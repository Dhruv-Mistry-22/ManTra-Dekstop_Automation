# Phase 5C.3 Pilot Sampling Report

- **Sampling Seed:** `202604` (deterministic, zero model predictions used).
- **Total Pilot Records:** **`100`**
  - `68` from `v0.2.0-candidate`: `37` (1 per canonical intent) + `5` `ambiguous` + `6` `oos` + `4` `multi_step` + `8` `negated_*` + `8` turns (`4` 2-turn `context_required` conversations).
  - `32` from `robustness_challenge_v1`: `4` each from `typo_noise`, `speech_noise`, `entity_variation`, `negation`, `ambiguity`, `out_of_scope`, `multi_step`, `destructive_sensitive`.
- **Blind Annotation Files:** `phase_5c_3_annotator_A.csv` and `phase_5c_3_annotator_B.csv` (identical `100` rows, blank label columns).
- **Hidden Reference File:** `hidden_reference_labels.jsonl` (kept separate from annotators).
