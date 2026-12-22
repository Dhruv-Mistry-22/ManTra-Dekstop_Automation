# Phase 6.0 External Evaluation Design Report

- **Verdict:** **PASS** — The 3-track external evaluation protocol (`Track A`, `Track B`, `Track C`) is scientifically defensible, leakage-protected, and ready for Phase 6 execution once approved.

## 1. Track Eligibility & Conclusion Boundaries
- **Track A (`HWU64` volume subset, `N = 36`):** Supports **exploratory** direct-transfer evaluation on `increase_volume` (`13`), `mute_volume` (`15`), and `decrease_volume` (`8`) only. **Should NOT be excluded**, but **cannot** support general 37-intent ManTra claims or per-class significance.
- **Track B (`BANKING77` `3,080`, `CLINC150` `oos_test` `1,000`, `HWU64` non-volume `1,040`):** Supports strong, well-powered OOS false-acceptance (`FAR`) and true-rejection (`TRR`) evaluation of `System B` and `System B-Safe` without test-set tuning.
- **Track C (`CLINC150` `5,500`, `HWU64` `1,076`, `BANKING77` `3,080`):** **In-Domain External NLU Benchmarks** comparing `TF-IDF + LinearSVC` vs `all-MiniLM-L6-v2` under official splits, strictly separated from desktop automation or cross-domain claims.

## 2. Prerequisites Before Running Phase 6 Experiments
1. Verify `public_dataset_manifest.json` SHA-256 hashes and `protected_hashes.json` (`18/18`) before execution.
2. Run all evaluations in isolated `research/experiments/phase_6/` scripts with `HF_HUB_OFFLINE=1` and isolated SQLite DBs.
3. Keep `Track A`, `Track B`, `Track C`, and native ManTra tables strictly separated in all outputs.

**Stopping after Phase 6.0 (Design Only).** No experiments executed.
