from __future__ import annotations

import secrets
from pathlib import Path

import pytest
from mcp.server.fastmcp import FastMCP
from starlette.testclient import TestClient
from starlette.types import ASGIApp

from integration_engine.mcp_server.server import create_private_http_app, main


def test_streamable_http_requires_bearer_token(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MCP_TRANSPORT", "streamable-http")
    monkeypatch.delenv("MCP_BEARER_TOKEN", raising=False)

    with pytest.raises(RuntimeError, match="MCP_BEARER_TOKEN"):
        main()


@pytest.mark.parametrize("token", ["short", "x" * 31 + " ", "é" * 32, "x" * 513])
def test_http_rejects_invalid_configured_tokens(token: str) -> None:
    with pytest.raises(ValueError, match="MCP_BEARER_TOKEN"):
        create_private_http_app(FastMCP("test"), token)


def test_http_authentication_guards_mcp_requests() -> None:
    token = secrets.token_urlsafe(32)
    mcp = FastMCP("test")

    @mcp.tool()
    def example() -> str:
        return "ok"

    app = create_private_http_app(mcp, token)
    with TestClient(app, base_url="http://127.0.0.1:8000") as client:
        for headers in [
            {},
            {"Authorization": f"Bearer {secrets.token_urlsafe(32)}"},
            {"Authorization": f"Basic {token}"},
            {"Authorization": f"Bearer {token} extra"},
        ]:
            response = client.post("/mcp", headers=headers, json={})
            assert response.status_code == 401
            assert response.headers["www-authenticate"] == "Bearer"

        for method in ["GET", "DELETE"]:
            assert client.request(method, "/mcp").status_code == 401

        duplicate = client.post(
            "/mcp",
            headers=[("Authorization", f"Bearer {token}"), ("Authorization", f"Bearer {token}")],
            json={},
        )
        assert duplicate.status_code == 401

        headers = {
            "Authorization": f"Bearer {token}",
            "Accept": "application/json, text/event-stream",
        }
        response = client.post(
            "/mcp",
            headers=headers,
            json={
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {
                    "protocolVersion": "2025-03-26",
                    "capabilities": {},
                    "clientInfo": {"name": "local-test", "version": "1"},
                },
            },
        )
        assert response.status_code == 200
        session_id = response.headers["mcp-session-id"]
        response = client.post(
            "/mcp",
            headers={**headers, "mcp-session-id": session_id},
            json={"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        )
        assert response.status_code == 200
        assert '"name":"example"' in response.text.replace(" ", "")

        denied = client.post(
            "/mcp", headers={"mcp-session-id": session_id}, json={"jsonrpc": "2.0", "id": 3}
        )
        assert denied.status_code == 401


def test_http_main_binds_only_loopback(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    token = secrets.token_urlsafe(32)
    monkeypatch.setenv("MCP_TRANSPORT", "streamable-http")
    monkeypatch.setenv("MCP_BEARER_TOKEN", token)
    monkeypatch.setenv("JOURNALS_PATH", str(tmp_path))
    monkeypatch.setenv("KNOWLEDGE_BACKEND", "local")
    for name in [
        "AWS_LIVE_DISCOVERY_ENABLED",
        "AZURE_LIVE_DISCOVERY_ENABLED",
        "SERVICENOW_LIVE_ENABLED",
        "FRESHSERVICE_LIVE_ENABLED",
    ]:
        monkeypatch.setenv(name, "false")

    def run(app: ASGIApp, *, host: str, port: int, log_level: str) -> None:
        assert host == "127.0.0.1"
        assert port == 8000
        with TestClient(app, base_url="http://127.0.0.1:8000") as client:
            assert client.post("/mcp", json={}).status_code == 401

    monkeypatch.setattr("integration_engine.mcp_server.server.uvicorn.run", run)
    main()
