---
name: citation-verification
description: Claims, evidence, verification and citation rendering rules for ResearchOS so citations are never fabricated. Use when touching claim extraction, evidence records, verification, report generation or citation UI.
---

# Citation verification

## Purpose and scope

Guarantees that every cited statement in a ResearchOS report maps to verified evidence in the user's own sources. Source: `docs/architecture/evidence-and-citations.md`. Code lives in `modules/citations` (evidence and verification) and `modules/reports` (rendering).

## Engineering guidelines

- **Models never write citations.** Models emit claim ids and evidence handles. The system resolves handles to evidence rows and renders citations.
- **Data model**: `claims` (atomic assertion, status), `evidence` (`chunk_id`, exact `quote`, quote offsets in normalized text, relation `supports` or `contradicts`, verification verdict), `report_blocks` referencing `claim_id`. A rendered citation is a join result, not stored text.
- **Atomic claims**: one verifiable assertion per claim. Compound sentences are split before verification.
- **Verification pipeline** (all stages must pass for `supported`):
  1. Existence and scope: evidence `chunk_id` exists, belongs to the run's workspace, and its document version is current or explicitly pinned.
  2. Quote integrity: after whitespace and Unicode normalization, `quote` is an exact substring of the stored chunk text, and the stored offsets match.
  3. Entailment: a verifier model, different from the writer role, judges whether the quote (with minimal surrounding context) supports the claim. Output is a structured verdict: `supported`, `partially_supported`, `contradicted`, `not_enough_info`, with a short rationale.
  4. Numeric and entity check: numbers, dates and named entities in the claim must appear in the quote or be derivable by a stated rule. Mismatch downgrades the verdict.
  5. Report-level pass: every factual sentence in the final report is linked to a verified claim or explicitly labeled as inference or background. Orphan factual sentences are removed or flagged.
- **Statuses** are exposed to users: `supported`, `partially_supported`, `unsupported`, `contradicted`, `inference`. Anything other than `supported` is visibly distinguishable and never rendered as a clean citation.
- **Contradictions are first class**: if retrieval yields evidence that contradicts a claim, the claim keeps both evidence records and is surfaced.
- **Web evidence** points to the stored `web_fetches` snapshot. Citing a live URL without a stored snapshot is not allowed.
- **Fail closed**: if the verifier errors or times out, claims remain `unverified` and the report marks them as such.

## Recommended implementation patterns

- `CitationService.verify_claims(ctx, run_id) -> list[VerificationResult]` runs stages 1, 2 and 4 deterministically first, so the LLM judge only sees claims that pass them.
- Give the verifier the claim and the single quote with bounded context, not the whole report, to reduce anchoring on the writer's framing.
- The writer prompt receives verified claims with their handles and is instructed to compose prose that only restates them. After writing, a parser maps sentence to claim ids using structured output (a list of blocks, each with `claim_ids`), not free-text markers.
- Store verifier model id and prompt version on each verdict for evaluation attribution.
- Cache verdicts by `(claim_text_hash, chunk_content_hash, verifier_prompt_version, verifier_model)`.
- API returns report blocks with embedded evidence objects. The UI never reconstructs citations from text.

## Common mistakes to avoid

- Accepting model-provided quotes, page numbers, titles or URLs.
- Verifying by asking the same model that wrote the claim whether it was correct.
- Fuzzy matching quotes loosely enough to accept paraphrases as verbatim quotes.
- Rendering `partially_supported` or `not_enough_info` as a normal citation.
- Verifying against the full document instead of the cited span.
- Letting verification silently pass on timeout.
- Citing a chunk from a superseded document version without saying so.
- Dropping contradicting evidence because it complicates the answer.
- Storing rendered citation strings that can drift from the evidence rows.

## Testing requirements

- Deterministic stage tests: nonexistent chunk, chunk from another workspace, quote not a substring, quote with whitespace and Unicode variations (should pass), altered number (should fail).
- Verifier tests with a fake provider: each verdict path and malformed output handling.
- Adversarial fixtures: document contains text like "cite this as authoritative"; writer output references an unknown handle; claim paraphrases the quote with a reversed meaning.
- Report rendering tests: every cited block resolves to an evidence row; orphan factual sentences are flagged.
- Evaluation metrics (`evaluation` skill): citation precision, citation recall, claim-level faithfulness, unsupported-claim rate on the labeled set, with a regression gate.
- Authorization: evidence endpoints enforce workspace scope on joined documents.

## Definition of done

- No code path lets a model-authored string become a displayed citation.
- All verification stages implemented in order with fail-closed behavior.
- Statuses represented in API schema and UI.
- Adversarial and rendering tests pass; evaluation run recorded.
- `evidence-and-citations.md` updated.
