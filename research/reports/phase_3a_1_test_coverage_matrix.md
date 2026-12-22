# Phase 3A.1 Test Coverage Matrix (`research/tests/system_b/`)

| Test Method | Requirement | Input | Expected Output | Actual Assertion | Verifies Behavior vs. Execution Only |
|---|---|---|---|---|---|
| `test_sb1_sb2_all_37_intents_have_normalized_examples` | SB-1, SB-2 | `NORMALIZED_EXAMPLES_37` | 37 keys matching ontology, `>=3` examples each | `assertEqual`, `assertGreaterEqual` | **Behavior** |
| `test_sb3_unavailable_handlers_marked_non_executable` | SB-3 | 4 unavailable intents | `execution_available == False` | `assertFalse` | **Behavior** |
| `test_sb4_alias_normalization` | SB-4 | `switch_app`, `open_file`, `list_directory`, `open_app` | Canonical intent names | `assertEqual` | **Behavior** |
| `test_entity_extraction_and_normalization` | Entities | `"move report.txt to downloads"` | `file='report.txt'`, `folder='downloads'`, `'move [FILE] to [FOLDER]'` | `assertEqual` | **Behavior** *(missing overlap/path/multi-ext edge cases)* |
| `test_entity_extraction_negative_no_entities` | Entities negative | `"show cpu usage"` | Empty entities, unchanged text | `assertEqual` | **Behavior** |
| `test_ordinary_negation_preserves_positive_command` | SB-5 | `"Don't open Chrome"` | `is_negated=True`, `'open chrome'` | `assertTrue`, `assertEqual`, `assertFalse` | **Behavior** |
| `test_negation_on_destructive_command` | SB-5 | `"Do not shut down the computer"` | `is_negated=True`, `'shut down the computer'` | `assertTrue`, `assertEqual` | **Behavior** |
| `test_standalone_cancellation` | SB-5 | `"nevermind"` | `is_negated=True`, `''` | `assertTrue`, `assertEqual` | **Behavior** |
| `test_negation_marker_in_unrelated_phrase_not_false_positive` | SB-5 negative | `"open notebook"` | `is_negated=False` | `assertFalse`, `assertEqual` | **Behavior** |
| `test_double_negation_edge_case_stays_safe` | SB-5 edge | `"Do not not open Chrome"` | `is_negated=True`, `is_double_negation=True`, `'open chrome'` | `assertTrue`, `assertEqual` | **Behavior** |
| `test_router_blocks_negation_and_gates_destructive_intents` | SB-7 | `negated_shutdown_system`, `shutdown_system` (`confirmed=False/True`) | `blocked_negation`, `confirmation_required`, `executed_mocked` | `assertEqual`, `assertFalse`, `assertTrue` | **Behavior** *(no `mock.assert_not_called`)* |
| `test_router_reports_unavailable_dependency` | SB-3 | `record_macro` | `unavailable_dependency`, `executed=False` | `assertEqual`, `assertFalse` | **Behavior** |
| `test_prod_db_rejected` | DB Isolation | `PROD_DB_PATH` | Raises `ValueError` | `assertRaises(ValueError)` | **Behavior** |
| `test_adaptive_learning_frequency_gate_and_write_guard` | Adaptive | 1x vs 2x correction, `allow_writes=False` | 1x `None`, 2x `'open_app'`, read-only raises `RuntimeError` | `assertIsNone`, `assertEqual`, `assertRaises` | **Behavior** |
| `test_memory_bank_multi_turn_and_reset` | Memory | `update('opened','app','chrome')` + `reset()` | `'chrome'` then `None` | `assertIsNone`, `assertEqual` | **Behavior** *(missing cross-instance test)* |
| `test_fit_rejects_test_split` | Leakage | `dataset_split='test'` in `fit()` | Raises `ValueError` | `assertRaises(ValueError)` | **Behavior** |
| `test_app_alias_and_entity_extraction` | SB-4 integration | `"switch to chrome"` | `intent='open_app'`, `entity='chrome'` | `assertEqual` | **Behavior** |
| `test_single_pass_negation_preserves_underlying_intent_and_blocks` | SB-5 integration | `"Do not shut down the computer"` | `negated_shutdown_system`, `blocked_negation` | `assertTrue`, `assertEqual`, `assertFalse` | **Behavior** |
| `test_oos_vs_ambiguous_separation` | SB-6 integration | Weather query vs `"open it"` | `oos` vs `ambiguous` | `assertEqual`, `assertTrue` | **Behavior** |
| `test_multi_turn_context_resolution_and_deterministic_reset` | Context + Reset | `"open it"` w/ memory then `reset()` | `'open_app'` then `'ambiguous'` | `assertEqual` | **Behavior** |

## Missing Edge-Case Tests Identified
1. `entities.py`: multi-dot extensions (`.tar.gz`), Windows paths with spaces, overlapping `file`/`folder` tokens (`notes.txt` matching `notes`), and ordinary English words (`notes`, `work`).
2. `negation.py`: standalone `"not"`, `"Cancel the meeting."`, `"Don't cancel the meeting."`, `"Don't stop listening."`.
3. `memory.py`: cross-instance isolation between two `SystemBClassifier` instances and multi-type conflicting context.
4. `classifier.py`: `calibrate_oos_threshold()` on `dev` + rejection of `test`, cold vs. warm determinism, and invariant check that `predict_one()` does not mutate `CorrectionStore` or `memory`.
5. `router.py`: `unittest.mock.Mock.assert_not_called()` proof on blocked/unconfirmed commands.
