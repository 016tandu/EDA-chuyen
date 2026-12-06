"""
Usecase: Payment Triage Service (4-Layer Fast-Fail Orchestrator)
Hiện thực hóa kiến trúc phòng thủ 4 tầng:
- Layer 1: Pydantic Schema Validation (bảo vệ ở cấp Entrypoint Router)
- Layer 2: Blocking Rule Engine (Blacklist, Velocity check) -> Ngắt lỗi trong < 5ms
- Layer 3: Idempotency SHA-256 Cache -> Trả kết quả cũ tức thì trong < 3ms
- Layer 4: Conformal ML Inference -> Phân loại 3 ngã rẽ với độ trễ đuôi p99 < 30ms
"""

import time
import numpy as np
import pandas as pd
from typing import Dict, Any, Optional, List
import lightgbm as lgb

from src.domain.cost_matrix import CostMatrix, TriageDecision
from src.domain.conformal import ConformalPredictionSet
from src.usecase.conformal_engine import ConformalEngine
from src.adapter.cache.idempotency_cache import IdempotencyCache
from src.adapter.rules.rule_engine import RuleEngine
from src.adapter.telemetry.telemetry_service import TelemetryCollector
from src.entrypoint.api.schemas import CheckoutRequest, TriageResponse



class BlockingRuleError(Exception):
    """Lỗi ngắt sớm tại Layer 2 (Rule Engine)."""
    def __init__(self, error_code: str, message: str, latency_ms: float):
        self.error_code = error_code
        self.message = message
        self.latency_ms = latency_ms
        super().__init__(message)


class InvalidModelFeature(ValueError):
    def __init__(self, feature: str, message: str):
        self.feature = feature
        super().__init__(message)


