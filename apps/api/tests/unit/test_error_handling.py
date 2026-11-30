import logging
from collections.abc import AsyncIterator

import httpx
import pytest
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from researchos.core.errors import AppError, register_exception_handlers
from researchos.core.middleware import RequestContextMiddleware

pytestmark = pytest.mark.unit

INTERNAL_SECRET = "postgres://admin:s3cret@db.internal/prod"
PROBLEM_MEDIA_TYPE = "application/problem+json"


class QuotaExceededError(AppError):
    status_code = 429
    code = "quota_exceeded"


class CreateNote(BaseModel):
    title: str = Field(min_length=3)
    pages: int = Field(ge=1)


def build_app() -> FastAPI:
    app = FastAPI()
    app.add_middleware(RequestContextMiddleware)
    register_exception_handlers(app)

    @app.get("/quota")
    async def quota() -> None:
        raise QuotaExceededError("Daily quota reached.")

    @app.get("/teapot")
    async def teapot() -> None:
        raise HTTPException(status_code=418, detail="short and stout")

    @app.get("/forbidden")
    async def forbidden() -> None:
        raise HTTPException(status_code=403)

    @app.get("/explode")
    async def explode() -> None:
        raise RuntimeError(INTERNAL_SECRET)

    @app.post("/notes")
    async def create_note(note: CreateNote) -> CreateNote:
        return note

    return app


@pytest.fixture
async def http() -> AsyncIterator[httpx.AsyncClient]:
    transport = httpx.ASGITransport(app=build_app(), raise_app_exceptions=False)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        yield client


async def test_application_errors_become_problem_details(http: httpx.AsyncClient) -> None:
    response = await http.get("/quota")

    assert response.status_code == 429
    assert response.headers["content-type"] == PROBLEM_MEDIA_TYPE
    body = response.json()
    assert body["code"] == "quota_exceeded"
    assert body["type"] == "urn:researchos:problem:quota_exceeded"
    assert body["title"] == "Too Many Requests"
    assert body["status"] == 429
    assert body["detail"] == "Daily quota reached."
    assert body["instance"] == "/quota"


async def test_problem_details_include_the_request_id_from_the_header(
    http: httpx.AsyncClient,
) -> None:
    response = await http.get("/quota", headers={"X-Request-ID": "trace-abcdef123"})

    assert response.json()["request_id"] == "trace-abcdef123"
    assert response.headers["x-request-id"] == "trace-abcdef123"


async def test_unknown_routes_return_a_stable_not_found_code(http: httpx.AsyncClient) -> None:
    response = await http.get("/missing")

    assert response.status_code == 404
    assert response.headers["content-type"] == PROBLEM_MEDIA_TYPE
    assert response.json()["code"] == "not_found"


async def test_wrong_method_returns_method_not_allowed_and_keeps_allow_header(
    http: httpx.AsyncClient,
) -> None:
    response = await http.post("/quota")

    assert response.status_code == 405
    assert response.json()["code"] == "method_not_allowed"
    assert "GET" in response.headers["allow"]


async def test_http_exceptions_without_detail_do_not_invent_one(http: httpx.AsyncClient) -> None:
    response = await http.get("/forbidden")

    assert response.status_code == 403
    assert response.json()["code"] == "forbidden"


async def test_unmapped_http_statuses_use_the_generic_code(http: httpx.AsyncClient) -> None:
    response = await http.get("/teapot")

    assert response.status_code == 418
    assert response.json()["code"] == "http_error"
    assert response.json()["detail"] == "short and stout"


async def test_validation_errors_list_fields_without_echoing_input(
    http: httpx.AsyncClient,
) -> None:
    response = await http.post("/notes", json={"title": "ab", "pages": "private-text-value"})

    assert response.status_code == 422
    body = response.json()
    assert body["code"] == "validation_error"
    locations = {tuple(error["location"]) for error in body["errors"]}
    assert locations == {("body", "title"), ("body", "pages")}
    assert "private-text-value" not in response.text


async def test_unexpected_errors_hide_internals_from_the_client(
    http: httpx.AsyncClient,
) -> None:
    response = await http.get("/explode", headers={"X-Request-ID": "trace-abcdef123"})

    assert response.status_code == 500
    assert response.headers["content-type"] == PROBLEM_MEDIA_TYPE
    body = response.json()
    assert body["code"] == "internal_error"
    assert body["detail"] == "An unexpected error occurred."
    assert body["request_id"] == "trace-abcdef123"
    assert INTERNAL_SECRET not in response.text
    assert "RuntimeError" not in response.text
    assert "Traceback" not in response.text


async def test_unexpected_errors_are_logged_with_the_request_id(
    http: httpx.AsyncClient, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.ERROR):
        await http.get("/explode", headers={"X-Request-ID": "trace-abcdef123"})

    records = [r for r in caplog.records if r.message == "request.unhandled_exception"]
    assert len(records) == 1
    assert records[0].__dict__["request_id"] == "trace-abcdef123"
    assert records[0].exc_info is not None


async def test_every_response_carries_a_request_id_header(http: httpx.AsyncClient) -> None:
    response = await http.get("/quota")

    assert len(response.headers["x-request-id"]) == 32


async def test_completed_requests_are_logged_without_query_strings(
    http: httpx.AsyncClient, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.INFO, logger="researchos.access"):
        await http.get("/quota?token=do-not-log-me")

    records = [r for r in caplog.records if r.name == "researchos.access"]
    assert len(records) == 1
    assert records[0].message == "request.completed"
    assert records[0].__dict__["path"] == "/quota"
    assert records[0].__dict__["status_code"] == 429
    assert "do-not-log-me" not in str(records[0].__dict__)
