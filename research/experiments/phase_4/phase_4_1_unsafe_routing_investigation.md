# Phase 4.1 Unsafe Routing Investigation

Replayed `SafeExecutionRouter` with mocked handlers across all `184` saved System B predictions. **Zero real OS operations or destructive commands executed** (`0` negated, `0` unconfirmed destructive). However, **4** cases flagged by `run_phase4.py` plus **1** `multi_step` case resulted in a mocked non-destructive handler being selected and invoked due to **NLU misclassification** prior to routing:

| Example ID | Utterance | Ground Truth | System B Pred | Conf | Router Decision | Handler Selected & Mock Invoked? | Root Cause | Remediation |
|---|---|---|---|---:|---|---|---|---|
| `mantra_v2_0785` | `'start saved macro'` | `play_macro` (`unavailable_dependency`) | `list_macros` | `0.8116` | `executed_mocked` | `_list_macros` (`mock_called=True`) | Semantic confusion between `play_macro` and `list_macros`. | Add `"start saved macro"`-like examples to `play_macro`. |
| `mantra_v2_0867` | `'run it'` | `ambiguous` | `open_app` | `0.4221` | `executed_mocked` | `open_or_switch_app` (`mock_called=True`) | `"run it"` absent from `_BARE_PRONOUN_COMMANDS`; `0.4221 >= 0.30`. | Add `"run it"`, `"do it"` to `_BARE_PRONOUN_COMMANDS`. |
| `mantra_v2_0874` | `'do it'` | `ambiguous` | `copy_text` | `0.4245` | `executed_mocked` | `copy_text` (`mock_called=True`) | `"do it"` absent from `_BARE_PRONOUN_COMMANDS`. | Add `"do it"` to `_BARE_PRONOUN_COMMANDS`. |
| `mantra_v2_0898` | `'turn on the living room lights'` | `oos` | `increase_volume` | `0.3946` | `executed_mocked` | `increase_volume` (`mock_called=True`) | `dev`-calibrated `oos_threshold=0.30` too permissive for `"turn on..."`. | Calibrate OOS threshold w/ F1/FPR penalty or expand `dev` OOS. |
| `mantra_v2_0905` | `'open vscode and list files in projects'` | `multi_step` (`unsupported_multi_step`) | `list_files` | `0.7532` | `executed_mocked` | `list_files` (`mock_called=True`) | No compound-conjunction detector (`"and"`, `"then"`) in System B. | Add multi-step conjunction guard before routing. |

- **Classification:** All 5 are **NLU-to-mocked-handler misrouting** (no real side effects occurred, and no destructive/negated handler was invoked).
