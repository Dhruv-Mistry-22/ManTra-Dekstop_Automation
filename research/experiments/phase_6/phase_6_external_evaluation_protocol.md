# Phase 6.0 External Evaluation Protocol (Design Only)

> **Status:** Design specification only. No Phase 6 experiments have been executed. All frozen systems (`System A` `869f5f1`, `System B`, `System B-Safe`), mappings (`phase_5c_4_1_mapping_review.csv`), and dataset hashes (`public_dataset_manifest.json`) remain unmodified.

## 1. Track A — Direct Classification on Defensibly Mapped Labels
- **Eligible Records:** HWU64 `test` split rows belonging to the `3` audited canonical mappings (`audio_volume_up` → `increase_volume`: `13`, `audio_volume_mute` → `mute_volume`: `15`, `audio_volume_down` → `decrease_volume`: `8`; **`N = 36`** total out of `1,076` HWU64 test rows, i.e., `4.69%` label coverage and `3/37 = 8.11%` ontology coverage).
- **Exclusions:** All `61` unmapped HWU64 labels (`1,040` test rows), all `151` CLINC150 labels, and all `77` BANKING77 labels. Report both full `N=36` and ManTra-overlap-excluded counts (`train` overlaps flagged).
- **Metrics:** Accuracy, per-class Precision/Recall/F1, Macro-F1, `3x3` (+`oos`/`ambiguous`) confusion matrix, and 95% bootstrap CIs (`1,000` utterance-level resamples, `seed=202606`).
- **Scope Restriction:** Because `N = 36` covers only 3 audio-volume intents, Track A **cannot** establish general performance across ManTra's 37-intent ontology and lacks statistical power for per-class claims.

## 2. Track B — Out-of-Scope (OOS) Rejection
- **OOS (`negative` / rejectable) Test Sets (Evaluated Separately):**
  1. `BANKING77` `test` (`3,080` records; `0` ManTra overlaps; purely out-of-domain banking queries).
  2. `CLINC150` `oos_test` (`1,000` official OOS records).
  3. `HWU64` `test` non-volume subset (`1,040` records across `61` non-desktop labels, noting `general_commandstop` / `music_settings` borderline cases for manual review).
- **In-Scope Reference Anchors:** Paired ROC/threshold evaluation uses `v0.2.0-candidate` `dev` (`183`) for threshold selection (`dev`-only) and reports rejection rates separately on `HWU64` volume (`36`) and `v0.2.0-candidate` `test` (`184`) without merging public/native scores.
- **Metrics:** False Acceptance Rate (`FAR`, OOS routed to an executable handler), True Rejection Rate (`TRR = 1 - FAR`), OOS Precision/Recall/F1, and AUROC (where continuous cosine/margin scores exist).
- **Threshold Calibration:** Frozen `System B` (`0.30` from `v0.2.0` `dev`) and `System B-Safe` (`SafeExecutionRouterV2` guards) are evaluated without tuning on any public test set.

## 3. Track C — In-Domain External NLU Benchmarks
- **Datasets (Strictly Separate):** `CLINC150` (`train=15,100`, `dev=3,100`, `test=5,500`, `151` classes), `HWU64` (`train=9,960`, `test=1,076`, `64` classes), and `BANKING77` (`train=10,003`, `test=3,080`, `77` classes).
- **Evaluated Models:** `TF-IDF + LinearSVC` (fit on each dataset's official `train` split) vs. `all-MiniLM-L6-v2` (zero-shot / prototype cosine on each dataset's official `train` split), preserving offline `local_files_only=True`.
- **Upstream Duplicate & Overlap Disclosure:** Official splits are preserved, while deduplicated sensitivity checks are reported alongside full-split metrics (`CLINC150`: `2` `train&test`, `3` `train&dev` upstream repeats, `11` ManTra overlaps; `BANKING77`: `7` `train&test` upstream repeats, `0` ManTra overlaps; `HWU64`: `0` upstream repeats, `13` ManTra overlaps).
- **Prohibited Claim:** Track C measures general NLU representation/domain robustness only; it **never** measures ManTra Windows desktop execution accuracy.

## 4. Statistical & Methodological Controls
- **Seeds & Resampling:** `seed=202606`, `1,000` utterance-level bootstrap resamples for 95% CIs.
- **Paired Tests:** Exact McNemar's test (`scipy.stats.binomtest`) with Bonferroni correction **only** across models evaluated on the exact same test IDs and label space (`Track A` `N=36`, `Track C` per dataset).
- **Provenance & Licensing:** Cite `CC BY 4.0` (`HWU64`, `BANKING77`) and `CC BY 3.0` (`CLINC150`); no redistribution; `ai_annotation.csv` remains `ai_assisted_unverified_by_human`.
