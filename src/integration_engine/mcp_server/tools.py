from __future__ import annotations

from integration_engine.models.workflow import WorkflowRequest
from integration_engine.workflows.engine import WorkflowEngine


class ToolFacade:
    def __init__(self, engine: WorkflowEngine, runtime_capabilities: dict[str, object]) -> None:
        self.engine = engine
        self.runtime_capabilities = runtime_capabilities

    def run_reference_workflow(self, payload: dict[str, object]) -> dict[str, object]:
        request = WorkflowRequest.model_validate(payload)
        result = self.engine.execute(request)
        return result.model_dump()

    def get_runtime_capabilities(self) -> dict[str, object]:
        return self.runtime_capabilities
