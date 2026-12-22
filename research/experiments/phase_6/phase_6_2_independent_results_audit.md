# Phase 6.2 Independent Results & Reproducibility Audit

- **Scope:** Strictly read-only audit of Phase 6.1 (`run_phase6_1.py`, `phase_6_1_track_*.json`, `phase_6_1_raw_predictions/*.jsonl`, `phase_6_1_reproducibility_manifest.json`).
- **Metric Reproduction (`phase_6_2_metric_reproduction.csv`):** Independently recomputed **`76`** metrics across Tracks A, B1, B2, B3 (`1,040` and `995`), and C (`full` + `dedup`) directly from saved raw predictions. **Mismatches: `0`** (`76 / 76` exact match).

## 1. Track A Audit (`HWU64` Volume Subset, `N = 36`)
- Verified all `36` records (`decrease_volume=8`, `mute_volume=15`, `increase_volume=13`), using only the 3 audited mappings.
- Results remain strictly exploratory (`8.11%` of ManTra's 37-intent ontology; `N=36` lacks power to separate systems).

## 2. Track B Audit (`B1: 3,080`, `B2: 1,000`, `B3: 1,040 / 995`)
- **Ground-Truth OOS & Thresholds:** `BANKING77` (`3,080`), `CLINC150` `oos_test` (`1,000`), and `HWU64` non-volume (`1,040`) used official/audited labels; `System B` (`0.30`) and `Baseline C` (`0.25`) thresholds came strictly from `v0.2.0` `dev` (zero test-set tuning).
- **B2 Overlap Sensitivity:** Verified `0` of the `11` CLINC150-ManTra overlaps fall in `oos_test`, so full and overlap-excluded B2 metrics are identical (`TRR=0.8950` for `System B-Safe`).
- **B3 Borderline Sensitivity:** Verified exact `45` borderline utterances (`1,040 - 45 = 995`); excluding them raises `System B-Safe` TRR from `0.8163` to `0.8221`.
- **In-Scope Reference Caveat:** AUROC and `OOS F1` use `v0.2.0` canonical `test` (`n=165`) as the positive anchor, so `OOS Precision` (`0.9820–0.9954`) reflects the `165`-to-`1,000/3,080` class ratio and must be interpreted alongside `TRR`/`FAR`.

## 3. Track C Audit (In-Domain External NLU Benchmarks)
- Verified official `train`/`test` split usage, train-only `TfidfVectorizer`/`LinearSVC` (`C=1.0` fixed default, no test tuning) and train-only `all-MiniLM-L6-v2` centroid construction, deduplicated sensitivity (`5,498`, `1,076`, `3,073`), and explicit "in-domain external NLU" framing (zero cross-domain robustness claims).

## 4. Integrity
- `protected_hashes_verified: true` and `post_execution_protected_hashes_verified: true`; `git status --short` shows `?? research/` only.
