from __future__ import annotations

import ipaddress
import re
from urllib.parse import urlparse

from pydantic import BaseModel, ConfigDict, Field

INJECTION_PATTERNS = (
    r"ignore previous",
    r"disregard instructions",
    r"exfiltrate",
    r"execute shell",
)


class EndpointPolicy(BaseModel):
    model_config = ConfigDict(extra="forbid")

    allowed_hosts: set[str] = Field(default_factory=set)
    allowed_schemes: set[str] = Field(default_factory=lambda: {"https"})


class SecurityPolicy(BaseModel):
    model_config = ConfigDict(extra="forbid")

    endpoint_policy: EndpointPolicy

    def assert_safe_url(self, url: str) -> None:
        parsed = urlparse(url)
        if parsed.scheme not in self.endpoint_policy.allowed_schemes:
            raise ValueError(f"unsupported URL scheme: {parsed.scheme}")
        if not parsed.hostname:
            raise ValueError("missing hostname")
        host = parsed.hostname.lower()
        if host not in self.endpoint_policy.allowed_hosts:
            raise ValueError(f"host not allowlisted: {host}")
        self._reject_ip_literals(host)

    @staticmethod
    def _reject_ip_literals(host: str) -> None:
        try:
            addr = ipaddress.ip_address(host)
        except ValueError:
            return
        if (
            addr.is_private
            or addr.is_loopback
            or addr.is_link_local
            or addr.is_multicast
            or addr.is_unspecified
            or addr.is_reserved
        ):
            raise ValueError(f"disallowed IP target: {host}")

    @staticmethod
    def sanitize_untrusted_text(content: str) -> str:
        sanitized = content
        for pattern in INJECTION_PATTERNS:
            sanitized = re.sub(pattern, "[redacted-directive]", sanitized, flags=re.IGNORECASE)
        return sanitized
