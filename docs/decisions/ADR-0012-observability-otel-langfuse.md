# ADR-0012: OpenTelemetry for system telemetry, Langfuse for LLM telemetry

- Status: Accepted
- Date: 2026-11-30
- Related: [observability](../architecture/observability.md)

## Context

Debugging research runs needs both system-level traces (HTTP, database, queue, retrieval) and LLM-level detail (prompts, outputs, tokens, cost, scores). Content in telemetry is sensitive.

## Decision

Use OpenTelemetry for traces and metrics across API and worker, with trace context propagated through Celery headers. Use Langfuse for LLM traces, with the run id as the session id. All LLM telemetry is emitted from the single `LLMProvider` adapter wrapper. Content capture is off by default and enabled only by explicit configuration, with redaction.

## Consequences

- Vendor-neutral system telemetry; swapping the backend is configuration.
- Two systems to operate or pay for; correlation relies on shared ids.
- Hosting choice for Langfuse (managed versus self-hosted) has data residency implications and is open.
- Disabled content capture makes some debugging harder; mitigated by metadata, replay from evaluation configs and opt-in capture.

## Alternatives considered

- Langfuse only: lacks system-level tracing.
- OpenTelemetry only with custom LLM attributes: loses LLM-specific tooling (prompt management, scoring).
- Vendor APM products: heavier cost and lock-in.

## Validation

A failed run can be diagnosed from its trace without content capture; tests assert that logs and spans contain no content or secrets.
