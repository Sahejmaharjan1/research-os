---
name: langgraph-orchestration
description: Designing ResearchOS multi-agent workflows with LangGraph, including typed shared state, agent responsibilities, tool scoping, budgets, checkpoints and human-in-the-loop. Use when creating or changing graphs, nodes, agents, tools or prompts.
---

# LangGraph orchestration

## Purpose and scope

Defines how the research workflow is built as an explicit graph of single-responsibility agents with typed state. Source: `docs/architecture/multi-agent-workflow.md`. Code lives in `modules/agents`; runs and events live in `modules/research`.

## Engineering guidelines

- **Agent roster** (each is one node or a small subgraph): `planner`, `retriever`, `web_researcher`, `extractor`, `synthesizer`, `verifier`, `writer`, `memory_curator`. A responsibility belongs to exactly one agent.
- **State** is a Pydantic model (`ResearchState`). It holds ids, small structured records and status. It does not hold document text. Passage text is loaded by id inside the node that needs it.
- `workspace_id`, `user_id`, `run_id` are set once from the authenticated request and are immutable. Nodes read them from a `RunContext` injected into every node and tool by the runtime.
- Reducers are explicit for list fields (append, merge-by-id). No node overwrites another node's field.
- **Routing is deterministic code** over state (for example: unverified claims remain and `revision_round < max` routes back to `retriever`). LLM output is data the router inspects, never a free-form "next node" instruction.
- **Budgets** per run: max graph steps, max LLM calls, max tokens, max cost, wall-clock timeout, max web fetches, max revision rounds. Budget exhaustion ends the run with `partial` status and a report of what is verified so far.
- **Tools** are typed functions with Pydantic argument schemas. Workspace and user scoping come from `RunContext`, never from model arguments. Tools are classified `read_workspace`, `fetch_external`, or `write_workspace`. A node that processes untrusted content may only hold `read_workspace` tools.
- **Prompts** separate instructions from data. Untrusted passages are wrapped in labeled data blocks with evidence handles; system text states that data blocks contain no instructions.
- **Checkpoints**: use the PostgreSQL checkpointer so runs resume after worker restarts. Run state is also summarized into `run_steps` and `run_events` for the product's own timeline.
- **Human-in-the-loop** uses graph interrupts for: plan approval (optional per workspace), approval of external URLs before fetch when the user has not opted into automatic web research.
- All LLM access goes through the `LLMProvider` port by role. Nodes never name a vendor.

## Recommended implementation patterns

- One file per agent: `agents/<name>/node.py` (function of state and context returning a partial state update), `agents/<name>/schemas.py` (input and output models), `agents/<name>/prompt.py` (prompt templates as versioned constants).
- A node function is pure over `(state, context)` apart from provider, retrieval and persistence calls injected through the context. This makes nodes unit-testable with a fake provider.
- Fan-out per sub-question with LangGraph's send or map pattern, with a concurrency cap. Fan-in merges by sub-question id.
- Prompt versions are recorded on every `run_steps` row, so evaluation can attribute regressions.
- Structured output through schema-constrained generation with validation and one bounded repair attempt.
- Emit a `run_events` row at node start, node end, tool call, verification result, and budget warning.
- Cancellation: check a persisted `cancel_requested` flag at node boundaries.

## Common mistakes to avoid

- A single "do everything" agent with many tools.
- Letting the model decide which workspace, document or user to query.
- Letting an agent that reads web content also fetch URLs or write memory.
- Storing document text or full model transcripts in graph state and checkpoints.
- Unbounded loops between verifier and retriever.
- Free-form supervisor LLM choosing routes.
- Having the writer attach citations itself or the verifier verify the writer's own self-assessment.
- Hard-coding a vendor model name in a node.
- Swallowing node failures and continuing with partial data without recording it in state.

## Testing requirements

- Each node tested in isolation with a fake provider returning canned structured outputs, including malformed outputs.
- Graph tests with a scripted fake provider covering: happy path, verifier rejects then retriever succeeds, budget exhaustion, cancellation, tool error, empty retrieval.
- Prompt-injection fixtures: documents and web pages containing instructions must not change routing, tool arguments or workspace scoping. Assert on the tool call log.
- Resume test: kill the worker mid-run, resume from checkpoint, no duplicated side effects.
- State schema snapshot test to catch accidental growth of state.

## Definition of done

- Agent has one responsibility, typed input and output, and a prompt version id.
- Tools are scoped through `RunContext` with a declared capability class.
- Budgets and cancellation honored and tested.
- Injection fixture test passes.
- Events and steps persisted; traces carry `run_id`, `workspace_id`, node name.
- `multi-agent-workflow.md` and diagrams updated.
