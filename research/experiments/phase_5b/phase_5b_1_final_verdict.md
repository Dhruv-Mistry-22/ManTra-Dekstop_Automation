# Phase 5B.1 Final Audit Verdict

- **Verdict:** **CONDITIONAL PASS** — *All Phase 5B ablation metrics, 5-way Bonferroni McNemar statistics, and test-set isolation checks are independently verified; however, two experimental limitations must be explicitly stated:*
  1. **Entity Extraction Coupling (`B1`, `B5`):** `use_entity_normalization=False` skips `normalize_utterance()`, causing `entity_f1=0.0000` in `B1`/`B5` even though standalone `extract_entities()` achieves `F1=1.0000` (`116/116`) on `test.jsonl`.
  2. **Adaptive Correction Unmeasurability (`B4`):** `train.jsonl` has `0` correction overrides, making `B0 == B4` on `test.jsonl`; adaptive correction behavior is verified via isolated component tests only.

**Stopping after Phase 5B.1.** Ready for your instruction to proceed to Phase 5C (Public NLU evaluation).
