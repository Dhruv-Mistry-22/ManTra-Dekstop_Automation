# Phase 6.0.1 Independent External Evaluation Protocol Audit

- **Audit Scope:** Read-only review of Phase 6.0 (`phase_6_external_evaluation_protocol.md`, `phase_6_track_definition.csv`, `phase_6_leakage_and_validity_checklist.md`, `phase_6_design_report.md`) against `public_dataset_manifest.json` and `phase_5c_4_1_mapping_review.csv`.
- **Verdict:** **CONDITIONAL PASS** — Tracks A and B are scientifically sound with explicit caveats; Track C is misnamed as "Cross-Domain Robustness" when its design performs **in-domain** train/test evaluation on each public dataset.

## 1. Track A — Direct Classification (`N = 36` Verified)
- Verified `36` HWU64 `test` records across `3` canonical labels: `decrease_volume` (`8`), `mute_volume` (`15`), `increase_volume` (`13`).
- `0` unsupported labels included (`4.69%` HWU64 label coverage; `8.11%` of ManTra's 37 intents).
- **Evidence Boundary:** Strictly **exploratory** direct-transfer evidence; cannot support general 37-intent performance or per-class significance claims. No test examples influenced fitting or threshold selection (`0.30` calibrated on `v0.2.0` `dev`).

## 2. Track B — Out-of-Scope Rejection (`5,120` Total Across 3 Sub-Tracks)
- **Eligible Counts Verified:** `Track_B1` (`BANKING77` `test` = `3,080`), `Track_B2` (`CLINC150` `oos_test` = `1,000`), `Track_B3` (`HWU64` `test_non_vol` = `1,040`).
- **Borderline Semantics Check (`Track_B3`):** Inspected `HWU64` `test_non_vol` and found **`45` borderline utterances** (`general_commandstop`: `19`, `general_repeat`: `19`, `music_settings`: `7`), e.g., `"will you please shut down."` and `"please shut up."`, which semantically border `shutdown_system` / `mute_volume` / `ambiguous`. `Track_B3` must report both full (`1,040`) and borderline-excluded (`995`) metrics.
- **Threshold & Metrics:** `FAR = FP / N_oos`, `TRR = 1 - FAR`, OOS Precision/Recall/F1, and AUROC (where continuous scores exist, paired with `v0.2.0` `test` in-scope anchors without merging scores). Cross-dataset `FAR` comparisons are descriptive only (different domains).

## 3. Leakage & Statistical Validity
- **Upstream Duplicates:** `CLINC150` (`2` `train&test`, `3` `train&dev`) and `BANKING77` (`7` `train&test`) must be reported with deduplicated sensitivity checks.
- **ManTra Overlaps:** `HWU64` (`13`) and `CLINC150` (`11`) overlaps with ManTra must be reported with overlap-excluded sensitivity checks.
- **Bootstrap & Paired Tests:** `1,000` utterance-level resamples (`seed=202606`); paired McNemar's test restricted strictly to identical test IDs within the same track/dataset, with Bonferroni correction per track.
