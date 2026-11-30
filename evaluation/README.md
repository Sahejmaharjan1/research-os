# evaluation

Offline quality evaluation for retrieval, citation faithfulness and end-to-end research runs. Skill: `.agents/skills/evaluation/SKILL.md`.

- `datasets/<name>/`: versioned corpus manifests, `questions.jsonl`, `labels.jsonl`, `dataset.json`, README with license notes.
- `experiments/<yyyy-mm-dd>-<slug>/`: `config.json`, `metrics.json`, `results.jsonl`, `summary.md`.

Evaluation is not a substitute for tests. Tests gate correctness; evaluation tracks quality and guards regressions. No datasets exist yet; the first is created in milestone M4.
