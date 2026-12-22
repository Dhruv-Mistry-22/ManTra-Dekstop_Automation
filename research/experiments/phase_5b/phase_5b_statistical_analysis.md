# Phase 5B Statistical Analysis (`B1`–`B5` Paired vs `B0`)

1,000 paired bootstrap resamples (`seed=202602`) and exact McNemar's tests (`m = 5` Bonferroni correction) on `N = 184` test records:

| Variant | $\Delta$ Accuracy vs `B0` | 95% Diff CI | Macro-F1 Diff CI | `B0`+/`Var`- vs `B0`-/`Var`+ | Exact $p$ | Bonferroni $p$ ($5\times$) | Sig ($\alpha=0.05$)? |
|---|---:|---|---|---|---:|---:|---|
| **B1 (`no_entity_norm`)** | `-0.2174` | `[-0.2826, -0.1576]` | `[-0.1280, -0.0593]` | `41` vs `1` | `1.96e-11` | `9.78e-11` | **Yes** |
| **B2 (`no_negation`)** | `-0.0380` | `[-0.0707, -0.0163]` | `[-0.0992, -0.0507]` | `7` vs `0` | `0.0156` | `0.0781` | No (post-Bonf) |
| **B3 (`no_context_memory`)** | `-0.0054` | `[-0.0163, 0.0000]` | `[-0.0055, 0.0000]` | `1` vs `0` | `1.0000` | `1.0000` | No |
| **B4 (`no_adaptive`)** | `0.0000` | `[0.0000, 0.0000]` | `[0.0000, 0.0000]` | `0` vs `0` | `1.0000` | `1.0000` | No |
| **B5 (`base_semantic_only`)** | `-0.2554` | `[-0.3207, -0.1902]` | `[-0.2090, -0.1208]` | `48` vs `1` | `1.78e-13` | `8.88e-13` | **Yes** |

*Limitations:* `v0.2.0-candidate` remains `candidate_unreviewed`, and small `negation` (`n=7`) and `context_required` (`n=3`) slices limit statistical power under 5-way Bonferroni correction.
