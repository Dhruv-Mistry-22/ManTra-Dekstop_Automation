# Phase 4 Statistical Analysis

## 1. 95% Bootstrap Confidence Intervals (`1,000` Resamples, `seed=202602`)

| System | Accuracy (95% CI) | Macro F1 (95% CI) |
|---|---|---|
| **Baseline A (Keyword)** | `[0.5380, 0.6793]` | `[0.4726, 0.6229]` |
| **Baseline B (TF-IDF + SVM)** | `[0.3967, 0.5380]` | `[0.4124, 0.5654]` |
| **Baseline C (MiniLM Raw)** | `[0.5326, 0.6630]` | `[0.4322, 0.5801]` |
| **System A (Original)** | `[0.4674, 0.6088]` | `[0.3333, 0.4598]` |
| **System B (Candidate)** | `[0.8043, 0.8967]` | `[0.6878, 0.8329]` |

## 2. Paired Exact McNemar's Test vs. System B (`N = 184`)

| Comparison (`A` vs `System B`) | `A` Right / `B` Wrong | `A` Wrong / `B` Right | Discordant Pairs | Exact $p$-value | Significant ($\alpha=0.05$) |
|---|---:|---:|---:|---:|---|
| Baseline A vs System B | 11 | 55 | 66 | `< 1e-6` (`0.0`) | **Yes** |
| Baseline B vs System B | 12 | 83 | 95 | `< 1e-6` (`0.0`) | **Yes** |
| Baseline C vs System B | 14 | 61 | 75 | `< 1e-6` (`0.0`) | **Yes** |
| System A vs System B | 10 | 68 | 78 | `< 1e-6` (`0.0`) | **Yes** |

## 3. Sample-Size Limitations
- While aggregate paired differences on `N=184` are highly significant ($p < 0.05$), individual sparse slices (`n=3..7`) lack statistical power for per-slice significance claims, and `v0.2.0-candidate` remains `candidate_unreviewed` programmatically generated data.
