from __future__ import annotations

import httpx

from integration_engine.policies.security import SecurityPolicy


class GenericRestAdapter:
    def __init__(self, base_url: str, policy: SecurityPolicy, token: str | None = None) -> None:
        policy.assert_safe_url(base_url)
        headers = {"Accept": "application/json"}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        self._client = httpx.Client(base_url=base_url, timeout=10.0, headers=headers)

    def get(self, path: str) -> dict[str, object]:
        response = self._client.get(path)
        response.raise_for_status()
        payload = response.json()
        if not isinstance(payload, dict):
            return {}
        return {str(k): v for k, v in payload.items()}

    def close(self) -> None:
        self._client.close()
