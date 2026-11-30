from enum import StrEnum
from typing import Literal

from pydantic import BaseModel


class DependencyStatus(StrEnum):
    OK = "ok"
    UNAVAILABLE = "unavailable"


class ReadinessStatus(StrEnum):
    READY = "ready"
    NOT_READY = "not_ready"


class LivenessResponse(BaseModel):
    status: Literal["ok"] = "ok"


class ReadinessChecks(BaseModel):
    database: DependencyStatus
    redis: DependencyStatus


class ReadinessResponse(BaseModel):
    status: ReadinessStatus
    checks: ReadinessChecks
