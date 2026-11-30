# Database Design

Status: proposed. Engine: PostgreSQL with `pgvector`. ORM: SQLAlchemy 2.x. Migrations: Alembic.

## Conventions

- Primary keys: UUIDv7 generated in the application. Time-ordered keys keep indexes compact.
- Timestamps: `timestamptz` in UTC. `created_at` everywhere, `updated_at` where rows mutate.
- Tenancy: every workspace-owned table has `workspace_id uuid not null` with an index that starts with `workspace_id`. Global tables: `users`, `embedding_models`.
- Cross-table integrity: child rows that carry `workspace_id` use composite foreign keys `(workspace_id, parent_id)` to the parent's `(workspace_id, id)` unique constraint, so a row can never reference a parent in another workspace.
- Soft delete only where users expect recovery (`workspaces`, `documents`). Hard delete cascades for chunks and embeddings. Evidence referencing deleted sources is tombstoned.
- Enums are text with check constraints, not native enum types, to simplify migrations.
- JSONB only for genuinely schemaless metadata (parser metadata, run configuration snapshots). Queryable fields are columns.

## Entity relationship diagram

```mermaid
erDiagram
    users ||--o{ workspace_members : has
    workspaces ||--o{ workspace_members : has
    workspaces ||--o{ documents : owns
    documents ||--o{ document_versions : has
    document_versions ||--o{ chunks : has
    chunks ||--o{ chunk_embeddings : has
    embedding_models ||--o{ chunk_embeddings : defines
    documents ||--o| web_fetches : sourced_from
    document_versions ||--o{ ingestion_jobs : processed_by
    workspaces ||--o{ research_sessions : owns
    research_sessions ||--o{ research_runs : has
    research_runs ||--o{ run_steps : has
    research_runs ||--o{ run_events : emits
    research_runs ||--o{ claims : produces
    claims ||--o{ evidence : supported_by
    chunks ||--o{ evidence : cited_as
    research_runs ||--o{ reports : yields
    reports ||--o{ report_blocks : contains
    report_blocks }o--o{ claims : references
    workspaces ||--o{ memory_items : remembers
    memory_items ||--o{ memory_evidence : grounded_in
    evidence ||--o{ memory_evidence : linked
    workspaces ||--o{ audit_log : records
```

## Tables

### Identity and tenancy

| Table | Key columns | Notes |
|---|---|---|
| `users` | `id`, `external_subject` unique, `email`, `display_name` | Mapped from the identity provider `sub`. No passwords. |
| `workspaces` | `id`, `name`, `created_by`, `deleted_at` | Tenancy boundary. |
| `workspace_members` | `workspace_id`, `user_id`, `role` (`owner`, `editor`, `viewer`) | PK `(workspace_id, user_id)`. At least one owner enforced in service. |

### Documents and ingestion

| Table | Key columns | Notes |
|---|---|---|
| `documents` | `id`, `workspace_id`, `title`, `source_type` (`upload`, `web`), `current_version_id`, `status`, `deleted_at` | Logical document. |
| `document_versions` | `id`, `workspace_id`, `document_id`, `version`, `storage_key`, `sha256`, `size_bytes`, `detected_type`, `original_filename`, `text_storage_key`, `normalizer_version`, `page_count`, `parser_metadata` | Immutable per version. Offsets refer to the normalized text at `text_storage_key`. Unique `(document_id, sha256)` deduplicates. |
| `web_fetches` | `id`, `workspace_id`, `document_version_id`, `requested_url`, `final_url`, `http_status`, `content_type`, `fetched_at`, `content_sha256`, `extraction_method` | Provenance of imported pages. Snapshot stored in object storage. |
| `ingestion_jobs` | `id`, `workspace_id`, `document_version_id`, `stage`, `status`, `attempt`, `error_code`, `started_at`, `finished_at` | One row per stage attempt for resumability and UI. |
| `chunks` | `id`, `workspace_id`, `document_id`, `document_version_id`, `ordinal`, `text`, `char_start`, `char_end`, `page_start`, `page_end`, `section_path`, `token_count`, `content_hash`, `chunker_version`, `tsv` (generated `tsvector`) | `normalized_text[char_start:char_end]` equals `text`. GIN index on `tsv`. Index `(workspace_id, document_version_id, ordinal)`. |
| `embedding_models` | `id`, `provider`, `model`, `dimensions`, `distance` | Global registry. |
| `chunk_embeddings` | `chunk_id`, `workspace_id`, `embedding_model_id`, `embedding vector`, `created_at` | PK `(chunk_id, embedding_model_id)`. See vector indexing below. |

Only chunks whose document version has `ready` ingestion are visible to retrieval. Retrieval joins `documents.current_version_id` so superseded versions are excluded by default.

### Research

| Table | Key columns | Notes |
|---|---|---|
| `research_sessions` | `id`, `workspace_id`, `created_by`, `title` | A thread of related questions. |
| `research_runs` | `id`, `workspace_id`, `session_id`, `question`, `status`, `config_snapshot` (JSONB), `budget_snapshot` (JSONB), `graph_version`, `cancel_requested`, `langfuse_trace_id`, `started_at`, `finished_at`, `total_tokens`, `total_cost_usd` | `config_snapshot` records model roles and retrieval parameters for reproducibility. |
| `run_steps` | `id`, `workspace_id`, `run_id`, `node`, `status`, `prompt_version`, `provider`, `model`, `input_tokens`, `output_tokens`, `latency_ms`, `error_code`, `started_at`, `finished_at` | One row per node execution or LLM call, metadata only. |
| `run_events` | `run_id`, `seq`, `workspace_id`, `type`, `payload` (JSONB), `created_at` | PK `(run_id, seq)`. Replayable stream. Payloads contain ids and short labels, not document text. |
| LangGraph checkpoint tables | managed by the LangGraph PostgreSQL checkpointer | Separate schema `langgraph`. Thread id equals `run_id`. Rows are purged with the run's retention policy. |

