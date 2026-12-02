# Enterprise Integration Engine v0.1.0 (Draft)

Release date target: 2026-12-02

## Summary

Initial independent release of Enterprise Integration Engine as a vendor-neutral, policy-governed workflow orchestration reference platform with MCP support.

## Included in this release

- Independent repository structure and baseline release metadata.
- Internal package rename from `orchestrator` to `integration_engine`.
- MCP server runtime with stdio and streamable-http transport support.
- Provider adapter implementations for knowledge systems, cloud systems, and ITSM systems.
- Reproducible MCP end-to-end demonstration script at `scripts/mcp_e2e_demo.py`.
- Expanded tests for approval enforcement, duplicate prevention, failure propagation, and malicious input handling.
- CI enforcement for Ruff, mypy, pytest, pip-audit, Gitleaks, and MCP end-to-end demonstration.

## Security and quality validation

- Gitleaks working-tree scan: clean.
- Gitleaks git-history scan: clean (history depth depends on available commits).
- Dependency vulnerability audit: clean.
- Ruff: pass.
- mypy: pass.
- pytest: pass.

## Implementation boundary

- Implemented adapters are included for AWS, Azure, Cloudflare, Confluence, SharePoint/Graph, ServiceNow, and Freshservice.
- Default MCP demo execution uses synthetic cloud/ITSM providers for deterministic evidence output.
- Live credentialed integration verification is intentionally out of scope for public CI.

## Known limitations

- This release is an engineering reference implementation, not a production certification.
- Persistent audit storage and distributed coordination are not included.
- Public CI does not run live provider credentials.

## Release publication gating

This release remains private until final security/content review and CI completion on the GitHub-hosted repository.
