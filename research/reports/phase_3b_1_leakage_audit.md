# Phase 3B.1 Leakage & Split Quality Audit

## 1. Split Algorithm Inspection (`research/scripts/build_native_dataset.py`)
- `_assign_group_splits()` groups by `paraphrase_family_id` (and `conversation_id` for multi-turn sequences) using `random.Random(202601)`.
- Across all `299` records:
  - **Paraphrase-family cross-split leaks:** `0`
  - **Conversation-ID cross-split leaks:** `0`
  - **Exact cross-split duplicate utterances:** `0`
  - **Cross-split RapidFuzz `fuzz.ratio >= 95` pairs:** `0`

## 2. Cross-Split Overlap Below 95% & Shared Templates
- **Cross-split pairs with `fuzz.ratio >= 80`:** `23` pairs (highest `90.0`: `'rename folder backup'` [train] vs `'remove folder backup'` [test]; `85.7`: `'open the file'` [test] vs `'open the folder'` [dev]; `84.6`: `'open chrome'` [test] vs `'not open chrome'` [dev]). These are legitimate contrastive pairs across distinct intents/polarities rather than paraphrased duplicates.
- **Shared `normalized_utterance` templates across splits:** `19` (e.g., `open [APP]` appearing with `chrome` in `test` and `notepad` in `train`).
- **Shared `entity_value` (`train` ∩ `test`):** `12` entities (`backup`, `chrome`, `discord`, `documents`, `downloads`, `draft.txt`, `notepad`, `notes.txt`, `project.test.config.json`, `projects`, etc.).

## 3. Limitations of Duplicate Detection
- `rapidfuzz.fuzz.ratio` measures character-level Levenshtein similarity only; it cannot detect semantic paraphrases with disjoint surface words (e.g., `"shut down"` vs `"power off"`) and penalizes short commands differently than long sentences. Therefore, `paraphrase_family_id` grouping—not `fuzz.ratio` alone—is the primary anti-leakage control.
