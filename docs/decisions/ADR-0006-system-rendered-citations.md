# ADR-0006: System-rendered, verified citations

- Status: Accepted
- Date: 2026-11-30
- Related: [evidence-and-citations](../architecture/evidence-and-citations.md), `.agents/skills/citation-verification/SKILL.md`

## Context

The product promise is that users can trust cited claims. LLMs fabricate or misattribute citations when asked to write them. Verification by the generating model is unreliable.

## Decision

- Models never produce citation text, quotes, titles, URLs or page numbers. They reference evidence handles, which the system resolves to `chunk_id` records.
- Evidence records store the exact quote and offsets; quote integrity is checked as an exact substring of stored chunk text after deterministic normalization.
- Verification runs deterministic checks first, then an entailment judgment by a verifier role separate from the extractor and writer.
- Reports are structured blocks referencing claim ids; citations are derived by joins at render time.
- Fail closed: unverified or failed verification means no citation is displayed as supported.
- Invariant: 100 percent of rendered citations resolve to valid evidence records.

## Consequences

- Fabricated citations are structurally impossible; wrong-but-real citations are reduced by entailment and numeric checks, with residual risk measured by evaluation.
- More structured prompts and richer UI work.
- Extra LLM calls and latency for verification; controlled by short-circuiting, caching and budgets.
- Quotes must come from stored chunk text, which constrains chunk and normalization changes (offsets are versioned).

## Alternatives considered

- Ask the model to cite and post-hoc check links: allows fabricated text to reach users on check failures or gaps.
- Self-consistency verification by the same model: shares failure modes.
- Embedding similarity as verification: cannot detect negation or numeric errors.

## Validation

Adversarial citation tests, rendering tests, evaluation of citation precision and recall, verifier agreement with human labels.
