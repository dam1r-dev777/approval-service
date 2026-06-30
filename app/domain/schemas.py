import uuid
from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, field_validator


class SourceType(str, Enum):
    publication = "publication"
    scenario = "scenario"
    edit = "edit"
    external = "external"


class ApprovalStatus(str, Enum):
    pending = "pending"
    approved = "approved"
    rejected = "rejected"
    cancelled = "cancelled"


class ApprovalCreate(BaseModel):
    source_type: SourceType
    source_id: str
    title: str
    description: str | None = None
    reviewer_user_ids: list[str]

    @field_validator("reviewer_user_ids")
    @classmethod
    def reviewer_ids_not_empty(cls, v: list[str]) -> list[str]:
        if not v:
            raise ValueError("reviewer_user_ids must not be empty")
        return v


class DecisionSchema(BaseModel):
    type: str
    comment: str | None = None
    reason: str | None = None
    decided_by: str
    decided_at: datetime


class ApprovalResponse(BaseModel):
    id: uuid.UUID
    workspace_id: str
    source_type: SourceType
    source_id: str
    title: str
    description: str | None
    reviewer_user_ids: list[str] | None
    status: ApprovalStatus
    decision: dict[str, Any] | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
