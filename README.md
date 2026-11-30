# ResearchOS

An AI-powered research intelligence platform. Upload documents or import web pages into a workspace, ask complex research questions, and get reports where every claim is verified against original evidence.

> **Status: application foundation.** The repository contains architecture, engineering rules, specialist skills, a roadmap, and a runnable foundation: FastAPI skeleton, Next.js shell, generated contract types and a local Docker Compose stack. No domain feature (workspaces, documents, retrieval, citations, agents) exists yet. See [`docs/development/roadmap.md`](docs/development/roadmap.md).

## What makes it different from a chatbot

- **Evidence, not eloquence.** Citations are rendered by the system from stored evidence (chunk plus exact quote span). Models never write citations.
- **Provenance end to end.** Document version, chunk, evidence, claim and report sentence stay linked.
- **Multi-agent workflow with explicit state.** Planner, retriever, web researcher, extractor, synthesizer, verifier, writer and memory curator, orchestrated by LangGraph with budgets.
- **Hybrid RAG.** pgvector dense search plus PostgreSQL full-text, fused with RRF and reranked.
- **Workspace-level authorization** on every data path, and external content treated as untrusted.
- **Persistent research memory** that only stores verified findings with provenance.

## Planned capabilities

Upload PDF, DOCX, TXT and Markdown. Import web pages. Create workspaces. Ask research questions. Run multi-agent research. Hybrid search. Claim verification. Cited reports. Persistent memory.

## Stack

| Area | Technology |
|---|---|
| Frontend | Next.js, TypeScript, Tailwind CSS, shadcn/ui |
| Backend | Python, FastAPI, Pydantic, SQLAlchemy, Alembic |
| AI | LangGraph, OpenAI, Anthropic, Google Gemini behind a provider abstraction, hybrid retrieval, reranking |
| Data | PostgreSQL with pgvector, Redis, Celery, S3-compatible object storage |
| Observability | Langfuse, OpenTelemetry |
| Deployment | Google Cloud Run, Cloud Storage, Cloud SQL |

## Repository layout

```
apps/web                 Next.js frontend
apps/api                 FastAPI modular monolith, Alembic migrations (Celery worker entrypoints planned)
packages/shared-types    OpenAPI document and TypeScript types generated from it
infrastructure           Docker Compose, Dockerfiles; cloud deployment definitions planned
package.json             pnpm workspace scripts (web and contract tasks)
docs/architecture        System design (source of truth)
docs/decisions           Architecture Decision Records
docs/development         Testing strategy, roadmap, Cursor and skills guide
evaluation               Datasets and experiments
.cursor/rules            Cursor rules (.mdc)
.agents/skills           Specialist skills for coding agents
AGENTS.md                Root instructions for coding agents
```

## Documentation index

Architecture:

- [System overview](docs/architecture/system-overview.md): boundaries, modules, API architecture
- [Diagrams](docs/architecture/diagrams.md): Mermaid diagrams
- [Database design](docs/architecture/database-design.md)
- [Multi-agent workflow](docs/architecture/multi-agent-workflow.md) and shared state
- [Document ingestion](docs/architecture/ingestion.md)
- [RAG pipeline](docs/architecture/rag-pipeline.md): hybrid retrieval
- [Evidence and citations](docs/architecture/evidence-and-citations.md)
- [Persistent memory](docs/architecture/memory.md)
- [External web research](docs/architecture/web-research.md)
- [Authentication and authorization](docs/architecture/auth-and-authorization.md)
- [Observability](docs/architecture/observability.md)
- [Deployment](docs/architecture/deployment.md)
- [Security and threat model](docs/architecture/security-and-threat-model.md)

Development:

- [Testing strategy](docs/development/testing-strategy.md)
- [Implementation roadmap](docs/development/roadmap.md)
- [Cursor rules and skills guide](docs/development/cursor-and-skills.md)
- [Architecture Decision Records](docs/decisions/README.md)

## Working with AI coding agents

Read [`AGENTS.md`](AGENTS.md). Cursor rules in `.cursor/rules` are applied automatically; specialist skills in `.agents/skills` are read on demand as described in [`docs/development/cursor-and-skills.md`](docs/development/cursor-and-skills.md).

## Getting started

### Prerequisites

