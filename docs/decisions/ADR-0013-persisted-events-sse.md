# ADR-0013: Persisted run events streamed over SSE

- Status: Accepted
- Date: 2026-11-30
- Related: [multi-agent-workflow](../architecture/multi-agent-workflow.md), [system-overview](../architecture/system-overview.md)

## Context

Research runs last minutes. Users need live progress. Connections drop, Cloud Run instances restart, and workers run in a different process from the API.

## Decision

Workers append events to a `run_events` table with a per-run monotonic sequence. The API exposes `GET /runs/{id}/events` as Server-Sent Events, starting after `Last-Event-ID` and then tailing new rows. The web client uses `fetch` streaming to send the Authorization header and reconnects automatically. Events carry ids and short labels, not document text.

## Consequences

- Streams are resumable and auditable; the UI timeline can be rebuilt after the fact.
- Extra database writes per run and a tailing mechanism (polling with backoff initially; `LISTEN/NOTIFY` as an optimization).
- SSE connections consume API capacity and are bounded by Cloud Run timeouts; reconnect handles this.
- Unidirectional streaming only; user actions use normal requests.

## Alternatives considered

- WebSockets: bidirectional but more complex with Cloud Run and authentication; not needed.
- Redis pub/sub only: not durable; loses events on reconnect.
- Client polling: simple but wasteful and slower to react.

## Validation

Tests for resume correctness and ordering; load test for concurrent streams before M10.
