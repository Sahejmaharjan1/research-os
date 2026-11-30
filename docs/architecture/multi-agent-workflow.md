# Multi-Agent Workflow

Status: proposed. Orchestrator: LangGraph. Skill: `.agents/skills/langgraph-orchestration/SKILL.md`. Diagram: [diagrams.md](diagrams.md) section 5.

## Design stance

- A research run is a **bounded, deterministic graph** of single-responsibility agents, not an open-ended agent loop.
- LLMs produce structured data. **Code decides routing.**
- Each agent has typed input and output, a prompt version, an allowed tool set and a capability role for model selection.
- Generation and verification are separate agents with separate model roles. Nothing certifies itself.
- Anything derived from untrusted content is verified before it is shown as fact.
- Build order matters: a single-pass grounded QA with verification (M5) ships before the multi-agent graph (M6). The graph must beat that baseline on evaluation to justify its complexity.

## Agents

| Agent | Responsibility | Input | Output | Tool capability | Model role |
|---|---|---|---|---|---|
| `planner` | Decompose the question into sub-questions with success criteria, decide whether web research is needed | question, workspace summary (document titles, memory highlights) | `Plan` | none | `planner` |
| `retriever` | Run hybrid retrieval per sub-question, judge sufficiency | sub-question | `RetrievedSet` (passage ids, scores), sufficiency flag | `read_workspace` | none for search, `extractor` for sufficiency judgment |
| `web_researcher` | Find and import external pages to fill gaps | gap description, allowed domains policy | imported `document_id`s | `fetch_external` | `planner` for query formulation |
| `extractor` | Draft atomic claims from retrieved passages, referencing evidence handles | passages for a sub-question | `DraftClaim[]` with handles and quotes | none (no tools) | `extractor` |
| `synthesizer` | Merge claims across sub-questions, resolve duplicates, flag conflicts | all draft claims | consolidated claims, conflict list | none | `synthesizer` |
| `verifier` | Verify claims and the final report against stored evidence | claims | `VerificationResult[]` | `read_workspace` (evidence lookup only) | `verifier` |
| `writer` | Compose report blocks that restate verified claims only | verified claims, plan | `ReportBlock[]` with claim ids | none | `writer` |
| `memory_curator` | Propose durable memory items from verified claims | verified claims | `MemoryProposal[]` | `write_workspace` (proposal only) | `extractor` |

Tool classes and combination rule:

- `read_workspace`: workspace-scoped retrieval and evidence lookup.
- `fetch_external`: SSRF-hardened fetch and import, budgeted, allowed only for `web_researcher`.
- `write_workspace`: create proposals only (memory), allowed only for `memory_curator`.
- An agent that processes untrusted free text (`extractor`, `synthesizer`, `writer`) holds **no tools**. The agent holding `fetch_external` never sees raw page content beyond a bounded extract used to decide relevance.

## Shared agent state

`ResearchState` is a Pydantic model. It carries identifiers and small structured values; passage text is loaded by id inside the node that needs it and is never checkpointed.

| Field | Type | Writer | Notes |
|---|---|---|---|
| `run_id`, `workspace_id`, `user_id` | UUID | runtime | Immutable. Also in `RunContext`. |
| `question` | str | runtime | Original user input. |
| `plan` | `Plan` | planner | Sub-questions with ids, criteria, `needs_web` flag. |
| `retrieval` | map sub_question_id to `RetrievedSet` | retriever | Passage ids and scores only. |
| `web_imports` | list of `ImportedSource` | web_researcher | Document ids, URLs, fetch ids. |
| `draft_claims` | list of `DraftClaim` | extractor | Text, sub_question_id, evidence handles resolved to chunk ids. |
| `claims` | list of `Claim` | synthesizer, verifier | Status per claim. Merged by claim id. |
| `conflicts` | list of `Conflict` | synthesizer | Pairs of claim ids. |
| `report_blocks` | list of `ReportBlock` | writer | Blocks reference claim ids only. |
| `memory_proposals` | list of `MemoryProposal` | memory_curator | |
| `revision_round` | int | router | Bounded by `max_revision_rounds`. |
| `budget` | `BudgetState` | runtime | Steps, LLM calls, tokens, cost, fetches, deadline. |
| `status` | enum | runtime | `running`, `completed`, `partial`, `failed`, `cancelled`. |
| `errors` | list of `NodeError` | any | Typed, non-fatal errors recorded here. |

