from fastapi import APIRouter, Depends, Header, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.errors import AppError
from app.schemas import PolicyBindRequest, PolicyResponse
from app.services.policy_service import bind_policy, get_policy_by_id, list_policies

router = APIRouter(prefix="/policies", tags=["Policies"])


@router.post("/bind", response_model=PolicyResponse, status_code=status.HTTP_201_CREATED)
async def bind_policy_endpoint(
    payload: PolicyBindRequest,
    response: Response,
    db: AsyncSession = Depends(get_db),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
) -> PolicyResponse:
    policy = await bind_policy(db, payload, idempotency_key)
    if policy.idempotent_replay:
        response.status_code = status.HTTP_200_OK
        response.headers["X-Idempotent-Replay"] = "true"
    return policy


@router.get("", response_model=list[PolicyResponse])
async def list_policies_endpoint(
    limit: int = Query(default=25, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
) -> list[PolicyResponse]:
    return await list_policies(db, limit=limit)


@router.get("/{policy_id}", response_model=PolicyResponse)
async def get_policy_endpoint(
    policy_id: str,
    db: AsyncSession = Depends(get_db),
) -> PolicyResponse:
    policy = await get_policy_by_id(db, policy_id)
    if policy is None:
        raise AppError(
            code="POLICY_NOT_FOUND",
            message=f"Policy '{policy_id}' was not found.",
            status_code=404,
            details={"policy_id": policy_id},
        )
    return policy
