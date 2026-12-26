"""Local OpenTelemetry tracing around a simulated integration workflow."""

import secrets
from pathlib import Path
from tempfile import TemporaryDirectory

from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from opentelemetry.trace import StatusCode, Tracer

from integration_engine.approvals.service import ApprovalRecord, InMemoryApprovalService
from integration_engine.audit.logger import AuditTrail
from integration_engine.mcp_server.server import _DemoCloudProvider, _DemoITSMProvider
from integration_engine.models.common import CorrelationContext
from integration_engine.models.workflow import WorkflowRequest, WorkflowResult
from integration_engine.policies.approval_policy import ApprovalPolicy
from integration_engine.policies.security import EndpointPolicy, SecurityPolicy
from integration_engine.providers.knowledge.local_markdown import LocalMarkdownJournalProvider
from integration_engine.workflows.engine import WorkflowEngine


def execute_with_trace(
    engine: WorkflowEngine, request: WorkflowRequest, tracer: Tracer
) -> WorkflowResult:
    with tracer.start_as_current_span(
        "integration.workflow", record_exception=False, set_status_on_exception=False
    ) as span:
        span.set_attribute("workflow.ticket_kind", request.ticket_kind)
        try:
            result = engine.execute(request)
        except Exception:
            span.set_attribute("workflow.outcome", "error")
            span.set_status(StatusCode.ERROR)
            raise
        span.set_attribute("workflow.outcome", "success")
        span.set_status(StatusCode.OK)
        return result


def synthetic_workflow(path: Path, *, approved: bool) -> tuple[WorkflowEngine, WorkflowRequest]:
    path.mkdir(parents=True, exist_ok=True)
    (path / "sample.md").write_text("app=example-service\n", encoding="utf-8")
    token = secrets.token_urlsafe(32)
    approvals = InMemoryApprovalService()
    if approved:
        approvals.grant(
            ApprovalRecord(approval_token=token, approved_by="demo", scope="servicenow")
        )
    engine = WorkflowEngine(
        knowledge=LocalMarkdownJournalProvider(path),
        cloud=_DemoCloudProvider(),
        itsm=_DemoITSMProvider(),
        security_policy=SecurityPolicy(endpoint_policy=EndpointPolicy(allowed_hosts=set())),
        approval_policy=ApprovalPolicy(require_external_write_approval=True),
        approvals=approvals,
        audit=AuditTrail(),
    )
    request = WorkflowRequest(
        context=CorrelationContext(
            correlation_id="synthetic-correlation",
            idempotency_key="synthetic-idempotency",
            requested_by="demo",
        ),
        journal_id="sample",
        cloud_target="aws",
        ticket_system="servicenow",
        ticket_kind="incident",
        approval_token=token,
    )
    return engine, request


def main() -> None:
    exporter = InMemorySpanExporter()
    provider = TracerProvider(
        resource=Resource({"service.name": "berrystock-local-demo"}), shutdown_on_exit=False
    )
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    try:
        with TemporaryDirectory(prefix="berrystock-otel-") as directory:
            engine, request = synthetic_workflow(Path(directory), approved=True)
            execute_with_trace(engine, request, provider.get_tracer("berrystock.workflow.demo"))
            for span in exporter.get_finished_spans():
                print(span.to_json())
    finally:
        provider.shutdown()


if __name__ == "__main__":
    main()
