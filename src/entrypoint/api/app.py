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
from pathlib import Path
from secrets import randbits, token_urlsafe
from threading import Lock
import numpy as np
import pandas as pd
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.responses import JSONResponse, HTMLResponse
from fastapi.exceptions import RequestValidationError
from fastapi.staticfiles import StaticFiles

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from src.adapter.model_repository import ModelRepository
from src.usecase.conformal_engine import ConformalEngine
from src.domain.conformal import ConformalCalibrationConfig, CalibrationArtifacts
from src.domain.cost_matrix import CostMatrix
from src.usecase.triage_service import PaymentTriageService, BlockingRuleError, InvalidModelFeature
from src.entrypoint.api.schemas import (
    CheckoutRequest,
    DemoOrderRequest,
    DemoOrderResponse,
    DemoPaymentRequest,
    SimulatedPaymentRequest,
    TriageResponse,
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


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Khởi tạo mô hình, động cơ Conformal và tài nguyên Web UI khi khởi động API."""
    global triage_service, dashboard_html_content
    dashboard_html_content = _load_template_html("dashboard.html")
    triage_service = _init_triage_service()
    app.state.demo_orders = {}
    app.state.simulated_payments = {}
    app.state.demo_order_lock = Lock()
    yield


app = FastAPI(
    title="Payment Fraud Triage Engine API",
    description="Cổng API phân loại rủi ro gian lận thời gian thực với kiến trúc phòng thủ 4 tầng và Conformal Prediction",
    version="1.0.0",
    lifespan=lifespan
)
app.mount("/assets/payment", StaticFiles(directory=os.path.join(os.path.dirname(__file__), "..", "static")), name="payment-assets")


# --------------------------------------------------------------------------
# LAYER 1: SCHEMA VALIDATION ERROR HANDLER (Fast-Fail < 5ms)
# --------------------------------------------------------------------------
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    global triage_service
    errors = exc.errors()
    first_error = errors[0] if errors else {}
    msg = f"Lỗi cú pháp tại [{'.'.join(str(loc) for loc in first_error.get('loc', []))}]: {first_error.get('msg', 'Không hợp lệ')}"

    # Ghi nhận sự kiện vào Telemetry
    if triage_service and triage_service.telemetry:
        triage_service.telemetry.record_transaction(
            transaction_id="SYNTAX_ERR",
            amount=100.0,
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
        content=response_body.model_dump()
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
@app.get("/", response_class=HTMLResponse)
@app.get("/dashboard", response_class=HTMLResponse)
def get_dashboard():
    """Phục vụ giao diện điều khiển Dual-View Dashboard hoàn chỉnh."""
    global dashboard_html_content
    if not dashboard_html_content:
        dashboard_html_content = _load_template_html("dashboard.html")
    return HTMLResponse(content=dashboard_html_content, status_code=200)


# --------------------------------------------------------------------------
# API ENDPOINTS
# --------------------------------------------------------------------------
@app.get("/checkout", response_class=HTMLResponse)
def get_checkout():
    return HTMLResponse(content=_load_template_html("checkout.html"))


@app.get("/evidence", response_class=HTMLResponse)
def get_evidence():
    return HTMLResponse(content=_load_template_html("evidence.html"))


@app.get("/api/v1/demo/evaluation")
def demo_evaluation():
    reports = Path(PROJECT_ROOT) / "reports"
    return {
        "baseline": json.loads((reports / "metrics_baseline.json").read_text(encoding="utf-8")),
        "conformal": json.loads((reports / "metrics_conformal.json").read_text(encoding="utf-8")),
    }


@app.get("/api/v1/demo/transactions")
def list_demo_transactions(request: Request):
    with request.app.state.demo_order_lock:
        records = list(request.app.state.simulated_payments.values())
        return [{
            "transaction_id": item["transaction_id"],
            "created_at": item["created_at"],
            "amount": item["input"]["transaction_amt"],
            "status": item["status"],
            "decision": item["result"].get("decision", "RULE_BLOCK"),
        } for item in reversed(records)]


@app.get("/api/v1/demo/transactions/{transaction_id}")
def demo_transaction_detail(transaction_id: int, request: Request):
    with request.app.state.demo_order_lock:
        record = request.app.state.simulated_payments.get(transaction_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy giao dịch trong phiên.")
    return record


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
            "transaction_id": req.transaction_id, "created_at": time.strftime("%H:%M:%S"),
            "input": {"transaction_amt": req.transaction_amt, "p_emaildomain": req.p_emaildomain,
                      "card4": req.card4}, "feature_values": {}, "source_transaction_id": None,
        }
        try:
            result = triage_service.process_transaction(req)
        except BlockingRuleError as error:
            record.update(result={"layer": "LAYER_2_RULE", "message": error.message,
                                  "error_code": error.error_code}, status="RULE_BLOCK")
            with request.app.state.demo_order_lock:
                request.app.state.simulated_payments[req.transaction_id] = record
            raise
        row = triage_service._prepare_feature_row(req, triage_service._build_card_id(req))
        record.update(result=result.model_dump(),
                      feature_values={name: None if pd.isna(value) else str(value) for name, value in row.iloc[0].items()},
                      status="PENDING_OTP" if result.decision == "STEP_UP_2FA" else result.decision)
        with request.app.state.demo_order_lock:
            request.app.state.simulated_payments[req.transaction_id] = record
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
        "created_at": time.strftime("%H:%M:%S"),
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
        with request.app.state.demo_order_lock:
            request.app.state.simulated_payments[req.transaction_id] = record
        raise
    values = {name: None if pd.isna(value) else str(value) for name, value in row.iloc[0].items()}
    unchanged = (
        abs(payment.transaction_amt - features["TransactionAmt"]) < 1e-9
        and payment.card_network == features["card4"]
        and req.p_emaildomain == features["P_emaildomain"]
    )
    record.update(result=result.model_dump(), feature_values=values,
                  source_transaction_id=source["source_transaction_id"],
                  original_label=source["label"], input_unchanged=unchanged,
                  status="PENDING_OTP" if result.decision == "STEP_UP_2FA" else result.decision)
    with request.app.state.demo_order_lock:
        request.app.state.simulated_payments[req.transaction_id] = record
    return result


@app.post("/api/v1/demo/transactions/{transaction_id}/verify")
def verify_simulated_payment(transaction_id: int, verification: Verify2FARequest, request: Request):
    with request.app.state.demo_order_lock:
        record = request.app.state.simulated_payments.get(transaction_id)
        if not record or record["status"] != "PENDING_OTP" or verification.transaction_id != transaction_id:
            raise HTTPException(status_code=409, detail="Giao dịch không chờ xác thực.")
        result = verify_2fa(verification)
        if result.verified:
            record["status"] = "AUTHORIZED"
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
    with request.app.state.demo_order_lock:
        ids = set(request.app.state.simulated_payments)
    for item in stats["recent_audit_stream"]:
        item["detail_available"] = str(item["id"]) in {str(value) for value in ids}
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
