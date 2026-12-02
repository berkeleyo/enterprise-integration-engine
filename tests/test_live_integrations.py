from __future__ import annotations

import base64
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast

import pytest

from integration_engine.mcp_server.server import build_tool_facade
from integration_engine.models.normalized import IncidentDraft
from integration_engine.policies.security import EndpointPolicy, SecurityPolicy
from integration_engine.providers.aws.adapter import AwsProvider
from integration_engine.providers.azure.adapter import AzureProvider
from integration_engine.providers.itsm.freshservice import FreshserviceAdapter
from integration_engine.providers.itsm.servicenow import ServiceNowAdapter
from integration_engine.providers.knowledge.github_markdown import GitHubMarkdownJournalProvider


class _FakeResponse:
    def __init__(self, payload: object) -> None:
        self._payload = payload

    def raise_for_status(self) -> None:
        return

    def json(self) -> object:
        return self._payload


class _FakeGitHubClient:
    def __init__(self) -> None:
        self.put_calls: list[tuple[str, dict[str, object]]] = []

    def get(self, url: str, params: dict[str, str] | None = None) -> _FakeResponse:
        _ = params
        if "missing" in url:
            return _FakeResponse({"sha": "abc123", "content": ""})
        content = base64.b64encode(b"hello journal").decode("utf-8")
        return _FakeResponse({"sha": "abc123", "content": content})

    def put(self, url: str, json: dict[str, object]) -> _FakeResponse:
        self.put_calls.append((url, json))
        return _FakeResponse({"commit": {"sha": "newsha"}})


class _FakeEC2Client:
    def describe_vpcs(self) -> dict[str, list[dict[str, str]]]:
        return {"Vpcs": [{"VpcId": "vpc-123"}, {"VpcId": "vpc-999"}]}


class _FakeHTTPClient:
    def __init__(self) -> None:
        self.last_post: tuple[str, dict[str, object]] | None = None

    def get(self, path: str, params: dict[str, str]) -> _FakeResponse:
        if "incident" in path:
            return _FakeResponse({"result": [{"number": "INC100"}]})
        return _FakeResponse({"tickets": [{"id": "FS-1", "subject": "demo"}]})

    def post(self, path: str, json: dict[str, object]) -> _FakeResponse:
        self.last_post = (path, json)
        if "change" in path:
            return _FakeResponse({"id": "CHG-200", "result": {"number": "CHG200"}})
        return _FakeResponse({"id": "INC-200", "result": {"number": "INC200"}})


def test_github_markdown_provider_roundtrip() -> None:
    policy = SecurityPolicy(endpoint_policy=EndpointPolicy(allowed_hosts={"api.github.com"}))
    provider = GitHubMarkdownJournalProvider(
        repo="owner/repo",
        token="token-value",
        policy=policy,
        allow_write=True,
    )
    fake_client = _FakeGitHubClient()
    provider._client = cast(Any, fake_client)

    content = provider.get_entry("entry-1")
    assert "hello journal" in content

    provider.update_entry("entry-1", "updated journal")
    assert fake_client.put_calls
    put_path, payload = fake_client.put_calls[0]
    assert "entry-1.md" in put_path
    assert payload.get("message") == "update journal entry-1"


def test_github_markdown_provider_write_requires_enablement() -> None:
    policy = SecurityPolicy(endpoint_policy=EndpointPolicy(allowed_hosts={"api.github.com"}))
    provider = GitHubMarkdownJournalProvider(
        repo="owner/repo",
        token="token-value",
        policy=policy,
        allow_write=False,
    )
    provider._client = cast(Any, _FakeGitHubClient())

    try:
        provider.update_entry("entry-1", "updated journal")
    except PermissionError as exc:
        assert "disabled" in str(exc)
    else:
        raise AssertionError("Expected PermissionError")


def test_aws_provider_read_only_discovery(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "integration_engine.providers.aws.adapter.boto3.client",
        lambda *args, **kwargs: _FakeEC2Client(),
    )
    provider = AwsProvider(region_name="eu-west-2")

    all_resources = provider.discover_resources([])
    filtered = provider.discover_resources(["123"])
    assert len(all_resources) == 2
    assert len(filtered) == 1
    assert all_resources[0].provider == "aws"
    diagnostics = provider.get_diagnostics(all_resources)
    assert "vpc-123" in diagnostics


