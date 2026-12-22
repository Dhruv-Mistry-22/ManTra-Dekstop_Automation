# Phase 5C Entity Extraction & Normalization Analysis

Measured independently of normalization-coupled classifier flags (`entity_standalone.json`):
- **Standalone Entity Extraction (`extract_entities()`):** `TP = 39`, `FP = 9`, `FN = 11` → **Precision = `0.8125`**, **Recall = `0.7800`**, **F1 = `0.7959`**.
- **Normalization Exact Match (`normalize_utterance()`):** **`1.0000`** (`124/124` matched `expected_normalized_form`).
- **Entity Variation Category (`n=10`):** Frozen System B achieved **`0.9000`** accuracy (`0.8333` Macro-F1) vs System A **`0.5000`** (`0.4000` Macro-F1), handling multi-dot extensions (`release.v3.tar.gz`, `project.env.local.json`), quoted/unquoted Windows paths with spaces, and unseen apps (`obsidian`, `docker desktop`, `figma`).
- **Extraction Errors:** `FN=11` came from unseen typoed entity strings (`chorme`, `notpad`, `budget dot xlsx`), and `FP=9` from context turn-2 or non-entity-annotated challenge items where an app/folder word appeared.
