from pathlib import Path

import pytest
from observability_demo import execute_with_trace, synthetic_workflow
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from opentelemetry.trace import StatusCode


@pytest.mark.parametrize("approved", [True, False])
def test_workflow_span_excludes_sensitive_data(tmp_path: Path, approved: bool) -> None:
    exporter = InMemorySpanExporter()
    provider = TracerProvider(resource=Resource({}), shutdown_on_exit=False)
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    engine, request = synthetic_workflow(tmp_path, approved=approved)
    try:
        tracer = provider.get_tracer("test")
        if approved:
            result = execute_with_trace(engine, request, tracer)
            assert result.ticket_reference == "INC-DEMO-NEW"
        else:
            with pytest.raises(PermissionError, match="approval token not recognized"):
                execute_with_trace(engine, request, tracer)

        spans = exporter.get_finished_spans()
        assert len(spans) == 1
        span = spans[0]
        assert span.status.status_code == (StatusCode.OK if approved else StatusCode.ERROR)
        assert dict(span.attributes or {}) == {
            "workflow.ticket_kind": "incident",
            "workflow.outcome": "success" if approved else "error",
        }
        assert not span.events
        serialized = span.to_json()
        assert request.approval_token not in serialized
        assert request.context.correlation_id not in serialized
        assert "example-service" not in serialized
    finally:
        provider.shutdown()
