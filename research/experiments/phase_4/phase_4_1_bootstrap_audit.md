# Phase 4.1 Bootstrap Confidence Interval Audit

- **Implementation Inspected:** `_bootstrap_ci()` in `research/experiments/phase_4/run_phase4.py`.
- **Resamples & Seed:** Exactly `n_boot = 1000` resamples with `seed = 202602` (`random.Random(202602)`).
- **Resampling Unit:** Individual held-out test records (`N = 184` utterances sampled with replacement).
- **Comparability:** Identical resampling procedure applied across all 5 systems.
- **CI Calculation:** Empirical 2.5th and 97.5th percentiles (`np.percentile(..., 2.5 / 97.5)`).
- **Suitability:** Suitable for aggregate Accuracy (`N=184`) and overall Macro-F1; however, sparse individual classes (`support = 1..3`) cause slightly wider Macro-F1 CIs (e.g., System B `[0.6878, 0.8329]`) and should not be over-interpreted per class.
