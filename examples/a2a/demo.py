"""Loopback-only A2A demonstration using the existing simulated cloud provider."""

import json

import uvicorn
from a2a.helpers import get_message_text, new_text_message
from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.routes import create_agent_card_routes, create_jsonrpc_routes
from a2a.server.tasks import InMemoryTaskStore
from a2a.types import AgentCapabilities, AgentCard, AgentInterface, AgentSkill
from starlette.applications import Starlette

from integration_engine.mcp_server.server import _DemoCloudProvider


class DiagnosticsExecutor(AgentExecutor):
    async def execute(self, context: RequestContext, event_queue: EventQueue) -> None:
        command = get_message_text(context.message).strip().lower()
        if command != "diagnose":
            await event_queue.enqueue_event(new_text_message("Unsupported request. Send: diagnose"))
            return

        provider = _DemoCloudProvider()
        resources = provider.discover_resources(["example-service"])
        result = {
            "mode": provider.integration_mode,
            "diagnostics": provider.get_diagnostics(resources),
        }
        await event_queue.enqueue_event(new_text_message(json.dumps(result)))

    async def cancel(self, context: RequestContext, event_queue: EventQueue) -> None:
        raise NotImplementedError("This demonstration does not support cancellation")


def create_app() -> Starlette:
    card = AgentCard(
        name="Berrystock simulated diagnostics",
        description="Local, read-only simulated infrastructure diagnostics.",
        version="0.1.0",
        default_input_modes=["text/plain"],
        default_output_modes=["text/plain"],
        capabilities=AgentCapabilities(streaming=False),
        supported_interfaces=[
            AgentInterface(
                protocol_binding="JSONRPC",
                url="http://127.0.0.1:9999",
                protocol_version="1.0",
            )
        ],
        skills=[
            AgentSkill(
                id="simulated_diagnostics",
                name="Simulated diagnostics",
                description="Return diagnostics for one synthetic service.",
                tags=["diagnostics", "simulation"],
                examples=["diagnose"],
            )
        ],
    )
    handler = DefaultRequestHandler(
        agent_executor=DiagnosticsExecutor(),
        task_store=InMemoryTaskStore(),
        agent_card=card,
    )
    routes = [
        *create_agent_card_routes(card),
        *create_jsonrpc_routes(handler, "/"),
    ]
    return Starlette(routes=routes)


if __name__ == "__main__":
    uvicorn.run(create_app(), host="127.0.0.1", port=9999)
