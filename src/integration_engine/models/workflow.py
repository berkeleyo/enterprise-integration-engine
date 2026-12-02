from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

from integration_engine.models.common import CorrelationContext, EvidenceItem


class WorkflowState(StrEnum):
    journal_retrieved = "journal_retrieved"
    identifiers_extracted = "identifiers_extracted"
    resources_discovered = "resources_discovered"
    dependencies_mapped = "dependencies_mapped"
    telemetry_collected = "telemetry_collected"
    incidents_searched = "incidents_searched"
    duplicate_prevented = "duplicate_prevented"
    assessment_built = "assessment_built"
    draft_prepared = "draft_prepared"
    approval_required = "approval_required"
    ticket_submitted = "ticket_submitted"
    journal_updated = "journal_updated"
    audit_recorded = "audit_recorded"


class WorkflowRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    context: CorrelationContext
    journal_id: str = Field(min_length=1, max_length=256)
    cloud_target: str = Field(pattern=r"^(azure|aws)$")
    ticket_system: str = Field(pattern=r"^(servicenow|freshservice)$")
    ticket_kind: str = Field(pattern=r"^(incident|change)$")
    approval_token: str | None = None


class WorkflowResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    states: list[WorkflowState] = Field(default_factory=list)
    assessment: str
    ticket_reference: str | None = None
    evidence: list[EvidenceItem] = Field(default_factory=list)