| Tool | Version | Used for |
|---|---|---|
| Docker with Compose v2 | recent | PostgreSQL with pgvector, Redis, and the full stack |
| [uv](https://docs.astral.sh/uv/) | 0.9 or newer | Python 3.12 and backend dependencies |
| Node.js | 20.19 or newer | Frontend |
| [pnpm](https://pnpm.io/) | 10.28 (`corepack enable` honours the pinned version) | Frontend and workspace dependencies |

### 1. Configure the environment

```bash
cp .env.example .env
```

`.env` is git-ignored. The defaults in `.env.example` are for local development only: the database password `researchos` must be replaced for any shared or deployed environment, and must stay URL-safe because it is embedded in connection strings. The compose file refuses to start if `POSTGRES_USER`, `POSTGRES_PASSWORD` or `POSTGRES_DB` is unset.

All services bind to `127.0.0.1`. PostgreSQL is published on host port **5433** (not 5432) so it does not collide with a local PostgreSQL. Change `POSTGRES_PORT` and the port inside `DATABASE_URL` together if 5433 is taken.

### 2a. Run everything in containers

```bash
docker compose --env-file .env -f infrastructure/compose/docker-compose.yml up -d --build --wait
```

This builds the API and web images, starts PostgreSQL (pgvector) and Redis, runs `alembic upgrade head` in a one-shot `migrate` service, then starts the API and web app once their dependencies are healthy.

| Service | URL |
|---|---|
| Web | http://localhost:3000 |
| API | http://localhost:8000 (`/healthz`, `/readyz`, and `/docs` outside production) |
| PostgreSQL | `localhost:5433` |
| Redis | `localhost:6379` |

Useful commands:

```bash
docker compose --env-file .env -f infrastructure/compose/docker-compose.yml ps
docker compose --env-file .env -f infrastructure/compose/docker-compose.yml logs -f api
docker compose --env-file .env -f infrastructure/compose/docker-compose.yml down
docker compose --env-file .env -f infrastructure/compose/docker-compose.yml down -v
```

`down` keeps the database and Redis volumes. `down -v` deletes them.

`NEXT_PUBLIC_API_BASE_URL` is compiled into the web image at build time (the browser-facing API URL). Rebuild after changing it. Inside Compose, the web server reaches the API through `API_INTERNAL_BASE_URL=http://api:8000`, which is set by the compose file.

### 2b. Run the apps on the host (hot reload)

Start only the data services:

```bash
docker compose --env-file .env -f infrastructure/compose/docker-compose.yml up -d --wait postgres redis
```

API (terminal 1):

```bash
cd apps/api
uv sync
uv run alembic upgrade head
uv run uvicorn researchos.main:create_app --factory --reload --port 8000
```

Web (terminal 2):

```bash
pnpm install
pnpm web:dev
```

The API reads the repository `.env` automatically when started from `apps/api`. The web app does not read the repository `.env`: on the host it defaults to `http://localhost:8000` for the API. To point it elsewhere, set `NEXT_PUBLIC_API_BASE_URL` (and `API_INTERNAL_BASE_URL` for server-side requests) in your shell or in `apps/web/.env.local`. Open http://localhost:3000.

### Verify

```bash
curl -i localhost:8000/healthz
curl -i localhost:8000/readyz
```

`/readyz` returns `200` with `{"status":"ready","checks":{"database":"ok","redis":"ok"}}` when both dependencies respond and `503` with the same shape when one does not. The web overview page shows the same information in its System status panel.

## Checks and tests

Backend (from `apps/api`, with PostgreSQL and Redis running as in 2b):

```bash
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv run pytest
uv run pytest -m "not integration"
```

Integration tests use the real PostgreSQL and Redis from `.env` (`DATABASE_URL`, `REDIS_URL`), or `TEST_DATABASE_URL` and `TEST_REDIS_URL` when set. Migration tests create and drop a scratch database on the same server, so the configured role needs `CREATEDB`. They fail, they do not skip, when a service is unreachable.

Frontend (from the repository root):

```bash
pnpm web:lint
pnpm web:typecheck
pnpm web:test
pnpm web:build
```

API contract and generated types:

```bash
pnpm contract:generate
pnpm contract:check
```

`contract:generate` exports the OpenAPI document from the FastAPI app to `packages/shared-types/openapi.json` and regenerates `packages/shared-types/src/api.ts`. `contract:check` regenerates and fails if either differs from what is committed. Run `contract:generate` after any change to API schemas or routes, and commit the output.

Compose validation:

```bash
docker compose --env-file .env -f infrastructure/compose/docker-compose.yml config -q
```

## Troubleshooting

- `port is already allocated`: another process owns the host port. Change `POSTGRES_PORT`, `REDIS_PORT`, `API_PORT` or `WEB_PORT` in `.env`.
- Web shows "Cannot reach the API": the API is not running or `API_INTERNAL_BASE_URL` (container) or `NEXT_PUBLIC_API_BASE_URL` (host, set in your shell or `apps/web/.env.local`) is wrong.
- Web shows "Degraded": the API is up but PostgreSQL or Redis is not. Check `docker compose ... ps`.
- Integration tests fail to connect: start PostgreSQL and Redis (step 2b) and confirm the ports in `.env`.

## Contributing

See [`CONTRIBUTING.md`](CONTRIBUTING.md).
