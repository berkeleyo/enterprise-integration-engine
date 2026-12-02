# Changelog

All notable changes to this project are documented in this file.

## [0.2.0] - In Development

### Added
- Environment-driven live integration routing for knowledge, cloud, and ITSM providers.
- GitHub Markdown knowledge provider for credentialed journal retrieval and optional controlled updates.
- MCP tool `get_runtime_capabilities` for explicit live/local/simulated runtime reporting.
- Copilot MCP setup guide and sample configuration.
- Integration results log template with recorded branch demonstration outcomes.
- Expanded adapter and runtime tests to validate live integration paths under mocked boundaries.

### Changed
- Workflow engine now routes cloud and ITSM operations based on request target (`cloud_target`, `ticket_system`).
- Ticket draft descriptions now include resource identifiers and diagnostic evidence keys.
- Demonstration script now classifies workflow outcomes and integration modes in output artifacts.
- Project version bumped to `0.2.0.dev0` on feature branch.

### Security
- Approval gating remains mandatory for external write operations.
- Runtime endpoint boundaries remain host-allowlist constrained via policy controls.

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
