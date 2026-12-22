# Phase 5B.1 Statistical Audit

Recalculated Accuracy, Macro-F1, Weighted-F1, exact McNemar's test, and 5-way Bonferroni corrections directly from `research/experiments/phase_5b/predictions/B*.jsonl` (`N = 184`).

- **Exact Metric Match (`B0`–`B5`):** `metric_match=True` for all 6 variants.
- **Exact McNemar & Bonferroni Match (`B1`–`B5` vs `B0`, family size `m = 5`):** `mcnemar_match=True` for all 5 comparisons (`B1`: `41` vs `1`, $p_{\text{bonf}} = 9.78 \times 10^{-11}$; `B2`: `7` vs `0`, $p_{\text{bonf}} = 0.0781$; `B3`: `1` vs `0`, $p_{\text{bonf}} = 1.0$; `B4`: `0` vs `0`, $p_{\text{bonf}} = 1.0$; `B5`: `48` vs `1`, $p_{\text{bonf}} = 8.88 \times 10^{-13}$).
- **Sparse-Support Limitation:** `negation` (`n=7`) and `context_required` (`n=3`) slices are too small for 5-way Bonferroni significance despite `100%` vs `0%` (`B2`) and `100%` vs `66.67%` (`B3`) slice differences.
