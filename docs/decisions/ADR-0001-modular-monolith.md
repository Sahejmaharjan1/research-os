# ADR-0001: Modular monolith backend

- Status: Accepted
- Date: 2026-11-30
- Related: [system-overview](../architecture/system-overview.md), `.agents/skills/architecture/SKILL.md`

## Context

The backend spans documents, ingestion, retrieval, agents, citations, reports and memory. These parts need strong consistency (a claim must reference an existing chunk in the same workspace). The team is small and the product is pre-launch. Over-distribution would add failure modes and operational cost before there is evidence of need.

## Decision

Build the backend as a single FastAPI codebase organized into modules with explicit public service interfaces. The worker is the same codebase and image with a different entrypoint. Modules do not import each other's repositories or ORM models.

## Consequences

- Transactions across modules are simple and consistent.
- One deployment pipeline and one database to operate.
- Boundaries rely on discipline and tooling; without enforcement they decay. An import-boundary check is planned in M1.
- Independent scaling is limited to the API/worker split. Extraction of a module later is possible because of the interface boundaries.

## Alternatives considered

- Microservices from the start: rejected for operational cost and distributed consistency problems with no current scaling driver.
- Unstructured monolith: rejected because the AI pipeline's complexity needs enforced boundaries.

## Validation

No cross-module repository imports (lint or review). Revisit if a module needs an independent scaling profile, release cadence or team ownership that the monolith cannot serve.
