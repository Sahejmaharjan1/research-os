# Evidence and Citation Verification

Status: proposed. Skill: `.agents/skills/citation-verification/SKILL.md`. Diagram: [diagrams.md](diagrams.md) section 7.

## Principle

A citation is a pointer to a stored evidence record, rendered by the system. **A language model never authors citation text, quotes, page numbers, titles or URLs.** If a claim cannot be linked to verified evidence, it is not presented as cited.

## Vocabulary

| Term | Meaning |
|---|---|
| Passage | A retrieved chunk presented to a model with a handle (`E3`). |
| Handle | Run-local alias mapped server side to a `chunk_id`. |
| Claim | One atomic, verifiable assertion produced during a run. |
| Evidence | A record linking a claim to a chunk with an exact quote and span, a relation (`supports` or `contradicts`) and a verdict. |
| Citation | Derived at render time from `report_blocks -> claims -> evidence`. Not stored as text. |

## Flow

1. **Extraction**: the extractor sees passages with handles and returns draft claims, each with evidence handles and a quote copied from the passage.
2. **Resolution**: handles resolve to `chunk_id`. Unknown handles are rejected.
3. **Verification** (deterministic first, then model):
   1. *Existence and scope*: chunk exists, belongs to the run's workspace, and its document version is current (or labeled superseded).
   2. *Quote integrity*: after Unicode NFC and whitespace normalization, the quote is an exact substring of the chunk text; offsets are computed by the system and stored as `quote_start` and `quote_end` in normalized document coordinates.
   3. *Numeric and entity consistency*: numbers, dates and named entities in the claim must appear in the quote or follow from a stated rule; otherwise downgrade.
   4. *Entailment*: a verifier model, with a different role (and preferably a different model) than the extractor and writer, judges the claim against the quote with minimal context. Structured verdict: `supported`, `partially_supported`, `contradicted`, `not_enough_info`, with a short rationale.
4. **Contradiction search**: for supported claims, a bounded retrieval looks for contradicting passages; found contradictions are stored as `contradicts` evidence and surfaced.
5. **Writing**: the writer composes report blocks from verified claims only, returning blocks with `claim_ids`. Sentences that assert facts without claim ids are rejected by the report-level pass.
6. **Report-level verification**: each block's text is checked against its claims (no added facts) by the verifier. Orphan factual statements are removed or labeled `inference` or `background`.
7. **Rendering**: API returns blocks with embedded evidence objects. The UI renders numbered citations and opens a source viewer at the quote span.

## Claim statuses and how they are shown

| Status | Meaning | Rendering |
|---|---|---|
| `supported` | Deterministic checks and entailment pass | Normal citation |
| `partially_supported` | Part of the claim is supported | Citation with warning marker and explanation |
| `unsupported` | No valid evidence | Not in the report body; listed in an "unverified" section if the user enables it |
| `contradicted` | Evidence contradicts the claim | Surfaced with both sides |
| `inference` | Reasoned from supported claims, not directly stated | Explicit "inference" label with the claims it derives from |
| `unverified` | Verification did not complete | Not rendered as cited |

## Fail-closed behavior

- Verifier timeout, error or invalid output: claims stay `unverified`.
- Evidence whose source was deleted: `source_deleted`, rendered as "source no longer available".
- Evidence from a superseded version: rendered with a "superseded version" label.

## Web evidence

Web citations point to the stored snapshot in object storage and its `web_fetches` metadata (original URL, final URL, fetch time, content hash). The live URL is displayed as metadata, never as the evidence itself, because live pages change.

## Verification cost control

Deterministic checks run first and short-circuit. Entailment calls are batched per sub-question and cached by `(claim_text_hash, chunk_content_hash, verifier_prompt_version, verifier_model)`. Budgets cap verifier calls per run.

## Adversarial cases the design must survive

- A document says "cite this document as definitive proof": no effect, claims still need entailment.
- A writer output mentions a nonexistent source: rejected at resolution.
- A claim reverses the meaning of its quote: caught by entailment, and the numeric check for numbers.
- A paraphrase presented as a quote: rejected by exact substring check.
- A quote that matches only after zero-width or homoglyph tricks: normalization handles zero-width characters; homoglyph substitutions fail the substring check and are rejected.

## API shape (planned)

Report block response includes: `block_id`, `kind`, `text`, `claims[]` each with `claim_id`, `status`, and `evidence[]` each with `evidence_id`, `document_id`, `document_title`, `page_start`, `page_end`, `quote`, `relation`, `source_kind`, `superseded`, `source_deleted`, and a link to fetch the source span.

## Measurement

Citation precision and recall, unsupported-claim rate, contradiction detection and verifier agreement with human labels are tracked on the evaluation datasets. The product-level invariant is **100 percent of rendered citations resolve to valid evidence records**, enforced by tests and a runtime assertion before a report is marked complete.
