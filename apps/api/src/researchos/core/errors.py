import logging
from http import HTTPStatus
from typing import Any, cast

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from starlette.exceptions import HTTPException as StarletteHTTPException

PROBLEM_MEDIA_TYPE = "application/problem+json"
REQUEST_ID_HEADER = "X-Request-ID"
PROBLEM_TYPE_PREFIX = "urn:researchos:problem:"

STATUS_CODES: dict[int, str] = {
    400: "bad_request",
    401: "unauthenticated",
    403: "forbidden",
    404: "not_found",
    405: "method_not_allowed",
    409: "conflict",
    413: "payload_too_large",
    415: "unsupported_media_type",
    422: "validation_error",
    429: "rate_limited",
    503: "service_unavailable",
}
INTERNAL_ERROR_CODE = "internal_error"
INTERNAL_ERROR_DETAIL = "An unexpected error occurred."

logger = logging.getLogger(__name__)


class ProblemFieldError(BaseModel):
    location: list[str | int]
    message: str
    type: str


class ProblemDetails(BaseModel):
    type: str
    title: str
    status: int
    code: str
    detail: str | None = None
    instance: str | None = None
    request_id: str | None = None
    errors: list[ProblemFieldError] | None = None


class AppError(Exception):
    status_code: int = 500
    code: str = INTERNAL_ERROR_CODE

    def __init__(self, detail: str | None = None) -> None:
        super().__init__(detail)
        self.detail = detail


def request_id_of(request: Request) -> str | None:
    value = getattr(request.state, "request_id", None)
    return value if isinstance(value, str) else None


def build_problem_response(
    request: Request,
    status_code: int,
    code: str,
    detail: str | None = None,
    errors: list[ProblemFieldError] | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    request_id = request_id_of(request)
    problem = ProblemDetails(
        type=f"{PROBLEM_TYPE_PREFIX}{code}",
        title=HTTPStatus(status_code).phrase,
        status=status_code,
        code=code,
        detail=detail,
        instance=request.url.path,
        request_id=request_id,
        errors=errors,
    )
    response_headers = dict(headers or {})
    if request_id is not None:
        response_headers[REQUEST_ID_HEADER] = request_id
    return JSONResponse(
        status_code=status_code,
        content=problem.model_dump(exclude_none=True),
        media_type=PROBLEM_MEDIA_TYPE,
        headers=response_headers,
    )


async def handle_app_error(request: Request, exc: Exception) -> JSONResponse:
    error = cast(AppError, exc)
    return build_problem_response(request, error.status_code, error.code, error.detail)


async def handle_http_exception(request: Request, exc: Exception) -> JSONResponse:
    http_error = cast(StarletteHTTPException, exc)
    code = STATUS_CODES.get(http_error.status_code, "http_error")
    detail = http_error.detail if isinstance(http_error.detail, str) else None
    return build_problem_response(
        request, http_error.status_code, code, detail, headers=dict(http_error.headers or {})
    )


async def handle_validation_error(request: Request, exc: Exception) -> JSONResponse:
    validation_error = cast(RequestValidationError, exc)
    errors = [
        ProblemFieldError(
            location=list(error["loc"]),
            message=str(error["msg"]),
            type=str(error["type"]),
        )
        for error in validation_error.errors()
    ]
    return build_problem_response(
        request,
        422,
        STATUS_CODES[422],
        "The request did not pass validation.",
        errors=errors,
    )


async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
    logger.error(
        "request.unhandled_exception",
        exc_info=exc,
        extra={
            "request_id": request_id_of(request),
            "method": request.method,
            "path": request.url.path,
        },
    )
    return build_problem_response(request, 500, INTERNAL_ERROR_CODE, INTERNAL_ERROR_DETAIL)


def register_exception_handlers(app: FastAPI) -> None:
    handlers: dict[Any, Any] = {
        AppError: handle_app_error,
        StarletteHTTPException: handle_http_exception,
        RequestValidationError: handle_validation_error,
        Exception: handle_unexpected_error,
    }
    for exception_class, handler in handlers.items():
        app.add_exception_handler(exception_class, handler)