### Claims, evidence, reports

| Table | Key columns | Notes |
|---|---|---|
| `claims` | `id`, `workspace_id`, `run_id`, `sub_question_id`, `text`, `status` (`unverified`, `supported`, `partially_supported`, `unsupported`, `contradicted`, `inference`), `verifier_model`, `verifier_prompt_version`, `verified_at` | Atomic assertions. |
| `evidence` | `id`, `workspace_id`, `claim_id`, `chunk_id`, `document_version_id`, `quote`, `quote_start`, `quote_end`, `relation` (`supports`, `contradicts`), `verdict`, `rationale`, `source_deleted` | `quote_start`, `quote_end` are offsets into the normalized text. `chunk_id` is nullable only after tombstoning. |
| `reports` | `id`, `workspace_id`, `run_id`, `version`, `title`, `status` | |
| `report_blocks` | `id`, `workspace_id`, `report_id`, `ordinal`, `kind` (`heading`, `paragraph`, `list_item`, `table`, `caveat`), `text`, `claim_ids` (uuid array or join table) | Citations are derived from `claim_ids` through `evidence`. No stored citation strings. Use a join table `report_block_claims` if referential integrity on `claim_ids` is required. |

### Memory

| Table | Key columns | Notes |
|---|---|---|
| `memory_items` | `id`, `workspace_id`, `kind` (`finding`, `entity`, `preference`, `open_question`), `content`, `status` (`proposed`, `active`, `superseded`, `rejected`, `archived`), `source_run_id`, `superseded_by`, `created_by_agent`, `reviewed_by`, `embedding` (vector, with model reference) | Only verified findings may be `active` automatically. |
| `memory_evidence` | `memory_item_id`, `evidence_id`, `workspace_id` | A memory item without evidence is allowed only for `preference` kind. |

### Operations

| Table | Key columns | Notes |
|---|---|---|
| `audit_log` | `id`, `workspace_id`, `actor_user_id`, `action`, `target_type`, `target_id`, `metadata`, `created_at` | Membership changes, deletions, exports, run creation, URL imports. |
| `idempotency_keys` | `workspace_id`, `key`, `request_hash`, `response_ref`, `expires_at` | For run creation and URL import. |

## Vector indexing

- Different embedding models have different dimensions, and pgvector indexes need a fixed dimension. Store `embedding` as an untyped `vector` and create **partial expression indexes per model**:

  ```
  CREATE INDEX chunk_embeddings_hnsw_<model>
    ON chunk_embeddings USING hnsw ((embedding::vector(<dims>)) vector_cosine_ops)
    WHERE embedding_model_id = '<model_id>';
  ```

  Queries cast the same way and filter on `embedding_model_id` so the planner can use the index. Each model addition is a migration.
- Filtered search: queries filter by `workspace_id` (and optional document ids). Selective filters with HNSW can under-return, so enable pgvector's iterative index scan, verify returned counts, and use exact search for small workspaces. A recall test with a selective filter is required in CI.
- Alternative if filtering proves problematic: list partitioning of `chunk_embeddings` by workspace hash. Deferred until measurements justify it.
- Distance: cosine unless the chosen embedding model documents otherwise.

## Full-text search

- `chunks.tsv` is a generated column using a language configuration chosen at ingestion (fall back to `simple`). GIN index. Ranking by `ts_rank_cd`. A BM25 extension is deliberately not adopted initially to limit dependencies and keep Cloud SQL compatibility.

## Authorization at the data layer

- Primary defense is mandatory `workspace_id` arguments in repositories and composite foreign keys.
- Defense in depth: PostgreSQL row-level security with a per-transaction setting `app.workspace_id` is planned as a hardening milestone (ADR-0007). It requires the API's database role to be non-owner and non-superuser.

## Retention and deletion

- Deleting a document: remove chunks and embeddings, purge objects, tombstone evidence (`source_deleted = true`, `chunk_id = null`), mark dependent claims as `source_deleted` in API output, flag memory items grounded only in that document for review.
- Deleting a workspace: soft delete, then a scheduled hard purge job after the retention period.
- `run_events` and checkpoints follow a retention window (default 90 days, configurable). Reports and claims remain.

## Migration practices

- One logical change per revision; always include downgrade unless explicitly irreversible.
- Large index builds in non-transactional migrations using `CONCURRENTLY`.
- Adding an embedding model: new `embedding_models` row, new partial index, backfill job, then switch retrieval config. Never rewrite vectors in place.
- Required extensions: `vector`, `pg_trgm` optional for title search. Confirm availability on the chosen Cloud SQL version before M1 completes.

## Open points

- Whether to use a join table for `report_blocks` to `claims` (leaning yes for integrity).
- Whether to partition `chunk_embeddings` (decide from evaluation and load tests).
- Retention windows per table.
