# GitHub Copilot MCP Setup

This document provides a safe, explicit setup for invoking Enterprise Integration Engine tools from GitHub Copilot.

## Local MCP server configuration

Create a local Copilot MCP server entry using the project CLI:

```json
{
  "servers": {
    "enterprise-integration-engine": {
      "command": ".venv/bin/enterprise-integration-engine",
      "args": [],
      "env": {
        "JOURNALS_PATH": "examples/journals",
        "KNOWLEDGE_BACKEND": "local",
        "AWS_LIVE_DISCOVERY_ENABLED": "false",
        "AZURE_LIVE_DISCOVERY_ENABLED": "false",
        "SERVICENOW_LIVE_ENABLED": "false",
        "FRESHSERVICE_LIVE_ENABLED": "false"
      }
    }
  }
}
```

A sample is provided at `examples/copilot/mcp.sample.json`.

## Natural-language invocation examples

Use prompts like:

- "List runtime capabilities from enterprise-integration-engine and tell me which systems are live versus simulated."
- "Run the reference workflow with journal sample_incident, AWS cloud target, ServiceNow ticket system, and include the correlation ID in the response."
- "Run the workflow in Azure mode and summarize discovered resources and ticket evidence fields."

## Safety requirements

- Keep cloud discovery read-only.
- Require approval token before external writes.
- Use least-privilege tokens and non-production test instances.
- Use explicit host allowlists via `EIE_ALLOWED_HOSTS`.
- Never place tokens in committed files.
