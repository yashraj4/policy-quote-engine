import json
import logging
from typing import Any

import redis.asyncio as aioredis
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db.models import RateTable
from app.errors import RateNotFoundError

logger = logging.getLogger(__name__)


class RedisCacheManager:
    """Manages Redis connections, rate lookup caching, and idempotency fast-path."""

    def __init__(self) -> None:
        self.client: aioredis.Redis | None = None

    async def connect(self) -> None:
        try:
            self.client = aioredis.from_url(
                settings.redis_url,
                encoding="utf-8",
                decode_responses=True,
                socket_connect_timeout=2,
                socket_timeout=2,
            )
            await self.client.ping()
        except Exception as exc:
            logger.warning("Redis unavailable (%s); continuing with DB fallback.", exc)
            self.client = None

    async def close(self) -> None:
        if self.client is not None:
            await self.client.aclose()
            self.client = None

    async def ping(self) -> bool:
        if self.client is None:
            return False
        try:
            return bool(await self.client.ping())
        except Exception:
            return False

    @staticmethod
    def rate_cache_key(product_line: str, state_code: str, coverage_tier: str) -> str:
        return f"rate:{product_line.upper()}:{state_code.upper()}:{coverage_tier.upper()}"

    async def get_rate(
        self,
        db: AsyncSession,
        product_line: str,
        state_code: str,
        coverage_tier: str,
    ) -> tuple[dict[str, Any], bool]:
        """
        Cache-aside rate lookup.
        Returns (rate_dict, cache_hit).
        """
        key = self.rate_cache_key(product_line, state_code, coverage_tier)

        if self.client is not None:
            try:
                cached = await self.client.get(key)
                if cached is not None:
                    return json.loads(cached), True
            except Exception as exc:
                logger.warning("Redis GET failed for %s: %s", key, exc)

        stmt = select(RateTable).where(
            RateTable.product_line == product_line.upper(),
            RateTable.state_code == state_code.upper(),
            RateTable.coverage_tier == coverage_tier.upper(),
            RateTable.is_active.is_(True),
        )
        result = await db.execute(stmt)
        rate = result.scalar_one_or_none()
        if rate is None:
            raise RateNotFoundError(product_line, state_code, coverage_tier)

        payload = {
            "id": rate.id,
            "product_line": rate.product_line,
            "state_code": rate.state_code,
            "coverage_tier": rate.coverage_tier,
            "base_annual_rate": str(rate.base_annual_rate),
            "regional_hazard_multiplier": str(rate.regional_hazard_multiplier),
            "min_deductible": rate.min_deductible,
            "max_coverage_limit": rate.max_coverage_limit,
        }

        if self.client is not None:
            try:
                await self.client.setex(
                    key, settings.rate_cache_ttl_seconds, json.dumps(payload)
                )
            except Exception as exc:
                logger.warning("Redis SETEX failed for %s: %s", key, exc)

        return payload, False

    async def warm_rate_cache(self, db: AsyncSession) -> int:
        """Preload active rate tables into Redis on startup."""
        if self.client is None:
            return 0
        stmt = select(RateTable).where(RateTable.is_active.is_(True))
        result = await db.execute(stmt)
        rates = result.scalars().all()
        if not rates:
            return 0

        pipe = self.client.pipeline()
        for rate in rates:
            key = self.rate_cache_key(rate.product_line, rate.state_code, rate.coverage_tier)
            payload = {
                "id": rate.id,
                "product_line": rate.product_line,
                "state_code": rate.state_code,
                "coverage_tier": rate.coverage_tier,
                "base_annual_rate": str(rate.base_annual_rate),
                "regional_hazard_multiplier": str(rate.regional_hazard_multiplier),
                "min_deductible": rate.min_deductible,
                "max_coverage_limit": rate.max_coverage_limit,
            }
            pipe.setex(key, settings.rate_cache_ttl_seconds, json.dumps(payload))
        await pipe.execute()
        return len(rates)

    async def get_idempotency(self, endpoint: str, idempotency_key: str) -> dict[str, Any] | None:
        if self.client is None:
            return None
        try:
            raw = await self.client.get(f"idem:{endpoint}:{idempotency_key}")
            return json.loads(raw) if raw else None
        except Exception:
            return None

    async def set_idempotency(
        self, endpoint: str, idempotency_key: str, payload: dict[str, Any]
    ) -> None:
        if self.client is None:
            return
        try:
            await self.client.setex(
                f"idem:{endpoint}:{idempotency_key}",
                settings.idempotency_ttl_seconds,
                json.dumps(payload),
            )
        except Exception:
            pass


cache_manager = RedisCacheManager()
