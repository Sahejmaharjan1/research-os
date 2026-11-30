---
name: fastapi-backend
description: FastAPI, Pydantic, SQLAlchemy, Alembic and Celery conventions for the ResearchOS API. Use when writing routers, services, repositories, schemas, migrations, background tasks, or SSE endpoints.
---

# FastAPI backend

## Purpose and scope

Defines how backend code in `apps/api` is structured so that authorization, typing and testability are consistent. Covers API design, module layering, persistence, migrations, background tasks and streaming. See `docs/architecture/system-overview.md`, `database-design.md`, `auth-and-authorization.md`.

## Engineering guidelines

- Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2.x with typed declarative models and async sessions, Alembic, `mypy --strict`, `ruff`.
- API is versioned under `/api/v1`. Workspace resources are nested: `/api/v1/workspaces/{workspace_id}/documents`, `.../runs`, `.../reports`, `.../memory`.
- Long operations return `202 Accepted` with a resource id (`run_id`, `document_id`). Progress is read from `GET .../runs/{run_id}/events` (SSE) or the resource's status endpoint.
- Errors use RFC 9457 problem details with a stable `code` field. Never return stack traces or provider error text to clients.
- Pagination is cursor-based. Lists have a maximum page size enforced server side.
- State-changing endpoints that start expensive work (`create run`, `import url`) accept an `Idempotency-Key` header.
- Access control: a `get_workspace_access` dependency validates the JWT, loads membership and role for the path `workspace_id`, and returns an `WorkspaceContext`. Services receive the context, not raw ids from the body.
- Settings: one typed `Settings` object (pydantic-settings). No other module reads environment variables.
- Database sessions are request-scoped (API) or task-scoped (worker). Transactions are opened in services, not routers.
- IDs are UUIDv7 (time-ordered) generated in the application.
- Timestamps are `timestamptz` in UTC.

## Recommended implementation patterns

- **Module layout**:
  - `router.py`: HTTP only. Parse, call service, map result to schema.
  - `schemas.py`: Pydantic request and response models. The public contract.
  - `service.py`: business rules, authorization by role, transactions, calls to other modules' services.
  - `repository.py`: SQLAlchemy queries. Every method takes `workspace_id` unless the table is global.
  - `models.py`: ORM models. Private to the module.
- **Role checks** are expressed once as a small policy table (`viewer`, `editor`, `owner` mapped to allowed actions) in `identity`, and services call `require(ctx, Action.UPLOAD_DOCUMENT)`.
- **Celery tasks** are thin: load ids, open a session, call a service method, record outcome. Tasks use `acks_late`, are idempotent by status checks, and set explicit `soft_time_limit`. Retries use exponential backoff only for transient errors (network, rate limit), never for validation failures.
- **Outbox-style enqueue**: write the DB row with status `pending`, commit, then enqueue. A periodic reaper re-enqueues rows stuck in `pending` or `processing` beyond a timeout.
- **SSE**: events are rows in `run_events` with a monotonically increasing sequence per run. The endpoint streams from `Last-Event-ID` and then tails new rows. Disconnects never affect the run.
- **Migrations**: one logical change per revision, reviewed for locks (use `CREATE INDEX CONCURRENTLY` via a non-transactional migration for large tables), always include downgrade unless the change is irreversible and noted.
- **Health**: `/healthz` (process alive), `/readyz` (database and Redis reachable). No auth on these; no data returned.
- **Rate limiting** on expensive endpoints keyed by `(workspace_id, user_id)` using Redis.

## Common mistakes to avoid

- Using `workspace_id` from the request body or query string for authorization.
- Fetching a row by primary key only (`get(document_id)`) and checking workspace afterward. Always query with both.
- Blocking the event loop with sync I/O, PDF parsing or embedding calls in request handlers. Heavy work goes to workers.
- Returning ORM objects from routers.
- Catching broad exceptions and returning success.
- Enqueuing a task before the transaction commits.
- Passing large payloads (document text) through Celery.
- Editing an applied Alembic migration.
- Reading `os.environ` outside settings.
- Using SQLite for tests.

## Testing requirements

- Unit tests for services with fake repositories only when logic is complex; otherwise prefer integration tests with real PostgreSQL and pgvector.
- Authorization matrix test for every workspace endpoint: anonymous, non-member, viewer, editor, owner, member of another workspace.
- Migration test: upgrade from empty to head, and downgrade one step, in CI.
- Task tests: idempotency (run twice), wrong-workspace rejection, transient failure retry.
- OpenAPI snapshot test so contract changes are deliberate.
- SSE test: resume from `Last-Event-ID` returns exactly the missed events.

## Definition of done

- Router, schemas, service, repository separation respected.
- `mypy --strict`, `ruff` clean.
- Authorization matrix test present and passing.
- Migration included, reviewed, and tested up and down.
- OpenAPI regenerated and `packages/shared-types` updated.
- Structured logs and trace spans include `request_id` and `workspace_id`.
- Docs in `docs/architecture` updated for any contract or schema change.
