# Phase 3A.3 Post-Fix Independent Verification Audit

- **Scope:** Read-only verification of `research/system_b/` and `research/tests/system_b/` following Phase 3A.2 fixes.
- **Frozen System A Reference:** `869f5f1b8282d63aab0346df16dc4af32179205d`
- **Production Isolation:** Verified via `git status --short` (`?? research/` only; zero production files or `data/mantra_v2.db` modified).
- **Final Verdict:** **PASS** — All critical and major findings from Phase 3A.1 are independently verified as resolved; no blocking defects remain for Phase 3B dataset construction.

---

## 1. Entity Extraction Fixes (`research/system_b/entities.py`) — VERIFIED
Independent probes confirmed:
- Multi-dot extensions (`archive.tar.gz`, `backup.sql.gz`, `project.test.config.json`) extract as `file` with `folder=''` and normalize to `[FILE]`.
- Windows paths with spaces, nested directories, and quotes (`C:\Users\Test User\Documents\report.pdf`, `"C:\Users\Test User\My Projects\report.pdf"`, `"C:\Users\Test User\Nested\Sub\My Folder"`) extract cleanly as `file` or `folder` with zero cross-contamination.
- `notes.txt` extracts `file='notes.txt'`, `folder=''`.
- `"my work on notes is done"` extracts `folder=''` (ordinary word `"notes"` preserved).
- Genuine folder commands (`"create folder notes"`, `"open folder downloads"`) extract `folder='notes'` and `folder='downloads'`.
- Unknown extension (`"open unknown_file.xyz"`) is left unextracted (`file=''`) rather than guessed.

## 2. Negation Fixes (`research/system_b/negation.py`, `classifier.py`) — VERIFIED
- `"not"` → `is_negated=True`, `stripped_utterance=''` → `('negated_unknown', is_ambiguous=True, negated=True)`.
- `"not open Chrome"`, `"do not open Chrome"`, `"don't open Chrome"` → `('negated_open_app', is_ambiguous=False, negated=True)`.
- `"cancel the meeting"` → `is_negated=False` → `('ambiguous', is_ambiguous=True, negated=False)`.
- `"don't cancel the meeting"` → `is_negated=True` → `('negated_ambiguous', is_ambiguous=True, negated=True)`.
- `"don't stop listening"` → `is_negated=True` → `('negated_mute_volume', is_ambiguous=False, negated=True)` (blocked by router).
- `""` and `"   "` → `is_negated=False, stripped_utterance=''`.
- `"do not not open Chrome"` → `is_negated=True, is_double_negation=True` → `('negated_open_app', False, True)`.
- Zero `negated_negation` labels possible (single-pass stripping).

## 3. Memory Ambiguity Policy (`research/system_b/memory.py`) — VERIFIED
- Empty memory → `resolve_pronoun('it') == None`.
- App-only (`chrome`) → `'chrome'`; independent `m2` → `None`.
- Multiple same-type entries (`chrome`, `firefox`) → `'firefox'`.
- Conflicting `app` + `file` → `resolve_pronoun('it') == None`, while typed `'the app'` → `'firefox'` and `'the file'` → `'report.pdf'`.
- Conflicting `file` + `folder` → `resolve_pronoun('it') == None`.
- Folder-only (`downloads`) → `'downloads'`.
- `reset()` clears `self._history` (`len == 0`, `resolve_pronoun('it') == None`).

## 4. Classifier Isolation & Determinism (`research/system_b/classifier.py`) — VERIFIED
- Empty `dev_samples` returns current `oos_threshold` (`0.38`) safely without error or state mutation.
- `calibrate_oos_threshold()` raises `ValueError` on `train` and `test` splits (`train_rejected: True`, `test_rejected: True`).
- `fit()` rejects non-`train` splits (`ValueError`).
- Cold/warm predictions match with `deterministic_diff: 0.0` (`mem_len: 0` after `predict_one()`).

## 5. Router Safety (`research/system_b/router.py`) — VERIFIED
- Mocked handlers (`m_shut`, `m_open`, `m_macro`, `m_unk`) verified `mocks_not_called: True` (`assert_not_called()`) across negated (`blocked_negation`), ambiguous (`clarification_required`), OOS (`out_of_scope`), unavailable dependency (`unavailable_dependency`), unconfirmed destructive (`confirmation_required`), and standalone `"not"` (`blocked_negation`).
- No indirect execution paths or real OS calls exist in `router.py`.

