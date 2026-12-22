# Dataset Validation & Leakage Prevention Audit

> **Phase 2.1 Audit:** Review of split integrity, leakage prevention, duplicate/near-duplicate detection, class coverage, OOS handling, and adaptive-learning isolation enforced in `research/metrics/validation.py` and `research/configs/split_config.yaml`.

## 1. Grouped Paraphrase-Family Splits
- **Rule (`split_config.yaml`):** `group_by_field: "paraphrase_family_id"`, `require_disjoint_groups: true`.
- **Enforcement:** `validate_native_dataset()` tracks `family_splits[paraphrase_family_id]`. If any `paraphrase_family_id` appears in more than one of `{"train", "dev", "test"}`, validation fails with `"Paraphrase-family leakage: '<fam>' spans splits ..."`.

## 2. Conversation-Level Grouping
- **Rule (`split_config.yaml`):** `context_sequence_field: "conversation_id"`, `preserve_conversation_turns: true`.
- **Enforcement:** `validate_native_dataset()` tracks `conv_splits[conversation_id]` and rejects any `conversation_id` spanning multiple splits. Additionally, `check_conversation_turn_order()` verifies that `turn_id` values within each `conversation_id` are strictly increasing (`1, 2, ...`) without duplicates so contextual memory sequences are preserved.

## 3. Duplicate and Near-Duplicate Detection
- **Exact Duplicate IDs:** `validate_native_dataset()` rejects duplicate `sample_id` values.
- **Exact & Near-Duplicate Utterances:** `detect_utterance_duplicates()` normalizes whitespace/casing to flag exact duplicate utterances across splits (cross-split utterance leakage) and uses `rapidfuzz.fuzz.ratio >= 95` across different splits to flag near-duplicate utterances that lack a shared `paraphrase_family_id`.

## 4. Class Coverage Across `train` / `dev` / `test`
- **Enforcement:** `check_split_class_coverage()` verifies that every non-test-only intent class present in the dataset appears in `train` (for supervised baselines and adaptive learning) as well as `dev` and `test`, reporting any missing classes per split before experiments run.

## 5. Label Mapping & OOS Handling
- **Allowed Labels:** `load_valid_ontology_intents()` loads the 37 production intents from `research/reports/intent_ontology.json`, their `negated_<intent>` counterparts, and the 3 special evaluation labels `{"ambiguous", "oos", "multi_step"}`.
- **Public vs. Native Separation:** `validate_experiment_config()` enforces `tracks.public_nlu.combine_with_native == false`. Public NLU datasets (`CLINC150`, `HWU64`, `BANKING77`, `SLURP`) preserve their original labels and official splits.

## 6. Adaptive-Learning & Database Isolation
- **DB Isolation:** `enforce_isolated_db_path()` resolves both candidate and `data/mantra_v2.db` paths and raises `ValueError` if they match.
- **Train-Only CorrectionStore:** `FullManTraPipelineEvaluator.fit(train_samples)` receives **only** `dataset_split == "train"` samples; `dev` and `test` samples are never inserted into the isolated `CorrectionStore` and `predict_one()` never writes corrections back.
