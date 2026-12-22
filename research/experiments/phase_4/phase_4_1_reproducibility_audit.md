# Phase 4.1 Reproducibility Audit

- **Test Performed:** Instantiated a fresh `SystemBClassifier` in an isolated `TemporaryDirectory`, ran `fit(train_b)`, `calibrate_oos_threshold(dev_b, ...)`, and predicted all `184` `test.jsonl` records without touching `research/experiments/phase_4/`.
- **Result:**
  - Calibrated threshold: `0.30` (exact match).
  - Predictions across all `184` test examples: **`REPRO_SYS_B_EXACT_MATCH: True`** (`184/184` identical).
- **Nondeterminism Notes:** Cold-start and per-utterance wall-clock latencies (`ms`) and process RSS (`MB`) naturally vary slightly across OS runs due to CPU scheduling and disk cache state.
