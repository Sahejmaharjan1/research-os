---
name: architecture
description: ResearchOS system architecture, module boundaries, dependency rules and ADR practice. Use when adding or changing a module, crossing a boundary, making a cross-cutting design choice, or writing an ADR.
---

# Architecture

## Purpose and scope

Keeps ResearchOS a coherent modular monolith with an independently deployable frontend. Covers module layout, dependency direction, frontend/backend contract, deployables, and how architectural decisions are recorded. Source documents: `docs/architecture/system-overview.md`, `diagrams.md`, `docs/decisions/`.

## Engineering guidelines

- Deployables: `web` (Next.js), `api` (FastAPI), `worker` (Celery, same codebase and image as `api` with a different entrypoint). Frontend and backend share only the OpenAPI contract and generated types.
- Backend modules live under `apps/api/src/researchos/modules/`: `identity`, `workspaces`, `documents`, `ingestion`, `retrieval`, `llm`, `agents`, `research` (runs and events), `citations`, `reports`, `memory`, `web`. Cross-cutting code lives in `core/` (settings, db, errors, logging, telemetry, auth dependencies).
- Dependency direction: `router -> service -> repository` inside a module. Between modules, only `service -> other module's public service interface`. `agents` may depend on `retrieval`, `citations`, `memory`, `web` and `llm` services. Nothing depends on `agents` except `research`.
- `llm` is a leaf: it depends on nothing in the domain. `core` never imports from `modules`.
- The workspace is the tenancy boundary. A new table gets `workspace_id` or is declared global in `docs/architecture/database-design.md`.
- Anything user-visible about a run is persisted as run events first, then streamed. The stream is a view of persisted state.
- Prefer boring technology: PostgreSQL for relational, vector and full-text; Redis only as broker and rate-limit store; object storage for original files and extracted text.

## Recommended implementation patterns

- **Public surface per module**: `service.py` interface plus `schemas.py`. Everything else is private. Enforce with an import-boundary lint rule (decision pending in the roadmap; until then, enforce in review).
- **Ports and adapters only where there are two real implementations**: `LLMProvider`, `ObjectStore` (S3-compatible and local), `Embedder`, `Reranker`, `Fetcher`. Do not create ports for things with one implementation.
- **Contract first for cross-app change**: change Pydantic schemas, regenerate OpenAPI, regenerate `packages/shared-types`, then update the frontend.
- **Events over callbacks**: ingestion and run lifecycles emit domain events persisted in tables (`ingestion_jobs`, `run_events`) rather than calling across modules.
- **ADR for any**: new dependency with runtime footprint, new datastore, new deployable, change to authorization model, change to citation rules, change to provider abstraction.

## Common mistakes to avoid

- Importing another module's SQLAlchemy models "just for a join". Add a service method or a read-model query owned by the module that needs it.
- Letting Next.js read the database or call LLM providers.
- Putting business logic in routers or Celery tasks. Tasks call services.
- Creating a microservice, queue or datastore for a problem PostgreSQL solves at current scale.
- Passing full document text through agent state or Celery payloads.
- Adding an abstraction with a single implementation "for flexibility".
- Updating code without updating the architecture doc or ADR that describes it.

## Testing requirements

- Architecture-level invariants are tested: import boundaries (once the lint rule exists), every workspace-scoped repository method rejects missing `workspace_id`, OpenAPI schema is up to date with committed generated types (CI diff check).
- New modules ship with service-level tests and at least one integration test through the router.

## Definition of done

- Module placement and dependencies match this skill and `system-overview.md`.
- Diagrams in `docs/architecture/diagrams.md` and affected docs updated.
- ADR added or superseded for any decision in the ADR list above.
- No new cross-module import of repositories or ORM models.
- Generated types regenerated if the contract changed.
