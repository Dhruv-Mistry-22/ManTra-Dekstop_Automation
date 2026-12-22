# Phase 5C Dataset Quality Audit

- **Schema & Completeness:** All `124` records include all `19` required fields (`challenge_id`, `original_example_id`, `utterance`, `expected_intent`, `expected_entity_type`, `expected_entity_value`, `expected_normalized_form`, `challenge_category`, `perturbation_type`, `is_negated`, `is_ambiguous`, `is_oos`, `context_required`, `conversation_id`, `turn_id`, `risk_level`, `generation_source`, `annotation_status`, `notes`).
- **Paired Perturbation Integrity:** `clean_baseline` (`10`) links 1-to-1 via `original_example_id` (`base_01`..`base_10`) to `natural_paraphrase` (`10`), `informal` (`10`), `typo_noise` (`10`), and `speech_noise` (`10`).
- **Limitations:** Programmatic `candidate_unreviewed` examples (`10–12` items per category); results are exploratory rather than human-validated population estimates.
