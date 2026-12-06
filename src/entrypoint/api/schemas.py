"""
Entrypoint Schemas: Pydantic Data Models (Layer 1 Schema Validation)
Kiểm tra chặt chẽ định dạng, kiểu dữ liệu, ràng buộc biên trước khi vào các tầng bên dưới.
"""

from typing import Annotated, Optional, Dict, Any, List, Literal
from uuid import UUID
import re
from email_validator import EmailNotValidError, validate_email
from ipaddress import ip_address
from pydantic import BaseModel, ConfigDict, Field, field_validator


class CheckoutRequest(BaseModel):
    transaction_id: int = Field(..., description="Mã định danh giao dịch duy nhất")
    transaction_amt: float = Field(..., gt=0.0, le=1_000_000.0, description="Số tiền thanh toán phải lớn hơn 0 và không quá $1,000,000")
    product_cd: str = Field(..., min_length=1, max_length=5, description="Mã nhóm sản phẩm (W, C, R, H, S)")
    card1: int = Field(..., gt=0, le=999999, description="Mã dải thẻ / Ngân hàng phát hành (BIN)")
    card2: Optional[float] = Field(None, ge=0.0, le=999.0)
    card3: Optional[float] = Field(None, ge=0.0, le=999.0)
    card4: Optional[str] = Field(None, max_length=20)
    card6: Optional[str] = Field(None, max_length=20)
    addr1: Optional[float] = Field(None, ge=0.0, le=9999.0)
    addr2: Optional[float] = Field(None, ge=0.0, le=999.0)
    client_ip: Optional[str] = Field(None, max_length=45)
    device_info: Optional[str] = Field(None, max_length=100)
    device_type: Optional[Literal["desktop", "mobile"]] = None
    p_emaildomain: Optional[str] = Field(None, max_length=50)
    c1: Optional[float] = Field(None, ge=0.0)
    c2: Optional[float] = Field(None, ge=0.0)
    d1: Optional[float] = Field(None, ge=0.0)
    explain: bool = False
    extra_features: Optional[Dict[str, Any]] = Field(default_factory=dict)

    @field_validator("product_cd")
    @classmethod
    def validate_product_code(cls, v: str) -> str:
        clean = v.strip().upper()
        if clean not in {"W", "C", "R", "H", "S"}:
            raise ValueError(f"Mã sản phẩm [{v}] không hợp lệ. Phải thuộc một trong các mã: W, C, R, H, S.")
        return clean


class DemoOrderRequest(BaseModel):
    items: dict[str, Annotated[int, Field(strict=True, ge=1, le=10)]] = Field(
        min_length=1, max_length=10
    )
    recipient: Annotated[str, Field(min_length=1, max_length=80)]
    address: Annotated[str, Field(min_length=1, max_length=200)]

    @field_validator("recipient", "address", mode="before")
    @classmethod
    def strip_shipping_detail(cls, value: Any) -> Any:
        return value.strip() if isinstance(value, str) else value


class DemoOrderResponse(BaseModel):
    order_id: str
    total_cents: int


class DemoPaymentRequest(BaseModel):
    order_id: str
    payment_method: Literal["demo-4242", "demo-4444", "demo-1881"]


class SimulatedPaymentRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    transaction_amt: float = Field(gt=0, le=1_000_000, allow_inf_nan=False)
    email: str = Field(min_length=3, max_length=100, pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
    card_number: str = Field(pattern=r"^[0-9]{13,19}$")
    card_network: Literal["visa", "mastercard", "discover", "american express"]
    expiry: str = Field(pattern=r"^(0[1-9]|1[0-2])/\d{2}$")
    cvv: str = Field(pattern=r"^\d{3,4}$")


class BankReference(BaseModel):
    batch_id: Optional[UUID] = None
    iban: Optional[str] = Field(None, max_length=48)
    bic: Optional[str] = Field(None, max_length=11)

    @field_validator("iban", "bic")
    @classmethod
    def validate_bank_code(cls, value, info):
        from stdnum import bic, iban
        if value is None:
            return None
        validator = iban if info.field_name == "iban" else bic
        if not validator.is_valid(value):
            raise ValueError(f"{info.field_name.upper()} không hợp lệ.")
        return validator.compact(value)


class SandboxRequest(BankReference):
    model_config = ConfigDict(extra="forbid")
    source_id: int = Field(gt=0, strict=True)
    transaction_amt: Optional[float] = Field(None, gt=0, le=1_000_000, allow_inf_nan=False)
    transaction_id: Optional[int] = Field(None, gt=0, le=4503599627370495)
    client_ip: Optional[str] = Field(None, max_length=45)

    @field_validator("source_id")
    @classmethod
    def check_source(cls, value):
        from src.adapter.sandbox_catalog import sandbox_catalog
        if value not in sandbox_catalog():
            raise ValueError("Bản ghi không thuộc danh sách sandbox.")
        return value

    @field_validator("client_ip")
    @classmethod
    def validate_ip(cls, value):
        return str(ip_address(value)) if value else None


class DashboardSimulationRequest(BankReference):
    model_config = ConfigDict(extra="forbid")
    transaction_id: Optional[int] = Field(None, gt=0, le=4503599627370495)
    transaction_amt: float = Field(gt=0, le=1_000_000, allow_inf_nan=False)
    card_number: str = Field(pattern=r"^[0-9]{13,19}$")
    card_network: Literal["visa", "mastercard", "discover", "american express"]
    card_type: Literal["credit", "debit"]
    email: str = Field(min_length=3, max_length=100, pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
    address: str = Field(min_length=1, max_length=250)
    billing_country: Optional[Literal["VN", "US"]] = None
    postal_code: Optional[str] = Field(None, max_length=10, validate_default=True)
    client_ip: Optional[str] = Field(None, max_length=45)
    device_info: Optional[str] = Field(None, max_length=100)
    device_type: Optional[Literal["desktop", "mobile"]] = None

    @field_validator("address")
    @classmethod
    def validate_address(cls, value: str) -> str:
        value = value.strip()
        if len(value) < 3 or not any(char.isalnum() for char in value) or not value.isprintable():
            raise ValueError("Địa chỉ cần ít nhất 3 ký tự in được, gồm chữ hoặc số.")
        return value

    @field_validator("postal_code")
    @classmethod
    def validate_postcode(cls, value, info):
        country = info.data.get("billing_country")
        patterns = {"VN": r"[0-9]{5}", "US": r"[0-9]{5}(-[0-9]{4})?"}
        if country and not re.fullmatch(patterns[country], value or ""):
            raise ValueError("Mã bưu chính chưa đúng định dạng của quốc gia đã chọn.")
        if value and not country:
            raise ValueError("Chọn quốc gia để kiểm tra mã bưu chính.")
        return value

    @field_validator("email")
    @classmethod
    def validate_contact(cls, value):
        try:
            return validate_email(value, check_deliverability=False, test_environment=True).normalized
        except EmailNotValidError as exc:
            raise ValueError("Địa chỉ email chưa đúng cú pháp.") from exc

    @field_validator("client_ip")
    @classmethod
    def validate_ip(cls, value: Optional[str]) -> Optional[str]:
        return str(ip_address(value)) if value else None


class StatefulPaymentRequest(SimulatedPaymentRequest):
    request_id: UUID
    card_type: Literal["credit", "debit"]


class TriageResponse(BaseModel):
    transaction_id: int
    decision: str  # "APPROVE", "STEP_UP_2FA", "BLOCK"
    fraud_probability: float
    conformal_set: List[str]
    estimated_cost_usd: float
    layer_reached: str
    cache_hit: bool
    latency_ms: float
    message: str
    reason_codes: List[str] = Field(default_factory=list)
    decision_thresholds: Optional[Dict[str, float]] = None
    feature_contributions: List[Dict[str, Any]] = Field(default_factory=list)


class SimulationTriageResponse(TriageResponse):
    device_info_status: Literal["recognized", "unseen", "not_provided", "unavailable"]
    explanation_inputs: Dict[str, Any]
    payment_status: str
    model_analysis: Dict[str, Any]


class FastFailErrorResponse(BaseModel):
    error_code: str
    message: str
    layer: str
    latency_ms: float


class HealthResponse(BaseModel):
    status: str
    model_loaded: bool
    conformal_calibrated: bool
    cache_entries: int
    uptime_seconds: float


class Verify2FARequest(BaseModel):
    transaction_id: int = Field(..., description="Mã giao dịch cần xác thực OTP")
    otp_code: str = Field(..., min_length=4, max_length=10, description="Mã OTP do người dùng nhập")


class Verify2FAResponse(BaseModel):
    transaction_id: int
    verified: bool
    final_status: str  # "AUTHORIZED", "REJECTED"
    message: str
    latency_ms: float


class TelemetryStatsResponse(BaseModel):
    uptime_seconds: float
    total_transactions: int
    total_amount_usd: float
    fraud_loss_prevented_usd: float
    early_exit_count: int
    early_exit_rate_pct: float
    layer_counts: Dict[str, int]
    decision_counts: Dict[str, int]
    latency_benchmarks: Dict[str, float]
    recent_audit_stream: List[Dict[str, Any]]

