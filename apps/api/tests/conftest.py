from collections.abc import AsyncIterator, Callable
from contextlib import AbstractAsyncContextManager, asynccontextmanager
from typing import Any

import httpx
import pytest
from fastapi import FastAPI
from pydantic import AliasChoices, Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

from researchos.core.settings import Settings
from researchos.main import create_app

UNREACHABLE_POSTGRES_URL = "postgresql+asyncpg://nobody:nobody@127.0.0.1:1/nothing"
UNREACHABLE_REDIS_URL = "redis://127.0.0.1:1/0"


class ServiceUrls(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=("../../.env",), env_file_encoding="utf-8", extra="ignore"
    )

    database_url: str = Field(
        default="postgresql+asyncpg://researchos:researchos@localhost:5433/researchos",
        validation_alias=AliasChoices("TEST_DATABASE_URL", "DATABASE_URL"),
    )
    redis_url: str = Field(
        default="redis://localhost:6379/0",
        validation_alias=AliasChoices("TEST_REDIS_URL", "REDIS_URL"),
    )


SettingsFactory = Callable[..., Settings]


@pytest.fixture(scope="session")
def service_urls() -> ServiceUrls:
    return ServiceUrls()


@pytest.fixture
def make_settings(service_urls: ServiceUrls) -> SettingsFactory:
    def factory(**overrides: object) -> Settings:
        values: dict[str, Any] = {
            "app_env": "test",
            "log_level": "WARNING",
            "database_url": SecretStr(service_urls.database_url),
            "redis_url": SecretStr(service_urls.redis_url),
            "cors_allowed_origins": ["http://localhost:3000"],
            "readiness_timeout_seconds": 2.0,
        }
        values.update(overrides)
        return Settings(_env_file=None, **values)

    return factory


ClientFactory = Callable[..., AbstractAsyncContextManager[httpx.AsyncClient]]


@asynccontextmanager
async def running_client(app: FastAPI) -> AsyncIterator[httpx.AsyncClient]:
    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app=app, raise_app_exceptions=False)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as http:
            yield http


@pytest.fixture
async def client(make_settings: SettingsFactory) -> AsyncIterator[httpx.AsyncClient]:
    async with running_client(create_app(make_settings())) as http:
        yield http


@pytest.fixture
def client_factory(make_settings: SettingsFactory) -> ClientFactory:
    def factory(**overrides: object) -> AbstractAsyncContextManager[httpx.AsyncClient]:
        return running_client(create_app(make_settings(**overrides)))

    return factory
