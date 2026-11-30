# ResearchOS

An AI-powered research intelligence platform. Upload documents or import web pages into a workspace, ask complex research questions, and get reports where every claim is verified against original evidence.

> **Status: foundation phase.** This repository currently contains architecture, engineering rules, specialist skills and a roadmap. No application code exists yet. See [`docs/development/roadmap.md`](docs/development/roadmap.md).

## What makes it different from a chatbot

- **Evidence, not eloquence.** Citations are rendered by the system from stored evidence (chunk plus exact quote span). Models never write citations.
- **Provenance end to end.** Document version, chunk, evidence, claim and report sentence stay linked.
- **Multi-agent workflow with explicit state.** Planner, retriever, web researcher, extractor, synthesizer, verifier, writer and memory curator, orchestrated by LangGraph with budgets.
- **Hybrid RAG.** pgvector dense search plus PostgreSQL full-text, fused with RRF and reranked.
- **Workspace-level authorization** on every data path, and external content treated as untrusted.
- **Persistent research memory** that only stores verified findings with provenance.

## Planned capabilities

Upload PDF, DOCX, TXT and Markdown. Import web pages. Create workspaces. Ask research questions. Run multi-agent research. Hybrid search. Claim verification. Cited reports. Persistent memory.

## Stack

| Area | Technology |
|---|---|
| Frontend | Next.js, TypeScript, Tailwind CSS, shadcn/ui |
| Backend | Python, FastAPI, Pydantic, SQLAlchemy, Alembic |
| AI | LangGraph, OpenAI, Anthropic, Google Gemini behind a provider abstraction, hybrid retrieval, reranking |
| Data | PostgreSQL with pgvector, Redis, Celery, S3-compatible object storage |
| Observability | Langfuse, OpenTelemetry |
| Deployment | Google Cloud Run, Cloud Storage, Cloud SQL |

## Repository layout

```
apps/web                 Next.js frontend
apps/api                 FastAPI modular monolith and Celery worker entrypoints
packages/shared-types    TypeScript types generated from the API contract
infrastructure           Local compose and cloud deployment definitions
docs/architecture        System design (source of truth)
docs/decisions           Architecture Decision Records
docs/development         Testing strategy, roadmap, Cursor and skills guide
evaluation               Datasets and experiments
.cursor/rules            Cursor rules (.mdc)
.agents/skills           Specialist skills for coding agents
AGENTS.md                Root instructions for coding agents
```

## Documentation index

Architecture:

- [System overview](docs/architecture/system-overview.md): boundaries, modules, API architecture
- [Diagrams](docs/architecture/diagrams.md): Mermaid diagrams
- [Database design](docs/architecture/database-design.md)
- [Multi-agent workflow](docs/architecture/multi-agent-workflow.md) and shared state
- [Document ingestion](docs/architecture/ingestion.md)
- [RAG pipeline](docs/architecture/rag-pipeline.md): hybrid retrieval
- [Evidence and citations](docs/architecture/evidence-and-citations.md)
- [Persistent memory](docs/architecture/memory.md)
- [External web research](docs/architecture/web-research.md)
- [Authentication and authorization](docs/architecture/auth-and-authorization.md)
- [Observability](docs/architecture/observability.md)
- [Deployment](docs/architecture/deployment.md)
- [Security and threat model](docs/architecture/security-and-threat-model.md)

Development:

- [Testing strategy](docs/development/testing-strategy.md)
- [Implementation roadmap](docs/development/roadmap.md)
- [Cursor rules and skills guide](docs/development/cursor-and-skills.md)
- [Architecture Decision Records](docs/decisions/README.md)

## Working with AI coding agents

Read [`AGENTS.md`](AGENTS.md). Cursor rules in `.cursor/rules` are applied automatically; specialist skills in `.agents/skills` are read on demand as described in [`docs/development/cursor-and-skills.md`](docs/development/cursor-and-skills.md).

## Getting started

There is nothing to run yet. The first runnable milestone (M1, walking skeleton) is described in the roadmap. Copy `.env.example` to `.env` when that milestone lands; never commit `.env`.

## Contributing

See [`CONTRIBUTING.md`](CONTRIBUTING.md).
