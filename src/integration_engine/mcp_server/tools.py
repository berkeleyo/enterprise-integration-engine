from __future__ import annotations

from integration_engine.models.workflow import WorkflowRequest
from integration_engine.workflows.engine import WorkflowEngine


class ToolFacade:
    def __init__(self, engine: WorkflowEngine) -> None:
        self.engine = engine

    def run_reference_workflow(self, payload: dict[str, object]) -> dict[str, object]:
        request = WorkflowRequest.model_validate(payload)
        result = self.engine.execute(request)
        return result.model_dump()
