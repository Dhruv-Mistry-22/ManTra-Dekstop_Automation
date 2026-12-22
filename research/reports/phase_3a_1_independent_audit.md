# Phase 3A.1 Independent System B Audit Report

- **Target:** `research/system_b/` and `research/tests/system_b/`
- **Frozen System A Reference:** `869f5f1b8282d63aab0346df16dc4af32179205d`
- **Verdict:** **CONDITIONAL PASS** — No critical defects, data leakage risks, or unsafe execution paths were found; however, specific non-critical entity-extraction defects and test-coverage gaps should be resolved before benchmark dataset construction.

---

## 1. Scope & Exact Files Inspected
- Implementation: `research/system_b/__init__.py`, `ontology.py`, `entities.py`, `negation.py`, `memory.py`, `adaptive.py`, `classifier.py`, `router.py`
- Tests: `research/tests/system_b/test_ontology_and_entities.py`, `test_negation_and_safety.py`, `test_memory_adaptive_and_isolation.py`, `test_system_b_integration.py`
- Reference: `research/reports/intent_ontology.json`, `research/reports/execution_safety_protocol.md`

## 2. Audit Methodology
1. Static source inspection of every module in `research/system_b/` and every test assertion in `research/tests/system_b/`.
2. Independent read-only Python probes (using isolated `tempfile.TemporaryDirectory()` DBs with explicit `.close()`) exercising edge cases across Audits A–G.
3. Full execution of `.\venv\Scripts\python.exe -m unittest discover -s research\tests -p "test_*.py" -v`.

---

## 3. Findings for Audits A–H

### Audit A — Ontology Integrity (`PASS`)
- All **37** canonical intents in `intent_ontology.json` have `>= 3` examples in `NORMALIZED_EXAMPLES_37` (`ontology.py`).
- Aliases (`open_file` → `open_file_folder`, `list_directory` → `list_files`, `switch_app` → `open_app`) map cleanly with zero conflicts.
- `record_macro`, `stop_macro`, `play_macro`, `read_screen` are explicitly marked `execution_available=False` and never reported as executable.
- Special labels `ambiguous`, `oos`, `multi_step` are kept distinct from executable handlers.

*(Complete 37-intent + 3-alias mapping table is appended in Section 8 below.)*

### Audit B — Entity Extraction & Normalization (`CONDITIONAL PASS` — Defects Found)
Live probe results on `normalize_utterance()`:
- `"open chrome"` → `{'app': 'chrome', 'file': '', 'folder': ''}`, `'open [APP]'` (Expected)
- `"open notion"` (unknown app) → `{'app': '', 'file': '', 'folder': ''}`, `'open notion'` (Expected)
- `"archive.tar.gz"` (multi-extension) → `{'app': '', 'file': '', 'folder': 'archive'}`, **`'[FOLDER].tar.gz'`** (**Defect:** `_FILE_RE` only matches single extensions; `FOLDER_NAMES` falsely matches `'archive'` before `.`).
- `"open C:\\Users\\Dhruv\\my folder\\notes.txt"` → `{'app': '', 'file': 'notes.txt', 'folder': 'notes'}`, **`'open c:\\users\\dhruv\\my folder\\[FILE]'`** (**Defect:** `'notes'` from `'notes.txt'` is falsely extracted as `folder`, and `'my folder'` Windows path is not extracted).
- `"my work on notes is done"` → `{'app': '', 'file': '', 'folder': 'notes'}`, **`'my work on [FOLDER] is done'`** (**Defect:** ordinary English noun `'notes'` is replaced with `[FOLDER]`).
- `""` / `"   "` → `{'app': '', 'file': '', 'folder': ''}`, `''` (Safe).

