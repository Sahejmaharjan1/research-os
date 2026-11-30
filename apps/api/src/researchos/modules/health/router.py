from fastapi import APIRouter, Response, status

from researchos.modules.health.dependencies import HealthServiceDep
from researchos.modules.health.schemas import (
    LivenessResponse,
    ReadinessResponse,
    ReadinessStatus,
)

router = APIRouter(tags=["health"])


@router.get("/healthz", response_model=LivenessResponse, summary="Liveness probe")
async def get_liveness() -> LivenessResponse:
    return LivenessResponse()


@router.get(
    "/readyz",
    response_model=ReadinessResponse,
    responses={status.HTTP_503_SERVICE_UNAVAILABLE: {"model": ReadinessResponse}},
    summary="Readiness probe",
)
async def get_readiness(response: Response, service: HealthServiceDep) -> ReadinessResponse:
    report = await service.check_readiness()
    if report.status is not ReadinessStatus.READY:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return report
