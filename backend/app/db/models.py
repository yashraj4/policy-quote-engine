import uuid
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    JSON,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


JSONVariant = JSON().with_variant(JSONB(), "postgresql")


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class RateTable(Base):
    """Base rates and regional hazard multipliers indexed for high-frequency lookups."""

    __tablename__ = "rate_tables"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    product_line: Mapped[str] = mapped_column(String(32), nullable=False)
    state_code: Mapped[str] = mapped_column(String(8), nullable=False)
    coverage_tier: Mapped[str] = mapped_column(String(32), nullable=False)
    base_annual_rate: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    regional_hazard_multiplier: Mapped[Decimal] = mapped_column(
        Numeric(6, 4), nullable=False, default=Decimal("1.0000")
    )
    min_deductible: Mapped[int] = mapped_column(Integer, nullable=False, default=250)
    max_coverage_limit: Mapped[int] = mapped_column(Integer, nullable=False, default=500000)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )

    __table_args__ = (
        UniqueConstraint(
            "product_line", "state_code", "coverage_tier", name="uq_rate_product_state_tier"
        ),
        Index(
            "ix_rate_lookup_composite",
            "product_line",
            "state_code",
            "coverage_tier",
            "is_active",
        ),
    )


class Quote(Base):
    """Calculated insurance quote with snapshot of applicant risk inputs and premium breakdown."""

    __tablename__ = "quotes"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    applicant_name: Mapped[str] = mapped_column(String(120), nullable=False)
    applicant_email: Mapped[str] = mapped_column(String(255), nullable=False)
    applicant_age: Mapped[int] = mapped_column(Integer, nullable=False)
    state_code: Mapped[str] = mapped_column(String(8), nullable=False)
    product_line: Mapped[str] = mapped_column(String(32), nullable=False)
    coverage_tier: Mapped[str] = mapped_column(String(32), nullable=False)
    deductible: Mapped[int] = mapped_column(Integer, nullable=False)
    credit_tier: Mapped[str] = mapped_column(String(32), nullable=False)
    prior_claims_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    asset_value: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    riders: Mapped[list[str]] = mapped_column(JSONVariant, nullable=False, default=list)

    base_premium: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    total_multiplier: Mapped[Decimal] = mapped_column(Numeric(8, 4), nullable=False)
    deductible_adjustment: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    riders_premium: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    final_annual_premium: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    monthly_premium: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)

    status: Mapped[str] = mapped_column(String(24), nullable=False, default="QUOTED")
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )

    audit_logs: Mapped[list["UnderwritingAuditLog"]] = relationship(
        back_populates="quote",
        cascade="all, delete-orphan",
        order_by="UnderwritingAuditLog.id",
    )
    policy: Mapped["Policy | None"] = relationship(back_populates="quote", uselist=False)

    __table_args__ = (
        Index("ix_quotes_email_status_created", "applicant_email", "status", "created_at"),
    )


class UnderwritingAuditLog(Base):
    """Relational audit trail recording every rule evaluation for a quote."""

    __tablename__ = "underwriting_audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    quote_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("quotes.id", ondelete="CASCADE"), nullable=False
    )
    rule_name: Mapped[str] = mapped_column(String(64), nullable=False)
    rule_version: Mapped[str] = mapped_column(String(16), nullable=False, default="1.0.0")
    outcome: Mapped[str] = mapped_column(String(24), nullable=False)
    multiplier_applied: Mapped[Decimal] = mapped_column(
        Numeric(8, 4), nullable=False, default=Decimal("1.0000")
    )
    premium_delta: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False, default=Decimal("0.00")
    )
    rationale: Mapped[str] = mapped_column(Text, nullable=False)
    input_snapshot: Mapped[dict[str, Any]] = mapped_column(JSONVariant, nullable=False)
    evaluated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )

    quote: Mapped["Quote"] = relationship(back_populates="audit_logs")

    __table_args__ = (Index("ix_audit_quote_evaluated", "quote_id", "evaluated_at"),)


class Policy(Base):
    """Bound insurance policy linked 1:1 to an accepted quote."""

    __tablename__ = "policies"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    policy_number: Mapped[str] = mapped_column(String(32), nullable=False, unique=True)
    quote_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("quotes.id", ondelete="RESTRICT"), nullable=False, unique=True
    )
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="ACTIVE")
    effective_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    expiration_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    bound_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )

    quote: Mapped["Quote"] = relationship(back_populates="policy")

    __table_args__ = (Index("ix_policies_status_bound", "status", "bound_at"),)


class IdempotencyKey(Base):
    """Durable idempotency store preventing duplicate quote creation or policy binding."""

    __tablename__ = "idempotency_keys"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    idempotency_key: Mapped[str] = mapped_column(String(128), nullable=False)
    endpoint: Mapped[str] = mapped_column(String(64), nullable=False)
    request_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    response_status: Mapped[int] = mapped_column(Integer, nullable=False)
    response_body: Mapped[dict[str, Any]] = mapped_column(JSONVariant, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )

    __table_args__ = (
        UniqueConstraint("endpoint", "idempotency_key", name="uq_endpoint_idempotency_key"),
        Index("ix_idempotency_lookup", "endpoint", "idempotency_key"),
    )
