from __future__ import annotations

import time

import httpx

from integration_engine.models.normalized import DependencyEdge, ResourceRef
from integration_engine.policies.security import SecurityPolicy


class CloudflareProvider:
    def __init__(self, token: str, policy: SecurityPolicy, account_id: str) -> None:
        base_url = "https://api.cloudflare.com"
        policy.assert_safe_url(base_url)
        self._account_id = account_id
        self._client = httpx.Client(
            base_url=base_url,
            timeout=10.0,
            headers={"Authorization": f"Bearer {token}", "Accept": "application/json"},
        )

    def discover_resources(self, identifiers: list[str]) -> list[ResourceRef]:
        zones = self._request("/client/v4/zones", {"per_page": 50})
        refs: list[ResourceRef] = []
        for zone in zones:
            zone_id = str(zone.get("id", ""))
            if not identifiers or any(token.lower() in zone_id.lower() for token in identifiers):
                refs.append(
                    ResourceRef(
                        provider="cloudflare",
                        resource_id=zone_id,
                        resource_type="zone",
                        region="global",
                    )
                )
        return refs

    def map_dependencies(self, resources: list[ResourceRef]) -> list[DependencyEdge]:
        return [
            DependencyEdge(
                from_resource_id=r.resource_id,
                to_resource_id=f"account:{self._account_id}",
                relation="belongs_to",
            )
            for r in resources
        ]

    def get_diagnostics(self, resources: list[ResourceRef]) -> dict[str, str]:
        return {r.resource_id: "cloudflare-analytics-not-enabled-in-reference" for r in resources}

    def _request(self, path: str, params: dict[str, int]) -> list[dict[str, object]]:
        for attempt in range(3):
            response = self._client.get(path, params=params)
            if response.status_code == 429:
                time.sleep(0.5 * (attempt + 1))
                continue
            response.raise_for_status()
            payload = response.json()
            if not isinstance(payload, dict):
                return []
            results = payload.get("result", [])
            if not isinstance(results, list):
                return []
            normalized: list[dict[str, object]] = []
            for item in results:
                if isinstance(item, dict):
                    normalized.append({str(k): v for k, v in item.items()})
            return normalized
        raise RuntimeError("Cloudflare API retries exhausted")
