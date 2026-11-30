# System Overview

Status: proposed baseline for milestone M1. Diagrams: [diagrams.md](diagrams.md).

## Goals and constraints

- Verifiable research: every cited claim traces to evidence in the user's sources.
- Single-team operability: one backend codebase, one primary datastore.
- Frontend and backend independently deployable and versioned through a contract.
- Providers (LLM, embedding, reranker, object storage) replaceable without touching domain code.
- Safe with hostile content and multi-tenant data.

## Deployable units

| Unit | Tech | Responsibility | Scales on |
|---|---|---|---|
| `web` | Next.js | UI, session handling with the identity provider | Requests |
| `api` | FastAPI | HTTP API, authorization, SSE, synchronous reads and writes | Requests |
| `worker` | Celery, same image as `api` | Ingestion, embedding, research runs, verification | Queue depth |
| PostgreSQL | pgvector | Relational data, full-text, vectors, run events, LangGraph checkpoints | Vertical, then read replicas |
| Redis | Redis | Celery broker, rate limiting, short-lived locks | Vertical |
| Object storage | S3-compatible (GCS in production) | Original files, extracted text, web snapshots | Managed |
| Langfuse, OTel collector | Self-hosted or managed | LLM and system telemetry | Managed |

`api` and `worker` share code and a database but are separate processes with separate scaling and resource limits. Parsing and long agent runs must never compete with request latency.

## Frontend and backend boundary

- The contract is the OpenAPI document produced by FastAPI plus JSON Schemas for run events. Both are published to `packages/shared-types` as generated TypeScript.
- The web app calls only the API. It never reads the database, Redis, or storage with its own credentials, and never calls LLM providers.
- Binary transfer uses signed storage URLs issued by the API (upload and download). The API authorizes issuance; storage enforces expiry and object scope.
- Authentication: the web app holds the user's session with the identity provider and sends a bearer token. The API validates it and is the sole authorization authority. See [auth-and-authorization.md](auth-and-authorization.md).
- Versioning: the API is `/api/v1`. Breaking changes require `/api/v2` or a compatibility period; additive changes do not. Web and API can deploy in either order for additive changes.

## Backend modular monolith

```
apps/api/src/researchos/
  core/        settings, database, errors, logging, telemetry, auth dependencies
  modules/
    health/       liveness and readiness probes (operational, no domain data)
    identity/     users, token validation, membership policy
    workspaces/   workspaces, members, roles
    documents/    documents, versions, storage references, upload flow
    ingestion/    parse, normalize, chunk, embed, index pipeline and job state
    retrieval/    hybrid search, fusion, reranking, context assembly
    llm/          provider port and adapters, role routing, structured output
    agents/       LangGraph graphs, nodes, tools, prompts, budgets
    research/     research sessions, runs, steps, events, SSE
    citations/    claims, evidence, verification
    reports/      report assembly and rendering to structured blocks
    memory/       persistent research memory
    web/          SSRF-hardened fetcher, page extraction, web snapshots
  workers/     Celery app and thin tasks
```

### Dependency rules

- Inside a module: `router -> service -> repository`.
- Between modules: only through the other module's public service interface and schemas.
- `core` never imports `modules`. `llm` imports nothing from the domain.
- `agents` may use `retrieval`, `citations`, `memory`, `web`, `llm`. Only `research` invokes `agents`.
- Celery tasks call services and contain no business logic.
- Boundary enforcement is by review initially, and by an import-linter style check once added (open decision).

### Why a modular monolith

Strong consistency between documents, chunks, evidence, claims and reports matters more than independent scaling of those parts. Distribution would add network failure modes between modules that must be transactionally consistent. Module boundaries keep extraction possible later. Likely first extraction candidate, if ever needed: ingestion workers (already a separate process).

## API architecture

- Resource style, nested under workspace: `/api/v1/workspaces/{workspace_id}/documents|runs|reports|memory|sessions`.
- Asynchronous operations return `202 Accepted` with a resource id. Examples: complete document upload, import URL, create run.
- `Idempotency-Key` supported on run creation and URL import.
- Run progress: `GET /runs/{run_id}/events` is Server-Sent Events backed by the persisted `run_events` table, resumable with `Last-Event-ID`. Cancelling is `POST /runs/{run_id}/cancel`.
- Search endpoint: `POST /workspaces/{id}/search` returns passages with stage scores (for debugging and UI), evidence handles are not created by search.
- Errors: RFC 9457 `application/problem+json` with stable `code`.
- Pagination: cursor-based with server-enforced maximum page size.
- Rate limits: per user and per workspace on uploads, imports, runs and search.
- Request IDs: accepted from a trusted header or generated, propagated to logs, traces and Celery headers.
- Health: `/healthz` liveness and `/readyz` readiness (database and Redis). Both are unauthenticated and return only fixed status values, never connection details. `/readyz` returns 503 with the same body shape when a dependency is unavailable.
- Authorization: every workspace route depends on the workspace access dependency. See [auth-and-authorization.md](auth-and-authorization.md).

### Core endpoint groups (planned)

| Group | Examples |
|---|---|
| Workspaces | create, list, update, members, roles |
| Documents | create upload, complete upload, list, get, delete, reprocess, get text span |
| Web imports | import URL, list fetches |
| Search | hybrid search over workspace |
| Research | create session, create run, get run, stream events, cancel, approve plan or URL |
| Evidence | get evidence with source span |
| Reports | get report blocks, export |
| Memory | list, edit, archive, reject memory items |

## Run lifecycle

1. Client creates a run. API validates membership and budget limits, writes `research_runs` (`queued`) and enqueues a worker task with ids only.
2. Worker loads the run, builds `RunContext` (workspace, user, budgets), and executes the LangGraph graph.
3. Nodes write `run_steps` and `run_events`. The API streams events to any connected client.
4. Verification outputs claims and evidence. The writer produces report blocks referencing verified claims. The memory curator proposes memory items.
5. Run ends `completed`, `partial` (budget or verification limits), `failed` or `cancelled`.

See [multi-agent-workflow.md](multi-agent-workflow.md).

## Cross-cutting concerns

- **Configuration**: typed settings from environment, secrets from Secret Manager in production.
- **Observability**: OpenTelemetry for system traces and metrics, Langfuse for LLM traces. See [observability.md](observability.md).
- **Provider abstraction**: `LLMProvider`, `Embedder`, `Reranker` ports with role-based routing. Vendor SDKs only in adapters.
- **Object storage**: `ObjectStore` port with an S3-compatible adapter (MinIO locally) and a GCS adapter or S3 interoperability in production (open decision).
- **Time and ids**: UTC `timestamptz`; UUIDv7 ids generated in the application; injected clock and id generator for tests.

## Key trade-offs

| Decision | Benefit | Cost |
|---|---|---|
| PostgreSQL for vectors and full-text | One store, transactional consistency, simple ops | Lower vector scale ceiling than specialized stores; filtered HNSW needs care |
| Celery and Redis | Mature, simple retries, ecosystem | Awkward on Cloud Run; see [deployment.md](deployment.md) |
| Persisted events then SSE | Resumable, auditable timeline | Extra writes per run |
| Deterministic graph routing | Testable, budgetable | Less flexible than free-form agent loops |
| System-rendered citations | Fabrication-proof | More structure in prompts, richer UI work |
| Direct-to-storage uploads | Bypasses request size limits | More client and API steps, post-upload validation required |

## Non-goals (initially)

Realtime collaboration, OCR for scanned documents, fine-tuning, a plugin marketplace, mobile apps, cross-workspace search, on-premise installation.