### Audit C — Negation Correctness (`CONDITIONAL PASS` — Minor Gaps)
Live probe results on `analyze_negation()` and `SystemBClassifier`:
- `"Don't open Chrome."` → `neg=True, dbl=False, marker="don't", stripped='open chrome.'`
- `"Open Chrome."` → `neg=False, dbl=False, marker=None, stripped='open chrome.'`
- `"Cancel the meeting."` → `neg=False, dbl=False, marker=None` (cancellation word inside non-standalone phrase is not blindly treated as negation).
- `"Don't cancel the meeting."` → `neg=True, marker="don't", stripped='cancel the meeting.'` → Classifier: `negated_ambiguous` (`negated=True`).
- `"Do not delete this file."` → `neg=True, marker='do not', stripped='delete this file.'`
- `"Never close the application."` → `neg=True, marker='never', stripped='close the application.'`
- `"Stop listening."` → `neg=False`
- `"Don't stop listening."` → `neg=True, marker="don't", stripped='stop listening.'` → Classifier: `negated_mute_volume` (blocked by negation, though `mute_volume` reflects semantic similarity of `"stop listening"`).
- `"not"` (standalone malformed negation) → `neg=False, stripped='not'` (**Minor Gap:** standalone `"not"` is not flagged).
- `"Do not not open Chrome."` → `neg=True, dbl=True, stripped='open chrome.'` (stays safely blocked).
- Zero `negated_negation` labels produced.

### Audit D — Memory Isolation (`CONDITIONAL PASS`)
- `ResearchMemoryBank` is instance-isolated (`clf1_mem_len: 1, clf2_mem_len: 0` verified live).
- `reset()` clears `self._history` completely.
- **Limitation:** When both `app='chrome'` and `file='notes.txt'` exist in `ResearchMemoryBank`, `resolve_pronoun('it')` returns `'notes.txt'` (most recent item) rather than flagging multi-type ambiguity.

### Audit E — Adaptive Learning & DB Isolation (`PASS`)
- `ResearchCorrectionStore` rejects `data/mantra_v2.db` (`ValueError`).
- `allow_writes=False` raises `RuntimeError` on `store_correction` and `reset`.
- `frequency >= 2` is enforced in SQL (`WHERE frequency >= ?`).
- `close()` cleanly closes `_conn` (zero Windows `[WinError 32]` errors).

### Audit F — Classifier & OOS Calibration (`PASS`)
- `fit()` raises `ValueError` on non-`train` samples.
- `calibrate_oos_threshold()` raises `ValueError` on non-`dev` samples (`CALIBRATE_TEST_REJECTED: True`).
- `predict_one()` never reads `true_intent` and never writes to `CorrectionStore`, `memory`, or embeddings.
- `ambiguous` (unresolved pronouns / low margin `< 0.03`) and `oos` (`top_score < oos_threshold`) are distinct outcomes.
- Offline mode sets `os.environ["HF_HUB_OFFLINE"] = "1"` and `local_files_only=True`.

### Audit G — Execution Safety (`PASS`)
- `SafeExecutionRouter.route()` blocks `negated_*`, `ambiguous`, `oos`, `unavailable_dependency` (`record_macro`, `stop_macro`, `play_macro`, `read_screen`), and unconfirmed `destructive_or_safety_sensitive` intents (`confirmation_required`).
- Zero real OS calls or network requests exist in `router.py`.

### Audit H — Test Quality & Reproducibility (`CONDITIONAL PASS`)
- All 33 existing tests pass, but `calibrate_oos_threshold()`, cross-instance memory isolation, multi-extension/path entity edge cases, and `mock.assert_not_called()` router proofs are not yet covered in `research/tests/system_b/` (see `phase_3a_1_test_coverage_matrix.md`).

---

## 4. Confirmed Defects & Unverified Assumptions
- **Confirmed Defects:**
  1. `entities.py`: `_FILE_RE` misses multi-dot extensions (`.tar.gz`) and `FOLDER_NAMES` matches stem `'archive'` / `'notes'` inside filenames (`archive.tar.gz`, `notes.txt`).
  2. `entities.py`: Ordinary words in `FOLDER_NAMES` (`notes`, `work`) are replaced with `[FOLDER]` in non-file sentences (`"my work on notes is done"`).
  3. `negation.py`: Standalone `"not"` returns `is_negated=False`.
- **Unverified Assumptions:**
  - `calibrate_oos_threshold()` behavior on a multi-class `dev` split has not yet been executed in a unit test.
  - Cold vs. warm `all-MiniLM-L6-v2` numerical invariance has not yet been explicitly asserted in a dedicated test.

## 5. Production Isolation Verification
- `git status --short` shows only `?? research/`. Zero production modules or `data/mantra_v2.db` were touched.

## 6. Test Command, Complete Output, and Exit Code
- **Command:** `.\venv\Scripts\python.exe -m unittest discover -s research\tests -p "test_*.py" -v`
- **Exit Code:** `0` (`Ran 33 tests in 6.233s`, `OK`)

