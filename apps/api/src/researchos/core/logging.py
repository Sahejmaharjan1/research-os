import json
import logging
import sys
from datetime import UTC, datetime
from typing import Any

from researchos.core.log_context import current_log_context
from researchos.core.settings import Settings

REDACTED = "[redacted]"
SENSITIVE_KEY_FRAGMENTS = (
    "password",
    "secret",
    "token",
    "authorization",
    "api_key",
    "apikey",
    "cookie",
    "signature",
)
RESERVED_RECORD_ATTRIBUTES = frozenset(
    logging.LogRecord("", 0, "", 0, "", None, None).__dict__.keys()
    | {"message", "asctime", "color_message"}
)
FRAMEWORK_LOGGERS_USING_ROOT_HANDLER = ("uvicorn", "uvicorn.error", "alembic")


class StructuredLogHandler(logging.StreamHandler[Any]):
    pass


def is_sensitive_key(key: str) -> bool:
    lowered = key.lower()
    return any(fragment in lowered for fragment in SENSITIVE_KEY_FRAGMENTS)


class JsonFormatter(logging.Formatter):
    def __init__(self, service_name: str, environment: str) -> None:
        super().__init__()
        self._service_name = service_name
        self._environment = environment

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.fromtimestamp(record.created, tz=UTC).isoformat(),
            "level": record.levelname.lower(),
            "logger": record.name,
            "event": record.getMessage(),
            "service": self._service_name,
            "environment": self._environment,
        }
        payload.update(current_log_context())
        for key, value in record.__dict__.items():
            if key in RESERVED_RECORD_ATTRIBUTES:
                continue
            payload[key] = REDACTED if is_sensitive_key(key) else value
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, default=str, ensure_ascii=False)


def configure_logging(settings: Settings) -> None:
    root = logging.getLogger()
    for existing in [h for h in root.handlers if isinstance(h, StructuredLogHandler)]:
        root.removeHandler(existing)

    handler = StructuredLogHandler(sys.stdout)
    handler.setFormatter(JsonFormatter(settings.service_name, settings.app_env))
    root.addHandler(handler)
    root.setLevel(settings.log_level)

    for name in FRAMEWORK_LOGGERS_USING_ROOT_HANDLER:
        framework_logger = logging.getLogger(name)
        framework_logger.handlers.clear()
        framework_logger.propagate = True

    logging.getLogger("uvicorn.access").disabled = True
