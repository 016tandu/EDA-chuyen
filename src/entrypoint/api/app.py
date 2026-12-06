"""
Entrypoint: FastAPI Application (Clean Architecture Entrypoint)
Cung cấp REST API cho cổng thanh toán với kiến trúc phòng thủ 4 tầng và Web Dashboard:
- GET  / hoặc /dashboard (Dual-View Risk Control Dashboard)
- POST /api/v1/checkout/triage
- POST /api/v1/checkout/verify-2fa
- GET  /api/v1/telemetry/stats
- POST /api/v1/telemetry/reset
- GET  /api/v1/health
"""

import os
import sys
import time
import json
import hashlib
from pathlib import Path
from functools import lru_cache
from secrets import randbits, token_urlsafe
from threading import Lock
import numpy as np
import pandas as pd
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, HTTPException, Query, Request, status
from fastapi.responses import JSONResponse, HTMLResponse
from fastapi.responses import RedirectResponse, StreamingResponse
import asyncio
from starlette.concurrency import run_in_threadpool
from fastapi.exceptions import RequestValidationError
from fastapi.staticfiles import StaticFiles

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from src.adapter.analytics_store import AnalyticsStore, utc_now
from src.entrypoint.api.analytics import router as analytics_router
from src.adapter.model_repository import ModelRepository
from src.adapter.sandbox_catalog import sandbox_catalog
from src.adapter.stateful_store import StatefulStore
from src.usecase.conformal_engine import ConformalEngine
from src.usecase.tree_trace import first_tree_trace, trace_for_leaf
from src.domain.conformal import ConformalCalibrationConfig, CalibrationArtifacts
from src.domain.cost_matrix import CostMatrix, TriageDecision
from src.usecase.triage_service import PaymentTriageService, BlockingRuleError, InvalidModelFeature
from src.usecase.test_transaction import (
    TransactionNotInTestSet, list_test_transactions, load_test_transaction, raw_test_transaction,
)
from src.entrypoint.api.schemas import (
    CheckoutRequest,
    DemoOrderRequest,
    DemoOrderResponse,
    DemoPaymentRequest,
    SimulatedPaymentRequest,
    DashboardSimulationRequest,
    SandboxRequest,
    StatefulPaymentRequest,
    TriageResponse,
    SimulationTriageResponse,
    FastFailErrorResponse,
    HealthResponse,
    TelemetryStatsResponse,
    Verify2FARequest,
    Verify2FAResponse,
)

# Biến toàn cục giữ service
triage_service: Optional[PaymentTriageService] = None
start_time: float = time.time()
dashboard_html_content: str = ""
DEMO_PRODUCTS = {
    "headphones": {"name": "Tai nghe không dây", "price_cents": 20000},
    "keyboard": {"name": "Bàn phím cơ", "price_cents": 7900},
    "mouse": {"name": "Chuột không dây", "price_cents": 3500},
}
DEMO_PAYMENT_PROFILES = json.loads(
    Path(__file__).with_name("checkout_profiles.json").read_text(encoding="utf-8")
)
DEMO_TEST_CARDS = {
    "4242424242424242": "low",
    "5555555555554444": "medium",
    "5555555555552222": "high",
}
DEMO_MODEL_SAMPLES = {
    key: {"transaction_amt": 200, **DEMO_PAYMENT_PROFILES[method]}
    for key, method in (
        ("standard", "demo-4242"), ("review", "demo-4444"), ("high", "demo-1881")
    )
}


def _load_template_html(filename: str) -> str:
    template_path = os.path.join(os.path.dirname(__file__), "..", "templates", filename)
    if os.path.exists(template_path):
        with open(template_path, "r", encoding="utf-8") as f:
            content = f.read()
    else:
        return "<h1>Payment Shield (Template missing)</h1>"
    if "__PORTAL_NAVIGATION__" in content:
        navigation = Path(template_path).with_name("portal-navigation.html").read_text(encoding="utf-8")
        content = content.replace("__PORTAL_NAVIGATION__", navigation)
    if filename == "dashboard.html":
        return content.replace("__DEMO_MODEL_SAMPLES__", json.dumps(DEMO_MODEL_SAMPLES))
    if filename == "checkout.html":
        return content.replace("__DEMO_CATALOG__", json.dumps(DEMO_PRODUCTS))
    return content


def _init_triage_service() -> PaymentTriageService:
    models_dir = os.path.join(PROJECT_ROOT, "models")
    repo = ModelRepository(base_dir=models_dir)
    model, meta = repo.load_model("baseline_lightgbm")

    conformal_art_path = os.path.join(models_dir, "conformal_artifacts.json")
    with open(conformal_art_path, "r", encoding="utf-8") as f:
        art_data = json.load(f)

    config = ConformalCalibrationConfig(**art_data["config"])
    conformal_engine = ConformalEngine(config=config)
    conformal_engine.artifacts = CalibrationArtifacts(
        q_hat_0=art_data["q_hat_0"],
        q_hat_1=art_data["q_hat_1"],
        config=config,
        optimal_cost_thresholds=art_data["optimal_cost_thresholds"],
        metadata=art_data.get("metadata", {})
    )
    return PaymentTriageService(
        model=model,
        conformal_engine=conformal_engine,
        feature_cols=meta["features"],
        categorical_features=meta.get("metadata", {}).get("categorical_features", []),
        cost_matrix=CostMatrix()
    )


