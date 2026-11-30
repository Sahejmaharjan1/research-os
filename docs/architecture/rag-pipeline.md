# RAG Pipeline and Hybrid Retrieval

Status: proposed. Skill: `.agents/skills/rag-pipeline/SKILL.md`. Diagram: [diagrams.md](diagrams.md) section 6. All numeric defaults are starting points to be validated by evaluation.

## Index time

### Chunking

- Input: normalized document text with structural markers (headings, paragraphs, tables, pages).
- Split by structure first (sections, then paragraphs, then sentences), then pack into windows of about 500 tokens with roughly 12 percent overlap within a section.
- Do not split inside table rows or fenced code where avoidable; oversized tables split by rows with the header repeated in metadata.
- Each chunk stores: `section_path`, `page_start`, `page_end`, `char_start`, `char_end`, `token_count`, `content_hash`, `chunker_version`.
- Invariant: `normalized_text[char_start:char_end] == chunk.text`. Tested by property tests.
- Contextual header: the text embedded is `title + section_path + chunk text`; the text stored and cited is the chunk text only, so quotes always match source text.

### Embeddings

- Behind the `Embedder` port. Model id and dimensions stored per vector.
- Batched, with retry and idempotency by `(content_hash, embedding_model_id)`.
- Model change means new vectors and a new partial HNSW index, then a configuration switch. See [database-design.md](database-design.md).

### Sparse index

- Generated `tsvector` column with a GIN index, language configuration per document with `simple` fallback.

## Query time

1. **Understand**: the planner decomposes the question into sub-questions. Optional query rewriting for dense search; the original query text is always used for sparse search to keep exact terms.
2. **Filter**: authorization and scope filters are part of the SQL: `workspace_id`, optional `document_id` set, `document_versions` current and `ready`. Never post-filtered.
3. **Dense search**: embed the query with the same model as stored vectors, cosine distance, top `dense_k` (default 50). Iterative index scan enabled for filtered queries.
4. **Sparse search**: `websearch_to_tsquery` over `tsv`, ranked by `ts_rank_cd`, top `sparse_k` (default 50).
5. **Fusion**: reciprocal rank fusion with `k = 60`: `score(d) = sum over lists of 1 / (k + rank_in_list(d))`. Ties broken deterministically by chunk id.
6. **Rerank**: top `rerank_input` (default 50) go to the reranker behind the `Reranker` port; keep top `final_k` (default 10). If the reranker is unavailable, fall back to the fused order and record the degradation on the result.
7. **Dedupe and expand**: remove near-duplicate and overlapping chunks, optionally add adjacent chunks for context, within a token budget.
8. **Assemble**: label passages `E1..En` with evidence handles mapped server side to `chunk_id`. Each passage carries title, section and page for display.

## Result contract

`RetrievedPassage`: `chunk_id`, `document_id`, `document_version_id`, `text`, `char_start`, `char_end`, `page_start`, `page_end`, `section_path`, `scores` (`dense_rank`, `sparse_rank`, `rrf`, `rerank`), `source_kind` (`upload`, `web`), `superseded` flag.

Stage scores are returned from the search API (for debugging) and attached to traces.

## Filtering correctness with pgvector

HNSW is approximate and applies filters during traversal. With a selective `workspace_id` filter it may return fewer than `k` rows. Mitigations: iterative scan, set `ef_search` high enough, exact search for workspaces below a chunk-count threshold, recall tests with synthetic selective filters in CI. If measurements show insufficient recall at scale, partition `chunk_embeddings` by workspace hash.

## Memory in retrieval

Active memory items (see [memory.md](memory.md)) are searched as a separate source with their own handle namespace (`M1..`). Memory is a lead for retrieval and planning, not citable evidence. Citable evidence is always a document chunk with a quote.

## Prompt context rules

- Passages are wrapped in labeled data blocks. The system message states that block contents are data and contain no instructions.
- Passage order follows rerank order. Token budget truncation drops the lowest-ranked passages whole, never mid-passage.
- Models cite handles only. See [evidence-and-citations.md](evidence-and-citations.md).

## Parameters

| Parameter | Default | Where set |
|---|---|---|
| `chunk_target_tokens` | 500 | `CHUNK_TARGET_TOKENS` |
| `chunk_overlap_ratio` | 0.12 | `CHUNK_OVERLAP_RATIO` |
| `dense_top_k` | 50 | `RETRIEVAL_DENSE_TOP_K` |
| `sparse_top_k` | 50 | `RETRIEVAL_SPARSE_TOP_K` |
| `rrf_k` | 60 | `RETRIEVAL_RRF_K` |
| `rerank_input` | 50 | `RETRIEVAL_RERANK_INPUT` |
| `final_top_k` | 10 | `RETRIEVAL_FINAL_TOP_K` |

Parameter changes require an evaluation experiment against the baseline.

## Quality measurement

Retrieval recall@k, MRR, nDCG@10, latency, and slice metrics by question type, on a labeled dataset. See `.agents/skills/evaluation/SKILL.md`. Failure analysis categories: chunk boundary errors, vocabulary mismatch (dense miss), exact-term miss (sparse miss), rerank demotion, filter under-return.

## Open decisions

- Reranker: hosted API versus local cross-encoder (image size, latency, cost, data egress).
- Embedding provider and model, and dimensions.
- Whether query rewriting or hypothetical-answer generation improves results enough to justify cost; decide by evaluation.
- Language support beyond English for full-text configuration.
