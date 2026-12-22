# Phase 5B.1 Adaptive Correction Audit

- **Corrections in `B0_full_system_b.db`:** **`0`** rows (`SELECT COUNT(*) FROM corrections` = `0`).
- **Correction Opportunities in `train.jsonl`:** `0` (`train.jsonl` has no `correction_target` overrides).
- **Correction Matches / Accepted / Rejected on `test.jsonl`:** `0` / `0` / `0`.
- **Test-Time Writes:** Blocked (`predict_one()` is read-only; `B0` DB remains at `0` rows).
- **Prediction Differences (`B0` vs `B4`):** **`0 / 184`**.
- **Conclusion:** Adaptive correction's quantitative contribution is **not measurable** in the `B0` vs `B4` benchmark comparison on `v0.2.0-candidate` (`test.jsonl`), and is verified only via the isolated unit/component tests (`freq1_blocked`, `freq2_applied`, `unseen_ignored`, `test_write_blocked`).
