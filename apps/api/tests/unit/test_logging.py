import json
import logging
import sys
from collections.abc import Iterator

import pytest
from pydantic import SecretStr

from researchos.core.log_context import bind_log_context, reset_log_context
from researchos.core.logging import (
    REDACTED,
    JsonFormatter,
    StructuredLogHandler,
    configure_logging,
    is_sensitive_key,
)
from researchos.core.settings import Settings

pytestmark = pytest.mark.unit


def make_record(message: str = "something.happened", **extra: object) -> logging.LogRecord:
    record = logging.LogRecord("researchos.test", logging.INFO, __file__, 1, message, None, None)
    for key, value in extra.items():
        setattr(record, key, value)
    return record


def format_record(record: logging.LogRecord) -> dict[str, object]:
    formatter = JsonFormatter(service_name="researchos-api", environment="test")
    payload: dict[str, object] = json.loads(formatter.format(record))
    return payload


@pytest.fixture
def settings() -> Settings:
    return Settings(
        _env_file=None,
        database_url=SecretStr("postgresql+asyncpg://u:p@localhost/db"),
        redis_url=SecretStr("redis://localhost:6379/0"),
        log_level="INFO",
    )


@pytest.fixture(autouse=True)
def remove_installed_handlers() -> Iterator[None]:
    yield
    root = logging.getLogger()
    for handler in [h for h in root.handlers if isinstance(h, StructuredLogHandler)]:
        root.removeHandler(handler)
    logging.getLogger("uvicorn.access").disabled = False


def test_record_is_rendered_as_json_with_service_metadata() -> None:
    payload = format_record(make_record("document.processed"))

    assert payload["event"] == "document.processed"
    assert payload["level"] == "info"
    assert payload["logger"] == "researchos.test"
    assert payload["service"] == "researchos-api"
    assert payload["environment"] == "test"
    assert isinstance(payload["timestamp"], str)


def test_extra_fields_are_included() -> None:
    payload = format_record(make_record(status_code=204, path="/healthz"))

    assert payload["status_code"] == 204
    assert payload["path"] == "/healthz"


def test_bound_context_fields_are_included_and_released() -> None:
    token = bind_log_context(request_id="req-1234", workspace_id="ws-1")
    try:
        inside = format_record(make_record())
    finally:
        reset_log_context(token)
    outside = format_record(make_record())

    assert inside["request_id"] == "req-1234"
    assert inside["workspace_id"] == "ws-1"
    assert "request_id" not in outside


def test_uvicorn_color_message_is_not_emitted() -> None:
    payload = format_record(make_record(color_message="\x1b[1mstarted\x1b[0m"))

    assert "color_message" not in payload


@pytest.mark.parametrize(
    "key", ["password", "api_key", "Authorization", "access_token", "client_secret", "set_cookie"]
)
def test_sensitive_extra_fields_are_redacted(key: str) -> None:
    payload = format_record(make_record(**{key: "super-secret-value"}))

    assert payload[key] == REDACTED
    assert "super-secret-value" not in json.dumps(payload)


@pytest.mark.parametrize("key", ["path", "status_code", "duration_ms", "error_type"])
def test_ordinary_fields_are_not_treated_as_sensitive(key: str) -> None:
    assert is_sensitive_key(key) is False


def test_exception_traceback_is_rendered() -> None:
    try:
        raise ValueError("boom")
    except ValueError:
        record = logging.LogRecord(
            "researchos.test", logging.ERROR, __file__, 1, "failed", None, sys.exc_info()
        )

    payload = format_record(record)

    assert "ValueError: boom" in str(payload["exception"])


def test_configure_logging_installs_a_single_handler_even_when_called_twice(
    settings: Settings,
) -> None:
    configure_logging(settings)
    configure_logging(settings)

    installed = [h for h in logging.getLogger().handlers if isinstance(h, StructuredLogHandler)]
    assert len(installed) == 1


def test_configure_logging_routes_uvicorn_through_the_root_handler(settings: Settings) -> None:
    uvicorn_logger = logging.getLogger("uvicorn.error")
    uvicorn_logger.addHandler(logging.NullHandler())

    configure_logging(settings)

    assert uvicorn_logger.handlers == []
    assert uvicorn_logger.propagate is True
    assert logging.getLogger("uvicorn.access").disabled is True
