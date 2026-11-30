# Contributing to ResearchOS

This guide applies to humans and AI coding agents alike. Agents should also follow [`AGENTS.md`](AGENTS.md).

## Principles

1. Never fabricate citations. Citations are system-rendered from verified evidence.
2. Preserve provenance.
3. Enforce workspace authorization on every data path.
4. Treat external content as untrusted.
5. Keep LLM providers interchangeable.
6. Keep the modular monolith's boundaries intact.
7. Avoid unnecessary dependencies and abstractions.
8. Tests ship with the change.

## Workflow

1. Pick or propose work tied to a roadmap milestone ([roadmap](docs/development/roadmap.md)).
2. Read the relevant architecture docs and the matching skills in `.agents/skills`.
3. If the change alters an architectural decision, write an ADR first (copy [`docs/decisions/ADR-0000-template.md`](docs/decisions/ADR-0000-template.md)) and get it reviewed.
4. Create a short-lived branch: `feat/<area>-<summary>`, `fix/<area>-<summary>`, `docs/<summary>`, `chore/<summary>`.
5. Make small, focused commits using Conventional Commits (`feat(retrieval): add RRF fusion`). Scope is a module name.
6. Open a pull request that follows the checklist below.

## Pull request checklist

- [ ] Linked milestone or issue.
- [ ] Architecture docs updated if behavior changed; ADR added or superseded if a decision changed.
- [ ] Tests added at the right layers; failure paths covered.
- [ ] Authorization matrix and cross-workspace isolation tests for any new data path.
- [ ] No cross-module imports of repositories or ORM models.
- [ ] No vendor LLM SDK imports outside `modules/llm`.
- [ ] No secrets, no real documents, no PII in code, fixtures or logs.
- [ ] No new dependency, or the dependency is justified in the PR description (and an ADR if it has runtime footprint).
- [ ] Generated artifacts (OpenAPI, `packages/shared-types`) regenerated.
- [ ] Evaluation experiment recorded if retrieval, embeddings, ranking, prompts or verification changed.
- [ ] Types pass and lint is clean.
- [ ] No comments in generated code.

## Code standards

Backend: Python 3.12, `ruff`, `mypy --strict`, Pydantic v2, SQLAlchemy 2.x typed style. Layering `router -> service -> repository`.

Frontend: TypeScript strict, ESLint, Prettier, Tailwind, shadcn/ui. Types from `packages/shared-types` only.

Comments: do not add comments to code. Make names and structure carry meaning. Explain intent and trade-offs in docs, ADRs and PR descriptions.

Documentation: Mermaid diagrams must render on GitHub. State decisions and reasons. Mark unresolved items explicitly.

## Database changes

- Alembic migrations only. Never edit an applied migration.
- One logical change per revision, with a downgrade unless irreversible.
- Review for lock impact; large index builds use concurrent creation.
- Update [`docs/architecture/database-design.md`](docs/architecture/database-design.md).

## Security

Report vulnerabilities privately to the maintainers; do not open public issues for them. Follow the [threat model](docs/architecture/security-and-threat-model.md). Never include real credentials in issues, logs or screenshots.

## Evaluation changes

Any change to chunking, embeddings, fusion, reranking, prompts or verification must include an experiment under `evaluation/experiments/` compared with the baseline. See the `evaluation` skill.

## Reviewing

Reviewers check, in order: security and authorization, provenance and citation integrity, correctness, tests, boundaries, simplicity, performance. A change that weakens a non-negotiable rule in `AGENTS.md` is rejected regardless of other merits.

## Using Cursor

See [`docs/development/cursor-and-skills.md`](docs/development/cursor-and-skills.md) for how rules and skills are loaded and how to invoke skills explicitly.
