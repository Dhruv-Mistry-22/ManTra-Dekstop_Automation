# System A — Frozen Original ManTra Specification

- **Frozen Git Commit:** `869f5f1b8282d63aab0346df16dc4af32179205d` (`869f5f1 Replace legacy project with finalized ManTra`)
- **Status:** Immutable production baseline; never modified for benchmarking.

## Exact Production Behavior

1. **Intent Examples & Embedding Labels:**
   - `modules/intent_module.py:65` defines `INTENT_EXAMPLES` (37 intents), whereas `_load_model()` (`modules/intent_module.py:49`) calls `build_normalized_embeddings(_model)` (`modules/entity_aware_intent.py:271`), which embeds `NORMALIZED_INTENT_EXAMPLES` (`modules/entity_aware_intent.py:193`, **42** labels).
   - 11 executable intents are absent from `NORMALIZED_INTENT_EXAMPLES`; 16 normalized labels lack `execute_task()` handlers.
2. **Active Confidence Threshold:**
   - `hybrid_predict()` (`modules/entity_aware_intent.py:169`) applies cosine similarity `< 0.38` → `("ambiguous", "", confidence)`.
   - `CONFIDENCE_THRESHOLD = 0.40` (`modules/intent_module.py:34`) is used only in unused `_semantic_match()`.
3. **Negation Handling:**
   - `process_command()` (`modules/nlp_module.py:92–104`) sets `parsed["negated"] = True` via spaCy `dep_ == "neg"` or `_NEGATION_WORDS`.
   - `hybrid_predict()` (`modules/entity_aware_intent.py:157–158`) independently runs `detect_negation()` (`NEGATION_MARKERS`) and returns `("negation", "", 1.0)`.
   - `detect_intent()` Step 3 (`modules/intent_module.py:406–408`) prefixes `f"negated_{intent}"`, producing `"negated_negation"` when both trigger.
4. **Entity Extraction & Normalization:**
   - `extract_entities()` (`modules/entity_aware_intent.py`) extracts `app` (`KNOWN_APPS`), `file` (`FILE_EXTENSIONS`), `folder` (`FOLDER_NAMES`); `normalize_utterance()` substitutes `[APP]`, `[FOLDER]`, and file placeholders prior to `all-MiniLM-L6-v2` encoding (`local_files_only=True`, `HF_HUB_OFFLINE="1"`).
5. **Contextual Memory:**
   - `MemoryBank` (`core/context_memory.py`) keeps a `deque(maxlen=10)` over `{"app", "file", "folder", "command", "text"}`, updated by `execute_task()` after dispatch.
   - `detect_intent()` Step 0 resolves bare pronouns; unresolved pronouns in the 8-phrase tuple (`open it`, `open that`, `close it`, `close that`, `delete it`, `delete that`, `rename it`, `move it`) return `"ambiguous"` or `"negated_ambiguous"`.
6. **Adaptive Correction Retrieval:**
   - `CorrectionStore.check_correction(command_text, threshold=85)` (`core/adaptive_learning.py`, `modules/intent_module.py:461`) uses `rapidfuzz.fuzz.partial_ratio >= 85` gated by `frequency >= 2`, defaulting to `data/mantra_v2.db`.
7. **Intent-to-Execution Mapping:**
   - `execute_task(intent, keywords, full_command)` (`modules/execution_module.py:165`) resolves `_PRONOUN_TOKENS`, dispatches 37 explicit intent branches + `"unknown"` (`_KNOWN_APP_HINTS` fallback), and returns `"❌ Unknown command..."` for unmapped labels (`switch_app`, `open_file`, `list_directory`, `ambiguous`, `negated_negation`, `context_*`, `multi_step`).
8. **Fallback Behavior:**
   - On `hybrid_predict()` / `_load_model()` exception, `detect_intent()` falls back to `_keyword_fallback(command_text)` (`modules/intent_module.py:469`), which uses unthresholded keyword rules and returns `"unknown"` if no rule matches.
