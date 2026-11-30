# Implementation Roadmap

Status: proposed. Milestones are ordered by risk reduction and dependency. Each milestone has exit criteria that include tests and doc updates. Estimates are intentionally omitted until M1 provides velocity data.

## Sequencing rationale

1. Establish the tooling and a deployable skeleton before features, so every later change is tested and contract-checked.
2. Build authorization before any data feature, so nothing is ever built unscoped.
3. Prove retrieval quality with an evaluation harness before adding agents.
4. Ship single-pass grounded answers with verification (M5) before the multi-agent graph (M6), so the graph has a baseline to beat.
5. De-risk the Cloud Run worker model early with a staging spike during M1.

## M0: Foundation (this deliverable)

Architecture docs, ADRs, rules, skills, roadmap, environment template. Complete when reviewed.

## M1: Walking skeleton and developer environment

- Monorepo tooling: Python (`uv` or equivalent) and Node (`pnpm`) workspaces. Tool choices recorded in an ADR.
- `apps/api`: FastAPI app with settings, structured logging, health and readiness endpoints, Alembic baseline, test harness with PostgreSQL and pgvector.
- `apps/web`: Next.js with Tailwind and shadcn/ui, API client wired to generated types.
- OpenAPI to `packages/shared-types` generation and CI drift check.
- Docker Compose with PostgreSQL (pgvector), Redis, MinIO.
- Celery app with a trivial task, executed in tests.
- CI pipeline: lint, types, tests.
- Spike: Cloud Run worker execution model in staging (input to ADR-0009). No production deployment.
- Import-boundary check decision.

Exit: a clean clone reaches a running stack with one command; CI green; generated types in sync.

## M2: Identity, workspaces, authorization

- JWT validation, user provisioning, workspaces, membership and roles, policy table, workspace access dependency.
- Authorization matrix test framework and isolation test helpers.
- Audit log. Rate limiting foundation.
- Decision on RLS now versus later (ADR-0007 follow-up).

Exit: authorization matrix passing for all endpoints; isolation tests in place.

## M3: Document ingestion

- Signed-upload flow, validation, immutable originals, versioning and deduplication.
- Parsers for PDF, DOCX, TXT, Markdown; normalization with offsets; ingestion jobs and events; reaper.
- Document list, detail and status UI; source text viewer with span highlight.
- PDF parser selection based on a comparison.

Exit: all four types ingest end to end with provenance; malformed file and limit tests pass.

## M4: Embeddings, hybrid retrieval, evaluation harness

- `Embedder` port with adapters; chunking; embeddings; pgvector partial indexes; full-text; RRF; reranker port with the chosen reranker.
- Search endpoint and UI.
- First evaluation dataset (retrieval), runner, metrics, baseline experiment.
- Filtered-HNSW recall tests.

Exit: baseline retrieval metrics recorded; isolation tests across retrieval pass.

## M5: LLM provider abstraction and grounded single-pass QA with verification

- `LLMProvider` port with OpenAI, Anthropic and Gemini adapters; role routing; structured output; cost accounting; fake provider.
- Claims, evidence and citation verification pipeline (deterministic and entailment stages).
- Single-pass: retrieve, extract claims, verify, write, render citations. Report UI with citation viewer.
- Citation and faithfulness evaluation dataset and baseline.

Exit: 100 percent of rendered citations resolve; adversarial citation tests pass; baseline recorded.

## M6: Multi-agent research workflow

- LangGraph graph per [multi-agent-workflow.md](../architecture/multi-agent-workflow.md): planner, retriever, extractor, synthesizer, verifier, writer, fan-out, budgets, cancellation, checkpoints, events.
- Run creation, SSE streaming, timeline UI, plan approval interrupt.
- End-to-end evaluation versus the M5 baseline.
- Injection fixture suite for agents.

Exit: graph outperforms or justifies its cost relative to M5 on evaluation; budget and cancellation tests pass.

## M7: External web research

