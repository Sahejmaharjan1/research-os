# Architecture Decision Records

ADRs capture significant decisions, their context and trade-offs. Copy [`ADR-0000-template.md`](ADR-0000-template.md) to `ADR-NNNN-short-title.md` with the next number. Never rewrite an accepted ADR; supersede it with a new one and update the old one's status.

Statuses: `Proposed`, `Accepted`, `Superseded by ADR-NNNN`, `Rejected`. During the foundation phase most ADRs are `Accepted` for direction; items marked `Proposed` have open questions tracked in the roadmap.

| ADR | Title | Status |
|---|---|---|
| [0001](ADR-0001-modular-monolith.md) | Modular monolith backend | Accepted |
| [0002](ADR-0002-monorepo-independent-deployables.md) | Monorepo with independently deployable apps | Accepted |
| [0003](ADR-0003-postgresql-pgvector-retrieval-store.md) | PostgreSQL with pgvector as the retrieval store | Accepted |
| [0004](ADR-0004-langgraph-deterministic-orchestration.md) | LangGraph with typed state and deterministic routing | Accepted |
| [0005](ADR-0005-llm-provider-port.md) | Own thin LLM provider port | Accepted |
| [0006](ADR-0006-system-rendered-citations.md) | System-rendered, verified citations | Accepted |
| [0007](ADR-0007-workspace-authorization-boundary.md) | Workspace as the authorization boundary | Accepted (RLS timing open) |
| [0008](ADR-0008-untrusted-content-handling.md) | Untrusted content handling and tool capability separation | Accepted |
| [0009](ADR-0009-background-execution-celery.md) | Background execution with Celery and Redis | Proposed (Cloud Run worker model open) |
| [0010](ADR-0010-openapi-contract-generated-types.md) | OpenAPI contract and generated TypeScript types | Accepted |
| [0011](ADR-0011-direct-to-storage-uploads.md) | Direct-to-storage uploads | Accepted |
| [0012](ADR-0012-observability-otel-langfuse.md) | OpenTelemetry for system telemetry, Langfuse for LLM telemetry | Accepted |
| [0013](ADR-0013-persisted-events-sse.md) | Persisted run events streamed over SSE | Accepted |
| [0014](ADR-0014-application-foundation-toolchain.md) | Application foundation toolchain and dependencies | Accepted |
