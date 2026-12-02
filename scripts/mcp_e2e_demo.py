from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path
from typing import Any

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def run_demo() -> int:
    repo_root = Path(__file__).resolve().parents[1]
    journals_path = repo_root / "examples" / "journals"
    journals_path.mkdir(parents=True, exist_ok=True)

    journal_id = "sample_incident"
    journal_file = journals_path / f"{journal_id}.md"
    journal_file.write_text(
        "app=edge-api\ninfra=vpc-1\nresource=db-main\n",
        encoding="utf-8",
    )

    cloud_target = os.environ.get("DEMO_CLOUD_TARGET", "aws")
    ticket_system = os.environ.get("DEMO_TICKET_SYSTEM", "servicenow")
    approval_token = os.environ.get("APPROVAL_TOKEN") or f"demo-{os.urandom(8).hex()}"

    env = os.environ.copy()
    env["JOURNALS_PATH"] = str(journals_path)
    env["APPROVAL_TOKEN"] = approval_token
    env.setdefault("APPROVAL_SCOPE", ticket_system)

    local_entrypoint = (repo_root / ".venv" / "bin" / "enterprise-integration-engine").resolve()
    command = str(local_entrypoint) if local_entrypoint.is_file() else "enterprise-integration-engine"

    server = StdioServerParameters(
        command=command,
        args=[],
        env=env,
        cwd=str(repo_root),
    )

    payload: dict[str, Any] = {
        "context": {
            "correlation_id": "demo-corr-001",
            "idempotency_key": "demo-idem-001",
            "requested_by": "release-validation",
        },
        "journal_id": journal_id,
        "cloud_target": cloud_target,
        "ticket_system": ticket_system,
        "ticket_kind": "incident",
        "approval_token": approval_token,
    }

    async with stdio_client(server) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            tools = await session.list_tools()
            tool_names = [tool.name for tool in tools.tools]
            if "run_reference_workflow" not in tool_names:
                raise RuntimeError("run_reference_workflow tool not found")
            if "get_runtime_capabilities" not in tool_names:
                raise RuntimeError("get_runtime_capabilities tool not found")

            capabilities_result = await session.call_tool("get_runtime_capabilities", {})

            tool_result = await session.call_tool("run_reference_workflow", {"payload": payload})

    capabilities_dump = (
        capabilities_result.model_dump(mode="json")
        if hasattr(capabilities_result, "model_dump")
        else str(capabilities_result)
    )

    result: dict[str, Any] = {
        "tool_names": tool_names,
        "runtime_capabilities": capabilities_dump,
        "raw_tool_result": tool_result.model_dump(mode="json") if hasattr(tool_result, "model_dump") else str(tool_result),
        "journal_after": journal_file.read_text(encoding="utf-8"),
    }

    runtime_structured = result["runtime_capabilities"].get("structuredContent", {}) if isinstance(result["runtime_capabilities"], dict) else {}
    workflow_is_error = bool(result["raw_tool_result"].get("isError")) if isinstance(result["raw_tool_result"], dict) else False
    result["operation_classification"] = {
        "knowledge": runtime_structured.get("knowledge", {}),
        "cloud": runtime_structured.get("cloud", {}),
        "itsm": runtime_structured.get("itsm", {}),
        "workflow_status": "error" if workflow_is_error else "ok",
    }

    out_dir = repo_root / "artifacts"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / "mcp_e2e_demo_result.json"
    out_file.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")

    print(f"Tool discovery: {tool_names}")
    print(f"Selected cloud target: {cloud_target}")
    print(f"Selected ticket system: {ticket_system}")
    print(f"Workflow status: {result['operation_classification']['workflow_status']}")
    print(f"Wrote demo evidence: {out_file}")
    if workflow_is_error and _is_truthy(os.environ.get("DEMO_FAIL_ON_ERROR")):
        return 1
    return 0


def _is_truthy(value: str | None) -> bool:
    if value is None:
        return False
    return value.strip().lower() in {"1", "true", "yes", "on"}


def main() -> int:
    return asyncio.run(run_demo())


if __name__ == "__main__":
    raise SystemExit(main())
