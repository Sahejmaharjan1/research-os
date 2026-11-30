# ADR-0003: PostgreSQL with pgvector as the retrieval store

- Status: Accepted
- Date: 2026-11-30
- Related: [rag-pipeline](../architecture/rag-pipeline.md), [database-design](../architecture/database-design.md)

## Context

Retrieval needs dense vectors, keyword search, metadata filtering by workspace and document, and transactional consistency with chunk and provenance records. The chosen infrastructure already includes PostgreSQL, and Cloud SQL supports pgvector.

## Decision

Store chunks, `tsvector` columns and embeddings in PostgreSQL. Dense search uses pgvector HNSW indexes (partial expression indexes per embedding model). Sparse search uses PostgreSQL full-text search with GIN. Fusion (RRF) and reranking happen in application code.

## Consequences

- Workspace filtering and provenance joins are plain SQL and transactionally consistent with ingestion.
- One datastore to secure, back up and operate.
- Filtered HNSW queries can under-return; mitigations (iterative scan, exact fallback, recall tests) are required.
- PostgreSQL full-text ranking is weaker than true BM25; evaluation will show whether it matters.
- Vector scale ceiling is lower than specialized engines; partitioning is the escape hatch.

## Alternatives considered

- Dedicated vector database (Qdrant, Weaviate, Pinecone): extra system, separate authorization and consistency story, no demonstrated need.
- Elasticsearch or OpenSearch for hybrid: powerful but heavy for this scale.
- PostgreSQL with a BM25 extension: adds dependency and Cloud SQL compatibility risk.

## Validation

Retrieval evaluation baseline in M4 and a recall test with selective filters. Revisit if recall or latency targets cannot be met at projected scale.
