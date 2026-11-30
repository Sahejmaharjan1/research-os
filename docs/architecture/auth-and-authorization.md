# Authentication and Authorization

Status: proposed. Identity provider is an **open decision**. Skill: `.agents/skills/security/SKILL.md`. Diagram: [diagrams.md](diagrams.md) section 9.

## Authentication

- ResearchOS does not store passwords. An external identity provider issues JWT access tokens (OIDC). Candidate approaches: managed provider (Auth0, Clerk, Firebase/Identity Platform, Cognito) or self-hosted (Keycloak, Authentik). The API depends only on the token contract so the choice stays swappable.
- Token contract: RS256 or ES256 signed, validated against the provider JWKS with caching and key rotation. Required checks: signature, `iss`, `aud` (`researchos-api`), `exp`, `nbf`, small clock skew. Reject `alg: none` and unexpected algorithms.
- First valid token for an unknown `sub` creates a `users` row (just-in-time provisioning) with email and display name from claims.
- Web session: the Next.js app integrates with the provider's recommended session mechanism. The browser sends the bearer token to the API for REST and streaming (`fetch` streaming, not `EventSource`, so the Authorization header can be set).
- Service-to-service: the worker does not receive user tokens. It receives ids and acts with a system identity, but **re-verifies that referenced rows belong to the given workspace**, and records the originating user id for audit.
- CSRF: bearer tokens in headers, not cookies, are not subject to classic CSRF. If cookies are used for any API call, CSRF protection and `SameSite` policy become mandatory and this document must be updated.

## Authorization model

- **Tenancy unit**: workspace. Users access data only through membership.
- **Roles**:

| Role | Capabilities |
|---|---|
| `viewer` | Read documents, reports, memory, run results; run searches; view evidence |
| `editor` | Viewer plus upload and import documents, create runs, edit memory, delete own documents |
| `owner` | Editor plus manage members and roles, delete any document, delete workspace, configure web research and budgets |

- Roles map to **actions** in a single policy table in `identity`. Services call `require(ctx, Action.X)`; routers never hard-code role names.
- **Non-members get 404** for workspace resources, not 403, to avoid confirming existence. Members lacking a role get 403.
- An authenticated user may create workspaces and becomes `owner`.

## Enforcement layers

| Layer | Mechanism |
|---|---|
| Router | `get_workspace_access(workspace_id)` dependency validates token, loads membership, returns `WorkspaceContext(workspace_id, user_id, role)` |
| Service | `require(ctx, action)`; all calls pass `ctx` |
| Repository | `workspace_id` is a mandatory parameter on every query; composite foreign keys prevent cross-workspace references |
| Retrieval | `workspace_id` in the SQL filter before ranking |
| Agents | `RunContext` carries scope; tools take no scope arguments from the model |
| Workers | Tasks carry ids; each task loads rows by `(workspace_id, id)` and aborts on mismatch |
| Storage | Keys prefixed by `workspace_id`; signed URLs are per-object and short-lived |
| Cache and rate limits | Keys include `workspace_id` |
| Database (planned hardening) | Row-level security using `app.workspace_id` set per transaction (ADR-0007) |

## Invariants

1. No resource is fetched by id alone.
2. `workspace_id` for authorization comes only from the authenticated route and membership.
3. Model output cannot change scope.
4. Last owner cannot be removed or demoted.
5. Role changes and membership changes are audited.

## Invitations and membership (planned)

Invite by email with a signed, expiring, single-use token bound to the workspace and role. Accepting binds to the authenticated user. Detailed flow is part of milestone M2.

## Rate limiting and quotas

Per user and per workspace limits on uploads, imports, runs and searches, enforced in Redis. Quotas on storage and monthly run cost are planned and tracked in the roadmap.

## Audit

`audit_log` records: workspace creation and deletion, membership and role changes, document upload, delete and reprocess, URL imports, run creation and cancellation, exports, memory edits. Includes actor, action, target, request id, and time.

## Testing

Authorization matrix tests for every workspace endpoint, cross-workspace isolation tests across layers, JWT validation tests (expired, wrong audience, wrong issuer, wrong algorithm, key rotation), last-owner tests. See `docs/development/testing-strategy.md`.

## Open decisions

- Identity provider and session approach.
- Whether to ship organization-level grouping above workspaces.
- Whether RLS is enabled in M2 or in a later hardening milestone.
