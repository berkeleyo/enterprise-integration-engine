from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class ApprovalPolicy(BaseModel):
    model_config = ConfigDict(extra="forbid")

    require_external_write_approval: bool = True
