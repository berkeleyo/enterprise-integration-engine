# Security

## Default trust boundaries

- Untrusted inputs:
  - Journal content
  - Confluence, SharePoint, and ITSM ticket text
  - External REST responses
- Trusted controls:
  - Server-side policy engine
  - Approval service
  - Strict schema validation

## Hard controls

- Read-only infrastructure adapters by default.
- External writes require explicit, server-validated approval tokens.
- No dynamic shell command interfaces are exposed as MCP tools.
- Outbound HTTP targets are SSRF-checked and allowlist constrained.
- Secrets are never logged in plaintext.
- Correlation IDs and idempotency keys are mandatory for workflow execution.

## Credential handling

- No hardcoded credentials.
- Azure managed identity and environment credential chain supported.
- AWS IAM role and environment credential chain supported.
- Cloudflare and ITSM tokens must be provided via environment variables or secret stores.

## MCP transport limitation

The streamable-http startup check requires `MCP_BEARER_TOKEN`, but the server
does not currently verify that token on incoming requests. Use stdio for local
demonstrations; do not expose streamable-http until authentication and
authorization are implemented and tested.
