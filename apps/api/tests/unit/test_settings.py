from typing import Any

import pytest
from pydantic import SecretStr, ValidationError

from researchos.core.settings import Settings

VALID_DATABASE_URL = "postgresql+asyncpg://user:hunter2@localhost:5432/db"
VALID_REDIS_URL = "redis://localhost:6379/0"

pytestmark = pytest.mark.unit


def build(**overrides: object) -> Settings:
    values: dict[str, Any] = {
        "database_url": SecretStr(VALID_DATABASE_URL),
        "redis_url": SecretStr(VALID_REDIS_URL),
    }
    values.update(overrides)
    return Settings(_env_file=None, **values)


def test_defaults_are_safe_for_local_development() -> None:
    settings = build()

    assert settings.app_env == "local"
    assert settings.log_level == "INFO"
    assert settings.cors_allowed_origins == []
    assert settings.is_production is False


def test_cors_origins_are_parsed_from_a_comma_separated_string() -> None:
    settings = build(cors_allowed_origins="http://a.test, http://b.test ,")

    assert settings.cors_allowed_origins == ["http://a.test", "http://b.test"]


def test_cors_origins_are_read_from_the_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", VALID_DATABASE_URL)
    monkeypatch.setenv("REDIS_URL", VALID_REDIS_URL)
    monkeypatch.setenv("CORS_ALLOWED_ORIGINS", "http://a.test,http://b.test")

    settings = Settings(_env_file=None)

    assert settings.cors_allowed_origins == ["http://a.test", "http://b.test"]


def test_rejects_wildcard_cors_origin() -> None:
    with pytest.raises(ValidationError, match="wildcard"):
        build(cors_allowed_origins="*")


def test_rejects_database_url_without_the_asyncpg_driver() -> None:
    with pytest.raises(ValidationError, match="postgresql\\+asyncpg"):
        build(database_url=SecretStr("postgresql://user:pw@localhost/db"))


def test_rejects_redis_url_with_unknown_scheme() -> None:
    with pytest.raises(ValidationError, match="redis"):
        build(redis_url=SecretStr("http://localhost:6379"))


def test_requires_database_and_redis_urls(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("REDIS_URL", raising=False)

    with pytest.raises(ValidationError) as error:
        Settings(_env_file=None)

    missing = {str(item["loc"][0]) for item in error.value.errors()}
    assert missing == {"database_url", "redis_url"}


def test_rejects_unknown_log_level() -> None:
    with pytest.raises(ValidationError):
        build(log_level="CHATTY")


def test_connection_secrets_do_not_appear_in_repr() -> None:
    settings = build()

    assert "hunter2" not in repr(settings)
    assert "hunter2" not in str(settings.model_dump())


def test_production_environment_is_detected() -> None:
    assert build(app_env="production").is_production is True
