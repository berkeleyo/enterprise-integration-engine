from __future__ import annotations

import re
from collections.abc import Callable, Sequence
from typing import cast

from integration_engine.approvals.service import InMemoryApprovalService
from integration_engine.audit.logger import AuditTrail
from integration_engine.models.common import EvidenceItem
from integration_engine.models.normalized import IncidentDraft, ResourceRef
from integration_engine.models.workflow import WorkflowRequest, WorkflowResult, WorkflowState
from integration_engine.policies.approval_policy import ApprovalPolicy
from integration_engine.policies.security import SecurityPolicy
from integration_engine.providers.base import CloudProvider, ITSMProvider, KnowledgeProvider


class WorkflowEngine:
    def __init__(
        self,
        knowledge: KnowledgeProvider,
        cloud: CloudProvider,
        itsm: ITSMProvider,
        security_policy: SecurityPolicy,
        approval_policy: ApprovalPolicy,
        approvals: InMemoryApprovalService,
        audit: AuditTrail,
    ) -> None:
        self.knowledge = knowledge
        self.cloud = cloud
        self.itsm = itsm
        self.security_policy = security_policy
        self.approval_policy = approval_policy
        self.approvals = approvals
        self.audit = audit

    def execute(self, request: WorkflowRequest) -> WorkflowResult:
        states: list[WorkflowState] = []
        evidence: list[EvidenceItem] = []
        cid = request.context.correlation_id

        cloud_provider = self._resolve_cloud_provider(request.cloud_target)
        itsm_provider = self._resolve_itsm_provider(request.ticket_system)
        knowledge_mode = str(getattr(self.knowledge, "integration_mode", "unknown"))
        cloud_mode = str(getattr(cloud_provider, "integration_mode", "unknown"))
        itsm_mode = str(getattr(itsm_provider, "integration_mode", "unknown"))
        evidence.append(
            EvidenceItem(
                source="runtime",
                kind="integration_modes",
                summary=f"knowledge={knowledge_mode}; cloud={cloud_mode}; itsm={itsm_mode}",
                attributes={
                    "knowledge_mode": knowledge_mode,
                    "cloud_mode": cloud_mode,
                    "itsm_mode": itsm_mode,
                },
            )
        )

        journal = self.knowledge.get_entry(request.journal_id)
        journal = self.security_policy.sanitize_untrusted_text(journal)
        states.append(WorkflowState.journal_retrieved)
        self.audit.record("journal_retrieved", cid, {"journal_id": request.journal_id})

        identifiers = self._extract_identifiers(journal)
        states.append(WorkflowState.identifiers_extracted)
        evidence.append(EvidenceItem(source="journal", kind="identifiers", summary=str(identifiers)))

        resources = cloud_provider.discover_resources(identifiers)
        states.append(WorkflowState.resources_discovered)
        evidence.append(
            EvidenceItem(source="cloud", kind="resources", summary=f"discovered={len(resources)}")
        )

        dependencies = cloud_provider.map_dependencies(resources)
        states.append(WorkflowState.dependencies_mapped)
        evidence.append(
            EvidenceItem(
                source="cloud", kind="dependencies", summary=f"mapped={len(dependencies)}"
            )
        )

        diagnostics = cloud_provider.get_diagnostics(resources)
        states.append(WorkflowState.telemetry_collected)
        evidence.append(EvidenceItem(source="cloud", kind="diagnostics", summary=str(diagnostics)))

        incidents = itsm_provider.search_incidents(" OR ".join(identifiers) or request.journal_id)
        states.append(WorkflowState.incidents_searched)
        evidence.append(
            EvidenceItem(source="itsm", kind="existing_incidents", summary=f"found={len(incidents)}")
        )

        assessment = (
            f"Assessment for {request.journal_id}: identifiers={len(identifiers)} "
            f"resources={len(resources)} dependencies={len(dependencies)} incidents={len(incidents)}"
        )
        states.append(WorkflowState.assessment_built)

        draft = IncidentDraft(
            title=f"Workflow Assessment {request.context.correlation_id}",
            description=self._build_ticket_description(
                assessment=assessment,
                identifiers=identifiers,
                resources=resources,
                diagnostics=diagnostics,
            ),
            priority="medium",
            correlation_id=request.context.correlation_id,
        )
        states.append(WorkflowState.draft_prepared)

        if incidents:
            states.append(WorkflowState.duplicate_prevented)
            ticket_reference = incidents[0].get("id", "existing-incident")
        else:
            if self.approval_policy.require_external_write_approval:
                states.append(WorkflowState.approval_required)
                self.approvals.assert_approved(request.approval_token, scope=request.ticket_system)

            if request.ticket_kind == "incident":
                ticket_reference = itsm_provider.create_incident(draft)
            else:
                ticket_reference = itsm_provider.create_change(draft)
        states.append(WorkflowState.ticket_submitted)

        update_suffix = f"\n\nTicket reference: {ticket_reference}\nCorrelation ID: {cid}\n"
        self.knowledge.update_entry(request.journal_id, journal + update_suffix)
        states.append(WorkflowState.journal_updated)

        self.audit.record(
            "workflow_completed",
            cid,
            {
                "states": [s.value for s in states],
                "ticket_reference": ticket_reference,
            },
        )
        states.append(WorkflowState.audit_recorded)

        return WorkflowResult(
            states=states,
            assessment=assessment,
            ticket_reference=ticket_reference,
            evidence=evidence,
        )

    @staticmethod
    def _extract_identifiers(content: str) -> list[str]:
        candidates = re.findall(r"(?:app|svc|resource|infra)[:=]([A-Za-z0-9._\-/]+)", content)
        return list(dict.fromkeys(candidates))

    def _resolve_cloud_provider(self, target: str) -> CloudProvider:
        resolver = cast(Callable[[str], CloudProvider] | None, getattr(self.cloud, "for_target", None))
        if callable(resolver):
            return resolver(target)
        return self.cloud

    def _resolve_itsm_provider(self, target: str) -> ITSMProvider:
        resolver = cast(Callable[[str], ITSMProvider] | None, getattr(self.itsm, "for_target", None))
        if callable(resolver):
            return resolver(target)
        return self.itsm

    @staticmethod
    def _build_ticket_description(
        assessment: str,
        identifiers: list[str],
        resources: Sequence[ResourceRef],
        diagnostics: dict[str, str],
    ) -> str:
        resource_ids = [resource.resource_id for resource in resources if resource.resource_id]
        diagnostics_keys = sorted(diagnostics.keys())
        lines = [
            assessment,
            "",
            "Evidence:",
            f"- identifiers: {identifiers}",
            f"- resources: {resource_ids}",
            f"- diagnostics_keys: {diagnostics_keys}",
        ]
        return "\n".join(lines)