def _model_analysis(service: PaymentTriageService, row: pd.DataFrame, *, simulation=False, trace=None):
    shap_values = service.model.predict(row, pred_contrib=True)[0]
    feature_effects = []
    for name, effect in zip(service.feature_cols, shap_values[:-1]):
        raw_value = row[name].iloc[0]
        value = None if pd.isna(raw_value) else str(raw_value)
        effective_status = "missing" if value is None else "provided"
        if name in service.categorical_features and value is not None:
            categories = service.category_values.get(name)
            if categories is None:
                effective_status = "unverified"
            elif value not in categories:
                effective_status = "unseen"
        source = "ieee_row" if not simulation else "form"
        if value is None:
            source = "missing"
        elif simulation:
            if name in {"card1", "ProductCD", "C1", "C2", "D1", "card_freq", "client_freq", "hour_of_day", "day_of_week"}:
                source = "default"
            elif name in {"amt_to_mean_card1", "amt_to_std_card1"}:
                source = "estimated"
            elif name in {"log_TransactionAmt", "P_emaildomain"}:
                source = "derived"
        feature_effects.append({
            "source": source,
            "feature": name, "value": value, "status": effective_status, "effect": float(effect),
        })
    feature_effects.sort(key=lambda item: abs(item["effect"]), reverse=True)
    bias = float(shap_values[-1])
    total_effect = float(np.sum(shap_values[:-1]))
    return {
        "baseline_log_odds": bias,
        "baseline_probability": float(1 / (1 + np.exp(-bias))),
        "total_effect_log_odds": total_effect,
        "final_log_odds": bias + total_effect,
        "feature_effects": feature_effects,
        "leaf_indices": service.model.predict(row, pred_leaf=True).ravel().astype(int).tolist(),
        "tree_trace": trace or first_tree_trace(service.model, row),
    }

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Khởi tạo mô hình, động cơ Conformal và tài nguyên Web UI khi khởi động API."""
    global triage_service, dashboard_html_content
    dashboard_html_content = _load_template_html("dashboard.html")
    triage_service = _init_triage_service()
    app.state.demo_orders = {}
    db_path = Path(PROJECT_ROOT) / "data" / "analytics" / "portal.sqlite3"
    url = os.environ.get("FRAUD_DATABASE_URL")
    if not url:
        db_path.parent.mkdir(parents=True, exist_ok=True)
        url = "sqlite:///" + db_path.as_posix()
    if url.startswith("postgresql://"):
        url = url.replace("postgresql://", "postgresql+psycopg://", 1)
    app.state.analytics = AnalyticsStore(url)
    models = Path(PROJECT_ROOT) / "models"
    app.state.versions = {
        key: hashlib.sha256(path.read_bytes()).hexdigest()
        for key, path in [("model", models / "baseline_lightgbm/model.joblib"),
                          ("policy", models / "conformal_artifacts.json")]
    }
    app.state.demo_order_lock = Lock()
    app.state.stateful_store = None
    app.state.stateful_init_lock = Lock()
    try:
        yield
    finally:
        app.state.analytics.engine.dispose()


app = FastAPI(
    title="Payment Fraud Triage Engine API",
    description="Cổng API phân loại rủi ro gian lận thời gian thực với kiến trúc phòng thủ 4 tầng và Conformal Prediction",
    version="1.0.0",
    lifespan=lifespan
)
app.include_router(analytics_router)
app.mount("/assets/payment", StaticFiles(directory=os.path.join(os.path.dirname(__file__), "..", "static")), name="payment-assets")


# --------------------------------------------------------------------------
# LAYER 1: SCHEMA VALIDATION ERROR HANDLER (Fast-Fail < 5ms)
# --------------------------------------------------------------------------
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    global triage_service
    errors = exc.errors()
    first_error = errors[0] if errors else {}
    if isinstance(exc.body, dict) and "source_id" in exc.body:
        first_error = next((error for error in errors if "SandboxRequest" in error.get("loc", ())), first_error)
    msg = f"Lỗi cú pháp tại [{'.'.join(str(loc) for loc in first_error.get('loc', []))}]: {first_error.get('msg', 'Không hợp lệ')}"

    # Ghi nhận sự kiện vào Telemetry
    if triage_service and triage_service.telemetry and request.method == "POST" and request.url.path != "/api/v1/simulation/validate":
        triage_service.telemetry.record_transaction(
            transaction_id="SYNTAX_ERR",
            amount=0.0,
            layer="LAYER_1_SCHEMA",
            decision="FAST_FAIL_ERROR",
            latency_ms=1.5,
            reason=msg
        )

    response_body = FastFailErrorResponse(
        error_code="SCHEMA_VALIDATION_ERROR",
        message=msg,
        layer="LAYER_1_SCHEMA",
        latency_ms=1.5
    )
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={**response_body.model_dump(), "field": str(first_error.get("loc", [""])[-1])}
    )


# --------------------------------------------------------------------------
# LAYER 2: BLOCKING RULE ERROR HANDLER (Fast-Fail < 5ms)
# --------------------------------------------------------------------------
@app.exception_handler(BlockingRuleError)
async def blocking_rule_exception_handler(request: Request, exc: BlockingRuleError):
    global triage_service
    # Ghi nhận sự kiện vào Telemetry
    if triage_service and triage_service.telemetry:
        payload = getattr(request.state, "triage_payload", None)
        if payload is None:
            payload = await request.json()
        triage_service.telemetry.record_transaction(
            transaction_id=str(payload["transaction_id"]),
            amount=payload["transaction_amt"],
            layer="LAYER_2_RULE",
            decision="BLOCK",
            latency_ms=exc.latency_ms,
            reason=exc.message
        )

    response_body = FastFailErrorResponse(
        error_code=exc.error_code,
        message=exc.message,
        layer="LAYER_2_RULE",
        latency_ms=round(exc.latency_ms, 2)
    )
    return JSONResponse(
        status_code=status.HTTP_403_FORBIDDEN,
        content={**response_body.model_dump(), **(
            {"transaction_id": request.state.triage_payload["transaction_id"]}
            if getattr(request.state, "triage_payload", None) else {}
        )}
    )


# --------------------------------------------------------------------------
# WEB DASHBOARD ENDPOINTS
# --------------------------------------------------------------------------
@app.get("/dashboard", response_class=HTMLResponse)
def get_dashboard():
    """Phục vụ giao diện điều khiển Dual-View Dashboard hoàn chỉnh."""
    return HTMLResponse(
        content=_load_template_html("dashboard.html"),
        status_code=200,
        headers={"Cache-Control": "no-store"},
    )


# --------------------------------------------------------------------------
# API ENDPOINTS
# --------------------------------------------------------------------------
@app.get("/", response_class=HTMLResponse)
@app.get("/analytics", response_class=HTMLResponse)
@app.get("/analytics/transactions", response_class=HTMLResponse)
def analytics_page():
    return HTMLResponse(_load_template_html("analytics.html"), headers={"Cache-Control": "no-store"})


@app.get("/analytics/reports/{view}", response_class=HTMLResponse)
def report_page(view: str):
    if view not in {"risk", "devices", "otp", "model", "policy", "explanations", "health"}:
        raise HTTPException(404)
    return HTMLResponse(_load_template_html("analytics-report.html"), headers={"Cache-Control": "no-store"})


@lru_cache(maxsize=1)
def sandbox_experiment(service):
    cases = list(sandbox_catalog().values())
    rows = pd.DataFrame([case["features"] for case in cases], columns=service.feature_cols)
    for column in rows:
        rows[column] = rows[column].astype("category") if column in service.categorical_features else pd.to_numeric(rows[column])
    scores = service.model.predict(rows)
    contributions = np.abs(service.model.predict(rows, pred_contrib=True)[:, :-1]).mean(axis=0)
    return {"cases": [{"id": case["source_transaction_id"], "label": case["label"],
                       "amount": case["features"]["TransactionAmt"], "score": float(score),
                       "costs": {action.value: service.cost_matrix.calculate_cost(action, case["label"],
                                    case["features"]["TransactionAmt"]) for action in TriageDecision}}
                      for case, score in zip(cases, scores)],
            "importance": sorted([{"name": name, "mean_abs_shap": float(effect)}
                                  for name, effect in zip(service.feature_cols, contributions)],
                                 key=lambda item: item["mean_abs_shap"], reverse=True)[:20],
            "thresholds": service.conformal_engine.artifacts.optimal_cost_thresholds}


@app.get("/api/v1/analytics/sandbox-experiment")
def sandbox_experiment_data():
    return sandbox_experiment(triage_service)


@app.get("/checkout", response_class=HTMLResponse)
def get_checkout():
    return HTMLResponse(content=_load_template_html("checkout.html"))


@app.get("/evidence", response_class=HTMLResponse)
def get_evidence(id: Optional[int] = None):
    if id is not None:
        return RedirectResponse(f"/transactions/{id}")
    return HTMLResponse(content=_load_template_html("evidence.html"))


@app.get("/transactions/{transaction_id}", response_class=HTMLResponse)
def transaction_page(transaction_id: int, request: Request):
    demo_transaction_detail(transaction_id, request)
    return HTMLResponse(_load_template_html("transaction-detail.html"), headers={"Cache-Control": "no-store"})


@app.get("/test-transactions", response_class=HTMLResponse)
def get_test_transactions_page():
    return HTMLResponse(
        content=_load_template_html("test-transactions.html"),
        headers={"Cache-Control": "no-store"},
    )


@app.get("/api/v1/test-transactions")
def browse_test_transactions(
    offset: int = Query(0, ge=0),
    limit: int = Query(25, ge=1, le=100),
    query: str = Query("", max_length=16, pattern=r"^[0-9]*$"),
    label: Optional[int] = Query(None, ge=0, le=1),
):
    try:
        return list_test_transactions(Path(PROJECT_ROOT) / "data" / "processed", offset, limit, query, label)
    except FileNotFoundError as error:
        raise HTTPException(status_code=503, detail="Thiếu dữ liệu giao dịch Parquet trong data/processed.") from error


@app.get("/api/v1/test-transactions/{transaction_id}/raw")
def get_raw_test_transaction(transaction_id: int):
    if transaction_id <= 0:
        raise HTTPException(status_code=422, detail="Mã giao dịch phải là số nguyên dương.")
    try:
        return raw_test_transaction(Path(PROJECT_ROOT) / "data" / "processed", transaction_id)
    except TransactionNotInTestSet as error:
        raise HTTPException(status_code=404, detail="Không tìm thấy mã này trong tập kiểm thử.") from error
    except FileNotFoundError as error:
        raise HTTPException(status_code=503, detail="Thiếu dữ liệu Parquet trong data/processed.") from error


@app.get("/api/v1/test-transactions/{transaction_id}")
def inspect_test_transaction(transaction_id: int):
    global triage_service
    if transaction_id <= 0:
        raise HTTPException(status_code=422, detail="Mã giao dịch phải là số nguyên dương.")
    if not triage_service:
        triage_service = _init_triage_service()
    try:
        row, info = load_test_transaction(
            Path(PROJECT_ROOT) / "data" / "processed", transaction_id,
            triage_service.feature_cols, triage_service.categorical_features,
        )
    except TransactionNotInTestSet as error:
        raise HTTPException(
            status_code=404,
            detail="Không tìm thấy mã này trong tập kiểm thử từ ngày 150 trở đi.",
        ) from error
    except FileNotFoundError as error:
        raise HTTPException(
            status_code=503,
            detail="Thiếu dữ liệu Parquet trong data/processed; cần dữ liệu giao dịch và định danh.",
        ) from error
    score = float(triage_service.model.predict(row)[0])
    triage = triage_service.conformal_engine.predict_triage(score, transaction_id=transaction_id)
    policy = triage_service.conformal_engine.artifacts.optimal_cost_thresholds
    return {
        **info,
        "fraud_probability": score,
        "decision": triage.decision.value,
        "conformal_set": triage.formatted_labels,
        "decision_thresholds": {key: policy[key] for key in ("t_approve", "t_block")},
        "model_analysis": _model_analysis(triage_service, row),
        "replay_method": "existing_evaluation_pipeline",
    }


@app.get("/stateful", response_class=HTMLResponse)
def get_stateful_page():
    return HTMLResponse(content=_load_template_html("stateful.html"))


def _stateful_store(request: Request) -> StatefulStore:
    with request.app.state.stateful_init_lock:
        if request.app.state.stateful_store is None:
            database = Path(os.environ.get("STATEFUL_POC_DB", str(Path(PROJECT_ROOT) / "data" / "stateful" / "payments.sqlite3")))
            model_path = Path(PROJECT_ROOT) / "models" / "poc_student_labels.txt"
            if not model_path.is_file():
                raise HTTPException(status_code=503, detail="Chưa có mô hình Student PoC. Hãy chạy scripts/run_stateful_poc.py.")
            request.app.state.stateful_store = StatefulStore(database, model_path)
        return request.app.state.stateful_store


@app.post("/api/v1/stateful/payments")
def create_stateful_payment(payment: StatefulPaymentRequest, request: Request):
    try:
        return _stateful_store(request).evaluate(
            str(payment.request_id), payment.transaction_amt, payment.card_number,
            payment.card_network, payment.card_type, payment.email
        )
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error


@app.get("/api/v1/stateful/payments")
def list_stateful_payments(request: Request):
    return _stateful_store(request).recent()


@app.get("/api/v1/demo/evaluation")
def demo_evaluation():
    reports = Path(PROJECT_ROOT) / "reports"
    return {
        "baseline": json.loads((reports / "metrics_baseline.json").read_text(encoding="utf-8")),
        "conformal": json.loads((reports / "metrics_conformal.json").read_text(encoding="utf-8")),
    }


@app.get("/api/v1/demo/transactions")
def list_demo_transactions(request: Request):
    return request.app.state.analytics.page()


@app.get("/api/v1/demo/transactions/{transaction_id}")
def demo_transaction_detail(transaction_id: int, request: Request):
    record = request.app.state.analytics.get(transaction_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy giao dịch trong phiên.")
    return record


@app.get("/api/v1/demo/transactions/{transaction_id}/trees/{index}")
def saved_tree(transaction_id: int, index: int, request: Request):
    record = demo_transaction_detail(transaction_id, request)
    analysis = record.get("model_analysis") or {}
    if index == 0 and analysis.get("tree_trace"):
        stored = analysis["tree_trace"]
        if record.get("versions", {}).get("model") == request.app.state.versions["model"]:
            return trace_for_leaf(triage_service.model, index, stored["leaf_index"])
        return stored
    leaves = analysis.get("leaf_indices", [])
    if not 0 <= index < len(leaves):
        raise HTTPException(404, "Hồ sơ không chứa cây này.")
    if record["versions"]["model"] != request.app.state.versions["model"]:
        raise HTTPException(409, "Cần đúng phiên bản mô hình của giao dịch để dựng cây này.")
    return trace_for_leaf(triage_service.model, index, leaves[index])


def save_record(request, record):
    record.setdefault("source", "checkout")
    record["versions"] = request.app.state.versions
    if record.get("model_analysis"):
        calibration = triage_service.conformal_engine.artifacts
        record["calibration"] = {"alpha_legit": calibration.config.alpha_legit, "alpha_fraud": calibration.config.alpha_fraud,
                                 "q_legit": calibration.q_hat_0, "q_fraud": calibration.q_hat_1}
    try:
        return request.app.state.analytics.save(record)
    except ValueError as error:
        raise HTTPException(409, str(error)) from error


@app.post("/api/v1/demo/payments")
def create_simulated_payment(payment: SimulatedPaymentRequest, request: Request):
    global triage_service
    if not triage_service:
        triage_service = _init_triage_service()
    card_key = DEMO_TEST_CARDS.get(payment.card_number)
    if card_key is None:
        payload = {"card1": 12072, "product_cd": "S", "transaction_amt": payment.transaction_amt,
                   "card4": payment.card_network, "p_emaildomain": payment.email.rsplit("@", 1)[1].lower(),
                   "transaction_id": randbits(52) + 1, "explain": True}
        req = CheckoutRequest(**payload)
        request.state.triage_payload = payload
        record = {
            "transaction_id": req.transaction_id, "created_at": utc_now(),
            "input": {"transaction_amt": req.transaction_amt, "p_emaildomain": req.p_emaildomain,
                      "card4": req.card4}, "feature_values": {}, "source_transaction_id": None,
        }
        try:
            result = triage_service.process_transaction(req)
        except BlockingRuleError as error:
            record.update(result={"layer": "LAYER_2_RULE", "message": error.message,
                                  "error_code": error.error_code}, status="RULE_BLOCK")
            save_record(request, record)
            raise
        row = triage_service._prepare_feature_row(req, triage_service._build_card_id(req))
        record.update(result=result.model_dump(), model_analysis=_model_analysis(triage_service, row, simulation=True),
                      feature_values={name: None if pd.isna(value) else str(value) for name, value in row.iloc[0].items()},
                      status="PENDING_OTP" if result.decision == "STEP_UP_2FA" else result.decision)
        save_record(request, record)
        return result
    source = json.loads((Path(PROJECT_ROOT) / "models" / f"demo_ieee_{card_key}.json").read_text(encoding="utf-8"))
    features = source["features"]
    payload = {
        "card1": int(features["card1"]), "card2": features["card2"],
        "card3": features["card3"], "card6": features["card6"],
        "addr1": features["addr1"], "addr2": features["addr2"],
        "product_cd": features["ProductCD"], "transaction_amt": payment.transaction_amt,
        "card4": payment.card_network, "p_emaildomain": payment.email.rsplit("@", 1)[1].lower(),
        "transaction_id": randbits(52) + 1, "explain": True,
    }
    req = CheckoutRequest(**payload)
    request.state.triage_payload = payload
    record = {
        "transaction_id": req.transaction_id,
        "created_at": utc_now(),
        "input": {"transaction_amt": payment.transaction_amt, "p_emaildomain": req.p_emaildomain,
                  "card4": payment.card_network},
        "feature_values": {},
    }
    row_data = dict(features)
    row_data.update(TransactionAmt=req.transaction_amt, card4=req.card4, P_emaildomain=req.p_emaildomain,
                    log_TransactionAmt=float(np.log1p(req.transaction_amt)))
    mean, std = features["card1_amt_mean"], features["card1_amt_std"]
    row_data["amt_to_mean_card1"] = req.transaction_amt / (mean + 1e-5) if mean is not None else None
    row_data["amt_to_std_card1"] = (req.transaction_amt - mean) / (std + 1e-5) if mean is not None and std is not None else None
    row = pd.DataFrame([row_data], columns=triage_service.feature_cols)
    for col in triage_service.feature_cols:
        if col in triage_service.categorical_features:
            row[col] = row[col].astype("category")
        else:
            row[col] = pd.to_numeric(row[col])
    try:
        result = triage_service.process_transaction(req, feature_row=row)
    except BlockingRuleError as error:
        record.update(result={"layer": "LAYER_2_RULE", "message": error.message,
                              "error_code": error.error_code}, status="RULE_BLOCK")
        save_record(request, record)
        raise
    values = {name: None if pd.isna(value) else str(value) for name, value in row.iloc[0].items()}
    unchanged = (
        abs(payment.transaction_amt - features["TransactionAmt"]) < 1e-9
        and payment.card_network == features["card4"]
        and req.p_emaildomain == features["P_emaildomain"]
    )
    analysis = _model_analysis(triage_service, row)
    for item in analysis["feature_effects"]:
        if item["feature"] in {"TransactionAmt", "card4", "P_emaildomain"}:
            item["source"] = "form"
        if item["feature"] in {"log_TransactionAmt", "amt_to_mean_card1", "amt_to_std_card1"} and item["value"] is not None:
            item["source"] = "derived"
    record.update(result=result.model_dump(), feature_values=values, model_analysis=analysis,
                  source_transaction_id=source["source_transaction_id"],
                  original_label=source["label"], input_unchanged=unchanged,
                  status="PENDING_OTP" if result.decision == "STEP_UP_2FA" else result.decision)
    save_record(request, record)
    return result


@app.post("/api/v1/demo/transactions/{transaction_id}/verify")
def verify_simulated_payment(transaction_id: int, verification: Verify2FARequest, request: Request):
    result = verify_2fa(verification)
    if verification.transaction_id != transaction_id or not request.app.state.analytics.verify(transaction_id, result.verified):
        raise HTTPException(status_code=409, detail="Giao dịch không chờ xác thực.")
    return result


@app.get("/api/v1/health", response_model=HealthResponse)
def health_check():
    global triage_service, start_time
    return HealthResponse(
        status="HEALTHY",
        model_loaded=(triage_service is not None),
        conformal_calibrated=(triage_service is not None and triage_service.conformal_engine.artifacts is not None),
        cache_entries=len(triage_service.cache._cache) if triage_service else 0,
        uptime_seconds=round(time.time() - start_time, 2)
    )


@app.get("/api/v1/simulation/seeds")
def simulation_seeds():
    return [{"source_id": source["source_transaction_id"], "card_number": source["card"],
             "expected_decision": source["expected_decision"],
             "transaction_amt": f["TransactionAmt"], "card_network": f["card4"],
             "card_type": f["card6"], "email_domain": f["P_emaildomain"],
             "device_info": f["DeviceInfo"], "device_type": f["DeviceType"]}
            for source in sandbox_catalog().values() for f in [source["features"]]]


@app.post("/api/v1/simulation/validate")
def validate_simulation(payment: DashboardSimulationRequest | SandboxRequest):
    return {"valid": True}


@app.post("/api/v1/simulation/triage", response_model=SimulationTriageResponse)
def simulate_dashboard_transaction(payment: DashboardSimulationRequest | SandboxRequest, request: Request):
    global triage_service
    if not triage_service:
        triage_service = _init_triage_service()
    received_at = utc_now()
    timeline = [{"stage": "validated", "at": received_at}]

    def stage(name, **data):
        timeline.append({"stage": name, "at": utc_now()})
        if name not in {"model_scored", "policy_evaluated"} and (notify := getattr(request.state, "on_stage", None)):
            notify(name, **data)

    sandbox = isinstance(payment, SandboxRequest)
    if sandbox:
        source = sandbox_catalog()[payment.source_id]
        card = source["card"]
        fields = source["features"].copy()
        amount = payment.transaction_amt or fields["TransactionAmt"]
        edited = amount != fields["TransactionAmt"]
        if edited:
            fields["TransactionAmt"] = amount
            fields["log_TransactionAmt"] = float(np.log1p(amount))
            mean, std = fields["card1_amt_mean"], fields["card1_amt_std"]
            fields["amt_to_mean_card1"] = amount / (mean + 1e-5) if mean is not None else None
            fields["amt_to_std_card1"] = (amount - mean) / (std + 1e-5) if None not in (mean, std) else None
        row = pd.DataFrame([fields], columns=triage_service.feature_cols)
        for col in row:
            row[col] = row[col].astype("category") if col in triage_service.categorical_features else pd.to_numeric(row[col])
        payload = {k: fields[k] for k in ("card1","card2","card3","card4","card6","addr1","addr2")}
        payload.update(transaction_amt=amount, product_cd=fields["ProductCD"], p_emaildomain=fields["P_emaildomain"],
                       device_info=fields["DeviceInfo"], device_type=fields["DeviceType"])
    else:
        card = payment.card_number
        row = None
        payload = {
            "transaction_amt": payment.transaction_amt, "card1": 12072, "product_cd": "W",
            "card4": payment.card_network, "card6": payment.card_type,
            "p_emaildomain": payment.email.rsplit("@", 1)[1].lower(),
            "device_info": payment.device_info, "device_type": payment.device_type,
        }
    payload.update(transaction_id=payment.transaction_id or (randbits(52) or 1), explain=True, client_ip=payment.client_ip)
    request.state.triage_payload = payload
    rule_card_id = hashlib.sha256(card.encode("ascii")).hexdigest()
    category_status = {}
    for feature, value in (
        ("card4", payload["card4"]),
        ("card6", payload["card6"]),
        ("P_emaildomain", payload["p_emaildomain"]),
        ("DeviceType", payload["device_type"]),
        ("DeviceInfo", payload["device_info"]),
    ):
        categories = triage_service.category_values.get(feature)
        if not value:
            state = "not_provided"
        elif categories is None:
            state = "unavailable"
        elif value in categories:
            state = "recognized"
        else:
            state = "unseen"
        category_status[feature] = {"value": value, "status": state}
    explanation_inputs = {
        "amount_usd": payload["transaction_amt"],
        "client_ip": payment.client_ip,
        "categories": category_status,
    }
    record = {
        "transaction_id": payload["transaction_id"],
        "input": {"transaction_amt": payload["transaction_amt"],
                  "p_emaildomain": payload["p_emaildomain"], "card4": payload["card4"]},
        "feature_values": {},
        "source_transaction_id": None,
        "explanation_inputs": explanation_inputs,
        "origin": "dashboard_simulation",
        "source": "sandbox" if sandbox else "manual", "batch_id": str(payment.batch_id) if payment.batch_id else None,
        "device": payload["device_type"], "timeline": timeline, "created_at": received_at,
        "fingerprint": hashlib.sha256(json.dumps([payload, rule_card_id, payment.source_id if sandbox else None,
                                                  str(payment.batch_id)], sort_keys=True).encode()).hexdigest(),
    }
    if sandbox:
        explanation_inputs.update(source_id=payment.source_id, edited=edited)
        record.update(source_transaction_id=payment.source_id, source_seconds=source["source_seconds"],
                      original_label=source["label"], input_unchanged=not edited)
    previous = request.app.state.analytics.get(payment.transaction_id) if payment.transaction_id else None
    if previous and (record["fingerprint"] != previous.get("fingerprint") or previous["status"] == "RULE_BLOCK"):
        raise HTTPException(409, "Mã giao dịch đã được sử dụng. Hãy tạo mã mới.")
    try:
        req = CheckoutRequest(**payload)
        result = triage_service.process_transaction(req, feature_row=row, rule_card_id=rule_card_id,
                                                   on_stage=stage, prior_result=previous["result"] if previous else None)
        if previous:
            analysis = previous["model_analysis"]
            if notify := getattr(request.state, "on_stage", None):
                notify("trace", tree=analysis["tree_trace"], features=analysis["feature_effects"], cached=True)
            return SimulationTriageResponse(**result.model_dump(), device_info_status=category_status["DeviceInfo"]["status"],
                explanation_inputs=previous["explanation_inputs"], payment_status=previous["status"], model_analysis=analysis)
        if row is None:
            row = triage_service._prepare_feature_row(req, triage_service._build_card_id(req))
        trace = first_tree_trace(triage_service.model, row)
        if on_stage := getattr(request.state, "on_stage", None):
            values = []
            for name in {step["feature"] for step in trace["steps"]}:
                value = row[name].iloc[0]
                values.append({"feature": name, "value": None if pd.isna(value) else str(value),
                               "status": category_status.get(name, {}).get("status")})
            on_stage("trace", tree=trace, features=values, cached=result.cache_hit)
        model_analysis = _model_analysis(triage_service, row, simulation=not sandbox, trace=trace)
        if sandbox and edited:
            for item in model_analysis["feature_effects"]:
                if item["feature"] == "TransactionAmt":
                    item["source"] = "form"
                elif item["feature"] in {"log_TransactionAmt", "amt_to_mean_card1", "amt_to_std_card1"} and item["value"] is not None:
                    item["source"] = "derived"
        record.update(
            result=result.model_dump(),
            feature_values={name: None if pd.isna(value) else str(value) for name, value in row.iloc[0].items()},
            model_analysis=model_analysis,
            status="PENDING_OTP" if result.decision == "STEP_UP_2FA" else result.decision,
        )
        timeline.append({"stage": "decision", "at": utc_now()})
        saved = save_record(request, record)
        if saved["status"] == "RULE_BLOCK":
            raise HTTPException(409, "Mã giao dịch đã có quyết định chặn bởi luật.")
        response = dict(saved["result"])
        if saved is not record:
            response.update(cache_hit=True)
        return SimulationTriageResponse(
            **response, device_info_status=saved["explanation_inputs"]["categories"]["DeviceInfo"]["status"],
            explanation_inputs=saved["explanation_inputs"], payment_status=saved["status"], model_analysis=saved["model_analysis"],
        )
    except BlockingRuleError as error:
        if error.error_code == "RULE_VELOCITY_EXCEEDED":
            error = BlockingRuleError(
                error.error_code,
                "Thẻ giả lập đã gửi quá nhiều yêu cầu trong thời gian ngắn.",
                error.latency_ms,
            )
        record.update(result={"layer": "LAYER_2_RULE", "message": error.message,
                              "error_code": error.error_code}, status="RULE_BLOCK")
        timeline.append({"stage": "rule_block", "at": utc_now()})
        record["result"]["latency_ms"] = error.latency_ms
        if payment.transaction_id and request.app.state.analytics.get(payment.transaction_id):
            payload["transaction_id"] = record["transaction_id"] = randbits(52) or 1
        save_record(request, record)
        raise error


@app.post("/api/v1/simulation/stream")
async def stream_simulation(payment: DashboardSimulationRequest | SandboxRequest, request: Request):
    """Report actual stages of one submission through the same simulation handler."""
    async def events():
        queue = asyncio.Queue()
        loop = asyncio.get_running_loop()
        request.state.on_stage = lambda stage, **data: loop.call_soon_threadsafe(queue.put_nowait, {"stage": stage, **data})

        async def run():
            try:
                result = await run_in_threadpool(simulate_dashboard_transaction, payment, request)
                await queue.put({"status": 200, "result": result.model_dump()})
            except BlockingRuleError as exc:
                response = await blocking_rule_exception_handler(request, exc)
                await queue.put({"status": 403, "result": json.loads(response.body)})
            except HTTPException as exc:
                await queue.put({"status": exc.status_code, "result": {"message": exc.detail}})
            finally:
                await queue.put(None)

        task = asyncio.create_task(run())
        try:
            yield '{"stage":"validated"}\n'
            while (event := await queue.get()) is not None:
                yield json.dumps(event) + "\n"
        finally:
            await task

    return StreamingResponse(events(), media_type="application/x-ndjson", headers={"Cache-Control": "no-store"})


@app.post("/api/v1/checkout/triage", response_model=TriageResponse)
def triage_transaction(request: CheckoutRequest):
    global triage_service
    if not triage_service:
        triage_service = _init_triage_service()

    try:
        return triage_service.process_transaction(request)
    except InvalidModelFeature as error:
        raise RequestValidationError([{
            "loc": ("body", "extra_features", error.feature),
            "msg": str(error),
        }]) from error


@app.post("/api/v1/checkout/demo-orders", response_model=DemoOrderResponse, status_code=201)
def create_demo_order(order: DemoOrderRequest, request: Request):
    if order.items.keys() - DEMO_PRODUCTS.keys():
        raise HTTPException(status_code=422, detail="Sản phẩm không tồn tại.")
    total = sum(DEMO_PRODUCTS[sku]["price_cents"] * quantity for sku, quantity in order.items.items())
    order_id = token_urlsafe(12)
    with request.app.state.demo_order_lock:
        request.app.state.demo_orders[order_id] = {
            "details": order, "total_cents": total, "paid": False, "pending_id": None,
        }
    return DemoOrderResponse(order_id=order_id, total_cents=total)


@app.post("/api/v1/checkout/demo-payment", response_model=TriageResponse)
def submit_demo_payment(payment: DemoPaymentRequest, request: Request):
    with request.app.state.demo_order_lock:
        order = request.app.state.demo_orders.get(payment.order_id)
        if order is None:
            raise HTTPException(status_code=404, detail="Đơn hàng không tồn tại.")
        if order["paid"]:
            raise HTTPException(status_code=409, detail="Đơn hàng đã thanh toán.")
        payload = {
            **DEMO_PAYMENT_PROFILES[payment.payment_method],
            "transaction_amt": order["total_cents"] / 100,
            "transaction_id": randbits(52) + 1,
        }
        request.state.triage_payload = payload
        order["pending_id"] = None
        result = triage_transaction(CheckoutRequest(**payload))
        order["paid"] = result.decision == "APPROVE"
        if result.decision == "STEP_UP_2FA":
            order["pending_id"] = result.transaction_id
        return result


@app.post("/api/v1/checkout/demo-orders/{order_id}/verify", response_model=Verify2FAResponse)
def verify_demo_payment(order_id: str, verification: Verify2FARequest, request: Request):
    with request.app.state.demo_order_lock:
        order = request.app.state.demo_orders.get(order_id)
        if order is None or order["pending_id"] != verification.transaction_id:
            raise HTTPException(status_code=409, detail="Giao dịch không chờ xác thực cho đơn hàng này.")
        result = verify_2fa(verification)
        if result.verified:
            order["paid"] = True
            order["pending_id"] = None
        return result


@app.post("/api/v1/checkout/verify-2fa", response_model=Verify2FAResponse)
def verify_2fa(request: Verify2FARequest):
    """Xác thực mã OTP 2FA cho giao dịch nghi vấn."""
    t_start = time.perf_counter()
    # Mã OTP hợp lệ giả lập: "123456"
    is_valid = (request.otp_code.strip() == "123456")
    elapsed_ms = (time.perf_counter() - t_start) * 1000.0


    if is_valid:
        return Verify2FAResponse(
            transaction_id=request.transaction_id,
            verified=True,
            final_status="AUTHORIZED",
            message=f"Xác thực OTP thành công cho giao dịch #{request.transaction_id}. Thanh toán đã được phê duyệt an toàn.",
            latency_ms=round(elapsed_ms, 2)
        )
    else:
        return Verify2FAResponse(
            transaction_id=request.transaction_id,
            verified=False,
            final_status="REJECTED",
            message=f"Mã OTP không chính xác. Giao dịch #{request.transaction_id} tiếp tục bị khóa bảo vệ.",
            latency_ms=round(elapsed_ms, 2)
        )


@app.get("/api/v1/telemetry/stats", response_model=TelemetryStatsResponse)
def get_telemetry_stats(request: Request):
    """Lấy dữ liệu telemetry thống kê thời gian thực phục vụ Dashboard."""
    global triage_service
    if not triage_service:
        triage_service = _init_triage_service()
    stats = triage_service.telemetry.get_summary_stats()
    for item in stats["recent_audit_stream"]:
        key = str(item["id"])
        item["detail_available"] = key.isdigit() and request.app.state.analytics.has(int(key))
    return stats


@app.post("/api/v1/telemetry/reset")
def reset_telemetry():
    """Đặt lại dữ liệu telemetry."""
    global triage_service
    if triage_service and triage_service.telemetry:
        triage_service.telemetry.reset()
    return {"message": "Telemetry stats reset successfully."}


@app.post("/api/v1/cache/clear")
def clear_cache():
    global triage_service
    if triage_service:
        triage_service.cache.clear()
        triage_service.rule_engine.reset()
    return {"message": "Cache and rule engine history cleared successfully."}
