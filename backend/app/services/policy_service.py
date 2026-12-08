import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.models import Policy, Quote
from app.errors import (
    MissingIdempotencyKeyError,
    PolicyAlreadyBoundError,
    QuoteExpiredError,
    QuoteNotFoundError,
)
from app.schemas import PolicyBindRequest, PolicyResponse
from app.services.idempotency import check_idempotency, compute_request_hash, save_idempotency


def _generate_policy_number(product_line: str) -> str:
    year = datetime.now(timezone.utc).year
    suffix = uuid.uuid4().hex[:8].upper()
    prefix = product_line[:3].upper()
    return f"POL-{prefix}-{year}-{suffix}"


def _build_policy_response(policy: Policy, quote: Quote, replay: bool = False) -> PolicyResponse:
    return PolicyResponse(
        id=policy.id,
        policy_number=policy.policy_number,
        quote_id=policy.quote_id,
        status=policy.status,
        effective_date=policy.effective_date,
        expiration_date=policy.expiration_date,
        bound_at=policy.bound_at,
        final_annual_premium=quote.final_annual_premium,
        monthly_premium=quote.monthly_premium,
        coverage_tier=quote.coverage_tier,
        product_line=quote.product_line,
        applicant_name=quote.applicant_name,
        idempotent_replay=replay,
    )


async def bind_policy(
    db: AsyncSession,
    payload: PolicyBindRequest,
    idempotency_key: str | None,
) -> PolicyResponse:
    if not idempotency_key or not idempotency_key.strip():
        raise MissingIdempotencyKeyError()

    clean_key = idempotency_key.strip()
    endpoint = "POST:/policies/bind"
    req_hash = compute_request_hash(payload.model_dump(mode="json"))

    existing_idem = await check_idempotency(db, endpoint, clean_key, req_hash)
    if existing_idem is not None:
        _, stored_body = existing_idem
        stored_body["idempotent_replay"] = True
        return PolicyResponse.model_validate(stored_body)

    stmt = (
        select(Quote)
        .options(selectinload(Quote.policy))
        .where(Quote.id == payload.quote_id)
    )
    quote = (await db.execute(stmt)).scalar_one_or_none()
    if quote is None:
        raise QuoteNotFoundError(payload.quote_id)

    if quote.policy is not None or quote.status == "BOUND":
        existing_num = quote.policy.policy_number if quote.policy else "UNKNOWN"
        raise PolicyAlreadyBoundError(quote.id, existing_num)

    now = datetime.now(timezone.utc)
    expires_at = quote.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at < now:
        quote.status = "EXPIRED"
        await db.commit()
        raise QuoteExpiredError(quote.id, expires_at.isoformat())

    effective_date = payload.effective_date or now
    if effective_date.tzinfo is None:
        effective_date = effective_date.replace(tzinfo=timezone.utc)
    expiration_date = effective_date + timedelta(days=365)

    policy = Policy(
        policy_number=_generate_policy_number(quote.product_line),
        quote_id=quote.id,
        status="ACTIVE",
        effective_date=effective_date,
        expiration_date=expiration_date,
        bound_at=now,
    )
    quote.status = "BOUND"
    db.add(policy)
    await db.flush()

    response = _build_policy_response(policy, quote, replay=False)
    await save_idempotency(
        db=db,
        endpoint=endpoint,
        idempotency_key=clean_key,
        request_hash=req_hash,
        response_status=201,
        response_body=response.model_dump(mode="json"),
    )
    return response


async def get_policy_by_id(db: AsyncSession, policy_id: str) -> PolicyResponse | None:
    stmt = (
        select(Policy)
        .options(selectinload(Policy.quote))
        .where(Policy.id == policy_id)
    )
    policy = (await db.execute(stmt)).scalar_one_or_none()
    if policy is None:
        return None
    return _build_policy_response(policy, policy.quote, replay=False)


async def list_policies(db: AsyncSession, limit: int = 25) -> list[PolicyResponse]:
    stmt = (
        select(Policy)
        .options(selectinload(Policy.quote))
        .order_by(Policy.bound_at.desc())
        .limit(limit)
    )
    policies = (await db.execute(stmt)).scalars().all()
    return [_build_policy_response(p, p.quote, replay=False) for p in policies]