def test_azure_provider_read_only_discovery(monkeypatch: pytest.MonkeyPatch) -> None:
    from integration_engine.providers.azure import adapter as azure_adapter

    class _FakeResourceClient:
        def __init__(self) -> None:
            self.resources = SimpleNamespace(
                list=lambda: [
                    SimpleNamespace(
                        id="/subscriptions/sub-1/resourceGroups/rg-1/providers/Microsoft.Storage/storageAccounts/sa1",
                        type="Microsoft.Storage/storageAccounts",
                        location="westeurope",
                    )
                ]
            )

    monkeypatch.setattr(azure_adapter, "DefaultAzureCredential", lambda **kwargs: object())
    monkeypatch.setattr(azure_adapter, "ResourceManagementClient", lambda credential, subscription_id: _FakeResourceClient())

    provider = AzureProvider(subscription_id="sub-1")
    resources = provider.discover_resources(["storageAccounts"])
    assert len(resources) == 1
    assert resources[0].provider == "azure"
    assert provider.map_dependencies(resources)


def test_servicenow_adapter_search_and_create(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "integration_engine.providers.itsm.servicenow.httpx.Client",
        lambda **kwargs: _FakeHTTPClient(),
    )
    policy = SecurityPolicy(endpoint_policy=EndpointPolicy(allowed_hosts={"example.service-now.com"}))
    adapter = ServiceNowAdapter("https://example.service-now.com", "token", policy)

    incidents = adapter.search_incidents("short_descriptionLIKETest")
    assert incidents

    draft = IncidentDraft(
        title="Workflow ticket title",
        description="This is a sufficiently long description for testing ticket creation.",
        priority="medium",
        correlation_id="corr-itsm-001",
    )
    incident_ref = adapter.create_incident(draft)
    change_ref = adapter.create_change(draft)
    assert incident_ref == "INC200"
    assert change_ref == "CHG200"


def test_freshservice_adapter_search_and_create(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "integration_engine.providers.itsm.freshservice.httpx.Client",
        lambda **kwargs: _FakeHTTPClient(),
    )
    policy = SecurityPolicy(endpoint_policy=EndpointPolicy(allowed_hosts={"example.freshservice.com"}))
    adapter = FreshserviceAdapter("https://example.freshservice.com", "token", policy)

    incidents = adapter.search_incidents("query")
    assert incidents

    draft = IncidentDraft(
        title="Workflow ticket title",
        description="This is a sufficiently long description for testing ticket creation.",
        priority="medium",
        correlation_id="corr-itsm-002",
    )
    incident_ref = adapter.create_incident(draft)
    change_ref = adapter.create_change(draft)
    assert incident_ref == "INC-200"
    assert change_ref == "CHG-200"


def test_build_tool_facade_reports_runtime_capabilities(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    journals = tmp_path / "journals"
    journals.mkdir()
    (journals / "entry-1.md").write_text("app=edge-api infra=vpc-1", encoding="utf-8")

    monkeypatch.setenv("JOURNALS_PATH", str(journals))
    monkeypatch.setenv("APPROVAL_TOKEN", "token-12345678")
    monkeypatch.setenv("APPROVAL_SCOPE", "servicenow")

    facade = build_tool_facade()
    capabilities = facade.get_runtime_capabilities()
    assert isinstance(capabilities, dict)
    assert "knowledge" in capabilities
    assert "cloud" in capabilities
    assert "itsm" in capabilities

    payload: dict[str, object] = {
        "context": {
            "correlation_id": "corr-runtime-001",
            "idempotency_key": "idem-runtime-001",
            "requested_by": "tester",
        },
        "journal_id": "entry-1",
        "cloud_target": "aws",
        "ticket_system": "servicenow",
        "ticket_kind": "incident",
        "approval_token": "token-12345678",
    }
    result = facade.run_reference_workflow(payload)
    assert "states" in result
    assert "evidence" in result
    evidence_items = cast(list[dict[str, object]], result["evidence"])
    runtime_items = [item for item in evidence_items if item.get("kind") == "integration_modes"]
    assert runtime_items
