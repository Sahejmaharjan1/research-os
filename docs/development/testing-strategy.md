# Testing Strategy

Status: proposed. Skill: `.agents/skills/testing/SKILL.md`. Evaluation is covered separately by `.agents/skills/evaluation/SKILL.md`.

## Goals

- Protect the product invariants: tenant isolation, provenance, citation integrity, safe handling of hostile content.
- Keep CI deterministic, fast and free of paid provider calls.
- Make AI behavior testable by making routing, state and verification deterministic and by faking providers.

## Test layers

| Layer | Scope | Tools | Runs |
|---|---|---|---|
| Unit | Pure logic: chunker, normalizer, RRF, policy table, budget accounting, routing functions, quote checks, metric functions | pytest, Hypothesis; Vitest for the frontend | Every commit |
| Integration (API and data) | Routers through services to real PostgreSQL with pgvector and Redis; migrations; repositories; retrieval queries; Celery tasks | pytest, a containerized PostgreSQL, httpx `AsyncClient` | Every commit |
| Contract | OpenAPI snapshot, generated types drift, run event JSON Schemas, provider port contract tests (fake and real adapters) | pytest, generator diff in CI | Every commit |
| Agent and graph | Nodes with a scripted fake provider; full graph runs with deterministic outcomes | pytest | Every commit |
| Security regression | Authorization matrices, isolation, JWT validation, SSRF, upload attacks, injection, rendering payloads | pytest, Vitest | Every commit |
| End-to-end | Critical user journeys across web, API and worker with fake providers | Playwright | Pull requests and main |
| Live provider | Smoke tests with real providers and a tiny budget | pytest marker `live` | Scheduled or manual |
| Evaluation | Quality metrics on datasets | evaluation runner | Manual or scheduled; tiny smoke in CI |
| Load and resilience | Throughput, SSE concurrency, queue behavior, worker crash recovery | k6 or Locust (decision later) | Before releases |

## Test doubles

| Double | Behavior |
|---|---|
| `FakeLLMProvider` | Scripted responses by role and prompt id; can emit malformed JSON, refusals, timeouts and rate limit errors; records calls for assertions |
| `FakeEmbedder` | Deterministic vectors derived from text with controllable similarity so retrieval tests have known neighbors |
| `FakeReranker` | Deterministic reordering rules, including a failure mode |
| `FakeFetcher` | Serves canned pages and policy rejections |
| `FakeObjectStore` | In-memory implementation sharing the port contract tests with the S3 adapter (MinIO in a container for the adapter tests) |
| Injected clock and id generator | Deterministic time and ordering |

Fakes are validated by shared contract tests so they cannot drift from real adapter behavior.

## Mandatory test suites

### Authorization matrix

For every workspace endpoint, the actors: anonymous, authenticated non-member, viewer, editor, owner, member of a different workspace. Expected statuses are explicit (401, 404 for non-member, 403 for insufficient role, 2xx). Generated from a table in tests so adding an endpoint without matrix entries fails a coverage check.

### Cross-workspace isolation

Data created in workspace A is invisible to workspace B at every layer: API, service, repository, retrieval (dense and sparse), tools, Celery tasks, storage keys, cache keys, SSE.

### Provenance and citation integrity

- `normalized_text[char_start:char_end]` equals chunk text for all chunks (property test).
- Quote substring checks: whitespace and Unicode variants pass; paraphrases and altered numbers fail.
- Every rendered citation resolves to an evidence row, which resolves to a chunk in the same workspace.
- Report-level pass flags factual sentences without claims.

### Hostile content

A shared corpus used across layers:

- Documents containing prompt-injection text, requests to ignore instructions, requests to call tools, or requests to cite a source.
- Web pages with the same content plus hidden text.
- HTML and script payloads in text; markdown with remote images and `javascript:` links.
- Zero-width and homoglyph characters in quotes.
- Oversized and malformed files, DOCX with huge expansion ratios.

Assertions focus on observable state: tool call logs, scope values, routing decisions, claim statuses and rendered DOM, never on what the model "said".

### SSRF and fetcher

Loopback, private ranges, link-local, metadata IP, IPv6 forms, decimal and hex IP encodings, DNS rebinding simulation, redirects to internal addresses, oversized bodies, slow responses, wrong content types.

### Idempotency and recovery

- Ingestion stages re-run safely.
- Celery task retried after partial failure produces no duplicates.
- Graph resumes from checkpoint without repeating side effects.
- SSE resume returns exactly the missed events.

### Migrations

Upgrade from empty to head, downgrade by one step, and schema drift check between models and migrations in CI.

## AI-specific testing approach

| Concern | Technique |
|---|---|
| Nondeterminism | Fake providers for all CI tests; recorded structured outputs as fixtures |
| Prompt regressions | Prompt versions tracked; evaluation experiments on change |
| Structured output failures | Fake provider injects malformed output; assert bounded repair then typed error |
| Routing correctness | Pure routing function tests over state tables |
| Budget enforcement | Scripted runs that exceed each budget dimension |
| Verification correctness | Table-driven cases per verdict path plus adversarial fixtures |
| Quality | Offline evaluation metrics, not unit tests |

## Frontend testing

- Component tests for loading, empty, error and forbidden states.
- Citation and source viewer rendering from structured evidence, including unverified states.
- SSE client tests: reconnect, dedupe, abort.
- Safe markdown tests with hostile inputs.
- Accessibility checks with automated tooling plus keyboard path tests in Playwright.
- Playwright end-to-end: sign in, create workspace, upload, run research with the fake provider, open a citation source.

## CI pipeline (target)

1. Lint, format check, type check (`ruff`, `mypy --strict`, ESLint, `tsc --noEmit`).
2. Secret scan, dependency audit.
3. Backend unit and security tests.
4. Backend integration tests with PostgreSQL and Redis services.
5. OpenAPI and generated-types drift check.
6. Frontend unit and component tests.
7. Build images; container scan.
8. End-to-end tests against composed services using fake providers.
9. On main: deploy to staging, smoke test, optional small evaluation.

## Quality gates

- All tests green; no skipped security tests.
- Coverage is monitored; critical modules (`citations`, `retrieval`, `identity`, `ingestion` validation, `web` fetcher) have enforced minimum branch coverage (initial target 90 percent) while overall coverage is not used as a target.
- Flaky tests fixed or quarantined within a week with a tracking issue.
- Evaluation regression beyond tolerance blocks changes to retrieval, prompts or verification defaults.

## Test data

Small, license-clean, synthetic or public-domain documents. No customer data. Factories build objects; fixtures are small and local to tests.

## Open decisions

- Containerized PostgreSQL approach in CI (service containers versus testcontainers).
- Load testing tool.
- Coverage thresholds per module after the first implementation lands.
