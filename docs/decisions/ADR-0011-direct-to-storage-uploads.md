# ADR-0011: Direct-to-storage uploads

- Status: Accepted
- Date: 2026-11-30
- Related: [ingestion](../architecture/ingestion.md), [deployment](../architecture/deployment.md)

## Context

Cloud Run limits request size, and streaming large files through the API consumes API capacity and time. Uploaded content is untrusted and must be validated by content.

## Decision

Uploads use a three-step flow: create document and receive a signed URL scoped to a workspace-prefixed object key, upload directly to object storage, then call a completion endpoint. The API verifies the object after upload; validation by magic bytes, size and structure occurs in the worker. Orphaned uploads without completion are removed by lifecycle rules and a reaper.

## Consequences

- Large files bypass API limits and cost less to handle.
- Signed URLs are credentials: short TTL, single object, method-bound, never logged.
- Storage CORS must allow the web origin.
- Validation cannot happen before bytes land; objects start in an unvalidated state and are quarantined or deleted on failure.
- More client steps than a simple multipart POST.

## Alternatives considered

- Multipart through the API: simple; hits request limits and ties up API instances.
- Resumable upload protocols (tus): richer but more components; revisit if large-file reliability demands it.

## Validation

Tests for signed URL scope, completion authorization, orphan cleanup, and rejection of invalid files after upload.
