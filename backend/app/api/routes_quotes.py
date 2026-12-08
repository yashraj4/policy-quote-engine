from fastapi import APIRouter, Depends, Header, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.schemas import QuoteCreateRequest, QuoteResponse
from app.services.idempotency import check_idempotency, compute_request_hash, save_idempotency
from app.services.quote_service import create_quote, get_quote_by_id, list_quotes

router = APIRouter(prefix="/quotes", tags=["Quotes"])


@router.post("", response_model=QuoteResponse, status_code=status.HTTP_201_CREATED)
async def create_quote_endpoint(
    payload: QuoteCreateRequest,
    response: Response,
    db: AsyncSession = Depends(get_db),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
) -> QuoteResponse:
    if idempotency_key and idempotency_key.strip():
        clean_key = idempotency_key.strip()
        endpoint = "POST:/quotes"
        req_hash = compute_request_hash(payload.model_dump(mode="json"))
        existing = await check_idempotency(db, endpoint, clean_key, req_hash)
        if existing is not None:
            _, body = existing
            response.headers["X-Idempotent-Replay"] = "true"
            return QuoteResponse.model_validate(body)

        quote = await create_quote(db, payload)
        await save_idempotency(
            db=db,
            endpoint=endpoint,
            idempotency_key=clean_key,
            request_hash=req_hash,
            response_status=201,
            response_body=quote.model_dump(mode="json"),
        )
        response.headers["X-Cache"] = "HIT" if quote.cache_hit else "MISS"
        return quote

    quote = await create_quote(db, payload)
    response.headers["X-Cache"] = "HIT" if quote.cache_hit else "MISS"
    return quote


@router.get("", response_model=list[QuoteResponse])
async def list_quotes_endpoint(
    limit: int = Query(default=25, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
) -> list[QuoteResponse]:
    return await list_quotes(db, limit=limit)


@router.get("/{quote_id}", response_model=QuoteResponse)
async def get_quote_endpoint(
    quote_id: str,
    db: AsyncSession = Depends(get_db),
) -> QuoteResponse:
    return await get_quote_by_id(db, quote_id)
