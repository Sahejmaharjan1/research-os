from typing import Annotated

from fastapi import Depends

from researchos.core.dependencies import RedisDep, SessionDep, SettingsDep
from researchos.modules.health.repository import HealthRepository
from researchos.modules.health.service import HealthService


def get_health_service(
    session: SessionDep, redis: RedisDep, settings: SettingsDep
) -> HealthService:
    return HealthService(
        probes=HealthRepository(session, redis),
        timeout_seconds=settings.readiness_timeout_seconds,
    )


HealthServiceDep = Annotated[HealthService, Depends(get_health_service)]