- Hardened `Fetcher`, web import, extraction, snapshots, `web_fetches`, URL approval interrupt, `web_researcher` agent.
- Policy decisions: `robots.txt`, domain lists.

Exit: SSRF suite passes; web evidence cited from snapshots.

## M8: Reports and export

- Report versions, structured export (Markdown with footnotes, PDF or DOCX decision), share within workspace, unverified-claims view.

Exit: exported reports preserve evidence references; export audit entries.

## M9: Persistent memory

- Memory tables, curator agent, promotion policy, memory UI, invalidation on source deletion, memory-aware planning, poisoning tests.

Exit: memory never cited as evidence; hostile-memory tests pass.

## M10: Production hardening and deployment

- Terraform for Cloud Run, Cloud SQL, Cloud Storage, Secret Manager, networking; staging and production pipelines; migrations as jobs.
- Observability dashboards and alerts; cost controls; backups and restore drill.
- RLS hardening if not done earlier; threat model review and external penetration test; load testing; privacy documentation.

Exit: staging soak test; pen-test findings addressed; runbooks written.

## Open decisions

| # | Decision | Needed by | Notes |
|---|---|---|---|
| 1 | Identity provider and session approach | M2 | See [auth-and-authorization.md](../architecture/auth-and-authorization.md) |
| 2 | Worker execution model on Cloud Run (ADR-0009) | M1 spike, decide before M10, ideally by M3 | Celery on Cloud Run versus worker pools versus task push |
| 3 | PDF parsing library (license and quality) | M3 | PyMuPDF is AGPL |
| 4 | Reranker: hosted versus local cross-encoder | M4 | |
| 5 | Embedding provider, model and dimensions | M4 | |
| 6 | Row-level security timing | M2 or M10 | ADR-0007 |
| 7 | Import-boundary enforcement tool | M1 | Avoid dependency unless it pays off |
| 8 | OpenAPI-to-TypeScript generator | M1 | Decided: `openapi-typescript` with `openapi-fetch` ([ADR-0014](../decisions/ADR-0014-application-foundation-toolchain.md)) |
| 9 | Python and Node tooling (`uv`, `pnpm` proposed) | M1 | Decided: `uv` and `pnpm` ([ADR-0014](../decisions/ADR-0014-application-foundation-toolchain.md)) |
| 10 | Object storage adapter for GCS: native versus S3 interoperability | M3 | |
| 11 | Terraform versus alternatives | M10 | |
| 12 | Langfuse hosting and data residency | M5 | |
| 13 | Web research policy: robots.txt, domain lists, search provider | M7 | |
| 14 | Memory auto-promotion defaults | M9 | |
| 15 | Report export formats | M8 | |
| 16 | Load testing tool | M10 | |
| 17 | Quotas and pricing model | Before public launch | |
| 18 | Provider data retention terms per provider | M5 | |
| 19 | OCR for scanned documents | Post M10 | Deferred |
| 20 | Language support beyond English | Post M10 | Full-text configuration and embeddings |

## Risk register (top items)

| Risk | Impact | Mitigation | Milestone |
|---|---|---|---|
| Celery on Cloud Run proves costly or flaky | Rework of background execution | Early spike; thin idempotent tasks; replaceable dispatch | M1 |
| Filtered HNSW under-recall | Poor retrieval for small workspaces in large tenants | Iterative scans, exact fallback, recall tests, partition option | M4 |
| Verification cost and latency | Slow, expensive runs | Deterministic pre-checks, caching, budgets, batched judgments | M5 |
| Multi-agent graph not better than single pass | Wasted complexity | M5 baseline and M6 evaluation gate | M6 |
| Prompt injection incident | Trust loss | Layered design, hostile test corpus, tool scoping | All |
| Parser vulnerabilities | Worker compromise | Sandboxing, least privilege, updates | M3 |
| Embedding model lock-in | Costly migration | Per-model vectors and indexes, versioned configuration | M4 |
| Scope creep | Delay | Roadmap gates and ADR discipline | All |
