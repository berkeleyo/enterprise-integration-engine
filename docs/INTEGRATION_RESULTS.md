# Integration Results (v0.2.0 Development)

Record the actual outcomes of live and simulated runs here.

## Run metadata

- Date: 2026-12-02
- Branch: `feat/v0.2.0-live-interoperability`
- Operator: local development run
- Correlation ID: `demo-corr-001`

## Runtime capability snapshot

Latest runtime snapshot (from `artifacts/mcp_e2e_demo_result.json`):

- knowledge: local markdown backend (`mode=local`)
- cloud targets:
	- aws: `live(region=us-east-1)` when `AWS_LIVE_DISCOVERY_ENABLED=true`
	- azure: `simulated(disabled)`
- itsm systems:
	- servicenow: `simulated(disabled)`
	- freshservice: `simulated(disabled)`
- approval: required, granted scope `servicenow`

## Knowledge retrieval

- Backend (`local` or `github`): local
- Result: success (journal loaded and updated in simulated-success run)
- Notes: GitHub backend implemented but not exercised in this environment.

## AWS discovery

- Mode (`live` or `simulated`):
	- simulated success run: simulated
	- attempted live run: live requested
- Region boundary: `us-east-1` for live attempt
- Resource count:
	- simulated run: 3 demo resources
	- live attempt: none returned due credential refresh failure
- Notes: live attempt failed with AWS SSO token refresh error (`InvalidGrantException: Invalid refresh token provided`).

## Azure discovery

- Mode (`live` or `simulated`): simulated
- Subscription boundary: not set (`AZURE_SUBSCRIPTION_ID` missing)
- Resource count: not executed live
- Notes: adapter path is implemented; environment was not configured for live execution.

## ITSM integration

- System (`servicenow` or `freshservice`): ServiceNow (simulated)
- Mode (`live` or `simulated`): simulated
- Search result summary: `found=0`
- Ticket created (reference): `INC-DEMO-NEW` in simulated-success run
- Notes: live ServiceNow/Freshservice credentials were not configured.

## Journal update

- Updated entry ID: `sample_incident`
- Ticket reference written: `INC-DEMO-NEW` in simulated-success run
- Correlation ID written: `demo-corr-001` in simulated-success run
- Live AWS attempt: no journal update because workflow execution returned tool error.

## Security and policy checks

- Approval enforced before external write: yes
- Allowed host policy applied: yes
- Credentials sourced from environment: yes

## Classification

Clearly classify each operation:

- Live executed:
- Live executed:
	- MCP server runtime/tool invocation
	- AWS credentialed path attempted (failed due expired local SSO token)
- Simulated fallback:
	- Cloud discovery (default run)
	- ITSM ticket creation (default run)
- Not executed:
	- Azure live discovery
	- ServiceNow live ticket creation
	- Freshservice live ticket creation
