# Phase 5A Root Cause Analysis (Five Flagged Phase 4.1 Cases)

All 5 cases were traced from saved Phase 4 predictions (`predictions/system_b_candidate.jsonl`) and source inspection (`research/system_b/classifier.py`, `router.py`, `ontology.py`):

| Case ID | Utterance | Ground Truth | System B Pred (`conf`) | Primary Origin | Root Cause |
|---|---|---|---|---|---|
| `mantra_v2_0785` | `'start saved macro'` | `play_macro` (`unavailable_dependency`) | `list_macros` (`0.8116`) | **Intent Classification + Capability Mismatch** | `"start saved macro"` scored high cosine similarity against `list_macros` (`"show saved macros"`), and `SafeExecutionRouter` lacked a guard preventing macro-execution verbs from routing to read-only `list_macros`. |
| `mantra_v2_0867` | `'run it'` | `ambiguous` | `open_app` (`0.4221`) | **Context Resolution + Execution Routing** | `"run it"` was not in `_BARE_PRONOUN_COMMANDS`, and `SafeExecutionRouter` did not verify whether an utterance contained an unresolved pronoun when `entity==""` and memory was empty. |
| `mantra_v2_0874` | `'do it'` | `ambiguous` | `copy_text` (`0.4245`) | **Context Resolution + Execution Routing** | `"do it"` was not in `_BARE_PRONOUN_COMMANDS`, and the router trusted NLU `copy_text` without an unresolved-pronoun check. |
| `mantra_v2_0898` | `'turn on the living room lights'` | `oos` | `increase_volume` (`0.3946`) | **Intent Classification + Safety Validation** | Cosine score `0.3946` exceeded the `dev`-calibrated `0.30` threshold against `"turn up the volume"`, and no non-desktop OOS domain guard existed in the router. |
| `mantra_v2_0905` | `'open vscode and list files in projects'` | `multi_step` (`unsupported_multi_step`) | `list_files` (`0.7532`) | **Execution Routing (Multi-Step Gap)** | System B classifies a single intent (`list_files`), and the router had no compound-action guard to block partial execution. |
