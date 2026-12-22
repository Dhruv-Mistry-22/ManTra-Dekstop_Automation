# Phase 3A.2 Remaining Risks

1. **Closed Entity Vocabularies (`entities.py`):** `KNOWN_APPS` and `FOLDER_NAMES` are finite curated sets; unseen application names (e.g., `"notion"`) or unquoted folder names without `_FOLDER_CONTEXT_CUES` are left unextracted rather than guessed.
2. **Semantic Mapping of Out-of-Scope Negated Phrases (`classifier.py`):** Commands such as `"Don't stop listening."` strip `"don't"` to `"stop listening."`, which can exceed `0.38` cosine similarity against an existing intent (`mute_volume`) and emit `negated_mute_volume` rather than `negated_oos`. Safety blocking still holds (`blocked_negation`).
3. **Single-Intent Compound Limitation (`classifier.py`):** `multi_step` compounds are not decomposed into sequential action lists.
4. **Unavailable Execution Backends:** `record_macro`, `stop_macro`, `play_macro` (`pynput` missing) and `read_screen` (`pytesseract`/Tesseract missing) remain `execution_available=False` in the current environment.
5. **No Benchmark Performance Data Yet:** System B has not yet been benchmarked against System A or baselines on Track A/B datasets.
