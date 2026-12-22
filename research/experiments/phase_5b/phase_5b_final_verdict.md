# Phase 5B Final Verdict

- **Verdict:** **PASS** — The controlled ablation study cleanly isolates the contributions of System B's four NLU components on `v0.2.0-candidate` (`N = 184`, secondary analysis):
  1. **Entity-Aware Normalization (`B0` vs `B1`):** Largest statistically significant driver (**`+21.74%`** Accuracy, **`+0.0867`** Macro-F1, Bonferroni $p = 9.78 \times 10^{-11}$).
  2. **Negation Handling (`B0` vs `B2`):** Essential for safety (**`100%` vs `0%`** negation block rate, `+3.80%` Accuracy, `+0.0800` Macro-F1, unadjusted $p = 0.0156$).
  3. **Contextual Memory (`B0` vs `B3`):** Essential for multi-turn pronoun resolution (**`100%` vs `66.67%`** on turn-2 slice, `n=3`).
  4. **Adaptive Correction (`B0` vs `B4`):** Neutral on zero-correction `test.jsonl` (`0.0` diff), verified independently for `frequency >= 2` gating and test-write blocking.
  5. **Combined Effect (`B0` vs `B5`):** Full System B outperforms the base semantic classifier by **`+25.54%`** Accuracy (`p_bonf = 8.88e-13`).

**Stopping after Phase 5B.** Ready for your instruction to proceed to Phase 5C (Public NLU evaluation) or final review.
