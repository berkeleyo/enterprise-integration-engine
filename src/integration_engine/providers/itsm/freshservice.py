from __future__ import annotations

import httpx

from integration_engine.models.normalized import IncidentDraft
from integration_engine.policies.security import SecurityPolicy


class FreshserviceAdapter:
    integration_mode = "live"

    def __init__(self, base_url: str, token: str, policy: SecurityPolicy) -> None:
        policy.assert_safe_url(base_url)
        self._client = httpx.Client(
            base_url=base_url,
            timeout=10.0,
            headers={"Authorization": f"Bearer {token}", "Accept": "application/json"},
        )

    def search_incidents(self, query: str) -> list[dict[str, str]]:
        response = self._client.get("/api/v2/tickets", params={"query": query})
        response.raise_for_status()
        payload = response.json()
        if isinstance(payload, list):
            return [
                {str(k): str(v) for k, v in item.items()}
                for item in payload
                if isinstance(item, dict)
            ]
        if isinstance(payload, dict):
            tickets = payload.get("tickets", [])
            if isinstance(tickets, list):
                return [
                    {str(k): str(v) for k, v in item.items()}
                    for item in tickets
                    if isinstance(item, dict)
                ]
        return []

    def create_incident(self, draft: IncidentDraft) -> str:
        response = self._client.post("/api/v2/tickets", json=draft.model_dump())
        response.raise_for_status()
        body = response.json()
        return str(body.get("id", ""))

    def create_change(self, draft: IncidentDraft) -> str:
        response = self._client.post("/api/v2/changes", json=draft.model_dump())
        response.raise_for_status()
        body = response.json()
        return str(body.get("id", ""))
