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

## MCP transport

The default stdio transport is appropriate for local demonstrations. Optional
streamable HTTP binds to `127.0.0.1:8000` and requires `MCP_BEARER_TOKEN` on
every HTTP request. Configure a unique, cryptographically random token of at
least 32 ASCII bearer-token characters, keep it out of source control and logs,
and rotate it by restarting the server with a new token. Length validation
does not establish token randomness.

The HTTP mode uses one shared static token: it does not provide OAuth, scoped
permissions, per-user identity, TLS, revocation without restart or protection
against other local users who can obtain the token. Keep it private; do not
proxy, tunnel or expose it to a network until independent security review and
appropriate production authentication, authorization and transport controls.
