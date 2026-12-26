# Local OPA policy demonstration

This standalone policy example complements the engine's existing approval gate. It
does not replace that gate, connect to OPA from the server, create a ticket or access
ServiceNow/Freshservice. It evaluates synthetic inputs locally without an API account.

## Enterprise use case and architecture

For a tenant-scoped incident workflow, a trusted policy-enforcement component could
verify an agent's identity and an approval record, then ask OPA whether to search or
create an incident. This example permits same-tenant searches and permits a create
only when an unexpired approval binds the request, subject, tenant, ITSM system and
action. Unknown operations, missing fields and cross-tenant access default to deny.

```text
verified identity + server-side approval --> OPA decision --> existing workflow gate
                                                   |
                                            allow / deny
```

## Run and test

Install the open-source [OPA CLI](https://www.openpolicyagent.org/docs/#running-opa)
independently, then from the repository root run:

```sh
opa test examples/authorization -v
opa eval --data examples/authorization/itsm.rego \
  --input examples/authorization/approved-request.json \
  'data.integration.itsm.allow'
```

The sample's deterministic synthetic clock is `1000` and its approval expires at
`1100`; the decision is `true`. Change the request or approval binding to see `false`.
This example has no model, cloud account, endpoint or financial transaction.

## Security and deployment boundaries

**The JSON is not evidence of identity or approval.** Production code must build the
input from independently authenticated identity, trusted server-side tenant and request
metadata, a protected approval record and a trusted clock. Never accept these fields
from an agent or browser as authoritative. The policy does not validate tokens, revoke
approvals, enforce single-use/idempotency, authorize the downstream API or verify
customer data access. Production integration requires fail-closed OPA availability,
independent enforcement, audit controls, policy versioning, replay prevention and
tests against the real identity and ITSM systems. Do not copy the synthetic approval
as an operational credential. No actual deployment is included.

Commercial applicability: evaluate and implement scoped policy-as-code for enterprise
agent-to-ITSM workflows, subject to client-specific identity, security and acceptance
requirements. This demonstration is not a claim of production deployment.

References: [OPA policy testing](https://www.openpolicyagent.org/docs/policy-testing)
and [Rego policy language](https://www.openpolicyagent.org/docs/policy-language).
