# Phase 5C.2 Independent Dual-Human Annotation Protocol

1. **Blind Independent Pass:** At least two qualified human annotators receive identical copies of `phase_5c_2_annotation_template.csv` (which hides all model predictions, `generation_source` labels, and other annotators' labels) and `phase_5c_2_annotation_guidelines.md`.
2. **Prohibited Sharing:** Annotators must not discuss labels or view each other's annotations until both independent passes are locked.
3. **Adjudication Procedure:** Disagreements are logged in an adjudication sheet and resolved by a third adjudicator (or documented consensus meeting) producing `annotation_status: "adjudicated_dual"`.
4. **Agreement Measurement Plan:** Compute **Cohen's $\kappa$** separately for `ann_canonical_intent`, `ann_entity_type`, `ann_is_negated`, `ann_is_ambiguous`, `ann_is_oos`, `ann_is_multi_step`, `ann_risk_level`, and `ann_expected_safe_route`, plus exact-match percentage for `ann_entity_value`.
5. **Statistical Limitations:** Cohen's $\kappa$ is sensitive to high class-imbalance / prevalence bias (e.g., sparse `is_oos` or `is_negated` slices), so raw observed agreement ($p_o$) and per-label confusion counts must be reported alongside $\kappa$.
6. **Current Status:** **0 human annotations collected; Cohen's $\kappa$ is NOT reported and NOT fabricated.**
