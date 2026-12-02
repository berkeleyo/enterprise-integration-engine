from __future__ import annotations

import os
import secrets
from pathlib import Path

from integration_engine.approvals.service import ApprovalRecord, InMemoryApprovalService
from integration_engine.audit.logger import AuditTrail
from integration_engine.mcp_server.tools import ToolFacade
from integration_engine.models.normalized import DependencyEdge, IncidentDraft, ResourceRef
from integration_engine.policies.approval_policy import ApprovalPolicy
from integration_engine.policies.security import EndpointPolicy, SecurityPolicy
from integration_engine.providers.knowledge.local_markdown import LocalMarkdownJournalProvider
from integration_engine.workflows.engine import WorkflowEngine


class _DemoCloudProvider:
    def discover_resources(self, identifiers: list[str]) -> list[ResourceRef]:
        return [
            ResourceRef(
                provider="demo", resource_id=f"demo/{i}", resource_type="demo-resource", region="global"
            )
            for i in identifiers
        ]

    def map_dependencies(self, resources: list[ResourceRef]) -> list[DependencyEdge]:
        edges: list[DependencyEdge] = []
        for item in resources:
            rid = item.resource_id
            edges.append(DependencyEdge(from_resource_id=rid, to_resource_id="demo/dep", relation="uses"))
        return edges

    def get_diagnostics(self, resources: list[ResourceRef]) -> dict[str, str]:
        return {item.resource_id: "demo-diagnostics" for item in resources}


class _DemoITSMProvider:
    def search_incidents(self, query: str) -> list[dict[str, str]]:
        if "duplicate" in query.lower():
            return [{"id": "INC-DEMO-001", "title": "Existing duplicate"}]
        return []

    def create_incident(self, draft: IncidentDraft) -> str:
        return "INC-DEMO-NEW"

    def create_change(self, draft: IncidentDraft) -> str:
        return "CHG-DEMO-NEW"


def build_tool_facade() -> ToolFacade:
    journals_path = Path(os.getenv("JOURNALS_PATH", "examples/journals"))
    journals_path.mkdir(parents=True, exist_ok=True)

    security = SecurityPolicy(
        endpoint_policy=EndpointPolicy(
            allowed_hosts={
                "api.atlassian.com",
                "graph.microsoft.com",
                "api.cloudflare.com",
                "example.service-now.com",
                "example.freshservice.com",
            }
        )
    )
    approvals = InMemoryApprovalService()
    # Generate an ephemeral demo token when one is not provided by environment.
    approval_token = os.getenv("APPROVAL_TOKEN") or f"demo-{secrets.token_urlsafe(12)}"
    approvals.grant(
        ApprovalRecord(
            approval_token=approval_token,
            approved_by="security-approver",
            scope="servicenow",
        )
    )
    audit = AuditTrail()

    engine = WorkflowEngine(
        knowledge=LocalMarkdownJournalProvider(journals_path),
        cloud=_DemoCloudProvider(),
        itsm=_DemoITSMProvider(),
        security_policy=security,
        approval_policy=ApprovalPolicy(),
        approvals=approvals,
        audit=audit,
    )
    return ToolFacade(engine)


def main() -> None:
    try:
        from mcp.server.fastmcp import FastMCP
    except Exception as exc:  # pragma: no cover
        raise RuntimeError("Official MCP SDK is required. Install dependency 'mcp'.") from exc

    facade = build_tool_facade()
    mcp = FastMCP("enterprise-integration-engine")

    @mcp.tool()
    def run_reference_workflow(payload: dict[str, object]) -> dict[str, object]:
        return facade.run_reference_workflow(payload)

    transport = os.getenv("MCP_TRANSPORT", "stdio").lower()
    if transport == "stdio":
        mcp.run(transport="stdio")
        return

    # Streamable HTTP mode is enabled when MCP SDK supports it.
    if transport == "streamable-http":
        auth_token = os.getenv("MCP_BEARER_TOKEN")
        if not auth_token:
            raise RuntimeError("MCP_BEARER_TOKEN must be set for streamable-http mode")
        mcp.run(transport="streamable-http")
        return

    raise RuntimeError(f"Unsupported transport: {transport}")
