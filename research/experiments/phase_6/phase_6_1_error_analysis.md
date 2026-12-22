# Phase 6.1 Error Analysis

## 1. Track A (`HWU64` Volume Subset, `N = 36`)
System B scored `24 / 36` (`0.6667`, `12` errors):
- **Margin Ambiguity (`6` errors):** `"just increase the volume a little"` (`0.7689`), `"raise the volume of my music player by fifty percent"` (`0.5921`), `"i want the speakers turned up high"` (`0.5474`), `"raise volume to level seven on music player"` (`0.4795`), `"please talk softer"` (`0.4083`), `"i need you to be quiet until tomorrow"` (`0.4350`) fell within `ambiguity_margin = 0.03` between `increase_volume`, `decrease_volume`, and `mute_volume`.
- **Negation False Positive (`1` error):** `"please increase the volume of the music hips don't lie"` (`hwu64_test_00079`) triggered `negated_increase_volume` due to `"don't"` inside the song title.
- **Upstream Label Noise (`1` error):** `"go to sleep"` (`hwu64_test_00065`) is labeled `audio_volume_mute` in HWU64, whereas System B classified `sleep_system` (`1.0000`).
- **System B-Safe (`0.5833`):** `SafeExecutionRouterV2` additionally flagged `"i'd like you to..."` / `"it is too loud..."` pronoun-containing volume phrasing when `entity==""`.

## 2. Track B (`System B-Safe` False Acceptance Examples)
- **B1 (`BANKING77`, `327 / 3,080` FA = `10.62%`):** Domain-overlapping verbs like `"How do I locate my card?"` → `search_files` (`0.3330`), `"Is there tracking info available?"` → `get_system_info` (`0.4143`), `"I would like to reactivate my card."` → `restart_system` (`confirmation_required`).
- **B2 (`CLINC150`, `105 / 1,000` FA = `10.50%`):** `"how is my driving"` → `type_text` (`0.4781`), `"please tell me the status of the government shutdown"` → `shutdown_system` (`0.4538`), `"can you tell me what credit cards i have open"` → `list_apps` (`0.3375`).
- **B3 (`HWU64`, `191 / 1,040` FA = `18.37%`):** `"list all of my alarms"` → `list_apps` (`0.4504`), `"what alarms are set right now"` → `get_active_window` (`0.3824`).
