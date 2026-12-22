# Phase 5B Contextual Memory Analysis

- **Ablation Impact (`B0` vs `B3`):** Disabling `ResearchMemoryBank` reduces `context_turn2_acc` from **`1.0000` (`3/3`) to `0.6667` (`2/3`)** (`-0.54` percentage points overall Accuracy, `1` discordant pair, $p = 1.0$).
- **Component Tests (`component_tests.json`):** `same_type_and_isolation=True`, `conflict_guard_and_typed=True`, `reset=True` (verifying pronoun resolution, conflicting `app`+`file` ambiguity guard, typed references `"the app"`, `reset()`, and cross-instance isolation).
- **Limitation:** Because `test.jsonl` contains only `3` `context_required` turn-2 items, overall Accuracy difference is small despite `100%` vs `66.67%` slice impact.
