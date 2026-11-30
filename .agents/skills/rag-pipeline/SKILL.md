---
name: rag-pipeline
description: ResearchOS hybrid RAG pipeline on PostgreSQL and pgvector: chunking, embeddings, dense plus full-text retrieval, RRF fusion, reranking and context assembly with evidence handles. Use when changing retrieval, indexing or ranking behavior.
---

# RAG pipeline

## Purpose and scope

Defines indexing and retrieval so answers are grounded in workspace documents with preserved provenance. Source: `docs/architecture/rag-pipeline.md`. Code lives in `modules/retrieval` (query side) and `modules/ingestion` (index side).

## Engineering guidelines

- **Single store**: chunks, `tsvector` and embeddings live in PostgreSQL. Do not add a vector database without an ADR backed by evaluation evidence.
- **Chunking** is structure-aware: split on headings, paragraphs and sentences before falling back to token windows. Target about 400 to 600 tokens with 10 to 15 percent overlap inside a section. Never split inside a table row or code block when avoidable. Each chunk stores `section_path`, `page_start`, `page_end`, `char_start`, `char_end` into the normalized document text, and `content_hash`.
- **Embeddings**: stored with `embedding_model_id` and dimension. Indexes are partial HNSW indexes per model. Queries embed with the same model as the rows they search. Changing model means a new embedding set and a backfill, not mutation in place.
- **Hybrid retrieval**: dense top-k and sparse top-k run independently with workspace and document filters in SQL, then merge with reciprocal rank fusion (k=60 default), then rerank.
- **Reranking**: rerank the fused top 40 to 60 down to 6 to 12 passages. The reranker sits behind a `Reranker` port.
- **Filtered vector search**: with selective filters, HNSW can return fewer than k rows. Enable pgvector iterative scan, verify result counts in tests, and fall back to exact search for very small workspaces.
- **Query handling**: the planner decomposes questions into sub-questions. Query rewriting is optional and must preserve the original query for sparse retrieval.
- **Context assembly**: dedupe overlapping chunks, optionally expand to neighbor chunks, and label each passage with an evidence handle (`E1`, `E2`, ...) mapped to `chunk_id` server side. Enforce a token budget with the reranked order.
- **Only `ready` documents** are searchable. A document version being re-ingested is not visible until its new chunks are complete.

## Recommended implementation patterns

- `RetrievalService.search(ctx, query, filters, top_k) -> list[RetrievedPassage]` is the only retrieval entry point for API and agents. `RetrievedPassage` carries `chunk_id`, `document_id`, `document_version_id`, text, offsets, scores per stage, and title and location metadata for display.
- Keep stage scores (`dense_rank`, `sparse_rank`, `rrf_score`, `rerank_score`) on the passage and in traces so ranking bugs are diagnosable.
- Parameters (top-k per stage, RRF k, rerank cut, chunk size) are configuration with defaults checked into version control and tied to evaluation runs.
- Postgres full-text uses a language configuration per document language, falling back to `simple`. Store `tsvector` as a generated column with a GIN index.
- Batch embedding calls with retry and per-batch idempotency keyed by `content_hash` and model id, so re-ingestion of unchanged content costs nothing.

## Common mistakes to avoid

- Applying the workspace filter after ranking, or only in the application layer.
- Comparing embeddings from different models or dimensions.
- Dense-only retrieval for queries with names, identifiers or numbers.
- Chunks that lose their provenance (no offsets, no page).
- Tuning by anecdote. Every change needs an evaluation run.
- Making the reranker mandatory for correctness (it should improve ranking, not gate existence of results) or skipping it silently.
- Returning chunk text without an evidence handle, so the model cites by inventing.
- Expanding context beyond the token budget and silently truncating the end.
- Mutating embeddings or chunks in place for a live document.

## Testing requirements

- Chunker unit tests with fixtures: headings, tables, lists, page boundaries, offsets round-trip (`normalized_text[char_start:char_end]` equals chunk text).
- Retrieval integration tests on PostgreSQL with pgvector: workspace isolation (another workspace's chunk never returned), filter correctness, RRF merge determinism, empty workspace.
- Filtered-HNSW recall test on a synthetic workspace with a selective filter.
- Evaluation runs (`evaluation` skill) for recall@k, MRR and nDCG on the labeled retrieval set, with a regression gate.
- Fake embedder and reranker are deterministic and used in all non-live tests.

## Definition of done

- Provenance fields populated and round-trip tested.
- Workspace and document filters applied in SQL, with isolation test.
- Stage scores exposed on results and in traces.
- Evaluation experiment recorded and compared to baseline.
- `rag-pipeline.md` updated with changed parameters and rationale.
