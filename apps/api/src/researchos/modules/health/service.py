import asyncio
import logging
from collections.abc import Awaitable, Callable
from typing import Protocol

from researchos.modules.health.schemas import (
    DependencyStatus,
    ReadinessChecks,
    ReadinessResponse,
    ReadinessStatus,
)

logger = logging.getLogger(__name__)


class DependencyProbes(Protocol):
    async def ping_database(self) -> None: ...

    async def ping_redis(self) -> None: ...


class HealthService:
    def __init__(self, probes: DependencyProbes, timeout_seconds: float) -> None:
        self._probes = probes
        self._timeout_seconds = timeout_seconds

    async def check_readiness(self) -> ReadinessResponse:
        database, redis = await asyncio.gather(
            self._run_check("database", self._probes.ping_database),
            self._run_check("redis", self._probes.ping_redis),
        )
        all_ok = database is DependencyStatus.OK and redis is DependencyStatus.OK
        return ReadinessResponse(
            status=ReadinessStatus.READY if all_ok else ReadinessStatus.NOT_READY,
            checks=ReadinessChecks(database=database, redis=redis),
        )

    async def _run_check(self, name: str, probe: Callable[[], Awaitable[None]]) -> DependencyStatus:
        try:
            async with asyncio.timeout(self._timeout_seconds):
                await probe()
        except Exception as error:
            logger.warning(
                "readiness.dependency_unavailable",
                extra={"dependency": name, "error_type": type(error).__name__},
            )
            return DependencyStatus.UNAVAILABLE
        return DependencyStatus.OK
