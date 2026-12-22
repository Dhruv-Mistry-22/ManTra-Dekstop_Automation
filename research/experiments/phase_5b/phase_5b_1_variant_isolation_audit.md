# Phase 5B.1 Variant Isolation Audit

Inspected `research/system_b/classifier.py` and `research/experiments/phase_5b/run_phase5b.py`. Each variant (`B0`–`B5`) uses `SystemBClassifier` configuration flags with isolated SQLite DBs and per-conversation `memory.reset()`.

| Variant | Entity Norm | Entity Extract (`predict_one`) | Negation Guard | Context Memory | Adaptive Learning | Execution Order Preserved? | Shared State Leaks? |
|---|---|---|---|---|---|---|---|
| **B0** (`full_system_b`) | ON | ON | ON | ON | ON | Yes | None |
| **B1** (`no_entity_norm`) | **OFF** | **OFF (coupled)** | ON | ON | ON | Yes | None |
| **B2** (`no_negation`) | ON | ON | **OFF** | ON | ON | Yes | None |
| **B3** (`no_context_memory`) | ON | ON | ON | **OFF** | ON | Yes | None |
| **B4** (`no_adaptive`) | ON | ON | ON | ON | **OFF** | Yes | None |
| **B5** (`base_semantic_only`) | **OFF** | **OFF (coupled)** | **OFF** | **OFF** | **OFF** | Yes | None |

**Finding:** `B1` and `B5` toggle `use_entity_normalization=False`, which in `classifier.py` skips `normalize_utterance()` and therefore also zeroes `pred.entity` (see `phase_5b_1_entity_metric_audit.md`). `B5` genuinely represents the base `all-MiniLM-L6-v2` classifier over `NORMALIZED_EXAMPLES_37` with `dev`-calibrated OOS threshold (`0.30`).
