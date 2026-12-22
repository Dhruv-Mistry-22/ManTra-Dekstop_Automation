# Phase 5B Entity Normalization Analysis

- **Ablation Impact (`B0` vs `B1`):** Disabling entity normalization drops Accuracy by **`-21.74` percentage points** (`0.8533 → 0.6359`, `41` vs `1` discordant pairs, Bonferroni $p = 9.78 \times 10^{-11}$) and Macro-F1 by **`-0.0867`** (`0.7832 → 0.6965`).
- **Entity Extraction Metrics (`B0`):** `TP=116`, `FP=3`, `FN=0` (`Precision=0.9748`, `Recall=1.0000`, `F1=0.9872`).
- **Component Tests (`component_tests.json`):** `6 / 6` entity cases passed (`open chrome` → `chrome`, unseen `open notion` → `""`, quoted Windows path with spaces → `c:\users\test user\documents\report.pdf`, multi-dot `archive.tar.gz` → `archive.tar.gz`, contextual `downloads` → `downloads`, ordinary-word `"my work on notes is done"` → `""`).
- **Why It Matters:** Without `[APP]`/`[FILE]`/`[FOLDER]` placeholders, unseen apps/paths dilute cosine similarity against `NORMALIZED_EXAMPLES_37` and raise `ambiguous_rate` from `5.43%` to `17.93%`.
