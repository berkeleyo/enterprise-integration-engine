from __future__ import annotations

from azure.identity import DefaultAzureCredential
from azure.mgmt.resource import ResourceManagementClient

from integration_engine.models.normalized import DependencyEdge, ResourceRef


class AzureProvider:
    integration_mode = "live"

    def __init__(self, subscription_id: str) -> None:
        credential = DefaultAzureCredential(exclude_interactive_browser_credential=True)
        self._client = ResourceManagementClient(credential, subscription_id)

    def discover_resources(self, identifiers: list[str]) -> list[ResourceRef]:
        found: list[ResourceRef] = []
        resources = self._client.resources.list()
        for resource in resources:
            rid = resource.id or ""
            if not identifiers or any(token.lower() in rid.lower() for token in identifiers):
                found.append(
                    ResourceRef(
                        provider="azure",
                        resource_id=rid,
                        resource_type=resource.type or "unknown",
                        region=resource.location,
                    )
                )
        return found

    def map_dependencies(self, resources: list[ResourceRef]) -> list[DependencyEdge]:
        edges: list[DependencyEdge] = []
        for resource in resources:
            edges.append(
                DependencyEdge(
                    from_resource_id=resource.resource_id,
                    to_resource_id="platform:azure-monitor",
                    relation="observed_by",
                )
            )
        return edges

    def get_diagnostics(self, resources: list[ResourceRef]) -> dict[str, str]:
        return {r.resource_id: "diagnostics_collection_not_enabled_in_reference" for r in resources}
