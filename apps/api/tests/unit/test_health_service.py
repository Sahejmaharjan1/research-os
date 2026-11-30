import asyncio
import logging

import pytest

from researchos.modules.health.schemas import DependencyStatus, ReadinessStatus
from researchos.modules.health.service import HealthService

pytestmark = pytest.mark.unit

SECRET_IN_ERROR = "postgres://admin:s3cret@db.internal"


class ScriptedProbes:
    def __init__(
        self,
        database_error: Exception | None = None,
        redis_error: Exception | None = None,
        redis_hangs: bool = False,
    ) -> None:
        self._database_error = database_error
        self._redis_error = redis_error
        self._redis_hangs = redis_hangs

    async def ping_database(self) -> None:
        if self._database_error is not None:
            raise self._database_error

    async def ping_redis(self) -> None:
        if self._redis_hangs:
            await asyncio.Event().wait()
        if self._redis_error is not None:
            raise self._redis_error


async def test_reports_ready_when_every_dependency_responds() -> None:
    report = await HealthService(ScriptedProbes(), timeout_seconds=1).check_readiness()

    assert report.status is ReadinessStatus.READY
    assert report.checks.database is DependencyStatus.OK
    assert report.checks.redis is DependencyStatus.OK


async def test_reports_not_ready_when_the_database_fails() -> None:
    probes = ScriptedProbes(database_error=ConnectionRefusedError(SECRET_IN_ERROR))

    report = await HealthService(probes, timeout_seconds=1).check_readiness()

    assert report.status is ReadinessStatus.NOT_READY
    assert report.checks.database is DependencyStatus.UNAVAILABLE
    assert report.checks.redis is DependencyStatus.OK


async def test_reports_not_ready_when_redis_fails() -> None:
    probes = ScriptedProbes(redis_error=ConnectionError("down"))

    report = await HealthService(probes, timeout_seconds=1).check_readiness()

    assert report.status is ReadinessStatus.NOT_READY
    assert report.checks.database is DependencyStatus.OK
    assert report.checks.redis is DependencyStatus.UNAVAILABLE


async def test_treats_a_dependency_that_exceeds_the_timeout_as_unavailable() -> None:
    service = HealthService(ScriptedProbes(redis_hangs=True), timeout_seconds=0.05)

    report = await service.check_readiness()

    assert report.status is ReadinessStatus.NOT_READY
    assert report.checks.redis is DependencyStatus.UNAVAILABLE
    assert report.checks.database is DependencyStatus.OK


async def test_reports_every_failing_dependency() -> None:
    probes = ScriptedProbes(database_error=OSError("x"), redis_error=OSError("y"))

    report = await HealthService(probes, timeout_seconds=1).check_readiness()

    assert report.checks.database is DependencyStatus.UNAVAILABLE
    assert report.checks.redis is DependencyStatus.UNAVAILABLE


async def test_failure_logs_carry_the_error_class_but_never_its_message(
    caplog: pytest.LogCaptureFixture,
) -> None:
    probes = ScriptedProbes(database_error=ConnectionRefusedError(SECRET_IN_ERROR))

    with caplog.at_level(logging.WARNING):
        await HealthService(probes, timeout_seconds=1).check_readiness()

    records = [r for r in caplog.records if r.message == "readiness.dependency_unavailable"]
    assert len(records) == 1
    assert records[0].__dict__["dependency"] == "database"
    assert records[0].__dict__["error_type"] == "ConnectionRefusedError"
    assert SECRET_IN_ERROR not in caplog.text
