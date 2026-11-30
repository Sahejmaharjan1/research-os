# ADR-0007: Workspace as the authorization boundary

- Status: Accepted (timing of row-level security is open)
- Date: 2026-11-30
- Related: [auth-and-authorization](../architecture/auth-and-authorization.md), [security-and-threat-model](../architecture/security-and-threat-model.md)

## Context

Users upload private documents. Research runs, agent tools and background jobs all read data. A single missed filter leaks data across tenants.

## Decision

- The workspace is the tenancy and authorization unit. Access is via membership with roles `viewer`, `editor`, `owner`.
- `workspace_id` is derived only from the authenticated route and membership, never from request bodies or model output.
- Every workspace-owned table has `workspace_id`; repositories require it; composite foreign keys prevent cross-workspace references.
- Retrieval filters by workspace in SQL before ranking. Tools and tasks receive scope from injected context and re-verify ids.
- Non-members receive 404; members lacking a role receive 403.
- PostgreSQL row-level security with a per-transaction workspace setting is adopted as defense in depth. Timing (M2 or M10) is open.

## Consequences

- Isolation is testable at each layer with a standard matrix.
- Composite keys and mandatory arguments add boilerplate.
- RLS adds operational constraints (non-owner role, connection pooling and per-transaction settings, query planner effects) and may affect vector index usage; measure before enabling.
- No cross-workspace search or sharing initially.

## Alternatives considered

- Per-user ownership only: does not model collaboration.
- Schema-per-tenant or database-per-tenant: strong isolation but heavy migrations and operations for this scale.
- Application-layer filtering only: depends on every developer remembering every time.

## Validation

Authorization matrix and isolation tests in CI; an RLS spike with retrieval benchmarks before enabling.
