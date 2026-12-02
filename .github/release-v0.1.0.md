## Enterprise Integration Engine v0.1.0

Initial independent release of Enterprise Integration Engine as a vendor-neutral, policy-governed workflow orchestration reference platform with MCP support.

### Highlights

- Independent repository setup under `berkeleyo/enterprise-integration-engine`.
- Internal package namespace renamed from `orchestrator` to `integration_engine`.
- MCP server runtime with stdio and streamable-http modes.
- Reproducible MCP end-to-end demonstration via `scripts/mcp_e2e_demo.py`.
- Expanded automated tests for approval enforcement, duplicate prevention, failure propagation, and malicious input handling.
- CI enforcement for Ruff, mypy, pytest, pip-audit, Gitleaks, and MCP end-to-end demonstration.

### Implemented adapters

- Knowledge: local Markdown, Confluence REST, SharePoint/Graph, generic REST.
- Cloud: AWS, Azure, Cloudflare.
- ITSM: ServiceNow, Freshservice.

### Simulation and verification boundaries

- The default demo path uses in-process demo cloud and ITSM providers for deterministic, credential-free output.
- MCP protocol startup, tool discovery, and tool invocation are live-verified in automation.
- Public CI does not run credentialed live integration calls against external enterprise systems.

### Security and quality validation

- Gitleaks working-tree scan: clean.
- Gitleaks git-history scan: clean.
- Dependency vulnerability audit: clean.
- Ruff: pass.
- mypy: pass.
- pytest: pass.

### Known limitations

- This release is an engineering reference implementation, not a production certification.
- No persistent audit datastore or distributed coordination is included in v0.1.0.
- Live credentialed integration verification remains out of scope for public CI.

### Publication policy

This release remains in draft/private review state until final security and content checks are complete.
