---
name: evaluation
description: Offline evaluation of ResearchOS retrieval, citation faithfulness and agent workflows with versioned datasets, metrics, experiment records and regression gates. Use when adding datasets or metrics, or when changing chunking, embeddings, ranking, prompts or verification.
---

# Evaluation

## Purpose and scope

Makes quality changes measurable. Covers `evaluation/datasets` (inputs and labels) and `evaluation/experiments` (recorded runs). Evaluation is separate from tests: tests gate correctness, evaluation tracks quality.

## Engineering guidelines

- **Three evaluation levels**:
  1. Retrieval: given a question and a fixed corpus, are the labeled relevant chunks or spans retrieved? Metrics: recall@k (k = 5, 10, 20), MRR, nDCG@10, plus latency.
  2. Citation and faithfulness: given claims and evidence, does verification agree with human labels? Metrics: citation precision, citation recall, unsupported-claim rate, contradiction detection rate, verifier agreement with labels.
  3. End-to-end research: given a question and corpus, is the report correct, complete and fully grounded? Metrics: rubric-based correctness and coverage, faithfulness, citation validity (must be 100 percent of rendered citations valid), cost, latency, steps.
- **Datasets** are versioned files under `evaluation/datasets/<name>/` with `README.md`, `corpus/` (source documents or manifests with license notes), `questions.jsonl`, `labels.jsonl`, and a `dataset.json` containing version and checksums. Use only documents you may redistribute, or reference them by manifest.
- Question record fields: `id`, `question`, `type` (factual, multi-hop, comparison, numeric, unanswerable, adversarial), `relevant` (document id plus character span or chunk anchor), `reference_answer` (optional), `notes`.
- Include **unanswerable** and **adversarial** questions (prompt injection inside documents, near-duplicate documents, contradictory sources). The system must abstain or flag, not hallucinate.
- **Experiments** record: git commit, dataset name and version, full configuration (chunker, embedding model and dimension, k values, RRF k, reranker, prompt versions, provider and model per role), metrics, per-question results, and date. Store under `evaluation/experiments/<yyyy-mm-dd>-<slug>/` with `config.json`, `metrics.json`, `results.jsonl`, `summary.md`.
- LLM-as-judge is allowed for rubric scoring only with a model different from the system under test, a fixed judge prompt version, and spot-check agreement with human labels on a sample.
- Baselines: each metric has a committed baseline. A regression beyond a stated tolerance fails the evaluation gate.

## Recommended implementation patterns

- Evaluation runner lives in `apps/api` as a CLI that uses the same services as production (`RetrievalService`, `CitationService`, graph), not a re-implementation.
- Corpus for evaluation is ingested into an isolated workspace in a throwaway database.
- Make runs reproducible: fixed seeds, pinned prompts, recorded provider and model, temperature zero where possible. Accept and report variance for LLM-judged metrics by running multiple trials.
- Report confidence intervals or at least per-slice breakdowns (by question type), because an average hides regressions in multi-hop and numeric questions.
- Start with a small hand-labeled set (50 to 100 questions) and grow it from real failures.

## Common mistakes to avoid

- Evaluating on the corpus used to tune parameters without a held-out slice.
- Changing the dataset and the system in the same experiment.
- Reporting a single aggregate score.
- Letting the system under test judge itself.
- Skipping unanswerable and adversarial questions.
- Committing proprietary documents.
- Recording results without configuration, making them unreproducible.
- Treating evaluation as a one-time milestone.

## Testing requirements

- Metric functions have unit tests with hand-computed examples (recall@k, MRR, nDCG).
- Dataset validator tests: schema, unique ids, labels reference existing documents and valid spans.
- Runner smoke test on a tiny dataset with fake providers in CI. Full evaluation runs are manual or scheduled, and not part of the per-commit gate unless cheap.

## Definition of done

- Dataset versioned with README, license notes and validated schema.
- Experiment directory contains config, metrics, per-question results and summary.
- Comparison to baseline documented, with per-slice results.
- Regression tolerance respected or the change explicitly justified in the PR and an ADR when it alters defaults.
