from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.cache.redis_client import cache_manager
from app.config import settings
from app.db.models import Quote, UnderwritingAuditLog
from app.engine.underwriting import run_underwriting_engine
from app.errors import QuoteNotFoundError
from app.schemas import QuoteCreateRequest, QuoteResponse


async def create_quote(
    db: AsyncSession,
    payload: QuoteCreateRequest,
) -> QuoteResponse:
    rate_row, cache_hit = await cache_manager.get_rate(
        db=db,
        product_line=payload.product_line.value,
        state_code=payload.state_code,
        coverage_tier=payload.coverage_tier.value,
    )

    uw_result = run_underwriting_engine(payload, rate_row)

    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(hours=settings.quote_validity_hours)

    quote = Quote(
        applicant_name=payload.applicant_name.strip(),
        applicant_email=str(payload.applicant_email).lower(),
        applicant_age=payload.applicant_age,
        state_code=payload.state_code,
        product_line=payload.product_line.value,
        coverage_tier=payload.coverage_tier.value,
        deductible=payload.deductible,
        credit_tier=payload.credit_tier.value,
        prior_claims_count=payload.prior_claims_count,
        asset_value=payload.asset_value,
        riders=payload.riders,
        base_premium=uw_result.base_premium,
        total_multiplier=uw_result.total_multiplier,
        deductible_adjustment=uw_result.deductible_adjustment,
        riders_premium=uw_result.riders_premium,
        final_annual_premium=uw_result.final_annual_premium,
        monthly_premium=uw_result.monthly_premium,
        status="QUOTED",
        expires_at=expires_at,
    )
    db.add(quote)
    await db.flush()

    for entry in uw_result.audit_trail:
        db.add(
            UnderwritingAuditLog(
                quote_id=quote.id,
                rule_name=entry.rule_name,
                rule_version=entry.rule_version,
                outcome=entry.outcome,
                multiplier_applied=entry.multiplier_applied,
                premium_delta=entry.premium_delta,
                rationale=entry.rationale,
                input_snapshot=entry.input_snapshot,
            )
        )

    await db.commit()

    stmt = (
        select(Quote)
        .options(selectinload(Quote.audit_logs))
        .where(Quote.id == quote.id)
    )
    loaded = (await db.execute(stmt)).scalar_one()
    response = QuoteResponse.model_validate(loaded)
    response.cache_hit = cache_hit
    return response


async def get_quote_by_id(db: AsyncSession, quote_id: str) -> QuoteResponse:
    stmt = (
        select(Quote)
        .options(selectinload(Quote.audit_logs))
        .where(Quote.id == quote_id)
    )
    quote = (await db.execute(stmt)).scalar_one_or_none()
    if quote is None:
        raise QuoteNotFoundError(quote_id)
    return QuoteResponse.model_validate(quote)


async def list_quotes(db: AsyncSession, limit: int = 25) -> list[QuoteResponse]:
    stmt = (
        select(Quote)
        .options(selectinload(Quote.audit_logs))
        .order_by(Quote.created_at.desc())
        .limit(limit)
    )
    quotes = (await db.execute(stmt)).scalars().all()
    return [QuoteResponse.model_validate(q) for q in quotes]
