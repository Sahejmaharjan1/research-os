---
name: testing
description: ResearchOS testing practices across API, workers, agents, retrieval and frontend, including fakes for LLM providers, real PostgreSQL integration tests and authorization matrices. Use when writing or reviewing tests or CI gates.
---

# Testing

## Purpose and scope

Defines how tests are written so they are deterministic, fast, and protect the security and provenance invariants. Source: `docs/development/testing-strategy.md`.

## Engineering guidelines

- **Layers**: unit, integration (real PostgreSQL with pgvector and real Redis where a broker is needed), contract (OpenAPI), graph and agent tests (scripted fake provider), end-to-end (Playwright), and security regression tests.
- **No live LLM in CI.** Provide `FakeLLMProvider` (scripted responses keyed by role and prompt id, supports malformed output and errors), `FakeEmbedder` (deterministic hash-based vectors with controllable similarity), `FakeReranker`, and `FakeFetcher`. Live-provider tests are marked `live` and run manually or on a schedule.
- **Real database**: integration tests use PostgreSQL with the pgvector extension, created per test session and isolated per test with transactions or truncation. SQLite is not accepted because SQL behavior, full-text and vector search differ.
- **Authorization matrix** is mandatory for each workspace endpoint: anonymous, non-member, viewer, editor, owner, and a member of another workspace. Expected status codes are explicit.
- **Isolation tests** for data paths: create data in workspace A, assert workspace B cannot read, search, cite, or enqueue against it through API, service, repository, retrieval, tool and task layers.
- **Determinism**: freeze time through an injected clock, inject id generators where order matters, no `sleep` for synchronization.
- **Test data** built with small factories. Avoid giant shared fixtures.
- **Naming**: test names describe behavior (`rejects_quote_that_is_not_substring_of_chunk`).
- **Coverage** is a signal, not a goal. Required: high coverage of `citations`, `retrieval`, `identity`, `ingestion` validation. Review for untested branches in security-relevant code.

## Recommended implementation patterns

- `tests/unit`, `tests/integration`, `tests/contract`, `tests/agents`, `tests/security` for the API. `apps/web` colocates component tests and has `e2e/` for Playwright.
- A `pytest` marker per category (`unit`, `integration`, `live`, `slow`) and CI selecting by marker.
- Celery tests execute tasks eagerly against the test database for logic, plus a small number of broker-backed tests for acks and retries.
- Property-based tests (Hypothesis) for chunker offsets, normalization idempotence, quote substring checks and RRF properties.
- Snapshot tests for OpenAPI and graph state schema.
- Hostile-content corpus shared across ingestion, agent and frontend tests: prompt injections, HTML and script payloads in text, markdown with remote images, homoglyph and zero-width-character quotes.
- CI order: lint and type check, unit, integration, contract and generated-type drift, frontend tests, end-to-end on the fake provider.

## Common mistakes to avoid

- Mocking the database or SQLAlchemy session in tests of repository behavior.
- Asserting on LLM prose. Assert on structured outputs, tool calls and state.
- Tests that pass only in a certain order or depend on wall-clock time.
- Testing happy paths of authorization only.
- A fake provider that always returns success, hiding error handling gaps.
- Calling real provider APIs from CI.
- Copying production data into fixtures.
- Snapshot tests that are regenerated without review.

## Testing requirements (for tests themselves)

- Tests are independent, order-agnostic, and runnable in parallel where marked.
- Flaky tests are fixed or quarantined with a tracking issue within one working week.
- New fakes are validated against the real interface contract with a shared contract test that runs against both fake and real adapters where possible.

## Definition of done

- Appropriate layers covered for the change, including failure paths.
- Authorization matrix and isolation tests added for any new data access path.
- No live-provider dependency in default CI.
- Tests deterministic across 20 repeated local runs for new async or concurrent logic.
- CI green with type check, lint, and drift checks.
