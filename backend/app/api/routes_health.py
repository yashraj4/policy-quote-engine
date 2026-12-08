from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.cache.redis_client import cache_manager
from app.db.session import get_db
from app.schemas import HealthResponse

router = APIRouter(tags=["Health"])


@router.get("/health", response_model=HealthResponse)
async def health_check(db: AsyncSession = Depends(get_db)) -> HealthResponse:
    db_status = "ok"
    try:
        await db.execute(text("SELECT 1"))
    except Exception:
        db_status = "error"

    redis_ok = await cache_manager.ping()
    redis_status = "ok" if redis_ok else "unavailable"

    overall = "healthy" if db_status == "ok" else "degraded"
    return HealthResponse(status=overall, database=db_status, redis=redis_status)
