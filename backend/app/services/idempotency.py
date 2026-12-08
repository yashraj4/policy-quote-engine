import hashlib
import json
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.cache.redis_client import cache_manager
from app.db.models import IdempotencyKey
from app.errors import IdempotencyConflictError


def compute_request_hash(payload: dict[str, Any]) -> str:
    canonical = json.dumps(payload, sort_keys=True, default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


async def check_idempotency(
    db: AsyncSession,
    endpoint: str,
    idempotency_key: str,
    request_hash: str,
) -> tuple[int, dict[str, Any]] | None:
    """
    Look up an existing idempotency record in Redis first, then PostgreSQL.
    Raises IdempotencyConflictError if key was reused with a different payload.
    """
    cached = await cache_manager.get_idempotency(endpoint, idempotency_key)
    if cached is not None:
        if cached["request_hash"] != request_hash:
            raise IdempotencyConflictError(idempotency_key)
        return cached["response_status"], cached["response_body"]

    stmt = select(IdempotencyKey).where(
        IdempotencyKey.endpoint == endpoint,
        IdempotencyKey.idempotency_key == idempotency_key,
    )
    result = await db.execute(stmt)
    record = result.scalar_one_or_none()
    if record is None:
        return None

    if record.request_hash != request_hash:
        raise IdempotencyConflictError(idempotency_key)

    await cache_manager.set_idempotency(
        endpoint,
        idempotency_key,
        {
            "request_hash": record.request_hash,
            "response_status": record.response_status,
            "response_body": record.response_body,
        },
    )
    return record.response_status, record.response_body


async def save_idempotency(
    db: AsyncSession,
    endpoint: str,
    idempotency_key: str,
    request_hash: str,
    response_status: int,
    response_body: dict[str, Any],
) -> None:
    record = IdempotencyKey(
        endpoint=endpoint,
        idempotency_key=idempotency_key,
        request_hash=request_hash,
        response_status=response_status,
        response_body=response_body,
    )
    db.add(record)
    await db.commit()
    await cache_manager.set_idempotency(
        endpoint,
        idempotency_key,
        {
            "request_hash": request_hash,
            "response_status": response_status,
            "response_body": response_body,
        },
    )
