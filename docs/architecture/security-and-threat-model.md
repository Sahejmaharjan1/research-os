# Security and Threat Model

Status: initial model, to be revisited at every milestone that adds a trust boundary. Skill: `.agents/skills/security/SKILL.md`.

## Assets

| Asset | Why it matters |
|---|---|
| User documents and extracted text | Confidential, possibly sensitive or regulated |
| Research outputs and memory | Derived confidential data; integrity matters because users rely on it |
| Evidence and citation integrity | Core product guarantee |
| Provider API keys and signing credentials | Financial and data exposure |
| Identity tokens and membership data | Tenant isolation |
| Availability and cost budget | LLM spend is a denial-of-wallet vector |

## Actors

Legitimate users and workspace members; malicious or compromised members; external attackers without accounts; **authors of hostile content** (documents and web pages that users upload or import); curious cloud tenants and insiders; compromised dependencies; model providers as processors of data.

## Trust boundaries

1. Browser to API.
2. API and worker to PostgreSQL, Redis, object storage.
3. Worker to LLM providers (data leaves the system).
4. Worker to the open internet (web fetch).
5. Uploaded and fetched content to parsers.
6. Untrusted text to LLM prompts, and model output back to system actions.
7. CI/CD to cloud.

## Core design assumptions

- **Prompt injection will sometimes succeed** in altering model text. Security must not depend on the model resisting it.
- **Parsers are attack surface.**
- **Any URL from a user or model is hostile.**
- **Tenant isolation is a code property enforced at multiple layers, not a convention.**

## Threats and mitigations

| # | Threat | Vector | Mitigations | Residual risk |
|---|---|---|---|---|
| T1 | Cross-workspace data access (IDOR) | Guessing ids, missing scope in a query | Workspace dependency, mandatory `workspace_id` arguments, composite foreign keys, isolation tests across layers, 404 for non-members, planned RLS | Developer error in new code; mitigated by tests and review checklist |
| T2 | Indirect prompt injection | Instructions inside documents or web pages | Untrusted content only in labeled data blocks; tool-less extractor, synthesizer and writer; scoped tools; deterministic routing; verification; system-rendered citations | Model may produce misleading but unverified-looking text; verification fails closed |
| T3 | Data exfiltration through model output | Injection makes the model emit links or images with data in URLs | No remote image loading, link scheme allowlist, no model-controlled outbound requests, safe markdown renderer, citations are system-built | Users may click links the model included; links are labeled as untrusted |
| T4 | Citation fabrication | Model invents sources or quotes | Citations system-rendered from evidence rows; exact-substring quote check; entailment check; 100 percent resolvable citation invariant | Verifier model error; mitigated by deterministic stages and evaluation |
| T5 | SSRF via web import | Internal URLs, metadata endpoint, DNS rebinding, redirects | Hardened `Fetcher`, IP validation per hop and at connect, scheme and port allowlist, size and time caps, network-level egress deny rules | Novel bypass; mitigated by tests and network layer |
| T6 | Malicious file upload | Parser exploits, decompression bombs, malformed PDFs and DOCX | Content sniffing, size and page caps, constrained parser processes, immutable originals, no execution of content, dependency updates | Parser zero-day; limited by sandboxing and least-privilege worker identity |
| T7 | Stored XSS | Hostile text rendered in the UI | Plain text or sanitized markdown without raw HTML, strict CSP, no `dangerouslySetInnerHTML`, files served as attachments from signed URLs | Component regressions; covered by hostile-content tests |
| T8 | Memory poisoning | Hostile source plants durable false facts | Only verified findings promoted, memory is never evidence, labeled data injection, user review and edit | Subtle but verified-wrong source content: inherent to source quality, surfaced through provenance |
| T9 | Denial of wallet and service | Repeated expensive runs, huge uploads, fetch loops | Rate limits, quotas, per-run budgets, queue concurrency caps, size limits, fetch budgets, cost alerts | Distributed abuse across many accounts; alerting and signup controls |
| T10 | Authentication bypass | Forged or replayed tokens, wrong audience | JWKS validation, algorithm allowlist, `iss`, `aud`, `exp` checks, short token lifetimes | Identity provider compromise (accepted, provider-managed) |
| T11 | Secret leakage | Logs, traces, prompts, client bundle, error messages | Secret Manager, no secrets in repo, redaction, `NEXT_PUBLIC_` only for non-secrets, secret scanning in CI | Human error; scanning and review |
| T12 | Privilege escalation inside a workspace | Viewer performing editor actions | Central policy table, service-level checks, authorization matrix tests | Policy mistakes; reviewed on change |
| T13 | Supply chain compromise | Malicious dependency or image | Minimal dependencies, pinned versions and lockfiles, vulnerability scanning, SBOM, signed images where feasible | Zero-day in dependencies |
| T14 | Provider-side data exposure | Provider retains or trains on data | Provider selection with no-training terms, zero-retention settings where available, minimize sent content, documented per-provider posture, workspace-level provider choice later | Contractual, not technical, assurance |
| T15 | Replay or tampering of signed URLs | Leaked signed URL | Short TTL, single object, method-bound, no logging of query strings | Window of validity |
| T16 | Log or trace over-collection | Content captured by observability | Content capture off by default, redaction, ids only | Misconfiguration; config tests and review |
| T17 | Stale or deleted source still cited | Deleted documents remain in reports | Evidence tombstoning, UI states for deleted and superseded sources | User confusion; explicit labeling |
| T18 | Race or confused deputy in workers | Task with mismatched workspace and object ids | Tasks re-verify `(workspace_id, id)` pairs, ids-only payloads | Developer error; covered by tests |

## Prompt injection design rules

1. Instructions only from the system role. All other text is data, wrapped and labeled.
2. Agents processing untrusted text hold no tools.
3. Tool arguments never include scope; tools run with injected context.
4. Routing is code. Model output is validated data.
5. Side-effecting capabilities are separated from content-reading agents and bounded by budgets.
6. Verification and system-rendered citations bound the damage of a successful injection.
7. Hostile fixtures are part of the permanent test suite.

## Secure defaults

Deny by default; web research off until enabled; content capture off; signed URLs short-lived; uploads size-limited; rate limits on; CORS allowlist; strict security headers and CSP on `web`.

## Data protection

- Encryption in transit everywhere; at rest through managed encryption (Cloud SQL, Cloud Storage, Memorystore). Customer-managed keys are a future option.
- Data minimization to providers: send only retrieved passages and instructions.
- Deletion is real: chunks, embeddings, objects removed; evidence tombstoned; memory flagged.
- Retention windows for events, checkpoints and telemetry.
- Per-provider data handling posture is recorded and reviewed before enabling that provider in production.

## Security testing

Authorization matrices, isolation tests, JWT validation tests, SSRF tests, upload attack fixtures, injection fixtures, rendering payloads, secret scanning, dependency scanning, container image scanning. Details in `docs/development/testing-strategy.md`. A pre-launch threat model review and external penetration test are milestone M10 exit criteria.

## Incident readiness (planned)

Audit logs queryable by workspace, ability to revoke tokens and rotate provider keys quickly, documented contact and disclosure process, runbooks for suspected cross-tenant access and for leaked credentials.

## Open decisions

- Identity provider and session approach.
- Provider retention settings and contractual terms.
- Whether to enable row-level security at M2.
- PDF parser selection (licensing and security record).
- Network egress design for the fetch path on Cloud Run.
- Content Security Policy details once the UI exists.
