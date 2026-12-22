# Phase 5B.1 Entity Metric Audit

- **Observation:** `B1` and `B5` reported `entity_f1 = 0.0000` (`TP=0, FP=0, FN=116`).
- **Root Cause:** In `research/system_b/classifier.py`, `use_entity_normalization=False` skips calling `normalize_utterance()` and assigns `ents = {"app": "", "file": "", "folder": ""}`, disabling entity extraction output in `SystemBPrediction.entity` alongside placeholder normalization.
- **Independent Recalculation (`extract_entities()` on `test.jsonl`, `N = 184`):**
  - `TP = 116`, `FP = 0`, `FN = 0` → **Precision = `1.0000`**, **Recall = `1.0000`**, **F1 = `1.0000`**.
- **Why `B0` Had `FP = 3` (`Precision = 0.9748`):** On `3` test records (`ctx2_*` turn-2 pronoun items where `test.jsonl` `entity_value=""` because no literal entity appeared in the turn-2 surface text), `B0` resolved the entity from `MemoryBank` and populated `pred.entity`, which `_entity_prf()` counted as `FP=3`, whereas `B3` (`no_context_memory`) had `FP=0` (`F1=1.0000`).
