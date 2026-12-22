# Phase 5B Adaptive Correction Analysis

- **Ablation Impact (`B0` vs `B4`):** On `v0.2.0-candidate` (`test.jsonl`, `N=184`), `B0` and `B4` achieved identical metrics (`0.8533` Accuracy, `0` discordant pairs) because `train.jsonl` contains `0` user-correction overrides (`corrections` table empty, enforcing zero test-time learning).
- **Isolated Component Tests (`component_tests.json`):**
  - `freq1_blocked=True`: Single correction (`"boot up brave"`, `freq=1`) does not override.
  - `freq2_applied=True`: Repeated training correction (`freq=2`) overrides to `"open_app"`.
  - `unseen_ignored=True`: Unrelated utterances are unaffected.
  - `test_write_blocked=True`: `allow_writes=False` raises `RuntimeError` on any test-time write attempt.