class PaymentTriageService:
    def __init__(
        self,
        model: lgb.Booster,
        conformal_engine: ConformalEngine,
        feature_cols: List[str],
        categorical_features: Optional[List[str]] = None,
        rule_engine: Optional[RuleEngine] = None,
        cache: Optional[IdempotencyCache] = None,
        cost_matrix: Optional[CostMatrix] = None,
        telemetry: Optional[TelemetryCollector] = None
    ):
        self.model = model
        self.conformal_engine = conformal_engine
        self.feature_cols = feature_cols
        self.categorical_features = set(categorical_features or [])
        categorical_columns = [col for col in feature_cols if col in self.categorical_features]
        categories = getattr(model, "pandas_categorical", None)
        self.category_values = (
            {name: set(values) for name, values in zip(categorical_columns, categories)}
            if categories is not None and len(categories) == len(categorical_columns) else {}
        )
        self.rule_engine = rule_engine or RuleEngine()
        self.cache = cache or IdempotencyCache(ttl_seconds=300)
        self.cost_matrix = cost_matrix or CostMatrix()
        self.telemetry = telemetry or TelemetryCollector()


        # Tạo sẵn template dữ liệu chuẩn để tối ưu hóa tốc độ tạo row (< 2ms)
        self._template: Dict[str, Any] = {}
        for col in self.feature_cols:
            if col in self.categorical_features:
                self._template[col] = pd.Categorical([None])
            else:
                self._template[col] = np.array([np.nan], dtype=np.float32)

    def _build_card_id(self, req: CheckoutRequest) -> str:
        return f"{req.card1}_{req.card2 or 0.0}_{req.card3 or 0.0}_{req.card4 or 'na'}_{req.card6 or 'na'}_{req.addr1 or 0.0}"

    def _prepare_feature_row(self, req: CheckoutRequest, card_id: str) -> pd.DataFrame:
        """Tạo hàng dữ liệu 1-row với đầy đủ 440 đặc trưng siêu tốc (< 2ms)."""
        data_dict = dict(self._template)

        # 1. Các trường số
        data_dict["TransactionAmt"] = np.array([req.transaction_amt], dtype=np.float32)
        data_dict["log_TransactionAmt"] = np.array([np.log1p(req.transaction_amt)], dtype=np.float32)
        data_dict["amt_to_mean_card1"] = np.array([req.transaction_amt / 135.0], dtype=np.float32)
        data_dict["amt_to_std_card1"] = np.array([(req.transaction_amt - 135.0) / 230.0], dtype=np.float32)
        data_dict["card1"] = np.array([req.card1], dtype=np.float32)
        data_dict["card2"] = np.array([req.card2 if req.card2 is not None else np.nan], dtype=np.float32)
        data_dict["card3"] = np.array([req.card3 if req.card3 is not None else np.nan], dtype=np.float32)
        data_dict["addr1"] = np.array([req.addr1 if req.addr1 is not None else np.nan], dtype=np.float32)
        data_dict["addr2"] = np.array([req.addr2 if req.addr2 is not None else np.nan], dtype=np.float32)
        data_dict["C1"] = np.array([req.c1 if req.c1 is not None else 1.0], dtype=np.float32)
        data_dict["C2"] = np.array([req.c2 if req.c2 is not None else 1.0], dtype=np.float32)
        data_dict["D1"] = np.array([req.d1 if req.d1 is not None else 0.0], dtype=np.float32)
        data_dict["card_freq"] = np.array([1.0], dtype=np.float32)
        data_dict["client_freq"] = np.array([1.0], dtype=np.float32)
        data_dict["hour_of_day"] = np.array([12.0], dtype=np.float32)
        data_dict["day_of_week"] = np.array([3.0], dtype=np.float32)

        # 2. Các trường danh mục (Categorical)
        data_dict["ProductCD"] = pd.Categorical([req.product_cd])
        if req.card4:
            data_dict["card4"] = pd.Categorical([req.card4])
        if req.card6:
            data_dict["card6"] = pd.Categorical([req.card6])
        if req.p_emaildomain:
            data_dict["P_emaildomain"] = pd.Categorical([req.p_emaildomain])
        if req.device_info and "DeviceInfo" in self.categorical_features:
            data_dict["DeviceInfo"] = pd.Categorical([req.device_info])
        if req.device_type and "DeviceType" in self.categorical_features:
            data_dict["DeviceType"] = pd.Categorical([req.device_type])

        # 3. Gộp các đặc trưng bổ sung (nếu có)
        if req.extra_features:
            for k, v in req.extra_features.items():
                if k in data_dict:
                    if v is not None and (isinstance(v, bool) or not isinstance(v, (int, float, str))):
                        raise InvalidModelFeature(k, "Giá trị phải là số, chuỗi hoặc null.")
                    if k in self.categorical_features:
                        data_dict[k] = pd.Categorical([v])
                    else:
                        try:
                            with np.errstate(over="raise"):
                                data_dict[k] = np.array([v], dtype=np.float32)
                        except (ValueError, OverflowError, FloatingPointError) as error:
                            raise InvalidModelFeature(k, "Đặc trưng này cần giá trị số.") from error
                        if v is not None and not np.isfinite(data_dict[k][0]):
                            raise InvalidModelFeature(k, "Đặc trưng này cần giá trị số hữu hạn.")

        return pd.DataFrame(data_dict)

    def process_transaction(
        self, req: CheckoutRequest, feature_row: Optional[pd.DataFrame] = None,
        rule_card_id: Optional[str] = None, on_stage=None, prior_result=None,
    ) -> TriageResponse:
        t_start = time.perf_counter()
        card_id = self._build_card_id(req)

        # -------------------------------------------------------------
        # LAYER 2: BLOCKING RULE ENGINE (Fast-Fail trong < 3ms)
        # -------------------------------------------------------------
        if on_stage:
            on_stage("rules")
        passed, rule_code, err_msg = self.rule_engine.evaluate(rule_card_id or card_id, req.client_ip)
        if not passed:
            elapsed_ms = (time.perf_counter() - t_start) * 1000.0
            raise BlockingRuleError(
                error_code=rule_code or "RULE_VIOLATION",
                message=err_msg or "Giao dịch vi phạm quy tắc an ninh nghiêm trọng.",
                latency_ms=elapsed_ms
            )

        # -------------------------------------------------------------
        # LAYER 3: IDEMPOTENCY CACHE (SHA-256 Fast Replay trong < 2ms)
        # -------------------------------------------------------------
        if on_stage:
            on_stage("cache")
        cache_payload = req.model_dump(mode="json")
        if rule_card_id is not None:
            cache_payload["rule_card_id"] = rule_card_id
        hash_key = self.cache.compute_hash(cache_payload)
        cached_res = prior_result or self.cache.get(hash_key)
        if cached_res:
            elapsed_ms = (time.perf_counter() - t_start) * 1000.0
            if self.telemetry:
                self.telemetry.record_transaction(
                    transaction_id=str(req.transaction_id),
                    amount=req.transaction_amt,
                    layer="LAYER_3_CACHE",
                    decision=cached_res["decision"],
                    latency_ms=elapsed_ms,
                    fraud_prob=cached_res.get("fraud_probability"),
                    conformal_set=cached_res.get("conformal_set"),
                    reason="Idempotency Cache Replay"
                )
            return TriageResponse(
                transaction_id=req.transaction_id,
                decision=cached_res["decision"],
                fraud_probability=cached_res["fraud_probability"],
                conformal_set=cached_res["conformal_set"],
                estimated_cost_usd=cached_res["estimated_cost_usd"],
                layer_reached="LAYER_3_CACHE",
                cache_hit=True,
                latency_ms=round(elapsed_ms, 2),
                message=cached_res["message"],
                reason_codes=["IDEMPOTENT_REPLAY_SUCCESS"],
                decision_thresholds=cached_res.get("decision_thresholds"),
                feature_contributions=cached_res.get("feature_contributions", [])
            )


        # -------------------------------------------------------------
        # LAYER 4: CONFORMAL AI INFERENCE (Độ trễ p99 < 30ms)
        # -------------------------------------------------------------
        if on_stage:
            on_stage("model")
        X_row = feature_row if feature_row is not None else self._prepare_feature_row(req, card_id)
        fraud_prob = float(self.model.predict(X_row)[0])
        if on_stage:
            on_stage("model_scored")

        # Phân loại 3 ngã rẽ Conformal
        triage_set = self.conformal_engine.predict_triage(fraud_prob, transaction_id=req.transaction_id)
        if on_stage:
            on_stage("policy_evaluated")
        decision_enum = triage_set.decision

        # Tính toán chi phí ước tính
        estimated_cost = self.cost_matrix.calculate_cost(
            decision=decision_enum,
            is_fraud=1 if fraud_prob >= 0.5 else 0,
            transaction_amt=req.transaction_amt
        )

        reasons = []
        if decision_enum == TriageDecision.APPROVE:
            msg = "Điểm LightGBM dưới ngưỡng duyệt của chính sách."
            reasons.append("CONFORMAL_PROVABLY_SAFE")
        elif decision_enum == TriageDecision.STEP_UP_2FA:
            msg = "Điểm LightGBM nằm giữa ngưỡng duyệt và ngưỡng chặn, yêu cầu xác thực OTP."
            reasons.append("CONFORMAL_UNCERTAINTY_TRIAGE")
            reasons.append("STEP_UP_2FA_REQUIRED")
        else:
            block_threshold = self.conformal_engine.artifacts.optimal_cost_thresholds["t_block"]
            msg = (
                f"Điểm rủi ro LightGBM {fraud_prob:.2%} "
                f"đạt hoặc vượt ngưỡng chặn {block_threshold:.2%}."
            )
            reasons.append("CONFORMAL_HIGH_CONFIDENCE_FRAUD")
            reasons.append("TRANSACTION_BLOCKED")

        contributions = []
        thresholds = None
        if req.explain:
            policy = self.conformal_engine.artifacts.optimal_cost_thresholds
            thresholds = {key: policy[key] for key in ("t_approve", "t_block")}
            effects = self.model.predict(X_row, pred_contrib=True)[0][:-1]
            for index in np.argsort(-np.abs(effects))[:5]:
                if not effects[index]:
                    continue
                feature = self.feature_cols[index]
                value = X_row.iloc[0, index]
                contributions.append({
                    "feature": feature,
                    "value": None if pd.isna(value) else str(value),
                    "effect": round(float(effects[index]), 4),
                })

        elapsed_ms = (time.perf_counter() - t_start) * 1000.0

        response_data = {
            "transaction_id": req.transaction_id,
            "decision": decision_enum.value,
            "fraud_probability": fraud_prob,
            "conformal_set": triage_set.formatted_labels,
            "estimated_cost_usd": round(estimated_cost, 2),
            "layer_reached": "LAYER_4_CONFORMAL_ML",
            "cache_hit": False,
            "latency_ms": round(elapsed_ms, 2),
            "message": msg,
            "decision_thresholds": thresholds,
            "feature_contributions": contributions,
            "reason_codes": reasons
        }

        # Lưu đệm Layer 3 cho các yêu cầu lặp lại
        self.cache.set(hash_key, response_data)

        if self.telemetry:
            self.telemetry.record_transaction(
                transaction_id=str(req.transaction_id),
                amount=req.transaction_amt,
                layer="LAYER_4_CONFORMAL_ML",
                decision=decision_enum.value,
                latency_ms=elapsed_ms,
                fraud_prob=fraud_prob,
                conformal_set=triage_set.formatted_labels,
                reason=msg
            )

        return TriageResponse(**response_data)

