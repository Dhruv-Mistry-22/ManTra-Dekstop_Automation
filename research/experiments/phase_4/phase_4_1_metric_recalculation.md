# Phase 4.1 Metric Recalculation Audit

Recalculated all metrics directly from `research/experiments/phase_4/predictions/*.jsonl` against `research/datasets/native_mantra_v2/test.jsonl` (`N = 184`).

| System | Accuracy (Recalc / Rep) | Macro P | Macro R | Macro F1 | Weighted F1 | Coverage | Ambig Rate | Exact Match? |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| `baseline_a_keyword` | 0.6141 / 0.6141 | 0.6372 | 0.5696 | 0.5747 | 0.6159 | 0.8641 | 0.0000 | **MATCH** |
| `baseline_b_tfidf_svm` | 0.4674 / 0.4674 | 0.5391 | 0.5263 | 0.5194 | 0.4595 | 0.9783 | 0.0109 | **MATCH** |
| `baseline_c_minilm_raw` | 0.5978 / 0.5978 | 0.5577 | 0.5430 | 0.5232 | 0.5880 | 0.9783 | 0.0163 | **MATCH** |
| `system_a_original` | 0.5380 / 0.5380 | 0.4098 | 0.4293 | 0.4011 | 0.4964 | 0.8967 | 0.1033 | **MATCH** |
| `system_b_candidate` | 0.8533 / 0.8533 | 0.8209 | 0.7813 | 0.7832 | 0.8516 | 0.9239 | 0.0543 | **MATCH** |

Confusion matrix sums equal `184` for all 5 systems; zero metric discrepancies found.
