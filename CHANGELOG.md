# Changelog

All notable changes to this project are documented in this file.

## [0.1.0] - 2026-12-02

### Added
- Independent repository layout under `enterprise-integration-engine`.
- Reproducible MCP client/server demonstration script at `scripts/mcp_e2e_demo.py`.
- Expanded automated tests for approval enforcement, duplicate prevention, integration failures, and MCP auth guardrails.

### Changed
- Internal Python package renamed from `orchestrator` to `integration_engine`.
- Project script entrypoint updated to `enterprise-integration-engine`.
- README updated with release status, validated scope, and mock-versus-live integration boundaries.
- Workflow engine now prevents duplicate ticket creation when existing incidents are found.

### Security
- Dependency audit baseline updated; pytest range raised to include vulnerability fix (`>=9.0.3,<10`).
- Gitleaks reports generated for working tree and available git history.
