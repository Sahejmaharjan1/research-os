# apps/api

FastAPI modular monolith with Alembic migrations. Celery worker entrypoints are planned and not yet present.

## What exists

- `core/settings.py`: one typed `Settings` (pydantic-settings). Reads environment variables and the repository `.env`. Required: `DATABASE_URL` (must use `postgresql+asyncpg://`) and `REDIS_URL`. Wildcard CORS origins are rejected.
- `core/logging.py`, `core/log_context.py`, `core/middleware.py`: JSON logs on stdout, request id handling, one access log line per request. See [observability](../../docs/architecture/observability.md).
- `core/errors.py`: RFC 9457 problem details (`application/problem+json`) with a stable `code`. Validation errors list locations and messages and never echo input. Unexpected errors return a generic body and are logged with the request id.
- `core/db.py`, `core/redis.py`, `core/resources.py`, `core/dependencies.py`: async SQLAlchemy engine and session factory, Redis client, and request-scoped dependencies. Resources are created and disposed in the application lifespan.
- `modules/health`: `GET /healthz` (liveness) and `GET /readyz` (database and Redis, `503` when degraded).
- `alembic/`: async migration environment. `0001` enables the `vector` extension.
- `scripts/export_openapi.py`: writes the OpenAPI document that feeds `packages/shared-types`.

There are no ORM models yet. `core.db.Base` carries the naming convention Alembic will use when the first table is added.

## Layout

```
src/researchos/
  main.py            create_app() factory and lifespan
  core/              settings, db, redis, errors, logging, middleware, dependencies
  modules/health/    router, schemas, service, repository, dependencies
  scripts/           export_openapi
alembic/             env.py, versions/
tests/{unit,integration,contract}
```

Domain modules (`identity`, `workspaces`, `documents`, and so on) follow the same `router.py`, `schemas.py`, `service.py`, `repository.py`, `models.py` split and interact only through service interfaces.

## Commands

Run from `apps/api`. PostgreSQL and Redis must be running for the integration tests and for `alembic`.

```bash
uv sync
uv run alembic upgrade head
uv run alembic downgrade -1
uv run alembic revision -m "describe change"
uv run uvicorn researchos.main:create_app --factory --reload --port 8000
uv run ruff check . && uv run ruff format --check . && uv run mypy
uv run pytest
uv run python -m researchos.scripts.export_openapi
```

Test markers: `unit` (no services), `integration` (real PostgreSQL and Redis), `contract` (OpenAPI snapshot).

Rules: `.cursor/rules/backend.mdc`, `.cursor/rules/ai-agents.mdc`. Skills: `fastapi-backend`, `security`, `testing`, plus domain skills. Decision record: [ADR-0014](../../docs/decisions/ADR-0014-application-foundation-toolchain.md).
