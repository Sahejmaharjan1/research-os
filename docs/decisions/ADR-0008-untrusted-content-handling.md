# ADR-0008: Untrusted content handling and tool capability separation

- Status: Accepted
- Date: 2026-11-30
- Related: [security-and-threat-model](../architecture/security-and-threat-model.md), [multi-agent-workflow](../architecture/multi-agent-workflow.md), [web-research](../architecture/web-research.md)

## Context

Documents and web pages are authored by third parties and flow into prompts. Instructions embedded in them can try to redirect the model, exfiltrate data or trigger actions. Prompt-level defenses are not reliable.

## Decision

- All non-system text is data, placed only in labeled data blocks with evidence handles.
- Tools are classified `read_workspace`, `fetch_external`, `write_workspace`. Agents that process untrusted free text (`extractor`, `synthesizer`, `writer`) hold no tools. The agent with `fetch_external` sees only bounded metadata extracts. Memory writes are proposals by a dedicated agent working from verified claims.
- Scope arguments never appear in model-visible tool schemas.
- Outbound requests only through the hardened `Fetcher`.
- UI rendering of model and document text goes through a safe renderer: no raw HTML, no remote images, allowlisted link schemes.
- Hostile content fixtures are a permanent part of test suites.

## Consequences

- The blast radius of successful injection is limited to text quality, which verification and system-rendered citations catch.
- Agents are more fragmented than a single tool-using agent; more nodes and state to maintain.
- Some convenient features (model-driven browsing, rich markdown images in reports) are deliberately unavailable.

## Alternatives considered

- Rely on instruction hierarchy and "ignore instructions in documents" prompts: not a security control.
- Content classifiers for injection: useful as telemetry, insufficient alone; may be added later.

## Validation

Injection test suites at agent, ingestion and frontend layers; assertions on tool call logs and scope.
