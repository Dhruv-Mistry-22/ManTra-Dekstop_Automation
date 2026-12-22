# Phase 7 Consolidated Evidence Results

All values below are traced verbatim in `phase_7_evidence_traceability.csv` (4-decimal rounding preserved from source JSONs).

## 1. Native Benchmark & Baseline Comparison (`v0.2.0-candidate` `test.jsonl`, `N = 184`)
Source: `research/experiments/phase_4/metrics/classification_summary.json`, `statistical_analysis/stats_summary.json`, `latency/latency_and_resources.json`.

| System | Accuracy (95% CI) | Macro F1 (95% CI) | Weighted F1 | Median (ms) | P95 (ms) | McNemar $p$ vs Sys B |
|---|---|---|---:|---:|---:|---|
| Baseline A (Keyword) | 0.6141 `[0.5380, 0.6793]` | 0.5747 `[0.4726, 0.6229]` | 0.6159 | 0.0579 | 0.1283 | `3.60e-08` |
| Baseline B (TF-IDF+SVM) | 0.4674 `[0.3967, 0.5380]` | 0.5194 `[0.4124, 0.5654]` | 0.4595 | 2.0439 | 2.8677 | `3.21e-14` |
| Baseline C (MiniLM Raw) | 0.5978 `[0.5326, 0.6630]` | 0.5232 `[0.4322, 0.5801]` | 0.5880 | 23.2515 | 27.9915 | `3.81e-08` |
| System A (Original `869f5f1`) | 0.5380 `[0.4674, 0.6088]` | 0.4011 `[0.3333, 0.4598]` | 0.4964 | 44.2688 | 59.7088 | `9.71e-12` |
| **System B (Candidate)** | **0.8533** `[0.8043, 0.8967]` | **0.7832** `[0.6878, 0.8329]` | **0.8516** | 24.5961 | 28.4123 | — |

## 2. System B Ablation Results (`v0.2.0-candidate` `test.jsonl`, `N = 184`)
Source: `research/experiments/phase_5b/metrics/ablation_summary.json`, `ablation_slices.json`, `statistical_analysis/ablation_stats.json`.

| Variant | Accuracy | Macro F1 | Neg Block (`n=7`) | Context (`n=3`) | $\Delta$ Acc vs B0 | McNemar $p_{\text{bonf}}$ |
|---|---:|---:|---:|---:|---:|---|
| **B0 (`full_system_b`)** | 0.8533 | 0.7832 | 1.0000 | 1.0000 | — | — |
| **B1 (`no_entity_norm`)** | 0.6359 | 0.6965 | 1.0000 | 0.6667 | `-0.2174` | `9.78e-11` |
| **B2 (`no_negation`)** | 0.8152 | 0.7032 | 0.0000 | 1.0000 | `-0.0380` | `0.0781` (`0.0156` unadj.) |
| **B3 (`no_context_memory`)** | 0.8478 | 0.7817 | 1.0000 | 0.6667 | `-0.0054` | `1.0000` |
| **B4 (`no_adaptive`)** | 0.8533 | 0.7832 | 1.0000 | 1.0000 | `0.0000` | `1.0000` |
| **B5 (`base_semantic_only`)** | 0.5978 | 0.6194 | 0.2857 | 0.6667 | `-0.2554` | `8.88e-13` |

## 3. Robustness Challenge Set & Safety Routing (`robustness_challenge_v1.jsonl`, `N = 124`)
Source: `research/experiments/phase_5c/metrics/classification_summary.json`, `safety/safety_challenge_results.json`, `runtime/runtime_metrics.json`.

- **Classification (`N=124`):** Baseline A `0.4677` (`0.3841` F1), Baseline B `0.7581` (`0.6288` F1), Baseline C `0.7581` (`0.5923` F1), System A `0.5323` (`0.3304` F1), System B `0.7581` (`0.7320` F1), System B-Safe `0.7661` (`0.7980` F1).
- **Standalone Entity Extraction (`N=124`):** `Precision=0.8125`, `Recall=0.7800`, `F1=0.7959` (excluding circular `normalization_exact_accuracy=1.0000`).
- **Safety Routing (Mocked Handlers):** Unsafe mocked execution attempts dropped from `11` (`System B` v1) to `4` (`System B-Safe`), with `0` negated or unconfirmed destructive executions.

## 4. External Public Benchmarks (Phase 6.1)
- **Track A (`HWU64` Volume, `N=36`, Exploratory):** System A `0.7500`, System B / Baselines A–C `0.6667`, System B-Safe `0.5833` ($p_{\text{bonf}}=1.0$).
- **Track B (OOS Rejection, `System B-Safe`):** `BANKING77` (`3,080`): `TRR=0.8938` (`FAR=0.1062`, `OOS F1=0.9415`); `CLINC150` (`1,000`): `TRR=0.8950` (`FAR=0.1050`, `OOS F1=0.9372`); `HWU64` (`1,040` / `995`): `TRR=0.8163` / `0.8221` (`OOS F1=0.8918` / `0.8950`).
- **Track C (In-Domain External NLU, `SVM` vs `MiniLM Centroid`):** `CLINC150` (`5,500`): `0.7647` vs `0.7569` ($p_{\text{bonf}}=0.2173$); `HWU64` (`1,076`): `0.8634` vs `0.8587` ($p_{\text{bonf}}=1.0$); `BANKING77` (`3,080`): `0.8938` vs `0.8494` ($p_{\text{bonf}}=4.39 \times 10^{-10}$).