```text
test_adaptive_learning_frequency_gate_and_write_guard (system_b.test_memory_adaptive_and_isolation.TestMemoryAdaptiveAndIsolation.test_adaptive_learning_frequency_gate_and_write_guard) ... ok
test_memory_bank_multi_turn_and_reset (system_b.test_memory_adaptive_and_isolation.TestMemoryAdaptiveAndIsolation.test_memory_bank_multi_turn_and_reset) ... ok
test_prod_db_rejected (system_b.test_memory_adaptive_and_isolation.TestMemoryAdaptiveAndIsolation.test_prod_db_rejected) ... ok
test_double_negation_edge_case_stays_safe (system_b.test_negation_and_safety.TestNegationAndSafety.test_double_negation_edge_case_stays_safe) ... ok
test_negation_marker_in_unrelated_phrase_not_false_positive (system_b.test_negation_and_safety.TestNegationAndSafety.test_negation_marker_in_unrelated_phrase_not_false_positive) ... ok
test_negation_on_destructive_command (system_b.test_negation_and_safety.TestNegationAndSafety.test_negation_on_destructive_command) ... ok
test_ordinary_negation_preserves_positive_command (system_b.test_negation_and_safety.TestNegationAndSafety.test_ordinary_negation_preserves_positive_command) ... ok
test_router_blocks_negation_and_gates_destructive_intents (system_b.test_negation_and_safety.TestNegationAndSafety.test_router_blocks_negation_and_gates_destructive_intents) ... ok
test_router_reports_unavailable_dependency (system_b.test_negation_and_safety.TestNegationAndSafety.test_router_reports_unavailable_dependency) ... ok
test_standalone_cancellation (system_b.test_negation_and_safety.TestNegationAndSafety.test_standalone_cancellation) ... ok
test_entity_extraction_and_normalization (system_b.test_ontology_and_entities.TestOntologyAndEntities.test_entity_extraction_and_normalization) ... ok
test_entity_extraction_negative_no_entities (system_b.test_ontology_and_entities.TestOntologyAndEntities.test_entity_extraction_negative_no_entities) ... ok
test_sb1_sb2_all_37_intents_have_normalized_examples (system_b.test_ontology_and_entities.TestOntologyAndEntities.test_sb1_sb2_all_37_intents_have_normalized_examples) ... ok
test_sb3_unavailable_handlers_marked_non_executable (system_b.test_ontology_and_entities.TestOntologyAndEntities.test_sb3_unavailable_handlers_marked_non_executable) ... ok
test_sb4_alias_normalization (system_b.test_ontology_and_entities.TestOntologyAndEntities.test_sb4_alias_normalization) ... ok
test_app_alias_and_entity_extraction (system_b.test_system_b_integration.TestSystemBIntegration.test_app_alias_and_entity_extraction) ... ok
test_fit_rejects_test_split (system_b.test_system_b_integration.TestSystemBIntegration.test_fit_rejects_test_split) ... ok
test_multi_turn_context_resolution_and_deterministic_reset (system_b.test_system_b_integration.TestSystemBIntegration.test_multi_turn_context_resolution_and_deterministic_reset) ... ok
test_oos_vs_ambiguous_separation (system_b.test_system_b_integration.TestSystemBIntegration.test_oos_vs_ambiguous_separation) ... ok
test_single_pass_negation_preserves_underlying_intent_and_blocks (system_b.test_system_b_integration.TestSystemBIntegration.test_single_pass_negation_preserves_underlying_intent_and_blocks) ... ok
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
Ran 33 tests in 6.233s

OK
```

---

## 7. Final Verdict: **CONDITIONAL PASS**
Resolve the non-critical `entities.py` overlap/multi-extension issues and add the missing unit tests listed in `phase_3a_1_risk_register.md` before Phase 3B dataset construction.

---

## 8. Audit A Complete Intent Mapping Table (37 Canonical + 3 Aliases)

