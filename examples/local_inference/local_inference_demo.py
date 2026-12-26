"""Send only synthetic diagnostics to a fixed local Ollama endpoint."""

from typing import Literal

import httpx
from pydantic import BaseModel, Field

from integration_engine.mcp_server.server import _DemoCloudProvider

MODEL = "smollm2:135m"
ENDPOINT = "http://127.0.0.1:11434/api/generate"


class GenerateResponse(BaseModel):
    model: Literal["smollm2:135m"]
    response: str = Field(min_length=1)
    done: Literal[True]


def run_demo(transport: httpx.BaseTransport | None = None) -> str:
    provider = _DemoCloudProvider()
    resources = provider.discover_resources(["example-service"])
    diagnostics = provider.get_diagnostics(resources)
    prompt = (
        "In one short sentence, describe this synthetic diagnostic result. "
        f"Do not suggest changes: {diagnostics}"
    )
    with httpx.Client(transport=transport, timeout=60, trust_env=False) as client:
        response = client.post(
            ENDPOINT,
            json={
                "model": MODEL,
                "prompt": prompt,
                "stream": False,
                "keep_alive": 0,
                "options": {"num_predict": 64, "temperature": 0},
            },
        )
        response.raise_for_status()
        return GenerateResponse.model_validate(response.json()).response


if __name__ == "__main__":
    print("Untrusted local-model output:", run_demo())
