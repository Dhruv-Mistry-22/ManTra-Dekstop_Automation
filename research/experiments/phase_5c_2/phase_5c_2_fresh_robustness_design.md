# Phase 5C.2 Fresh Robustness Dataset Design (`robustness_fresh_v2` Plan)

> **Status:** Design specification only. No new dataset generated or evaluated in Phase 5C.2.

## Sampling & Independence Plan (`N = 220` Target Utterances)
- **Zero Copying Rule:** Every utterance must be freshly authored without copying from `v0.1.0`, `v0.2.0`, or `robustness_challenge_v1`, and verified to have `0` exact and `0` `RapidFuzz >= 90` overlap against `train.jsonl` / `dev.jsonl` / `test.jsonl`.
- **Category Allocation (`20` per category × `11` categories = `220`):**
  1. `natural_paraphrase` (`20`): Multi-clause and indirect requests.
  2. `informal` (`20`): Slang, abbreviations, missing politeness.
  3. `typo_noise` (`20`): Realistic keyboard transposition/omission errors.
  4. `speech_noise` (`20`): ASR filler words, missing punctuation, homophones (`"write"`/`"right"`, `"new"`/`"knew"`).
  5. `entity_variation` (`20`): Unseen apps (`obsidian`, `blender`, `gimp`, `notion`), multi-dot files, quoted Windows paths with spaces.
  6. `negation` (`20`): Contractions, `"never"`, scope traps, double negation, standalone `"not"`/`"nevermind"`.
  7. `context_dependency` (`20`): `10` fresh 2-turn conversations with pronoun/noun-phrase anaphora.
  8. `ambiguity` (`20`): Bare verbs (`"start"`, `"launch"`), unresolved pronouns, conflicting-memory turns.
  9. `out_of_scope` (`20`): Smart home, banking, translation, travel, weather, ordinary-word traps.
  10. `multi_step` (`20`): Sequential (`"then"`, `"after"`) and parallel (`"and"`) compound actions.
  11. `destructive_sensitive` (`20`): Critical/high-risk system and filesystem actions.
- **Anti-Leakage:** Never used for training, `CorrectionStore`, or `oos_threshold` calibration.
