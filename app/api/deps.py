from fastapi import Header

from app.repository.approval_repository import ApprovalRepository
from app.service.approval_service import ApprovalService


async def get_current_user(x_user_id: str = Header(default="mock_user_1")) -> str:
    return x_user_id


def get_approval_service() -> ApprovalService:
    return ApprovalService(repository=ApprovalRepository())
