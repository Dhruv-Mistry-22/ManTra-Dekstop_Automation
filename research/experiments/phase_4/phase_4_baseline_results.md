# Phase 4 Baseline Results Summary

Evaluated identically on the held-out `test` split (`N = 184`, `v0.2.0-candidate`):

| System | Accuracy | Macro Precision | Macro Recall | Macro F1 | Weighted F1 | Coverage | Ambiguous Rate |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Baseline A (Keyword Rules)** | 0.6141 | 0.6372 | 0.5696 | 0.5747 | 0.6159 | 0.8641 | 0.0000 |
| **Baseline B (TF-IDF + LinearSVC)** | 0.4674 | 0.5391 | 0.5263 | 0.5194 | 0.4595 | 0.9783 | 0.0109 |
| **Baseline C (MiniLM Raw, no norm)** | 0.5978 | 0.5577 | 0.5430 | 0.5232 | 0.5880 | 0.9783 | 0.0163 |
| **System A (Original ManTra)** | 0.5380 | 0.4098 | 0.4293 | 0.4011 | 0.4964 | 0.8967 | 0.1033 |
| **System B (Research Candidate)** | **0.8533** | **0.8209** | **0.7813** | **0.7832** | **0.8516** | 0.9239 | 0.0543 |

Machine-readable outputs: `metrics/classification_summary.json`, `predictions/*.jsonl`.
