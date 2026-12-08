from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class ProductLine(str, Enum):
    AUTO = "AUTO"
    HOME = "HOME"
    COMMERCIAL = "COMMERCIAL"


class CoverageTier(str, Enum):
    BASIC = "BASIC"
    STANDARD = "STANDARD"
    PREMIER = "PREMIER"


class CreditTier(str, Enum):
    EXCELLENT = "EXCELLENT"
    GOOD = "GOOD"
    FAIR = "FAIR"
    POOR = "POOR"


ALLOWED_STATES = {"CA", "NY", "TX", "FL", "WA"}
ALLOWED_DEDUCTIBLES = {250, 500, 1000, 2500}
ALLOWED_RIDERS = {
    "ROADSIDE_ASSISTANCE",
    "RENTAL_REIMBURSEMENT",
    "FLOOD_ENDORSEMENT",
    "CYBER_LIABILITY",
    "UMBRELLA_EXCESS",
}


class QuoteCreateRequest(BaseModel):
    applicant_name: str = Field(..., min_length=2, max_length=120)
    applicant_email: EmailStr
    applicant_age: int = Field(..., ge=18, le=95)
    state_code: str = Field(..., min_length=2, max_length=2)
    product_line: ProductLine
    coverage_tier: CoverageTier
    deductible: int = Field(..., ge=250, le=2500)
    credit_tier: CreditTier
    prior_claims_count: int = Field(default=0, ge=0, le=20)
    asset_value: Decimal = Field(..., gt=Decimal("1000"), le=Decimal("10000000"))
    riders: list[str] = Field(default_factory=list, max_length=5)

    @field_validator("state_code")
    @classmethod
    def validate_state(cls, v: str) -> str:
        code = v.strip().upper()
        if code not in ALLOWED_STATES:
            raise ValueError(f"Unsupported state '{code}'. Supported states: {sorted(ALLOWED_STATES)}")
        return code

    @field_validator("deductible")
    @classmethod
    def validate_deductible(cls, v: int) -> int:
        if v not in ALLOWED_DEDUCTIBLES:
            raise ValueError(f"Deductible must be one of {sorted(ALLOWED_DEDUCTIBLES)}")
        return v

    @field_validator("riders")
    @classmethod
    def validate_riders(cls, v: list[str]) -> list[str]:
        normalized = []
        for rider in v:
            code = rider.strip().upper()
            if code not in ALLOWED_RIDERS:
                raise ValueError(f"Unsupported rider '{code}'. Allowed: {sorted(ALLOWED_RIDERS)}")
            if code not in normalized:
                normalized.append(code)
        return normalized


class AuditLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    rule_name: str
    rule_version: str
    outcome: str
    multiplier_applied: Decimal
    premium_delta: Decimal
    rationale: str
    input_snapshot: dict[str, Any]
    evaluated_at: datetime


class QuoteResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    applicant_name: str
    applicant_email: str
    applicant_age: int
    state_code: str
    product_line: str
    coverage_tier: str
    deductible: int
    credit_tier: str
    prior_claims_count: int
    asset_value: Decimal
    riders: list[str]
    base_premium: Decimal
    total_multiplier: Decimal
    deductible_adjustment: Decimal
    riders_premium: Decimal
    final_annual_premium: Decimal
    monthly_premium: Decimal
    status: str
    expires_at: datetime
    created_at: datetime
    cache_hit: bool = False
    audit_logs: list[AuditLogResponse] = Field(default_factory=list)


class PolicyBindRequest(BaseModel):
    quote_id: str = Field(..., min_length=10, max_length=64)
    effective_date: datetime | None = None
    payment_plan: str = Field(default="ANNUAL", pattern="^(ANNUAL|MONTHLY)$")


class PolicyResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    policy_number: str
    quote_id: str
    status: str
    effective_date: datetime
    expiration_date: datetime
    bound_at: datetime
    final_annual_premium: Decimal
    monthly_premium: Decimal
    coverage_tier: str
    product_line: str
    applicant_name: str
    idempotent_replay: bool = False


class RateLookupResponse(BaseModel):
    id: int
    product_line: str
    state_code: str
    coverage_tier: str
    base_annual_rate: Decimal
    regional_hazard_multiplier: Decimal
    min_deductible: int
    max_coverage_limit: int
    cache_hit: bool


class HealthResponse(BaseModel):
    status: str
    database: str
    redis: str


class ErrorDetail(BaseModel):
    code: str
    message: str
    details: Any = None
    request_id: str | None = None


class ErrorEnvelope(BaseModel):
    error: ErrorDetail
