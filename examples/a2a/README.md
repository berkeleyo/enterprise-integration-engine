# A2A simulated diagnostics

This local example exposes the engine's existing simulated cloud provider through
an [A2A 1.0](https://a2a-protocol.org/v1.0.0/specification/) JSON-RPC agent.
An enterprise use case is testing an agent-to-agent diagnostics handoff before
connecting any real infrastructure. The only supported request, `diagnose`,
returns synthetic diagnostics for a fixed example service. It does not create
tickets, use an LLM, access cloud accounts or perform external API calls.

## Run and test

From the repository root:

```bash
python3 -m venv .venv
.venv/bin/pip install -e '.[a2a-demo,dev]'
.venv/bin/python -m pytest -o addopts= examples/a2a/test_demo.py
.venv/bin/python examples/a2a/demo.py
```

The card is available at `http://127.0.0.1:9999/.well-known/agent-card.json`
while the process is running. Stop it with Ctrl-C. The test discovers the card
and exchanges messages with the official A2A SDK over an in-process HTTP
transport; it also checks that an unsupported ticket-creation request is refused.

## Security and commercial scope

The example has no authentication or tenant isolation, uses an in-memory task
store and binds to loopback only. Other local processes can reach it. It is not
a production deployment or a claim of live A2A interoperability. Do not expose
it to a network: production use requires authenticated identity, authorization,
TLS, access controls, resource limits, audit, retention policy and independent
security review. A scoped customer engagement could adapt the handoff to
approved enterprise systems after those controls are designed and tested.
