# ADR-0002: Monorepo with independently deployable apps

- Status: Accepted
- Date: 2026-11-30
- Related: [system-overview](../architecture/system-overview.md), [ADR-0010](ADR-0010-openapi-contract-generated-types.md)

## Context

Frontend (Next.js) and backend (FastAPI) are different runtimes with different release needs, but they share an API contract that must stay in sync.

## Decision

Use one repository with `apps/web`, `apps/api`, `packages/shared-types`, `infrastructure`, `docs` and `evaluation`. Each app has its own build, tests and container image and can deploy independently. The only coupling is the API contract and the generated types.

## Consequences

- Atomic changes across contract and consumer in one pull request.
- Shared tooling for CI, docs and agent instructions (`AGENTS.md`, rules, skills).
- Two language toolchains in one repository; CI must run path-filtered jobs to stay fast.
- Independent deployment requires additive-first API changes and backward-compatible migrations.

## Alternatives considered

- Separate repositories: contract drift risk and harder cross-cutting changes; docs and agent rules would be split.
- A heavyweight monorepo build system (Nx, Bazel): unnecessary dependency at this size.

## Validation

CI drift check on generated types. Revisit if build times or team structure require splitting.
