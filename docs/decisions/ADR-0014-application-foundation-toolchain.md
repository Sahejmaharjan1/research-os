# ADR-0014: Application foundation toolchain and dependencies

- Status: Accepted
- Date: 2026-11-30
- Deciders: project owner
- Related: [ADR-0002](ADR-0002-monorepo-independent-deployables.md), [ADR-0010](ADR-0010-openapi-contract-generated-types.md), [roadmap open decisions 8 and 9](../development/roadmap.md), [system-overview](../architecture/system-overview.md)

## Context

The first application code (roadmap M1) needs a Python toolchain, a Node toolchain, a contract generator and a minimal runtime dependency set. AGENTS.md requires that dependencies with runtime footprint be justified and recorded.

## Decision

Toolchains:

- Python 3.12 managed with `uv`. `apps/api/uv.lock` is committed. Lint and format with `ruff`, types with `mypy --strict`, tests with `pytest` and `pytest-asyncio`.
- Node 20.19 or newer with a `pnpm` workspace at the repository root covering `apps/web` and `packages/shared-types`. `pnpm-lock.yaml` is committed.

Backend runtime dependencies, each with one reason:

| Dependency | Reason |
|---|---|
| `fastapi`, `uvicorn` | HTTP framework and ASGI server (system overview). |
| `pydantic-settings` | The single typed `Settings` object. |
| `sqlalchemy[asyncio]`, `asyncpg` | Async PostgreSQL access (fastapi-backend skill). |
| `alembic` | Migrations. |
| `redis` | Redis client for readiness now, rate limiting and Celery broker later. |

Structured logging uses the standard library with a small JSON formatter instead of `structlog`. Celery is not added until the first task exists.

Frontend runtime dependencies:

| Dependency | Reason |
|---|---|
| `next`, `react`, `react-dom` | App Router frontend. |
| `openapi-fetch` | Typed fetch client driven by the generated `paths` type, so no response shape is written by hand. |
| `radix-ui`, `class-variance-authority`, `cn`, `lucide-react`, `tw-animate-css`, `shadcn` | Runtime requirements of the shadcn/ui components copied into `components/ui` (radix preset). `cn` is the class merging helper published by the shadcn-ui organization and used by the current shadcn generator. |

Contract generation: `openapi-typescript` (dev dependency of `packages/shared-types`) turns `packages/shared-types/openapi.json` into `src/api.ts`. The OpenAPI document is exported from the FastAPI application by `researchos.scripts.export_openapi`. A backend contract test fails if the committed document differs from the application, and `pnpm contract:check` fails if regenerated types differ from the committed ones.

Backend layout decision: operational endpoints live in `modules/health` with the same `router`, `schemas`, `service`, `repository` split as domain modules. `core` stays free of module imports.

Local stack: Docker Compose in `infrastructure/compose` runs PostgreSQL with pgvector, Redis, a one-shot migration job, the API and the web app. Host ports bind to `127.0.0.1` and the default PostgreSQL host port is 5433 to avoid clashing with a local PostgreSQL.

## Consequences

- One command per ecosystem installs and tests reproducibly from lockfiles.
- The frontend cannot drift from the API contract without a failing check.
- `shadcn` brings several small UI dependencies; they are owned code plus well-known libraries.
- Two lockfiles to maintain.
- The import-boundary enforcement tool (open decision 7) remains undecided; boundaries are enforced by review.

## Alternatives considered

- `poetry` or `pip-tools`: slower, and `uv` is already the proposed tool in the roadmap.
- `structlog`: nicer ergonomics but an extra dependency for what a 60-line formatter provides.
- Hand-written frontend types or a code-generating client: violates ADR-0010 or adds a heavier dependency than `openapi-fetch`.
- `clsx` plus `tailwind-merge`: equivalent; `cn` is what the shadcn generator now emits, and keeping generator defaults eases future component updates.

## Validation

CI (planned in M1) runs lint, type checks, tests, the contract drift check and builds both images. Revisit the structured logging decision when OpenTelemetry log correlation is added.
