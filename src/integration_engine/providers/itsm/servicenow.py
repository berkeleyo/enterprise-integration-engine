from __future__ import annotations

import httpx

from integration_engine.models.normalized import IncidentDraft
from integration_engine.policies.security import SecurityPolicy


class ServiceNowAdapter:
    integration_mode = "live"

    def __init__(self, base_url: str, token: str, policy: SecurityPolicy) -> None:
        policy.assert_safe_url(base_url)
        self._client = httpx.Client(
            base_url=base_url,
            timeout=10.0,
            headers={"Authorization": f"Bearer {token}", "Accept": "application/json"},
        )

    def search_incidents(self, query: str) -> list[dict[str, str]]:
        response = self._client.get("/api/now/table/incident", params={"sysparm_query": query})
        response.raise_for_status()
        payload = response.json()
        if not isinstance(payload, dict):
            return []
        results = payload.get("result", [])
        if not isinstance(results, list):
            return []
        normalized: list[dict[str, str]] = []
        for item in results:
            if isinstance(item, dict):
                normalized.append({str(k): str(v) for k, v in item.items()})
        return normalized

    def create_incident(self, draft: IncidentDraft) -> str:
        response = self._client.post("/api/now/table/incident", json=draft.model_dump())
        response.raise_for_status()
        body = response.json().get("result", {})
        return str(body.get("number", ""))

    def create_change(self, draft: IncidentDraft) -> str:
        response = self._client.post("/api/now/table/change_request", json=draft.model_dump())
        response.raise_for_status()
        body = response.json().get("result", {})
        return str(body.get("number", ""))
