from __future__ import annotations

import os
import re
import secrets
from pathlib import Path
from typing import Any

import uvicorn
from mcp.server.fastmcp import FastMCP
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

from integration_engine.approvals.service import ApprovalRecord, InMemoryApprovalService
from integration_engine.audit.logger import AuditTrail
from integration_engine.mcp_server.tools import ToolFacade
from integration_engine.models.normalized import DependencyEdge, IncidentDraft, ResourceRef
from integration_engine.policies.approval_policy import ApprovalPolicy
from integration_engine.policies.security import EndpointPolicy, SecurityPolicy
from integration_engine.providers.aws.adapter import AwsProvider
from integration_engine.providers.azure.adapter import AzureProvider
from integration_engine.providers.base import CloudProvider, ITSMProvider, KnowledgeProvider
from integration_engine.providers.itsm.freshservice import FreshserviceAdapter
from integration_engine.providers.itsm.servicenow import ServiceNowAdapter
from integration_engine.providers.knowledge.github_markdown import GitHubMarkdownJournalProvider
from integration_engine.providers.knowledge.local_markdown import LocalMarkdownJournalProvider
from integration_engine.workflows.engine import WorkflowEngine


class _DemoCloudProvider:
    integration_mode = "simulated"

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
    integration_mode = "simulated"

    def search_incidents(self, query: str) -> list[dict[str, str]]:
        if "duplicate" in query.lower():
            return [{"id": "INC-DEMO-001", "title": "Existing duplicate"}]
        return []

    def create_incident(self, draft: IncidentDraft) -> str:
        return "INC-DEMO-NEW"

    def create_change(self, draft: IncidentDraft) -> str:
        return "CHG-DEMO-NEW"


class _CloudRouter:
    integration_mode = "mixed"

    def __init__(self, providers: dict[str, CloudProvider], fallback: CloudProvider) -> None:
        self._providers = providers
        self._fallback = fallback

    def for_target(self, target: str) -> CloudProvider:
        return self._providers.get(target, self._fallback)

    def discover_resources(self, identifiers: list[str]) -> list[ResourceRef]:
        return self._fallback.discover_resources(identifiers)

    def map_dependencies(self, resources: list[ResourceRef]) -> list[DependencyEdge]:
        return self._fallback.map_dependencies(resources)

    def get_diagnostics(self, resources: list[ResourceRef]) -> dict[str, str]:
        return self._fallback.get_diagnostics(resources)


class _ITSMRouter:
    integration_mode = "mixed"

    def __init__(self, providers: dict[str, ITSMProvider], fallback: ITSMProvider) -> None:
        self._providers = providers
        self._fallback = fallback

    def for_target(self, target: str) -> ITSMProvider:
        return self._providers.get(target, self._fallback)

    def search_incidents(self, query: str) -> list[dict[str, str]]:
        return self._fallback.search_incidents(query)

    def create_incident(self, draft: IncidentDraft) -> str:
        return self._fallback.create_incident(draft)

    def create_change(self, draft: IncidentDraft) -> str:
        return self._fallback.create_change(draft)


