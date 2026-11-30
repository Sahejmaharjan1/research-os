# Cursor Rules and Specialist Skills

How AI coding agents in Cursor receive ResearchOS instructions, and how the specialist skills are discovered and used.

## Instruction layers

| Layer | Location | How it reaches the agent | Purpose |
|---|---|---|---|
| Root agent instructions | `AGENTS.md` | Cursor reads `AGENTS.md` at the project root as project instructions | Repository map, non-negotiable rules, skill index, working agreement |
| Always-applied rules | `.cursor/rules/00-core-principles.mdc`, `01-security-and-provenance.mdc`, `02-skills-discovery.mdc` | `alwaysApply: true` puts them in every conversation | Core principles, security invariants, instruction to read skills |
| Scoped rules | `.cursor/rules/frontend.mdc`, `backend.mdc`, `ai-agents.mdc`, `testing.mdc`, `docs-and-adrs.mdc` | `globs` attach them when matching files are in context | Domain-specific constraints, each pointing to the relevant skills |
| Specialist skills | `.agents/skills/<name>/SKILL.md` | **Read on demand** (see below) | Deep, task-level guidance with checklists |
| Architecture docs | `docs/architecture/*.md` | Referenced from rules and skills; read when needed | Design source of truth |

Rules stay short so they are cheap to include in every conversation. Skills are longer and loaded only when a task needs them.

## Rules in this repository

| File | Applies | Content |
|---|---|---|
| `00-core-principles.mdc` | Always | Provenance-first principles, no fabricated citations, workspace scoping, provider isolation, minimalism, no code comments |
| `01-security-and-provenance.mdc` | Always | Authorization, untrusted content, provenance, secrets and logging invariants |
| `02-skills-discovery.mdc` | Always | Table mapping work type to the skill to read |
| `frontend.mdc` | `apps/web/**`, `packages/shared-types/**` | Next.js, safe rendering, typed client, SSE |
| `backend.mdc` | `apps/api/**` | Layering, migrations, tasks, error format |
| `ai-agents.mdc` | LLM, agents, retrieval, citations, ingestion, memory, web modules and `evaluation/**` | Provider port, graph rules, retrieval and verification rules |
| `testing.mdc` | Test paths | Fakes, real database, authorization matrix |
| `docs-and-adrs.mdc` | `docs/**` and top-level docs | ADR and documentation conventions |

Note on globs: the AI rule's globs reference module paths that do not exist yet. They begin matching when the code is created in M1 and later.

## How skills are discovered and used

Do not assume Cursor loads `.agents/skills/` automatically. Behavior varies by Cursor version and settings, so ResearchOS makes discovery explicit and independent of any auto-loading feature:

1. **Index in `AGENTS.md`.** A table maps each task type to a skill. The agent sees it in every session.
2. **Always-applied rule `02-skills-discovery.mdc`.** Tells the agent to read the matching `SKILL.md` in full before starting work in that domain and to check the Definition of done at the end.
3. **Scoped rules link to skills.** When a file under `apps/api/**` is in context, `backend.mdc` names the skills to read. This works as a second trigger.
4. **Explicit invocation.** In chat, attach a skill with `@.agents/skills/<name>/SKILL.md` (or `@` and the file name). The attached content is authoritative for that task. Use this when the agent has not read a skill you care about.
5. **If Cursor does load the skills natively** in your version, the explicit instructions are harmless: reading an already-loaded skill is redundant, not conflicting.

Verifying that discovery works: start a new chat and ask, "Which ResearchOS skills apply to adding a document upload endpoint, and what is in their definition of done?" The answer should name `fastapi-backend`, `document-ingestion`, `security` and `testing`, and quote their checklists. If it does not, attach the skills explicitly.

## Choosing skills for a task

| Task | Skills to read |
|---|---|
| New API endpoint on workspace data | `fastapi-backend`, `security`, `testing` |
| Change chunking or ranking | `rag-pipeline`, `evaluation`, `testing` |
| Add a new agent node | `langgraph-orchestration`, `citation-verification` (if it produces claims), `security`, `testing` |
| Citation UI | `nextjs-frontend`, `citation-verification`, `security` |
| Document upload or parser change | `document-ingestion`, `security`, `fastapi-backend`, `testing` |
| Web import | `document-ingestion`, `security`, `langgraph-orchestration` |
| New module or boundary change | `architecture`, plus the domain skill |
| Anything touching auth | `security`, `fastapi-backend`, `testing` |

## Authoring and maintaining skills

- Each skill has YAML frontmatter with `name` and `description`. The description states when to use the skill, since that is what a tool or agent uses to pick it.
- Sections: Purpose and scope, Engineering guidelines, Recommended implementation patterns, Common mistakes to avoid, Testing requirements, Definition of done.
- Skills describe how to build; architecture docs describe what the system is. If they conflict, the architecture doc wins and the skill is fixed.
- Keep skills specific to ResearchOS. Remove generic advice.
- When an architecture doc changes, update the skills that reference it in the same change.
- Optional later step: if Cursor's native skill discovery is verified in the team's setup, `.cursor/skills` symlinks or copies can be added; until then `.agents/skills` remains the single source.

## Working agreement for agents

1. Read `AGENTS.md` (automatic).
2. Identify domains touched; read matching skills and architecture docs.
3. Plan the change against the Definition of done of each skill.
4. Implement with tests; update docs and ADRs.
5. Self-review against the skills' checklists before presenting the result.
6. Do not install dependencies, deploy, or run destructive commands without explicit instruction.
7. Do not add comments to generated code.
