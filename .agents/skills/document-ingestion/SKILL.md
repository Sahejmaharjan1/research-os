---
name: document-ingestion
description: Secure ingestion of PDF, DOCX, TXT and Markdown uploads and imported web pages in ResearchOS: validation, storage, parsing, normalization, provenance and job lifecycle. Use when touching uploads, parsers, web import or ingestion jobs.
---

# Document ingestion

## Purpose and scope

Turns untrusted files and web pages into normalized, chunked, indexed documents with provenance intact. Source: `docs/architecture/ingestion.md` and `web-research.md`. Code lives in `modules/documents`, `modules/ingestion`, `modules/web`.

## Engineering guidelines

- **Upload flow**: `POST documents` creates a row (`status=awaiting_upload`) and returns a signed upload URL scoped to a workspace-prefixed object key. Client uploads directly to object storage. `POST documents/{id}/complete` verifies the object exists and enqueues ingestion. Direct-to-storage avoids the Cloud Run request size limit.
- **Validation** happens server side after upload: size limit, magic bytes sniffing to determine real type, allowed types only (`pdf`, `docx`, `txt`, `md`). Client filename and content type are stored as metadata and never trusted.
- **Original bytes are immutable**. Store the original under `workspaces/{workspace_id}/documents/{document_id}/{version}/original`. Extracted normalized text is stored separately and is the coordinate space for all offsets.
- **Versioning**: re-upload of changed content creates a new `document_version`. Unchanged content (same SHA-256) is deduplicated within a workspace.
- **Parsing runs in the worker** in a resource-limited context: file size cap, page cap, wall-clock timeout, memory limit. Parsers are run so that a crash or hang fails the job, not the worker pool.
- **Parsers**: PDF (text layer, page-aware; OCR is out of scope until scheduled), DOCX (paragraphs, headings, tables; ignore macros, embedded objects and external links), TXT (encoding detection with strict fallback), Markdown (structure preserved, raw HTML stripped). Check parser licenses; PyMuPDF is AGPL and not accepted without an ADR.
- **Normalization**: Unicode NFC, collapse whitespace deterministically, preserve paragraph boundaries and page markers, record the mapping from normalized offsets to pages. Normalization is versioned (`normalizer_version`) because offsets depend on it.
- **Web import**: the `Fetcher` is the only code that does outbound HTTP for user-provided URLs. It enforces http and https only, DNS resolution with rejection of private, loopback, link-local and metadata addresses (re-checked on every redirect and after connect), redirect limit, response size limit, timeout, allowed content types, and a fixed user agent. Extract main content, record `final_url`, `fetched_at`, HTTP status, content type, and content hash. The imported page becomes a `document` of type `web` with a `web_fetches` provenance row.
- **Job lifecycle**: `awaiting_upload -> queued -> processing -> ready | failed`. Failures store a stable error code and a user-safe message. Reprocess is an explicit action.
- Ingestion stages are idempotent and resumable by stage: `validate`, `extract`, `normalize`, `chunk`, `embed`, `index`.

## Recommended implementation patterns

- A stage table or status column per document version: each stage records `started_at`, `finished_at`, `error_code`, so retries resume at the failed stage.
- Parse in a subprocess with `resource` limits, or a separate worker queue for parsing with a lower concurrency and tight memory limits.
- Use content hash plus normalizer version plus chunker version plus embedding model id as the idempotency key for expensive stages.
- Emit `ingestion_events` that the UI can show per document.
- Quarantine: files that fail validation are deleted from the bucket or moved to a quarantine prefix with a short retention.
- Treat extracted text as data. Store it; never execute or render it as HTML.

## Common mistakes to avoid

- Trusting file extension or `Content-Type`.
- Fetching a URL with a plain `requests.get` without SSRF protection, or validating DNS only once.
- Following redirects without re-validating the destination.
- Parsing in the API process or in the event loop.
- Losing page numbers or offsets during normalization.
- Overwriting a document in place when content changes.
- Unlimited decompression (zip bombs inside DOCX), unlimited pages, unlimited response size.
- Storing a document under a key without `workspace_id`.
- Putting file contents in Celery messages.
- Sending raw HTML from web pages to the LLM instead of extracted text.

## Testing requirements

- Fixture corpus (small, license-clean): multi-page PDF, scanned PDF without text layer (expected to fail with a clear code), DOCX with tables and headings, DOCX with macro-like content, UTF-8 and Latin-1 TXT, Markdown with embedded HTML, oversized file, file with wrong extension, zip-bomb-like DOCX.
- Offsets round-trip tests from normalization through chunks.
- SSRF tests for the fetcher: localhost, `169.254.169.254`, private ranges, IPv6 loopback, DNS rebinding simulation, redirect to a private address, oversized body, wrong content type.
- Idempotency tests: re-run a stage, no duplicate chunks; re-upload identical content, deduplicated.
- Authorization tests: upload URLs and completion are workspace scoped; cross-workspace complete is denied.
- Parser failure containment test: a crashing parser fails the job and leaves the worker healthy.

## Definition of done

- Server-side validation by content, not metadata.
- Limits enforced (size, pages, time, memory, redirects, response size).
- Provenance recorded (original hash, source URL and fetch metadata for web, normalizer version).
- All stages idempotent and resumable.
- SSRF and malformed-file tests passing.
- `ingestion.md` and `web-research.md` updated.
