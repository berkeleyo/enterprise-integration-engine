# Architecture

Enterprise Integration Engine uses provider adapters with shared interfaces and normalized models.

```mermaid
flowchart LR
	K[Knowledge Providers] --> O[Workflow Orchestration Engine]
	C[Cloud Providers] --> O
	I[ITSM Providers] --> O
	O --> P[Policy and Approval Enforcement]
	O --> A[Audit and Evidence Trail]
	M[MCP Tool Surface] --> O
	H[Streamable HTTP Tool Surface] --> O
```

Layers:

- Integration protocol surfaces (MCP stdio or streamable HTTP)
- Workflow orchestration engine with explicit states
- Policy and approval enforcement
- Provider adapters (knowledge, cloud, ITSM)
- Audit and evidence outputs

Implementation boundary notes:

- Provider adapters are implemented as integration edges for AWS, Azure, Cloudflare, Confluence, SharePoint/Graph, ServiceNow, and Freshservice.
- The default reference runtime path in `mcp_server/server.py` uses in-process demo cloud and ITSM providers for deterministic, credential-free demonstration output.
- MCP protocol startup, tool registration, tool discovery, and workflow invocation are live-verified in repository automation.
- Runtime mode selection is environment-driven; `get_runtime_capabilities` reports which providers are live, local, or simulated at execution time.

The server defaults to stdio transport. Streamable HTTP binds to loopback and
requires the configured bearer token on each HTTP request. This is a local,
single-token demonstration, not OAuth or a production authorization system.
Keep it private pending independent security review.