| canonical_intent | examples_present | alias_of | execution_status | handler | dependency_status | notes |
|---|---|---|---|---|---|---|
| `open_app` | True (7) | — | Executable (mocked) | `open_or_switch_app` | Available | Also target of `switch_app` |
| `close_app` | True (5) | — | Executable (mocked, gated) | `close_app` | Available | Safety-sensitive |
| `list_apps` | True (4) | — | Executable (read-only) | `list_running_apps` | Available | Safe telemetry |
| `get_active_window` | True (4) | — | Executable (read-only) | `get_active_window` | Available | Safe telemetry |
| `create_file` | True (4) | — | Executable (sandboxed) | `create_file` | Available | — |
| `create_folder` | True (4) | — | Executable (sandboxed) | `create_folder` | Available | — |
| `open_file_folder` | True (5) | — | Executable (sandboxed/mocked) | `open_file / open_folder` | Available | Also target of `open_file` |
| `rename_file` | True (3) | — | Executable (sandboxed, gated) | `rename_file` | Available | Safety-sensitive |
| `rename_folder` | True (3) | — | Executable (sandboxed, gated) | `rename_folder` | Available | Safety-sensitive |
| `delete_file` | True (4) | — | Executable (sandboxed, gated) | `delete_file` | Available | Destructive |
| `delete_folder` | True (3) | — | Executable (sandboxed, gated) | `delete_folder` | Available | Destructive |
| `search_files` | True (4) | — | Executable (sandboxed) | `search_files` | Available | — |
| `move_file` | True (3) | — | Executable (sandboxed, gated) | `move_file` | Available | Safety-sensitive |
| `list_files` | True (4) | — | Executable (sandboxed) | `list_files` | Available | Also target of `list_directory` |
| `shutdown_system` | True (3) | — | Mocked only (gated) | `shutdown_system` | Available | Critical destructive |
| `restart_system` | True (3) | — | Mocked only (gated) | `restart_system` | Available | Critical destructive |
| `lock_system` | True (3) | — | Mocked only (gated) | `lock_system` | Available | Safety-sensitive |
| `logout_user` | True (3) | — | Mocked only (gated) | `logout_user` | Available | Critical destructive |
| `sleep_system` | True (3) | — | Mocked only (gated) | `sleep_system` | Available | Safety-sensitive |
| `increase_volume` | True (4) | — | Mocked only | `increase_volume` | Available | — |
| `decrease_volume` | True (4) | — | Mocked only | `decrease_volume` | Available | — |
| `mute_volume` | True (4) | — | Mocked only | `mute_volume` | Available | — |
| `get_system_info` | True (4) | — | Executable (read-only) | `get_system_info` | Available | Safe telemetry |
| `type_text` | True (4) | — | Mocked only | `type_text` | Available | — |
| `insert_predefined_text` | True (4) | — | Mocked only | `insert_predefined_text` | Available | — |
| `copy_text` | True (4) | — | Mocked only | `copy_text` | Available | — |
| `paste_text` | True (4) | — | Mocked only | `paste_text` | Available | — |
| `select_all` | True (4) | — | Mocked only | `select_all` | Available | — |
| `undo_action` | True (4) | — | Mocked only | `undo_action` | Available | — |
| `redo_action` | True (3) | — | Mocked only | `redo_action` | Available | — |
| `record_macro` | True (3) | — | **Unavailable** | `_start_macro_recording` | **Missing `pynput`** | Routed as `unavailable_dependency` |
| `stop_macro` | True (3) | — | **Unavailable** | `_stop_macro_recording` | **Missing `pynput`** | Routed as `unavailable_dependency` |
| `play_macro` | True (4) | — | **Unavailable** | `_play_macro` | **Missing `pynput`** | Routed as `unavailable_dependency` |
| `list_macros` | True (3) | — | Executable (isolated DB) | `_list_macros` | Available | SQLite read |
| `read_screen` | True (4) | — | **Unavailable** | `_read_screen` | **Missing `pytesseract`/Tesseract** | Routed as `unavailable_dependency` |
| `undo_last_action` | True (4) | — | Executable (sandboxed, gated) | `undo_last_creation` | Available | Destructive |
| `list_desktop` | True (4) | — | Mocked/read-only | `list_desktop_files` | Available | — |
| `open_file` *(alias)* | Via `open_file_folder` | `open_file_folder` | Mapped | `open_file / open_folder` | Available | Normalized via `ALIAS_MAP` |
| `list_directory` *(alias)* | Via `list_files` | `list_files` | Mapped | `list_files` | Available | Normalized via `ALIAS_MAP` |
| `switch_app` *(alias)* | Via `open_app` | `open_app` | Mapped | `open_or_switch_app` | Available | Normalized via `ALIAS_MAP` |
