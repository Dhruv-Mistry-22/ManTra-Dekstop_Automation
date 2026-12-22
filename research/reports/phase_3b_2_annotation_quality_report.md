# Phase 3B.2 Annotation Quality Report

## 1. Provenance & Annotation Status
- **Dataset Version:** `0.2.0-candidate` (`939` records in `research/datasets/native_mantra_v2/`).
- **Generation Source:** `programmatic_template_v2` (`research/scripts/expand_native_dataset.py`).
- **Annotation Status:** `candidate_unreviewed` (`annotator_id: "phase3b2_generator_unreviewed"`).
- **Human Review Status:** **Not yet human-reviewed.**

## 2. Inter-Annotator Agreement (Cohen's $\kappa$)
- **Status:** **Not reported / Unmeasured.**
- **Reason:** No second qualified human reviewer is available in this environment. Per Phase 3B.2 rules, Cohen's $\kappa$ is omitted rather than fabricated.
- **Recommendation:** Before IEEE paper submission or public `v1.0.0` release, run blind dual-human annotation on a stratified subset (plus all `negated_*`, `ambiguous`, and `oos` items) and compute Cohen's $\kappa$ on `canonical_intent`, `is_negated`, `is_ambiguous`, and `is_oos`.