Rules:

- List fields use explicit reducers (append, or merge by id). A node returns a partial update and never rewrites fields it does not own.
- State is size-bounded; a schema snapshot test fails if state starts to include free text blobs.
- `RunContext` (not state) holds service handles: `LLMProvider`, `RetrievalService`, `CitationService`, `Fetcher`, `MemoryService`, clock, and tracing. It is passed to nodes and tools by the runtime.

## Routing

| From | Condition | To |
|---|---|---|
| `planner` | plan approval required for workspace | interrupt, then fan-out |
| fan-out | per sub-question | `retriever` |
| `retriever` | insufficient evidence, web allowed, fetch budget remains | `web_researcher`, then `retriever` |
| `retriever` | sufficient or web not allowed | `extractor` |
| `synthesizer` | always | `verifier` |
| `verifier` | unverified claims remain and `revision_round < max` | `retriever` with targeted sub-questions, increment round |
| `verifier` | no further improvement possible or rounds exhausted | `writer` (unverified claims excluded or labeled) |
| `writer` | always | `verifier` (report-level pass) |
| report pass | always | `memory_curator` |
| any | budget exhausted, deadline, or cancel flag | finalize with `partial` or `cancelled` |

Routing functions are pure over `ResearchState` and covered by unit tests.

## Budgets and limits

Per run, from configuration snapshot: max steps, LLM calls, total tokens, cost in USD, wall-clock time, web fetches, revision rounds, fan-out concurrency. Budget checks happen before each LLM call and tool call. On exhaustion the run finalizes as `partial` with a report containing only verified content and a visible statement of what was not completed.

## Human in the loop

- Optional plan approval, configured per workspace.
- URL approval when the user has not enabled automatic web research: the run interrupts with the candidate URLs, and resumes on approval or denial.
- Interrupts are persisted (checkpoint) and surfaced as run events. A run waiting for input has status `awaiting_input` and does not consume worker time.

## Persistence and resumability

- LangGraph PostgreSQL checkpointer keyed by `run_id` allows resuming after worker restarts.
- Nodes are written to be idempotent: before an LLM call or fetch, check whether the step result already exists for this node and input hash.
- The product timeline (`run_steps`, `run_events`) is separate from checkpoints and is the source of truth for the UI and audit.

## Prompt and output handling

- Prompt templates are versioned constants per agent. The version is recorded on every step.
- Instructions live in the system role. Untrusted passages go in labeled data blocks with evidence handles, preceded by a statement that the block contains data only.
- Structured output is validated with Pydantic. One bounded repair attempt, then a typed node error.
- Model output never supplies workspace ids, document ids to fetch, URLs to fetch without policy checks, quotes, page numbers or citation text.

## Observability

Each node execution is a span with `run_id`, `workspace_id`, node name, prompt version, provider, model, tokens, latency and cost. LLM calls are also sent to Langfuse with the run as the session. See [observability.md](observability.md).

## Failure handling

| Failure | Behavior |
|---|---|
| Provider transient error | Retry with backoff up to limit, then typed node error |
| Structured output invalid | One repair attempt, then typed node error |
| Retrieval returns nothing | Planner is told; report states that the workspace lacks evidence; no ungrounded answer |
| Verifier unavailable | Claims remain `unverified` and are not rendered as cited |
| Fetch blocked by policy | Recorded as event; run continues without that source |
| Worker crash | Resume from checkpoint |

## Evaluation hooks

The run's config snapshot, prompt versions and model roles allow replay on evaluation datasets. See `.agents/skills/evaluation/SKILL.md`.
