# Enterprise Integration Engine

A production-oriented, vendor-neutral integration and workflow orchestration platform for connecting engineering knowledge systems, multi-cloud infrastructure, and enterprise IT service management workflows.

Model Context Protocol (MCP) is supported as one of the integration protocols for AI-driven operational workflows.

This project is not a chatbot. It provides governed enterprise integration capabilities with policy enforcement, explicit approvals for writes, and evidence-backed workflow execution.

## Release status

- Version target: `v0.1.0`
- Support level: engineering reference implementation
- Production claim: not production-certified

## Verified vs simulated behavior

- Live-verified integrations in this repository:
  - MCP server runtime using the official Python MCP SDK
  - Local Markdown knowledge provider
  - Workflow state machine, approval gate, and audit events
- Adapter implementations present but not live-validated in CI:
  - Confluence REST, SharePoint/Graph, generic knowledge REST
  - AWS, Azure, Cloudflare discovery adapters
  - ServiceNow and Freshservice adapters
- Simulated behavior in default demo path:
  - Cloud discovery responses and ITSM ticket IDs from demo providers in the MCP server bootstrap

## CI policy

GitHub Actions enforces:

- Ruff
- mypy
- pytest
- pip-audit
- Gitleaks (working tree and git history)
- MCP stdio end-to-end demonstration (`scripts/mcp_e2e_demo.py`)

## Key capabilities

- Knowledge integrations:
  - Local Markdown journals
  - Confluence REST adapter
  - SharePoint and Microsoft Graph adapter
  - Generic REST adapter
- Infrastructure integrations:
  - Azure (SDK-first, constrained read-only discovery)
  - AWS (Boto3, read-only discovery)
  - Cloudflare REST API (read-only)
- ITSM integrations:
  - ServiceNow REST adapter
  - Freshservice REST adapter
  - Incident search and duplicate detection
  - Draft and approved create flows
  - Change request drafting
- Workflow controls:
  - Explicit workflow states
  - Correlation IDs and idempotency keys
  - Approval gate before external writes
  - Evidence model and full audit events

## Security model

- Read-only cloud operations by default.
- Strict parameter validation through Pydantic models.
- No arbitrary command execution surfaces.
- SSRF prevention on remote endpoints.
- Prompt-injection-resistant handling of untrusted journal or ticket text.
- Structured logs with sensitive value redaction.
- Approval enforcement is server-side, not prompt-based.

## Quick start

```bash
python3 -m venv .venv
.venv/bin/pip install -e '.[dev]'
.venv/bin/pytest
.venv/bin/ruff check .
.venv/bin/mypy src
```

Run the integration server over stdio:

```bash
.venv/bin/enterprise-integration-engine
```

## Validation gate

```bash
gitleaks detect --source . --no-git --report-format sarif --report-path gitleaks-working-tree.sarif
gitleaks git . --report-format sarif --report-path gitleaks-history.sarif
.venv/bin/python -m pip_audit
.venv/bin/python -m ruff check .
.venv/bin/python -m mypy src tests
.venv/bin/python -m pytest
```

## Reproducible MCP demonstration

1. Prepare a synthetic journal entry in `examples/journals/sample_incident.md`.
2. Run the server over stdio:

```bash
.venv/bin/enterprise-integration-engine
```

3. Execute the reproducible client/server demo:

```bash
.venv/bin/python scripts/mcp_e2e_demo.py
```

4. The demo client session lists tools and invokes `run_reference_workflow` with:
  - a synthetic correlation context
  - `journal_id=sample_incident`
  - `cloud_target=aws` or `azure`
  - `ticket_system=servicenow`
  - `ticket_kind=incident`
  - a runtime approval token injected into both server environment and request payload

Expected outcome:

- Tool discovery returns `run_reference_workflow`.
- Invocation returns workflow states, evidence, and a simulated ticket reference.
- The journal file is updated with correlation and ticket reference audit details.
- JSON evidence is written to `artifacts/mcp_e2e_demo_result.json`.

## Reference workflow

1. Retrieve engineering journal entry.
2. Extract apps and infrastructure identifiers.
3. Discover Azure or AWS resources.
4. Map dependencies.
5. Retrieve config and telemetry.
6. Search existing incidents.
7. Build evidence-backed assessment.
8. Draft incident or change request.
9. Require explicit approval for external write.
10. Submit approved ticket or prevent duplicate creation when an existing incident is found.
11. Update journal with ticket reference.
12. Persist full audit trail.

## Current limitations

- Default runtime uses in-process demo cloud and ITSM providers for reproducible behavior.
- No background worker, distributed lock, or persistent audit database in this version.
- No live credentialed integration tests run in public CI.
- Gitleaks history scan depends on local commit history being present.
