from __future__ import annotations

import httpx

from integration_engine.policies.security import SecurityPolicy


class SharePointGraphAdapter:
    def __init__(self, base_url: str, token: str, policy: SecurityPolicy) -> None:
        policy.assert_safe_url(base_url)
        self._client = httpx.Client(
            base_url=base_url,
            timeout=10.0,
            headers={"Authorization": f"Bearer {token}", "Accept": "application/json"},
        )

    def list_site_pages(self, site_id: str) -> list[dict[str, str]]:
        response = self._client.get(f"/v1.0/sites/{site_id}/pages")
        response.raise_for_status()
        payload = response.json()
        if not isinstance(payload, dict):
            return []
        values = payload.get("value", [])
        if not isinstance(values, list):
            return []
        normalized: list[dict[str, str]] = []
        for item in values:
            if isinstance(item, dict):
                normalized.append({str(k): str(v) for k, v in item.items()})
        return normalized

    def close(self) -> None:
        self._client.close()
