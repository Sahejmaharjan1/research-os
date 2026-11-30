import httpx
import pytest

from tests.conftest import UNREACHABLE_POSTGRES_URL, UNREACHABLE_REDIS_URL, ClientFactory

pytestmark = pytest.mark.integration


async def test_liveness_responds_without_touching_dependencies(
    client_factory: ClientFactory,
) -> None:
    async with client_factory(
        database_url=UNREACHABLE_POSTGRES_URL, redis_url=UNREACHABLE_REDIS_URL
    ) as http:
        response = await http.get("/healthz")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


async def test_readiness_is_ready_when_postgres_and_redis_respond(
    client: httpx.AsyncClient,
) -> None:
    response = await client.get("/readyz")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ready",
        "checks": {"database": "ok", "redis": "ok"},
    }


async def test_readiness_returns_503_when_redis_is_unreachable(
    client_factory: ClientFactory,
) -> None:
    async with client_factory(redis_url=UNREACHABLE_REDIS_URL) as http:
        response = await http.get("/readyz")

    assert response.status_code == 503
    assert response.json() == {
        "status": "not_ready",
        "checks": {"database": "ok", "redis": "unavailable"},
    }


async def test_readiness_returns_503_when_postgres_is_unreachable(
    client_factory: ClientFactory,
) -> None:
    async with client_factory(database_url=UNREACHABLE_POSTGRES_URL) as http:
        response = await http.get("/readyz")

    assert response.status_code == 503
    assert response.json() == {
        "status": "not_ready",
        "checks": {"database": "unavailable", "redis": "ok"},
    }


async def test_readiness_does_not_leak_connection_details(
    client_factory: ClientFactory,
) -> None:
    async with client_factory(
        database_url=UNREACHABLE_POSTGRES_URL, redis_url=UNREACHABLE_REDIS_URL
    ) as http:
        response = await http.get("/readyz")

    assert "nobody" not in response.text
    assert "127.0.0.1" not in response.text


async def test_incoming_request_id_is_echoed(client: httpx.AsyncClient) -> None:
    response = await client.get("/healthz", headers={"X-Request-ID": "caller-supplied-id-1"})

    assert response.headers["x-request-id"] == "caller-supplied-id-1"


async def test_unsafe_request_id_is_replaced(client: httpx.AsyncClient) -> None:
    response = await client.get("/healthz", headers={"X-Request-ID": "bad id with spaces"})

    assert response.headers["x-request-id"] != "bad id with spaces"
    assert len(response.headers["x-request-id"]) == 32


async def test_unknown_route_returns_problem_details(client: httpx.AsyncClient) -> None:
    response = await client.get("/api/v1/unknown")

    assert response.status_code == 404
    assert response.headers["content-type"] == "application/problem+json"
    assert response.json()["code"] == "not_found"


async def test_cors_allows_the_configured_web_origin(client: httpx.AsyncClient) -> None:
    response = await client.get("/healthz", headers={"Origin": "http://localhost:3000"})

    assert response.headers["access-control-allow-origin"] == "http://localhost:3000"
    assert "access-control-allow-credentials" not in response.headers


async def test_cors_does_not_allow_other_origins(client: httpx.AsyncClient) -> None:
    response = await client.get("/healthz", headers={"Origin": "https://evil.example"})

    assert "access-control-allow-origin" not in response.headers


async def test_cors_preflight_for_a_foreign_origin_is_rejected(client: httpx.AsyncClient) -> None:
    response = await client.options(
        "/readyz",
        headers={
            "Origin": "https://evil.example",
            "Access-Control-Request-Method": "GET",
        },
    )

    assert response.status_code == 400
    assert "access-control-allow-origin" not in response.headers


async def test_docs_are_hidden_in_production(client_factory: ClientFactory) -> None:
    async with client_factory(app_env="production") as http:
        response = await http.get("/docs")

    assert response.status_code == 404
