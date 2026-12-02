from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class ApprovalRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    approval_token: str = Field(min_length=8, max_length=256)
    approved_by: str = Field(min_length=1, max_length=256)
    scope: str = Field(min_length=1, max_length=256)


class InMemoryApprovalService:
    def __init__(self) -> None:
        self._approvals: dict[str, ApprovalRecord] = {}

    def grant(self, record: ApprovalRecord) -> None:
        self._approvals[record.approval_token] = record

    def assert_approved(self, approval_token: str | None, scope: str) -> None:
        if not approval_token:
            raise PermissionError("approval token required")
        record = self._approvals.get(approval_token)
        if not record:
            raise PermissionError("approval token not recognized")
        if record.scope != scope:
            raise PermissionError("approval scope mismatch")
