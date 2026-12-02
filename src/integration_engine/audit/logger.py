from __future__ import annotations

from typing import Any, cast

import structlog

SENSITIVE_KEYS = {"authorization", "token", "password", "secret", "api_key", "cookie"}


def _redact(value: Any) -> Any:
    if isinstance(value, dict):
        redacted: dict[str, Any] = {}
        for key, item in value.items():
            if key.lower() in SENSITIVE_KEYS:
                redacted[key] = "[redacted]"
            else:
                redacted[key] = _redact(item)
        return redacted
    if isinstance(value, list):
        return [_redact(v) for v in value]
    return value


def get_logger() -> structlog.stdlib.BoundLogger:
    structlog.configure(
        processors=[
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            structlog.processors.add_log_level,
            structlog.processors.JSONRenderer(),
        ],
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )
    return cast(structlog.stdlib.BoundLogger, structlog.get_logger("enterprise_integration_engine"))


class AuditTrail:
    def __init__(self) -> None:
        self.events: list[dict[str, Any]] = []
        self.logger = get_logger()

    def record(self, event_type: str, correlation_id: str, details: dict[str, Any]) -> None:
        event = {
            "event_type": event_type,
            "correlation_id": correlation_id,
            "details": _redact(details),
        }
        self.events.append(event)
        self.logger.info("audit_event", **event)
