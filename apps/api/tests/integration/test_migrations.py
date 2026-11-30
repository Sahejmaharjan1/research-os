import asyncio
import uuid
from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import create_async_engine

from tests.conftest import ServiceUrls

pytestmark = pytest.mark.integration

API_ROOT = Path(__file__).resolve().parents[2]
HEAD_REVISION = "0001"


def administrative_url(service_urls: ServiceUrls) -> str:
    return make_url(service_urls.database_url).set(database="postgres").render_as_string(False)


async def run_administrative_statement(service_urls: ServiceUrls, statement: str) -> None:
    engine = create_async_engine(administrative_url(service_urls), isolation_level="AUTOCOMMIT")
    try:
        async with engine.connect() as connection:
            await connection.execute(text(statement))
    finally:
        await engine.dispose()


async def query_scalar(url: str, statement: str) -> object:
    engine = create_async_engine(url)
    try:
        async with engine.connect() as connection:
            return (await connection.execute(text(statement))).scalar()
    finally:
        await engine.dispose()


def alembic_config(database_url: str) -> Config:
    config = Config(str(API_ROOT / "alembic.ini"))
    config.attributes["database_url"] = database_url
    return config


@pytest.fixture
def scratch_database_url(service_urls: ServiceUrls) -> Iterator[str]:
    name = f"researchos_migration_{uuid.uuid4().hex[:12]}"
    asyncio.run(run_administrative_statement(service_urls, f'CREATE DATABASE "{name}"'))
    url = make_url(service_urls.database_url).set(database=name).render_as_string(False)
    try:
        yield url
    finally:
        drop = f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)'
        asyncio.run(run_administrative_statement(service_urls, drop))


def extension_installed(url: str) -> bool:
    count = asyncio.run(
        query_scalar(url, "SELECT count(*) FROM pg_extension WHERE extname = 'vector'")
    )
    return count == 1


def current_revision(url: str) -> object:
    return asyncio.run(query_scalar(url, "SELECT version_num FROM alembic_version"))


def test_upgrade_from_an_empty_database_enables_pgvector(scratch_database_url: str) -> None:
    command.upgrade(alembic_config(scratch_database_url), "head")

    assert current_revision(scratch_database_url) == HEAD_REVISION
    assert extension_installed(scratch_database_url)


def test_pgvector_is_usable_after_upgrade(scratch_database_url: str) -> None:
    command.upgrade(alembic_config(scratch_database_url), "head")

    distance = asyncio.run(
        query_scalar(scratch_database_url, "SELECT '[1,2,3]'::vector <-> '[1,2,4]'::vector")
    )

    assert distance == 1.0


def test_downgrade_one_step_removes_pgvector(scratch_database_url: str) -> None:
    config = alembic_config(scratch_database_url)
    command.upgrade(config, "head")

    command.downgrade(config, "-1")

    assert not extension_installed(scratch_database_url)


def test_upgrade_is_repeatable_after_a_downgrade(scratch_database_url: str) -> None:
    config = alembic_config(scratch_database_url)
    command.upgrade(config, "head")
    command.downgrade(config, "base")

    command.upgrade(config, "head")

    assert current_revision(scratch_database_url) == HEAD_REVISION
    assert extension_installed(scratch_database_url)


def test_upgrade_twice_is_a_no_op(scratch_database_url: str) -> None:
    config = alembic_config(scratch_database_url)
    command.upgrade(config, "head")

    command.upgrade(config, "head")

    assert current_revision(scratch_database_url) == HEAD_REVISION
