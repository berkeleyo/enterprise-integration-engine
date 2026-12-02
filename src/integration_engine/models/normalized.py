from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class ResourceRef(BaseModel):
    model_config = ConfigDict(extra="forbid")

    provider: str
    resource_id: str
    resource_type: str
    region: str | None = None


class DependencyEdge(BaseModel):
    model_config = ConfigDict(extra="forbid")

    from_resource_id: str
    to_resource_id: str
    relation: str


class IncidentDraft(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=8, max_length=240)
    description: str = Field(min_length=20, max_length=8000)
    priority: str = Field(pattern=r"^(low|medium|high|critical)$")
    correlation_id: str
