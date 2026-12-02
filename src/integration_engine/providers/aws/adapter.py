from __future__ import annotations

import boto3

from integration_engine.models.normalized import DependencyEdge, ResourceRef


class AwsProvider:
    integration_mode = "live"

    def __init__(self, region_name: str) -> None:
        self._ec2 = boto3.client("ec2", region_name=region_name)
        self._region = region_name

    def discover_resources(self, identifiers: list[str]) -> list[ResourceRef]:
        found: list[ResourceRef] = []
        vpcs = self._ec2.describe_vpcs().get("Vpcs", [])
        for vpc in vpcs:
            rid = vpc.get("VpcId", "")
            if not identifiers or any(token.lower() in rid.lower() for token in identifiers):
                found.append(
                    ResourceRef(
                        provider="aws",
                        resource_id=rid,
                        resource_type="ec2:vpc",
                        region=self._region,
                    )
                )
        return found

    def map_dependencies(self, resources: list[ResourceRef]) -> list[DependencyEdge]:
        return [
            DependencyEdge(
                from_resource_id=r.resource_id,
                to_resource_id="platform:cloudwatch",
                relation="observed_by",
            )
            for r in resources
        ]

    def get_diagnostics(self, resources: list[ResourceRef]) -> dict[str, str]:
        return {r.resource_id: "cloudwatch_query_not_enabled_in_reference" for r in resources}