def _env_flag(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _build_security_policy() -> SecurityPolicy:
    allowed_hosts = {
        "api.atlassian.com",
        "graph.microsoft.com",
        "api.cloudflare.com",
        "example.service-now.com",
        "example.freshservice.com",
        "api.github.com",
    }
    extras = os.getenv("EIE_ALLOWED_HOSTS", "")
    for host in extras.split(","):
        normalized = host.strip().lower()
        if normalized:
            allowed_hosts.add(normalized)
    return SecurityPolicy(endpoint_policy=EndpointPolicy(allowed_hosts=allowed_hosts))


def _build_knowledge_provider(
    journals_path: Path,
    security: SecurityPolicy,
) -> tuple[KnowledgeProvider, dict[str, object]]:
    backend = os.getenv("KNOWLEDGE_BACKEND", "local").strip().lower()
    if backend == "github":
        repo = os.getenv("GITHUB_KNOWLEDGE_REPO")
        token = os.getenv("GITHUB_KNOWLEDGE_TOKEN")
        if repo and token:
            provider = GitHubMarkdownJournalProvider(
                repo=repo,
                token=token,
                policy=security,
                branch=os.getenv("GITHUB_KNOWLEDGE_BRANCH", "main"),
                path_prefix=os.getenv("GITHUB_KNOWLEDGE_PATH", "journals"),
                allow_write=_env_flag("GITHUB_KNOWLEDGE_ALLOW_WRITE", default=False),
            )
            return provider, {
                "mode": "live",
                "backend": "github",
                "write_enabled": _env_flag("GITHUB_KNOWLEDGE_ALLOW_WRITE", default=False),
            }
    local_provider: KnowledgeProvider = LocalMarkdownJournalProvider(journals_path)
    return local_provider, {
        "mode": "local",
        "backend": "markdown",
        "path": str(journals_path),
    }


def _build_cloud_provider() -> tuple[CloudProvider, dict[str, object]]:
    fallback = _DemoCloudProvider()
    providers: dict[str, CloudProvider] = {}
    details: dict[str, str] = {}

    if _env_flag("AWS_LIVE_DISCOVERY_ENABLED", default=False):
        region = os.getenv("AWS_REGION") or os.getenv("AWS_DEFAULT_REGION") or "us-east-1"
        providers["aws"] = AwsProvider(region_name=region)
        details["aws"] = f"live(region={region})"
    else:
        details["aws"] = "simulated(disabled)"

    azure_subscription = os.getenv("AZURE_SUBSCRIPTION_ID")
    if _env_flag("AZURE_LIVE_DISCOVERY_ENABLED", default=False) and azure_subscription:
        providers["azure"] = AzureProvider(subscription_id=azure_subscription)
        details["azure"] = "live(subscription configured)"
    elif _env_flag("AZURE_LIVE_DISCOVERY_ENABLED", default=False):
        details["azure"] = "simulated(missing AZURE_SUBSCRIPTION_ID)"
    else:
        details["azure"] = "simulated(disabled)"

    return _CloudRouter(providers, fallback), {
        "mode": "mixed",
        "targets": details,
    }


def _build_itsm_provider(security: SecurityPolicy) -> tuple[ITSMProvider, dict[str, object]]:
    fallback = _DemoITSMProvider()
    providers: dict[str, ITSMProvider] = {}
    details: dict[str, str] = {}

    sn_base = os.getenv("SERVICENOW_BASE_URL")
    sn_token = os.getenv("SERVICENOW_TOKEN")
    if _env_flag("SERVICENOW_LIVE_ENABLED", default=False) and sn_base and sn_token:
        providers["servicenow"] = ServiceNowAdapter(sn_base, sn_token, security)
        details["servicenow"] = "live"
    elif _env_flag("SERVICENOW_LIVE_ENABLED", default=False):
        details["servicenow"] = "simulated(missing base url/token)"
    else:
        details["servicenow"] = "simulated(disabled)"

    fs_base = os.getenv("FRESHSERVICE_BASE_URL")
    fs_token = os.getenv("FRESHSERVICE_TOKEN")
    if _env_flag("FRESHSERVICE_LIVE_ENABLED", default=False) and fs_base and fs_token:
        providers["freshservice"] = FreshserviceAdapter(fs_base, fs_token, security)
        details["freshservice"] = "live"
    elif _env_flag("FRESHSERVICE_LIVE_ENABLED", default=False):
        details["freshservice"] = "simulated(missing base url/token)"
    else:
        details["freshservice"] = "simulated(disabled)"

    return _ITSMRouter(providers, fallback), {
        "mode": "mixed",
        "systems": details,
    }


def _seed_approvals() -> tuple[InMemoryApprovalService, dict[str, object]]:
    approvals = InMemoryApprovalService()
    granted_scopes: list[str] = []

    global_token = os.getenv("APPROVAL_TOKEN")
    global_scope = os.getenv("APPROVAL_SCOPE", "servicenow")
    if global_token:
        approvals.grant(
            ApprovalRecord(
                approval_token=global_token,
                approved_by="security-approver",
                scope=global_scope,
            )
        )
        granted_scopes.append(global_scope)

    for scope in ("servicenow", "freshservice"):
        scoped_token = os.getenv(f"APPROVAL_TOKEN_{scope.upper()}")
        if scoped_token:
            approvals.grant(
                ApprovalRecord(
                    approval_token=scoped_token,
                    approved_by="security-approver",
                    scope=scope,
                )
            )
            granted_scopes.append(scope)

    if not granted_scopes:
        ephemeral = f"demo-{secrets.token_urlsafe(12)}"
        approvals.grant(
            ApprovalRecord(
                approval_token=ephemeral,
                approved_by="security-approver",
                scope="servicenow",
            )
        )
        granted_scopes.append("servicenow")

    return approvals, {
        "required": True,
        "granted_scopes": sorted(set(granted_scopes)),
    }


def build_tool_facade() -> ToolFacade:
    journals_path = Path(os.getenv("JOURNALS_PATH", "examples/journals"))
    journals_path.mkdir(parents=True, exist_ok=True)

    security = _build_security_policy()
    knowledge, knowledge_cap = _build_knowledge_provider(journals_path, security)
    cloud, cloud_cap = _build_cloud_provider()
    itsm, itsm_cap = _build_itsm_provider(security)
    approvals, approval_cap = _seed_approvals()
    audit = AuditTrail()

    engine = WorkflowEngine(
        knowledge=knowledge,
        cloud=cloud,
        itsm=itsm,
        security_policy=security,
        approval_policy=ApprovalPolicy(),
        approvals=approvals,
        audit=audit,
    )
    runtime_capabilities: dict[str, object] = {
        "knowledge": knowledge_cap,
        "cloud": cloud_cap,
        "itsm": itsm_cap,
        "approval": approval_cap,
        "cloud_targets": ["aws", "azure"],
        "ticket_systems": ["servicenow", "freshservice"],
    }
    return ToolFacade(engine, runtime_capabilities)


class _BearerTokenMiddleware:
    def __init__(self, app: ASGIApp, token: bytes) -> None:
        self.app = app
        self.token = token

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http":
            headers = [value for name, value in scope["headers"] if name.lower() == b"authorization"]
            if len(headers) == 1:
                scheme, separator, supplied_token = headers[0].partition(b" ")
                if (
                    scheme.lower() == b"bearer"
                    and separator == b" "
                    and secrets.compare_digest(supplied_token, self.token)
                ):
                    await self.app(scope, receive, send)
                    return
            response = JSONResponse(
                {"error": "Unauthorized"},
                status_code=401,
                headers={"WWW-Authenticate": "Bearer", "Cache-Control": "no-store"},
            )
            await response(scope, receive, send)
            return
        if scope["type"] == "websocket":
            await send({"type": "websocket.close", "code": 1008})
            return
        await self.app(scope, receive, send)


def create_private_http_app(mcp: FastMCP[Any], token: str) -> ASGIApp:
    if not 32 <= len(token) <= 512 or re.fullmatch(r"[A-Za-z0-9._~+/\-]+=*", token) is None:
        raise ValueError("MCP_BEARER_TOKEN must be 32-512 ASCII bearer-token characters")
    return _BearerTokenMiddleware(mcp.streamable_http_app(), token.encode("ascii"))


def main() -> None:

    facade = build_tool_facade()
    mcp = FastMCP("enterprise-integration-engine")

    @mcp.tool()
    def run_reference_workflow(payload: dict[str, object]) -> dict[str, object]:
        return facade.run_reference_workflow(payload)

    @mcp.tool()
    def get_runtime_capabilities() -> dict[str, object]:
        return facade.get_runtime_capabilities()

    transport = os.getenv("MCP_TRANSPORT", "stdio").lower()
    if transport == "stdio":
        mcp.run(transport="stdio")
        return

    if transport == "streamable-http":
        auth_token = os.getenv("MCP_BEARER_TOKEN")
        if not auth_token:
            raise RuntimeError("MCP_BEARER_TOKEN must be set for streamable-http mode")
        app = create_private_http_app(mcp, auth_token)
        uvicorn.run(app, host="127.0.0.1", port=8000, log_level="info")
        return

    raise RuntimeError(f"Unsupported transport: {transport}")
