# Phase 5C.1 Statistical Audit

Recalculated all metrics directly from `research/experiments/phase_5c/predictions/*.jsonl` (`N = 124`).

- **Exact Metric Match:** `METRIC_MATCH = True` for all 6 systems (`baseline_a_keyword`, `baseline_b_tfidf_svm`, `baseline_c_minilm_raw`, `system_a_original`, `system_b_frozen`, `system_b_safe_routed`).
- **Paired McNemar's Test: Frozen System B vs. System B-Safe (`N = 124`):**
  - `system_b_frozen` right / `system_b_safe_routed` wrong: **`8`**
  - `system_b_frozen` wrong / `system_b_safe_routed` right: **`9`**
  - Discordant pairs: **`17`**, Exact McNemar **$p = 1.000000$**.
- **Conclusion:** System B-Safe's aggregate accuracy difference over System B (`0.7661` vs `0.7581`) is **not statistically significant** ($p = 1.0$). System B-Safe's contribution is **safety-routing reduction** (`11 → 4` unsafe attempts), not higher aggregate classification accuracy.
