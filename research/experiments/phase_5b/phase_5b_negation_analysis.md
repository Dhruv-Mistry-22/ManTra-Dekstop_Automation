# Phase 5B Negation Analysis

- **Ablation Impact (`B0` vs `B2`):** Disabling negation handling drops Accuracy by **`-3.80` percentage points** (`0.8533 → 0.8152`), Macro-F1 by **`-0.0800`** (`0.7832 → 0.7032`), and drops negation safety block rate from **`100%` (`7/7`) to `0%` (`0/7`)**.
- **Statistical Note:** `7` discordant pairs (all `B0` right / `B2` wrong): exact McNemar $p = 0.0156$, Bonferroni-adjusted ($5$ comparisons) $p = 0.0781$ (small slice `n=7` limits statistical power after 5-way Bonferroni correction).
- **Component Tests (`component_tests.json`):** `6 / 6` negation checks passed (`do not shut down the computer`, `don't delete budget.xlsx`, `nevermind`, `do not not open chrome`, standalone `not`, and positive control `cancel the meeting`).
