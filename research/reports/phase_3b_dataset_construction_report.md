# Phase 3B Dataset Construction Report

> **Scope:** Dataset construction, grouped splitting, provenance, and validation only. No baseline models were trained or evaluated, and no performance metrics are reported.

## 1. Actual Dataset Size & Split Distribution
- **Total Candidate Records:** `299` (`research/datasets/native_mantra/raw_candidates.jsonl`)
- **Split Distribution (`60/20/20` grouped by `paraphrase_family_id` & `conversation_id`, `seed=202601`):**
  - `train`: `184` examples (`156` unique families)
  - `dev`: `58` examples (`48` unique families)
  - `test`: `57` examples (`48` unique families)
- **Checksums:** Recorded in `research/datasets/split_manifests/split_manifest.json` and `research/datasets/provenance/provenance_manifest.json`.

## 2. Execution-Capability & Category Distribution
- `executable`: `235`
- `unavailable_dependency`: `20` (`record_macro`: 5, `stop_macro`: 5, `play_macro`: 5, `read_screen`: 5)
- `out_of_scope` (`oos`): `15`
- `blocked_negation` (`negated_*`): `14`
- `clarification_required` (`ambiguous`): `10`
- `unsupported_multi_step` (`multi_step`): `5`

## 3. Per-Intent Counts (`48` distinct canonical labels)
`open_app`: 21, `close_app`: 19, `oos`: 15, `create_file`: 13, `delete_file`: 11, `open_file_folder`: 11, `ambiguous`: 10, `create_folder`: 10, `list_apps`: 7, `move_file`: 7, `rename_file`: 7, `search_files`: 7, `shutdown_system`: 7, `delete_folder`: 6, `get_active_window`: 6, `list_files`: 6, `restart_system`: 6, `type_text`: 6, `copy_text`: 5, `decrease_volume`: 5, `get_system_info`: 5, `increase_volume`: 5, `insert_predefined_text`: 5, `list_desktop`: 5, `list_macros`: 5, `lock_system`: 5, `logout_user`: 5, `multi_step`: 5, `mute_volume`: 5, `paste_text`: 5, `play_macro`: 5, `read_screen`: 5, `record_macro`: 5, `redo_action`: 5, `rename_folder`: 5, `sleep_system`: 5, `stop_macro`: 5, `undo_action`: 5, `undo_last_action`: 5, `negated_open_app`: 3, `negated_unknown`: 3, `negated_delete_file`: 2, `negated_shutdown_system`: 2, `negated_close_app`: 1, `negated_delete_folder`: 1, `negated_logout_user`: 1, `negated_restart_system`: 1.

*(All 37 canonical intents appear in `train`, `dev`, and `test`; `missing_37_intents_by_split == {}`.)*

## 4. Generation & Annotation Provenance
- **Generation Source:** `programmatic_template_v1` (`research/scripts/build_native_dataset.py`).
- **Annotation Status:** `candidate_unreviewed` (`annotator_id: "phase3b_generator_unreviewed"`).
- **Human Review / Inter-Annotator Agreement:** **Unmeasured** (no two independent human reviewers have annotated the dataset yet; Cohen's $\kappa$ is not fabricated).

## 5. Leakage, Duplicate, & Validation Checks
- **Paraphrase-Family Cross-Split Leaks:** `0`
- **Conversation Cross-Split Leaks:** `0`
- **Exact Cross-Split Duplicate Utterances:** `0`
- **Near-Duplicate Cross-Split Utterances (`RapidFuzz >= 95`):** `0`
- **Validation Errors:** `0` (`research/datasets/validation/dataset_validation_report.md`)
- **Entity Overlap (`train` ∩ `test`):** `12` shared entity strings (expected when evaluating general command understanding over common Windows apps/folders across distinct phrasing families).

## 6. Public NLU License Findings
Documented in `research/datasets/public_nlu/public_nlu_compatibility_report.md`:
- **CLINC150** (`CC BY 3.0`), **HWU64** (`CC BY 4.0`), **BANKING77** (`CC BY 4.0`), **SLURP** (`CC BY 4.0`).
- Not bundled/redistributed; acquisition script provided at `research/datasets/public_nlu/acquire_and_preprocess.py` (requires `datasets>=2.18.0`).

## 7. Unresolved Limitations
1. All `299` native records are programmatic candidate examples (`candidate_unreviewed`) awaiting dual human review and Cohen's $\kappa$ measurement before final publication.
2. Individual negated subclasses (`negated_close_app`, `negated_logout_user`, etc.) have `1–3` examples each and should be evaluated as an aggregated `blocked_negation` slice unless expanded.
3. `pynput` and `pytesseract`/Tesseract remain unavailable in `venv`, so the `20` macro/OCR examples are flagged `unavailable_dependency`.

## 8. Exact Scripts, Commands, & Test Results
- Build dataset: `.\venv\Scripts\python.exe -m research.scripts.build_native_dataset` → `Generated 299 candidate records across train/dev/test.` (Exit `0`)
- Validate dataset: `.\venv\Scripts\python.exe -m research.datasets.validation.validate_dataset` → `Validated 299 records | errors=0 | exact_dups=0 | near_dups=0` (Exit `0`)
- Full test suite: `.\venv\Scripts\python.exe -m unittest discover -s research\tests -p "test_*.py" -v` → `Ran 46 tests in 7.143s` — `OK` (Exit `0`)
