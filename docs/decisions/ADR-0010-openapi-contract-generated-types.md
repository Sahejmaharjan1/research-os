# ADR-0010: OpenAPI contract and generated TypeScript types

- Status: Accepted
- Date: 2026-11-30
- Related: [system-overview](../architecture/system-overview.md), `packages/shared-types/README.md`

## Context

The frontend and backend deploy independently. Hand-maintained duplicate types drift and cause runtime errors.

## Decision

Pydantic schemas in `apps/api` are the source of truth. FastAPI emits the OpenAPI document; run event payloads have JSON Schemas exported from Pydantic. A generator produces TypeScript types into `packages/shared-types`, which is committed. CI fails if a fresh generation differs from the committed output. The generator tool is chosen in M1 with a preference for the smallest viable dependency.

## Consequences

- Contract changes are visible in review and enforced by CI.
- The frontend cannot hand-write API shapes without violating the rules.
- Generated types do not capture runtime behavior; contract tests and the frontend's own validation of critical payloads remain necessary.
- Additive-first changes keep independent deploys safe.

## Alternatives considered

- Hand-maintained shared types: drift.
- tRPC or GraphQL: not applicable to a Python backend.
- Runtime schema sharing (Zod generated from OpenAPI): possible later for critical payloads; not initially.

## Validation

Drift check in CI; OpenAPI snapshot test on the backend.