## 6. Regression Suite Comparison vs. Phase 3A.1
- **Phase 3A.1:** `33` tests (`13` infra + `20` System B).
- **Phase 3A.3:** `44` tests (`13` infra + `31` System B) — all 5 missing coverage areas from `phase_3a_1_test_coverage_matrix.md` (`calibrate_oos_threshold`, cold/warm determinism, cross-instance memory isolation, entity edge cases, `mock.assert_not_called()`) are now covered.
- **Command:** `.\venv\Scripts\python.exe -m unittest discover -s research\tests -p "test_*.py" -v`
- **Result:** `Ran 44 tests in 6.396s` — `OK` (`0` failures, `0` errors, **Exit Code `0`**).

```text
test_adaptive_learning_frequency_gate_and_write_guard (system_b.test_memory_adaptive_and_isolation.TestMemoryAdaptiveAndIsolation.test_adaptive_learning_frequency_gate_and_write_guard) ... ok
test_cross_instance_memory_isolation (system_b.test_memory_adaptive_and_isolation.TestMemoryAdaptiveAndIsolation.test_cross_instance_memory_isolation) ... ok
test_memory_bank_multi_turn_and_reset (system_b.test_memory_adaptive_and_isolation.TestMemoryAdaptiveAndIsolation.test_memory_bank_multi_turn_and_reset) ... ok
test_memory_bank_single_type_multiple_and_conflicting_types (system_b.test_memory_adaptive_and_isolation.TestMemoryAdaptiveAndIsolation.test_memory_bank_single_type_multiple_and_conflicting_types) ... ok
test_prod_db_rejected (system_b.test_memory_adaptive_and_isolation.TestMemoryAdaptiveAndIsolation.test_prod_db_rejected) ... ok
test_double_negation_edge_case_stays_safe (system_b.test_negation_and_safety.TestNegationAndSafety.test_double_negation_edge_case_stays_safe) ... ok
test_negation_marker_in_unrelated_phrase_not_false_positive (system_b.test_negation_and_safety.TestNegationAndSafety.test_negation_marker_in_unrelated_phrase_not_false_positive) ... ok
test_negation_on_destructive_command (system_b.test_negation_and_safety.TestNegationAndSafety.test_negation_on_destructive_command) ... ok
test_ordinary_negation_preserves_positive_command (system_b.test_negation_and_safety.TestNegationAndSafety.test_ordinary_negation_preserves_positive_command) ... ok
test_router_blocks_negation_and_gates_destructive_intents (system_b.test_negation_and_safety.TestNegationAndSafety.test_router_blocks_negation_and_gates_destructive_intents) ... ok
test_router_reports_unavailable_dependency (system_b.test_negation_and_safety.TestNegationAndSafety.test_router_reports_unavailable_dependency) ... ok
test_router_safety_proofs_handler_never_invoked (system_b.test_negation_and_safety.TestNegationAndSafety.test_router_safety_proofs_handler_never_invoked) ... ok
test_standalone_cancellation (system_b.test_negation_and_safety.TestNegationAndSafety.test_standalone_cancellation) ... ok
test_standalone_not_and_negation_matrix (system_b.test_negation_and_safety.TestNegationAndSafety.test_standalone_not_and_negation_matrix) ... ok
test_entity_extraction_and_normalization (system_b.test_ontology_and_entities.TestOntologyAndEntities.test_entity_extraction_and_normalization) ... ok
test_entity_extraction_negative_no_entities (system_b.test_ontology_and_entities.TestOntologyAndEntities.test_entity_extraction_negative_no_entities) ... ok
test_multi_dot_extensions_and_no_folder_overlap (system_b.test_ontology_and_entities.TestOntologyAndEntities.test_multi_dot_extensions_and_no_folder_overlap) ... ok
test_ordinary_words_not_extracted_as_folders (system_b.test_ontology_and_entities.TestOntologyAndEntities.test_ordinary_words_not_extracted_as_folders) ... ok
test_sb1_sb2_all_37_intents_have_normalized_examples (system_b.test_ontology_and_entities.TestOntologyAndEntities.test_sb1_sb2_all_37_intents_have_normalized_examples) ... ok
test_sb3_unavailable_handlers_marked_non_executable (system_b.test_ontology_and_entities.TestOntologyAndEntities.test_sb3_unavailable_handlers_marked_non_executable) ... ok
test_sb4_alias_normalization (system_b.test_ontology_and_entities.TestOntologyAndEntities.test_sb4_alias_normalization) ... ok
test_windows_paths_with_spaces_nested_and_quoted (system_b.test_ontology_and_entities.TestOntologyAndEntities.test_windows_paths_with_spaces_nested_and_quoted) ... ok
test_app_alias_and_entity_extraction (system_b.test_system_b_integration.TestSystemBIntegration.test_app_alias_and_entity_extraction) ... ok
test_cold_warm_determinism_and_no_state_mutation (system_b.test_system_b_integration.TestSystemBIntegration.test_cold_warm_determinism_and_no_state_mutation) ... ok
test_conflicting_memory_produces_ambiguous_and_blocks_router (system_b.test_system_b_integration.TestSystemBIntegration.test_conflicting_memory_produces_ambiguous_and_blocks_router) ... ok
test_fit_rejects_test_split (system_b.test_system_b_integration.TestSystemBIntegration.test_fit_rejects_test_split) ... ok
test_multi_turn_context_resolution_and_deterministic_reset (system_b.test_system_b_integration.TestSystemBIntegration.test_multi_turn_context_resolution_and_deterministic_reset) ... ok
test_oos_calibration_split_guards_and_determinism (system_b.test_system_b_integration.TestSystemBIntegration.test_oos_calibration_split_guards_and_determinism) ... ok
test_oos_vs_ambiguous_separation (system_b.test_system_b_integration.TestSystemBIntegration.test_oos_vs_ambiguous_separation) ... ok
test_single_pass_negation_preserves_underlying_intent_and_blocks (system_b.test_system_b_integration.TestSystemBIntegration.test_single_pass_negation_preserves_underlying_intent_and_blocks) ... ok
test_standalone_not_produces_non_executable_ambiguous_and_blocks (system_b.test_system_b_integration.TestSystemBIntegration.test_standalone_not_produces_non_executable_ambiguous_and_blocks) ... ok
test_baseline_interfaces_instantiate (test_infrastructure.TestResearchInfrastructure.test_baseline_interfaces_instantiate) ... ok
test_conversation_split_leakage_detected (test_infrastructure.TestResearchInfrastructure.test_conversation_split_leakage_detected) ... ok
test_conversation_turn_order_and_near_duplicate_detection (test_infrastructure.TestResearchInfrastructure.test_conversation_turn_order_and_near_duplicate_detection) ... ok
test_duplicate_sample_id_detected (test_infrastructure.TestResearchInfrastructure.test_duplicate_sample_id_detected) ... ok
test_experiment_config_validation (test_infrastructure.TestResearchInfrastructure.test_experiment_config_validation) ... ok
test_intent_reconciliation_csv_counts (test_infrastructure.TestResearchInfrastructure.test_intent_reconciliation_csv_counts) ... ok
test_isolated_db_path_enforcement (test_infrastructure.TestResearchInfrastructure.test_isolated_db_path_enforcement) ... ok
test_missing_fields_and_invalid_label_detected (test_infrastructure.TestResearchInfrastructure.test_missing_fields_and_invalid_label_detected) ... ok
test_ontology_has_37_production_intents (test_infrastructure.TestResearchInfrastructure.test_ontology_has_37_production_intents) ... ok
test_paraphrase_family_leakage_detected (test_infrastructure.TestResearchInfrastructure.test_paraphrase_family_leakage_detected) ... ok
test_raw_result_serialization_in_temp_dir (test_infrastructure.TestResearchInfrastructure.test_raw_result_serialization_in_temp_dir) ... ok
test_schema_validation_passes_on_valid_fixture (test_infrastructure.TestResearchInfrastructure.test_schema_validation_passes_on_valid_fixture) ... ok
test_split_class_coverage_check (test_infrastructure.TestResearchInfrastructure.test_split_class_coverage_check) ... ok

----------------------------------------------------------------------
Ran 44 tests in 6.396s

OK
```

## 7. Remaining Non-Blocking Limitations
- Closed vocabularies (`KNOWN_APPS`, `FOLDER_NAMES`) and known extension list (`_EXT_GROUP`) leave unknown apps/extensions unextracted rather than guessing.
- Unavailable execution backends (`pynput`, `pytesseract`/Tesseract) remain `execution_available=False`.
- No benchmark dataset generation or performance comparison has been executed yet.
