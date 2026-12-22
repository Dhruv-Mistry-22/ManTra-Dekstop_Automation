# Phase 5C.2 Reproducibility Plan

- **Preserved Artifacts:** `v0.1.0-candidate` (`299`), `v0.2.0-candidate` (`939`), `robustness_challenge_v1` (`124`), and all Phase 4/5A/5B/5C/5C.1 outputs remain immutable (`PROTECTED_OK: True`).
- **Phase 5C.2 Artifacts (`research/experiments/phase_5c_2/`):**
  - `clean_challenge_manifest.json` (`97` non-overlapping IDs, post-hoc filtered)
  - `overlap_register_data.json` + `phase_5c_2_overlap_register.md`
  - `phase_5c_2_annotation_template.csv` (`1,063` blank-annotation rows)
  - `phase_5c_2_annotation_guidelines.md`, `phase_5c_2_human_annotation_protocol.md`, `phase_5c_2_fresh_robustness_design.md`, `phase_5c_2_system_b_safe_issue_register.md`
- **Next Reproducible Steps (When Approved):**
  1. Collect two independent human annotations in `phase_5c_2_annotation_template.csv` and compute Cohen's $\kappa$.
  2. Author `robustness_fresh_v2` (`220` records) with zero lexical overlap against `v0.2.0`.
  3. Implement the 4 `System B-Safe` issue-register fixes as `System B-Safe v2` and evaluate on `robustness_fresh_v2`.
