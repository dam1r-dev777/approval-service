import uuid
from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, NotFoundError
from app.domain.schemas import ApprovalCreate, ApprovalResponse, ApprovalStatus
from app.repository.approval_repository import ApprovalRepository
from app.repository.models import ApprovalRequestModel


class ApprovalService:
    def __init__(self, repository: ApprovalRepository | None = None) -> None:
        self._repo = repository or ApprovalRepository()

    async def create_request(
        self, session: AsyncSession, data: ApprovalCreate, workspace_id: str
    ) -> ApprovalResponse:
        model = await self._repo.create(session, data, workspace_id)
        return ApprovalResponse.model_validate(model)

    async def get_request(
        self, session: AsyncSession, request_id: uuid.UUID, workspace_id: str
    ) -> ApprovalResponse:
        model = await self._repo.get(session, request_id, workspace_id)
        if model is None:
            raise NotFoundError(f"Approval request {request_id} not found")
        return ApprovalResponse.model_validate(model)

    async def get_requests(
        self,
        session: AsyncSession,
        workspace_id: str,
        limit: int = 20,
        offset: int = 0,
        status: ApprovalStatus | None = None,
        source_type: str | None = None,
        reviewer_user_id: str | None = None,
    ) -> list[ApprovalResponse]:
        models = await self._repo.get_list(
            session, workspace_id, limit, offset, status, source_type, reviewer_user_id
        )
        return [ApprovalResponse.model_validate(m) for m in models]

    async def _get_or_raise(
        self, session: AsyncSession, request_id: uuid.UUID, workspace_id: str
    ) -> ApprovalRequestModel:
        model = await self._repo.get(session, request_id, workspace_id)
        if model is None:
            raise NotFoundError(f"Approval request {request_id} not found")
        return model

    def _assert_pending(self, model: ApprovalRequestModel) -> None:
        if model.status != ApprovalStatus.pending.value:
            raise ConflictError(
                f"Cannot transition from '{model.status}': only 'pending' requests can be actioned"
            )

    async def approve(
        self,
        session: AsyncSession,
        request_id: uuid.UUID,
        workspace_id: str,
        decided_by: str,
        comment: str | None = None,
    ) -> ApprovalResponse:
        model = await self._get_or_raise(session, request_id, workspace_id)
        self._assert_pending(model)
        decision = {
            "type": "approved",
            "comment": comment,
            "decided_by": decided_by,
            "decided_at": datetime.now(timezone.utc).isoformat(),
        }
        model = await self._repo.update_decision(
            session, model, ApprovalStatus.approved, decision
        )
        return ApprovalResponse.model_validate(model)

    async def reject(
        self,
        session: AsyncSession,
        request_id: uuid.UUID,
        workspace_id: str,
        decided_by: str,
        reason: str,
    ) -> ApprovalResponse:
        if not reason or not reason.strip():
            raise ValueError("reason is required for rejection")
        model = await self._get_or_raise(session, request_id, workspace_id)
        self._assert_pending(model)
        decision = {
            "type": "rejected",
            "reason": reason,
            "decided_by": decided_by,
            "decided_at": datetime.now(timezone.utc).isoformat(),
        }
        model = await self._repo.update_decision(
            session, model, ApprovalStatus.rejected, decision
        )
        return ApprovalResponse.model_validate(model)

    async def cancel(
        self,
        session: AsyncSession,
        request_id: uuid.UUID,
        workspace_id: str,
        decided_by: str,
        reason: str,
    ) -> ApprovalResponse:
        if not reason or not reason.strip():
            raise ValueError("reason is required for cancellation")
        model = await self._get_or_raise(session, request_id, workspace_id)
        self._assert_pending(model)
        decision = {
            "type": "cancelled",
            "reason": reason,
            "decided_by": decided_by,
            "decided_at": datetime.now(timezone.utc).isoformat(),
        }
        model = await self._repo.update_decision(
            session, model, ApprovalStatus.cancelled, decision
        )
        return ApprovalResponse.model_validate(model)
