# Phase 5C.4 Dataset Overlap Report (Public vs. ManTra)

Checked normalized exact-utterance overlap between all `47,819` public records (`HWU64`, `CLINC150`, `BANKING77`) and ManTra's `1,063` records (`939` `v0.2.0-candidate` + `124` `robustness_challenge_v1`):

- **HWU64 (`11,036` records):** **`13`** exact matches (volume/audio commands such as `"volume up"`, `"turn up the volume"`, `"mute"`).
- **CLINC150 (`23,700` records):** **`11`** exact matches (general conversational/OOS phrases such as `"tell me a funny joke"`, `"nevermind"`).
- **BANKING77 (`13,083` records):** **`0`** exact matches.

**Handling Policy:** Public splits are preserved intact; overlapping items are logged in `public_dataset_manifest.json` so public evaluations can report both full-split and overlap-excluded numbers without altering official test splits.
