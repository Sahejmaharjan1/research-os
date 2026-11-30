# Document Ingestion

Status: proposed. Skill: `.agents/skills/document-ingestion/SKILL.md`. Diagram: [diagrams.md](diagrams.md) section 4.

## Supported inputs

PDF (text layer), DOCX, TXT, Markdown, and imported web pages (see [web-research.md](web-research.md)). Scanned PDFs without a text layer fail with `no_extractable_text` until OCR is scheduled.

## Upload flow

1. `POST /workspaces/{id}/documents` with filename, declared size and declared type. API authorizes (editor or owner), checks quotas, creates `documents` and `document_versions` (`awaiting_upload`), and returns a signed upload URL for the key `workspaces/{workspace_id}/documents/{document_id}/{version}/original`.
2. Client uploads directly to object storage. Signed URL: single object, `PUT`, short TTL, size bound where the storage supports it.
3. `POST .../complete`. API confirms the object exists and size matches limits, then marks `queued` and enqueues `ingest(workspace_id, document_version_id)`.
4. Worker runs the pipeline. UI watches status and per-stage events.

Why direct upload: Cloud Run limits request size, and large PDFs would otherwise pass through the API. Trade-off: validation must happen after upload, and orphaned objects need a reaper (objects with no `complete` within TTL are deleted).

## Pipeline stages

Each stage records `ingestion_jobs` rows, is idempotent, and can resume from the last successful stage.

| Stage | Work | Failure codes (examples) |
|---|---|---|
| `validate` | Read first bytes, sniff true type, check size, page count, encryption, SHA-256, deduplicate within workspace | `unsupported_type`, `too_large`, `encrypted`, `too_many_pages`, `duplicate` |
| `extract` | Parse into text with structure (headings, paragraphs, tables) and page mapping, inside resource limits | `parse_failed`, `parse_timeout`, `no_extractable_text` |
| `normalize` | Unicode NFC, deterministic whitespace handling, preserve paragraph and page markers, produce normalized text and offset-to-page map, store text object | `normalize_failed` |
| `chunk` | Structure-aware chunking with offsets | `chunk_failed` |
| `embed` | Batch embedding with the configured model | `embed_rate_limited`, `embed_failed` |
| `index` | Write chunks, `tsvector`, embeddings in one transaction, flip version to `ready` | `index_failed` |

## Parsers

| Type | Approach | Notes |
|---|---|---|
| PDF | Permissively licensed text extraction library with page awareness | **PyMuPDF is AGPL; not accepted without an ADR.** Candidates: `pypdfium2`, `pdfminer.six`, `pypdf`. Final choice is an open decision decided by an extraction-quality comparison in M3. |
| DOCX | Read OOXML paragraphs, headings, tables, lists | Ignore macros, embedded objects, external relationships. Limit uncompressed size and entry count to defend against zip bombs. |
| TXT | Encoding detection with strict fallback and replacement accounting | Reject files with excessive replacement characters. |
| Markdown | Parse structure, strip raw HTML | Preserve headings as `section_path`. |

## Resource limits

File size (default 50 MB), page count (default 500), parse timeout (default 120 s), memory limit, DOCX uncompressed ratio, entry count. Parsing runs in a constrained subprocess or a dedicated low-concurrency queue so one bad file cannot take down a worker. Limits are configuration (see `.env.example`).

## Normalization and offsets

Offsets used by chunks and evidence are character offsets into the **normalized text** stored for the document version. Normalization is deterministic and versioned (`normalizer_version`); changing it requires re-ingestion because offsets would shift. The offset-to-page map is stored with the text object so a UI can jump to a page and highlight a span.

## Chunking

Defined in [rag-pipeline.md](rag-pipeline.md). Ingestion owns running it; retrieval owns the parameters' meaning.

## Versioning and deduplication

- Same SHA-256 in the same workspace: reuse the existing version and report `duplicate`.
- New content for an existing logical document: a new version; the old version stays until the new one is `ready`, then `current_version_id` flips atomically. Evidence referencing the old version remains valid and is labeled as from a superseded version.

## Failure and retry

- Transient failures (network, rate limit) retry with exponential backoff and jitter, bounded attempts.
- Deterministic failures (unsupported type, parse failure) do not retry automatically; the user can trigger reprocess after a parser or normalizer update.
- A reaper re-enqueues versions stuck in `queued` or `processing` beyond a timeout, and deletes orphaned uploads.

## Security notes

All uploads are untrusted. Validation is by content. Parsers run constrained. Stored text is never rendered as HTML. Download links for originals are signed, short-lived, and served as attachments. See [security-and-threat-model.md](security-and-threat-model.md).

## Provenance recorded

Original SHA-256, size, declared and detected type, filename, uploader, upload time, parser name and version, normalizer version, chunker version, embedding model, and for web pages the fetch metadata.
