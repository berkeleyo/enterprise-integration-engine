# Local OpenTelemetry workflow tracing

This example wraps the existing workflow engine with an
[OpenTelemetry Python](https://opentelemetry.io/docs/languages/python/instrumentation/)
span. It uses synthetic journal data, simulated cloud and ITSM providers, and a
temporary local directory. It does not connect to a collector, cloud account,
ITSM system or external API.

An enterprise use case is measuring workflow success and latency before
designing an approved telemetry pipeline. This demonstrates local SDK
instrumentation, not a deployed collector or production monitoring service.

## Run and test

From the repository root:

```bash
python3 -m venv .venv
.venv/bin/pip install -e '.[observability-demo,dev]'
.venv/bin/python -m pytest -o addopts= examples/observability/test_observability.py
.venv/bin/python examples/observability/observability_demo.py
```

The command prints a locally collected span. No exporter sends data over a
network; the temporary journal is deleted when the command exits.

## Security and governance

The example records only outcome and ticket type. It deliberately omits
identifiers, tokens, journal text, ticket content and exception details.
Failures are marked as errors and re-raised. Before production export, review
SDK and automatic instrumentation, resource attributes, collector access,
data residency, retention, sampling and redaction. The example is not wired
into the production engine or evidence of any live customer deployment.
