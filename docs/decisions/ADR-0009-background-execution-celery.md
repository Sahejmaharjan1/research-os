# ADR-0009: Background execution with Celery and Redis

- Status: Proposed (Cloud Run worker model is open)
- Date: 2026-11-30
- Related: [deployment](../architecture/deployment.md), [ingestion](../architecture/ingestion.md)

## Context

Ingestion (parse, embed) and research runs are long, retryable, and must not run in request handlers. The selected stack includes Celery and Redis. The selected deployment target is Cloud Run, which is request-oriented; Celery workers are broker consumers that need CPU outside requests and do not serve HTTP.

## Decision

Use Celery with Redis as broker for background work. Tasks are thin: they carry ids only, re-verify `(workspace_id, id)`, call services, and are idempotent with `acks_late` and explicit time limits. Parsing runs on a separate queue with its own concurrency and memory limits. Enqueue happens after the database transaction commits, with a reaper to recover rows stuck in pending states.

How workers run on Cloud Run is undecided. Options are documented in [deployment.md](../architecture/deployment.md). An M1 staging spike will measure an always-allocated-CPU Cloud Run service with minimum instances, and review Cloud Run worker pools. If both are unsatisfactory, the dispatch mechanism can be replaced (for example Cloud Tasks pushing to an HTTP endpoint) without changing tasks' service-level logic.

## Consequences

- Mature retry, routing and concurrency features.
- Redis becomes a required operational dependency (Memorystore with VPC connectivity).
- Possible idle cost and awkward autoscaling on Cloud Run.
- Thin idempotent tasks keep the dispatch mechanism replaceable.

## Alternatives considered

- Cloud Tasks or Pub/Sub with HTTP push: better Cloud Run fit; departs from the stated stack and changes retry semantics.
- Cloud Run jobs per unit of work: good isolation, poor for frequent short tasks.
- Postgres-backed queue: fewer components, but not the selected stack and weaker tooling for this workload.
- GKE for workers: mature for consumers but adds a second platform.

## Validation

M1 spike results: cost per idle day, scaling behavior on queue depth, cold start effect, crash recovery. Decision finalized before the M10 deployment work, preferably by M3 when ingestion load exists.
