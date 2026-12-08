from decimal import Decimal

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.cache.redis_client import cache_manager
from app.db.session import get_db
from app.schemas import CoverageTier, ProductLine, RateLookupResponse

router = APIRouter(prefix="/rates", tags=["Rates"])


@router.get("", response_model=RateLookupResponse)
async def lookup_rate_endpoint(
    response: Response,
    product_line: ProductLine = Query(...),
    state_code: str = Query(..., min_length=2, max_length=2),
    coverage_tier: CoverageTier = Query(...),
    db: AsyncSession = Depends(get_db),
) -> RateLookupResponse:
    rate_row, cache_hit = await cache_manager.get_rate(
        db=db,
        product_line=product_line.value,
        state_code=state_code.upper(),
        coverage_tier=coverage_tier.value,
    )
    response.headers["X-Cache"] = "HIT" if cache_hit else "MISS"
    return RateLookupResponse(
        id=int(rate_row["id"]),
        product_line=rate_row["product_line"],
        state_code=rate_row["state_code"],
        coverage_tier=rate_row["coverage_tier"],
        base_annual_rate=Decimal(str(rate_row["base_annual_rate"])),
        regional_hazard_multiplier=Decimal(str(rate_row["regional_hazard_multiplier"])),
        min_deductible=int(rate_row["min_deductible"]),
        max_coverage_limit=int(rate_row["max_coverage_limit"]),
        cache_hit=cache_hit,
    )
