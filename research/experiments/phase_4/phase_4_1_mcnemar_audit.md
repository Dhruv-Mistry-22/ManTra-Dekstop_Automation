# Phase 4.1 McNemar Statistical Audit

Recalculated exact paired McNemar's tests (`scipy.stats.binomtest`) directly from saved predictions (`N = 184` identical test IDs), plus Bonferroni correction for `m = 4` comparisons:

| Pair (`A` vs `System B`) | `A` Right / `B` Wrong | `A` Wrong / `B` Right | Discordant | Exact $p$-value | Bonferroni $p$-value ($4\times$) | Report Match? |
|---|---:|---:|---:|---|---|---|
| `baseline_a_keyword` vs `system_b_candidate` | 11 | 55 | 66 | `3.601e-08` | `1.441e-07` | **MATCH** |
| `baseline_b_tfidf_svm` vs `system_b_candidate` | 12 | 83 | 95 | `3.211e-14` | `1.285e-13` | **MATCH** |
| `baseline_c_minilm_raw` vs `system_b_candidate` | 14 | 61 | 75 | `3.808e-08` | `1.523e-07` | **MATCH** |
| `system_a_original` vs `system_b_candidate` | 10 | 68 | 78 | `9.708e-12` | `3.883e-11` | **MATCH** |

- **Discordant Counts Explanation:** `a_correct_b_wrong` counts test examples answered correctly by system `A` and missed by System B; `a_wrong_b_correct` counts examples missed by `A` and answered correctly by System B.
- **Minor Reporting Note:** `stats_summary.json` rounded `p_value_exact_mcnemar` to 6 decimals (`0.0`); exact scientific notation (`3.211e-14` to `3.808e-08`) and Bonferroni-adjusted values confirm significance at $\alpha = 0.05$.
