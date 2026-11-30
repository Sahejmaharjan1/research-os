# ADR-0005: Own thin LLM provider port

- Status: Accepted
- Date: 2026-11-30
- Related: [system-overview](../architecture/system-overview.md), [observability](../architecture/observability.md)

## Context

OpenAI, Anthropic and Google Gemini must be interchangeable. Callers need structured output, usage accounting and error normalization. Features differ across vendors (structured output mechanisms, token accounting, rate limit semantics).

## Decision

Define small ports in `modules/llm`: `LLMProvider` (structured generation by capability role), `Embedder`, `Reranker`. Implement one adapter per vendor using the vendor SDKs, which are imported only in adapters. Callers request roles (`planner`, `extractor`, `synthesizer`, `verifier`, `writer`), and configuration maps roles to provider and model. Structured output is validated with Pydantic at the port boundary. The adapter layer is the single point for retries, timeouts, usage and cost accounting, and telemetry.

## Consequences

- Swapping a provider or model per role is configuration.
- We own a small amount of adapter code and must track vendor API changes.
- The port exposes the lowest-common-denominator feature set; vendor-specific features need an explicit extension decision.
- A fake provider enables deterministic tests.

## Alternatives considered

- LiteLLM or a similar gateway library: fewer adapters to write but a large dependency surface, opaque behavior in error and usage handling, and another place secrets flow through.
- LangChain model wrappers: tie the domain to LangChain abstractions beyond what LangGraph needs.
- Single vendor: contradicts requirements.

## Validation

Shared adapter contract tests (fake and real). Revisit if adapter maintenance cost exceeds the cost of adopting a gateway.
