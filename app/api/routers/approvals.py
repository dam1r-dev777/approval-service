import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_approval_service, get_current_user
from app.core.database import get_db
from app.domain.schemas import ApprovalCreate, ApprovalResponse, ApprovalStatus, SourceType
from app.service.approval_service import ApprovalService
from pydantic import BaseModel

router = APIRouter(
    prefix="/api/v1/workspaces/{workspace_id}/approval-requests",
    tags=["approval-requests"],
)


class ApproveBody(BaseModel):
    comment: str | None = None


class RejectBody(BaseModel):
    reason: str


class CancelBody(BaseModel):
    reason: str


@router.post("/", response_model=ApprovalResponse, status_code=201)
async def create_request(
    workspace_id: str,
    body: ApprovalCreate,
    user_id: str = Depends(get_current_user),
    service: ApprovalService = Depends(get_approval_service),
    session: AsyncSession = Depends(get_db),
) -> ApprovalResponse:
    return await service.create_request(session, body, workspace_id)


@router.get("/", response_model=list[ApprovalResponse])
async def list_requests(
    workspace_id: str,
    status: ApprovalStatus | None = Query(default=None),
    source_type: SourceType | None = Query(default=None),
    reviewer_user_id: str | None = Query(default=None),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=10, ge=1, le=100),
    user_id: str = Depends(get_current_user),
    service: ApprovalService = Depends(get_approval_service),
    session: AsyncSession = Depends(get_db),
) -> list[ApprovalResponse]:
    return await service.get_requests(
        session,
        workspace_id,
        limit=limit,
        offset=skip,
        status=status,
        source_type=source_type.value if source_type else None,
        reviewer_user_id=reviewer_user_id,
    )


@router.get("/{request_id}", response_model=ApprovalResponse)
async def get_request(
    workspace_id: str,
    request_id: uuid.UUID,
    user_id: str = Depends(get_current_user),
    service: ApprovalService = Depends(get_approval_service),
    session: AsyncSession = Depends(get_db),
) -> ApprovalResponse:
    return await service.get_request(session, request_id, workspace_id)


@router.post("/{request_id}/approve", response_model=ApprovalResponse)
async def approve_request(
    workspace_id: str,
    request_id: uuid.UUID,
    body: ApproveBody,
    user_id: str = Depends(get_current_user),
    service: ApprovalService = Depends(get_approval_service),
    session: AsyncSession = Depends(get_db),
) -> ApprovalResponse:
    return await service.approve(session, request_id, workspace_id, user_id, body.comment)


@router.post("/{request_id}/reject", response_model=ApprovalResponse)
async def reject_request(
    workspace_id: str,
    request_id: uuid.UUID,
    body: RejectBody,
    user_id: str = Depends(get_current_user),
    service: ApprovalService = Depends(get_approval_service),
    session: AsyncSession = Depends(get_db),
) -> ApprovalResponse:
    return await service.reject(session, request_id, workspace_id, user_id, body.reason)


@router.post("/{request_id}/cancel", response_model=ApprovalResponse)
async def cancel_request(
    workspace_id: str,
    request_id: uuid.UUID,
    body: CancelBody,
    user_id: str = Depends(get_current_user),
    service: ApprovalService = Depends(get_approval_service),
    session: AsyncSession = Depends(get_db),
) -> ApprovalResponse:
    return await service.cancel(session, request_id, workspace_id, user_id, body.reason)
