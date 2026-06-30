import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.schemas import ApprovalCreate, ApprovalStatus
from app.repository.models import ApprovalRequestModel


class ApprovalRepository:
    async def create(
        self, session: AsyncSession, data: ApprovalCreate, workspace_id: str
    ) -> ApprovalRequestModel:
        model = ApprovalRequestModel(
            workspace_id=workspace_id,
            source_type=data.source_type.value,
            source_id=data.source_id,
            title=data.title,
            description=data.description,
            reviewer_user_ids=data.reviewer_user_ids,
        )
        session.add(model)
        await session.commit()
        await session.refresh(model)
        return model

    async def get(
        self, session: AsyncSession, request_id: uuid.UUID, workspace_id: str
    ) -> ApprovalRequestModel | None:
        stmt = select(ApprovalRequestModel).where(
            ApprovalRequestModel.id == request_id,
            ApprovalRequestModel.workspace_id == workspace_id,
        )
        result = await session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_list(
        self,
        session: AsyncSession,
        workspace_id: str,
        limit: int = 20,
        offset: int = 0,
        status: ApprovalStatus | None = None,
        source_type: str | None = None,
        reviewer_user_id: str | None = None,
    ) -> list[ApprovalRequestModel]:
        stmt = select(ApprovalRequestModel).where(
            ApprovalRequestModel.workspace_id == workspace_id
        )
        if status is not None:
            stmt = stmt.where(ApprovalRequestModel.status == status.value)
        if source_type is not None:
            stmt = stmt.where(ApprovalRequestModel.source_type == source_type)
        if reviewer_user_id is not None:
            stmt = stmt.where(
                ApprovalRequestModel.reviewer_user_ids.any(reviewer_user_id)
            )
        stmt = stmt.offset(offset).limit(limit)
        result = await session.execute(stmt)
        return list(result.scalars().all())

    async def update_decision(
        self,
        session: AsyncSession,
        model: ApprovalRequestModel,
        status: ApprovalStatus,
        decision: dict[str, Any],
    ) -> ApprovalRequestModel:
        model.status = status.value
        model.decision = decision
        await session.commit()
        await session.refresh(model)
        return model
