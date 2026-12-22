# System B — Known Limitations & Trade-Offs (Phase 3A)

1. **No Accuracy Claims Yet:** System B has passed unit and functional integration tests, but has **not** yet been evaluated on Track A/B benchmarks against System A or other baselines.
2. **Unavailable Execution Dependencies:** `record_macro`, `stop_macro`, `play_macro` (`pynput` missing) and `read_screen` (`pytesseract`/Tesseract missing) are flagged `execution_available: false` and routed as `unavailable_dependency`.
3. **Conservative Double-Negation Policy:** `analyze_negation()` treats double negation (e.g., `"Do not not open Chrome"`) conservatively as `is_negated=True` so safety blocking is never bypassed by nested negations.
4. **Alias Collapse Trade-off:** Collapsing `switch_app` → `open_app`, `open_file` → `open_file_folder`, and `list_directory` → `list_files` aligns predictions with `execute_task()` handlers, but removes sub-intent granularity unless handlers are later separated.
5. **Regex-Based Entity Extraction Scope:** `research/system_b/entities.py` uses closed vocabularies (`KNOWN_APPS`, `FOLDER_NAMES`) and file-extension regexes (`_FILE_RE`); unseen app/folder names outside those lists are not placeholder-normalized unless added or learned.
6. **Multi-Step Compounds:** `multi_step` is recognized as a special evaluation label in the ontology/schema, but System B (like System A) predicts a single intent per utterance rather than decomposing compound utterances into sequential action lists.
