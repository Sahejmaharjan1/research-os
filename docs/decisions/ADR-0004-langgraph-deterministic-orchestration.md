# ADR-0004: LangGraph with typed state and deterministic routing

- Status: Accepted
- Date: 2026-11-30
- Related: [multi-agent-workflow](../architecture/multi-agent-workflow.md), `.agents/skills/langgraph-orchestration/SKILL.md`

## Context

Research workflows need multiple steps (plan, retrieve, extract, verify, write), loops with limits, interrupts for human approval, resumability and tracing. A free-form agent loop is hard to test, budget and secure against injection.

## Decision

Use LangGraph to define a graph of single-responsibility agents sharing a typed Pydantic state that holds ids and small structures. Routing is deterministic code over state. LLM output is data, not control flow. Runs have hard budgets. Checkpoints use the PostgreSQL checkpointer. Scope (`workspace_id`, `user_id`) comes from an injected `RunContext`, never from model-visible arguments.

## Consequences

- Graph behavior is testable with a scripted fake provider.
- Budgets, cancellation and resumption are first-class.
- Less autonomy than a free-form agent; new behaviors require graph changes.
- Dependency on LangGraph's API stability; node logic is kept in plain functions to limit lock-in.
- A single-pass baseline (M5) must exist so the graph's added complexity is justified by evaluation.

## Alternatives considered

- Hand-rolled state machine: more control and fewer dependencies, but re-implements checkpointing, interrupts and streaming.
- Free-form tool-calling agent loop: simplest to start, hardest to bound and secure.
- Other frameworks (CrewAI, AutoGen): weaker explicit-state and persistence story for this use.

## Validation

Graph tests, injection tests, M6 evaluation versus the M5 baseline. Revisit if LangGraph constraints block requirements.
