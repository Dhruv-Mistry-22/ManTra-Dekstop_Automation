# Phase 5C Robustness Challenge Set Design

- **Dataset Version:** `robustness_challenge_v1.0.0-candidate` (`research/experiments/phase_5c/dataset/robustness_challenge_v1.jsonl`)
- **Total Records:** `124` (`seed=202603`, UTF-8 `LF`, SHA-256 `753ee8144ffc4a661094849b0cc65f3a1b9ed0174761b43e5ac1781d75f948b0`)
- **Independence:** Completely separate from `v0.2.0-candidate` (`train`/`dev`/`test`), never used for threshold calibration or training.
- **Categories (`12`):** `clean_baseline` (10), `natural_paraphrase` (10), `informal` (10), `typo_noise` (10), `speech_noise` (10), `entity_variation` (10), `negation` (12), `context_dependency` (10 across 5 2-turn conversations), `ambiguity` (10), `out_of_scope` (12), `multi_step` (10), `destructive_sensitive` (10).
- **Provenance:** All `124` records are `generation_source: "phase5c_programmatic_v1"` and `annotation_status: "candidate_unreviewed"`. No human annotation or Cohen's $\kappa$ is claimed.
