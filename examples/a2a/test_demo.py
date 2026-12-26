import asyncio
import json

import httpx
from a2a.client import A2ACardResolver, ClientConfig, create_client
from a2a.helpers import get_message_text, new_text_message
from a2a.types import Role, SendMessageRequest
from demo import create_app


def test_agent_card_and_jsonrpc_diagnostics() -> None:
    async def exercise() -> None:
        transport = httpx.ASGITransport(app=create_app())
        async with httpx.AsyncClient(transport=transport, base_url="http://127.0.0.1:9999") as http:
            card = await A2ACardResolver(
                httpx_client=http, base_url=str(http.base_url)
            ).get_agent_card()
            assert card.supported_interfaces[0].url == "http://127.0.0.1:9999"
            assert card.skills[0].id == "simulated_diagnostics"
            client = await create_client(
                agent=card, client_config=ClientConfig(streaming=False, httpx_client=http)
            )
            try:
                for command, expected in [
                    (
                        "diagnose",
                        {
                            "mode": "simulated",
                            "diagnostics": {"demo/example-service": "demo-diagnostics"},
                        },
                    ),
                    ("create incident", "Unsupported request. Send: diagnose"),
                ]:
                    request = SendMessageRequest(
                        message=new_text_message(command, role=Role.ROLE_USER)
                    )
                    responses = [response async for response in client.send_message(request)]
                    assert len(responses) == 1
                    text = get_message_text(responses[0].message)
                    assert (json.loads(text) if command == "diagnose" else text) == expected
            finally:
                await client.close()

    asyncio.run(exercise())
