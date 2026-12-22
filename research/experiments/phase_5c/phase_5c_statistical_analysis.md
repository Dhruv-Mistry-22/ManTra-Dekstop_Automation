# Phase 5C Statistical Analysis (`N = 124` Challenge Set)

## 1. 95% Bootstrap Confidence Intervals (`1,000` Resamples, `seed=202603`)

| System | Accuracy (95% CI) | Macro-F1 (95% CI) |
|---|---|---|
| **Baseline A (Keyword)** | `[0.3790, 0.5565]` | `[0.3097, 0.4861]` |
| **Baseline B (TF-IDF + SVM)** | `[0.6855, 0.8306]` | `[0.5394, 0.7498]` |
| **Baseline C (MiniLM Raw)** | `[0.6855, 0.8306]` | `[0.4991, 0.6971]` |
| **System A (Original)** | `[0.4433, 0.6129]` | `[0.2847, 0.4199]` |
| **System B (Frozen)** | `[0.6855, 0.8306]` | `[0.6321, 0.8076]` |
| **System B-Safe (Routed)** | `[0.6933, 0.8387]` | `[0.7001, 0.8696]` |

## 2. Paired Exact McNemar's Tests vs. Frozen System B (`m = 4` Bonferroni)
- **Baseline A vs System B:** `1` vs `37` discordant → $p_{\text{exact}} = 2.84 \times 10^{-10}$, $p_{\text{bonf}} = 1.14 \times 10^{-9}$ (**Significant**).
- **System A vs System B:** `7` vs `35` discordant → $p_{\text{exact}} = 1.51 \times 10^{-5}$, $p_{\text{bonf}} = 6.04 \times 10^{-5}$ (**Significant**).
- **Baseline B vs System B:** `18` vs `18` discordant → $p_{\text{bonf}} = 1.0000$ (Not significant on aggregate Accuracy, though System B leads on Macro-F1 `0.7320` vs `0.6288` and negation/context slices).
- **Baseline C vs System B:** `15` vs `15` discordant → $p_{\text{bonf}} = 1.0000$ (Not significant on aggregate Accuracy, though System B leads on Macro-F1 `0.7320` vs `0.5923`).

*Exploratory Caveat:* Per-category slices (`n = 10..12`) are exploratory and lack power for per-category significance claims.
