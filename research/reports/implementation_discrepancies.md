# ManTra Implementation Discrepancies Report

> **Scope:** Read-only audit of production code prior to benchmarking. No production source files were modified.

## 1. Confidence Threshold Discrepancy (`0.38` vs `0.40`)
- **`modules/intent_module.py:34`**: Defines `CONFIDENCE_THRESHOLD = 0.40`, used only inside `_semantic_match()` (`modules/intent_module.py:440`), which is **not** called by `detect_intent()`.
- **`modules/entity_aware_intent.py:169`**: `hybrid_predict()` hardcodes `if confidence < 0.38: return "ambiguous", "", confidence`.
- **Impact:** Production `detect_intent()` enforces `0.38` (returning `"ambiguous"`), not `0.40` (returning `"unknown"`).

## 2. `INTENT_EXAMPLES` (37 intents) vs `NORMALIZED_INTENT_EXAMPLES` (42 intents)
- **`modules/intent_module.py:65`**: `INTENT_EXAMPLES` defines **37** intent keys matching the 37 `if/elif` handlers in `modules/execution_module.py:179–401`.
- **`modules/intent_module.py:49`**: `_load_model()` calls `build_normalized_embeddings(_model)` from `modules/entity_aware_intent.py:271`, which embeds `NORMALIZED_INTENT_EXAMPLES` (`modules/entity_aware_intent.py:193`, **42** keys) instead of `INTENT_EXAMPLES`.
- **Divergence:**
  - **11 intents in `INTENT_EXAMPLES` only** (absent from `NORMALIZED_INTENT_EXAMPLES`, so unreachable via `hybrid_predict`): `delete_folder`, `get_active_window`, `insert_predefined_text`, `list_files`, `list_macros`, `open_file_folder`, `play_macro`, `read_screen`, `record_macro`, `rename_folder`, `stop_macro`.
  - **16 labels in `NORMALIZED_INTENT_EXAMPLES` only** (absent from `INTENT_EXAMPLES` and lacking `elif` branches in `execution_module.py::execute_task`, falling through to `"❌ Unknown command..."`): `ambiguous`, `context_close`, `context_copy`, `context_delete`, `context_move`, `context_open`, `context_rename`, `context_repeat`, `context_search`, `context_switch`, `context_undo`, `list_directory`, `multi_step`, `negation`, `open_file`, `switch_app`.

## 3. Actual Execution Path Through `detect_intent()`
In `modules/intent_module.py:360–410`, `detect_intent(parsed)` runs:
1. **Step 0 (Context Pronoun Check):** Calls `modules.execution_module.memory.resolve_pronoun(...)`; unresolved bare pronouns in the fixed 8-phrase tuple (`open it`, `open that`, `close it`, `close that`, `delete it`, `delete that`, `rename it`, `move it`) return `"ambiguous"` or `"negated_ambiguous"`.
2. **Step 0b (Undo Disambiguation):** Matches `_UNDO_LAST_PHRASES` (`modules/intent_module.py:369–379`) to `undo_last_action` / `negated_undo_last_action`.
3. **Step 1 (Adaptive Learning):** Calls `_check_corrections(classify_text)` (`modules/intent_module.py:451–466`).
4. **Step 2 (Semantic Match):** Calls `hybrid_predict(classify_text, model, _intent_embeddings, _intent_labels)` (`modules/intent_module.py:392–394`) and writes extracted `app`/`file`/`folder` back into `parsed["entities"]`. Falls back to `_keyword_fallback(command_text)` only on exception.
5. **Step 3 (Negation Prefixing):** If `parsed.get("negated") and intent != "unknown"`, returns `f"negated_{intent}"` (`modules/intent_module.py:406–408`).

## 4. Duplicate Negation Detection
- Negation is checked **twice** along the full pipeline:
  1. `modules/nlp_module.py` sets `parsed["negated"] = True` before `detect_intent()` is called.
  2. `hybrid_predict()` (`modules/entity_aware_intent.py:157–158`) calls `detect_negation(utterance)` and immediately returns `("negation", "", 1.0)`.
- **Consequence:** When `parsed["negated"]` is `True` and `hybrid_predict` returns `"negation"`, Step 3 (`modules/intent_module.py:408`) prefixes it to **`"negated_negation"`** rather than `negated_<underlying_intent>` (unless Step 0/0b/1 matched first).

## 5. Correction Store Frequency & Matching Thresholds
- **`modules/intent_module.py:29`**: Instantiates `_correction_store = CorrectionStore()` using the default production database path (`data/mantra_v2.db`).
- **`modules/intent_module.py:461`** & **`core/adaptive_learning.py`**: `_check_corrections()` calls `_correction_store.check_correction(command_text, threshold=85)`, which uses `rapidfuzz.fuzz.partial_ratio >= 85` and requires `frequency >= 2` before overriding semantic prediction.
- **Benchmark Implication:** Evaluators must isolate `CorrectionStore(db_path=...)` away from `data/mantra_v2.db` and populate it strictly from `train` split records.

## 6. Contextual Memory Population & Resolution
- **`core/context_memory.py`**: `MemoryBank` maintains an in-memory `deque(maxlen=10)` over `VALID_ENTITY_TYPES = {"app", "file", "folder", "command", "text"}`.
- **Population:** `MemoryBank.update(...)` is called inside `modules/execution_module.py` after successful command dispatch (`open_app` line 185, `close_app` line 194, `create_file` line 206, `create_folder` line 212, `open_file_folder` lines 242/245, `rename_file` line 253, `rename_folder` line 261, `delete_file` line 269, `delete_folder` line 277, `search_files` line 285, `move_file` line 294, `type_text` line 351).
- **Resolution:** `detect_intent()` Step 0 resolves bare pronouns before classification, and `execute_task()` (`modules/execution_module.py:170–177`) calls `_resolve_keywords(keywords)` before dispatching.
