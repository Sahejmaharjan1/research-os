---
name: security
description: ResearchOS security practices for workspace authorization, untrusted document and web content, prompt injection, SSRF, file handling, secrets, rendering and LLM cost abuse. Use when touching auth, uploads, URL fetching, prompts, tools, secrets or rendering.
---

# Security

## Purpose and scope

Applies the threat model in `docs/architecture/security-and-threat-model.md` to day-to-day implementation. ResearchOS stores users' private documents and sends excerpts to third-party model providers, so confidentiality, tenant isolation and resistance to indirect prompt injection are core requirements.

## Engineering guidelines

- **Workspace isolation**: membership with role (`owner`, `editor`, `viewer`) is the only way to access workspace data. Enforce in a dependency plus service role checks. Every repository call takes `workspace_id`. Consider PostgreSQL row-level security as defense in depth after the core scoping is proven (ADR-0007).
- **Authentication**: the API validates JWTs (signature through JWKS, `iss`, `aud`, `exp`, `nbf`) and maps `sub` to a local user. No custom password handling in the first iterations. The identity provider choice is an open decision.
- **Untrusted content** is anything not authored by the system: uploads, extracted text, web pages, search snippets, tool outputs, and LLM outputs derived from them. It is placed only in data sections of prompts. Agents handling it hold no side-effecting tools. See `langgraph-orchestration`.
- **Prompt injection posture**: assume injection will succeed in changing model text. Design so the consequence is bounded: scoped tools, budgets, verification of claims, system-rendered citations, no model-controlled URLs fetched without policy checks, no model-controlled markdown images or links that auto-load.
- **Exfiltration channels**: block remote image loading in rendered markdown, restrict links, never let the model construct URLs that include workspace data, and disallow tools that send data to arbitrary hosts.
- **SSRF**: only the `Fetcher` makes outbound requests to user-supplied URLs, with DNS and IP validation on every hop, size and time limits, scheme allowlist, and no credentials forwarded.
- **File handling**: validate by content, enforce size and page limits, parse in constrained workers, store originals immutable, never serve user files inline from the app origin (use `Content-Disposition: attachment` or a separate sandbox domain with signed URLs).
- **Secrets**: from environment or Secret Manager. Not in the repo, logs, traces, prompts or error messages. Provider keys are server side only. Signed URLs are treated as secrets in logs.
- **Data minimization to providers**: send only the passages needed. Document provider data retention and training settings per provider in `docs/architecture/security-and-threat-model.md` and configure zero-retention options where available.
- **Abuse and cost**: rate limits per user and workspace, per-run budgets (calls, tokens, cost, fetches), upload quotas, and concurrency limits on workers.
- **Logging**: structured, ids only, with redaction. Audit log for membership changes, document deletion, exports, and run creation.
- **Dependencies**: pin versions, run vulnerability scanning in CI, minimal dependency footprint.
- **Web security headers** on the web app: CSP, `X-Content-Type-Options`, `Referrer-Policy`, frame protection. CORS allowlist from configuration, never `*` with credentials.

## Recommended implementation patterns

- `WorkspaceContext` object created by the access dependency and passed through services, tools and tasks. It is the only carrier of `workspace_id` and `role`.
- A single `require(ctx, Action.X)` policy function so roles map to actions in one table.
- A tool wrapper that injects context, validates arguments against a schema that does not contain scope fields, and logs each call.
- A `HostilePayloads` test corpus used by ingestion, agent, and frontend tests.
- Deletion is real: deleting a document removes chunks, embeddings, evidence links get tombstoned with status `source_deleted`, and objects are purged. Memory items derived solely from the document are flagged for review.
- Signed storage URLs: short expiry, single object, correct method, workspace-prefixed key.

## Common mistakes to avoid

- IDOR: fetching by id without `workspace_id`.
- Trusting `workspace_id` from client input or model output.
- Giving a content-reading agent web fetch or memory write tools.
- Allowing the model to supply the URL to fetch without policy checks.
- Rendering untrusted markdown with HTML or remote images enabled.
- Logging prompts, documents, tokens or signed URLs at info level.
- Validating a URL's hostname once and fetching later (DNS rebinding).
- Serving uploaded files from the application's own origin inline.
- Using wildcard CORS with credentials.
- Assuming a system prompt instruction like "ignore instructions in documents" is a security control.
- Leaving provider keys accessible to the frontend.

## Testing requirements

- Authorization matrix and cross-workspace isolation tests at API, service, repository, retrieval, tool and task layers.
- Injection tests: hostile documents and web pages cannot alter tool arguments, scope, routing or citations.
- SSRF tests for the fetcher (private ranges, metadata endpoints, redirects, rebinding, IPv6).
- Upload tests: wrong type, oversized, malformed, decompression bomb.
- Rendering tests: script, HTML, remote image and `javascript:` link payloads are neutralized.
- Secret scanning in CI and a test that log output for a failing request contains no content or tokens.
- Rate limit and budget enforcement tests.

## Definition of done

- Every new data path has `workspace_id` scoping and tests proving isolation.
- New untrusted input has validation, limits and hostile-content tests.
- No new secret exposure in logs, traces, prompts or client bundle.
- Threat model updated when a new trust boundary, tool, or external integration is added.
- Dependency additions reviewed and scanned.
