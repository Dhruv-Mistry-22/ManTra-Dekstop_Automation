# Phase 6.0.1 Execution Authorization

- **Overall Verdict:** **CONDITIONAL PASS**

| Track | Status | Conditions / Limitations |
|---|---|---|
| **Track A** (`HWU64` Volume Direct Classification, `N=36`) | **APPROVED WITH LIMITATIONS** | Exploratory only (`3` volume intents, `8.11%` of ontology); no general 37-intent or per-class significance claims. |
| **Track B1** (`BANKING77` OOS Rejection, `N=3,080`) | **APPROVED** | Purely out-of-domain banking queries; `0` ManTra overlaps; zero test-set threshold tuning. |
| **Track B2** (`CLINC150` `oos_test` OOS Rejection, `N=1,000`) | **APPROVED** | Official OOS split; report both full and ManTra-overlap-excluded sensitivity. |
| **Track B3** (`HWU64` `test_non_vol` OOS Rejection, `N=1,040`) | **APPROVED WITH LIMITATIONS** | Must report both full (`1,040`) and borderline-excluded (`995`, excluding `45` `general_commandstop` / `general_repeat` / `music_settings` items) sensitivity. |
| **Track C** (`CLINC150`, `HWU64`, `BANKING77` Native NLU) | **NOT APPROVED (Under Current Name)** | Must be renamed from *"Cross-Domain Robustness"* to **"In-Domain External NLU Benchmarks"** before execution; zero desktop-automation claims permitted. |

**Next Step:** Rename Track C in the Phase 6 runner/reports and execute Tracks A, B1–B3, and renamed Track C under these exact conditions.
