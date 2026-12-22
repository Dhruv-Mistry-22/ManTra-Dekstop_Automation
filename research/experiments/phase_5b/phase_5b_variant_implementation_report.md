# Phase 5B Variant Implementation Report

| Variant | Entity Norm | Negation Guard | Context Memory | Adaptive Learning | Implementation Mechanism |
|---|---|---|---|---|---|
| **B0** (`full_system_b`) | `True` | `True` | `True` | `True` | `SystemBClassifier(..., **flags)` |
| **B1** (`no_entity_norm`) | **`False`** | `True` | `True` | `True` | Bypasses `normalize_utterance()`, passing raw text to `all-MiniLM-L6-v2`. |
| **B2** (`no_negation`) | `True` | **`False`** | `True` | `True` | Bypasses `analyze_negation()`, classifying raw negated utterances directly. |
| **B3** (`no_context_memory`) | `True` | `True` | **`False`** | `True` | Disables `ResearchMemoryBank` pronoun resolution & turn-1 updates. |
| **B4** (`no_adaptive`) | `True` | `True` | `True` | **`False`** | Bypasses `ResearchCorrectionStore` lookup. |
| **B5** (`base_semantic_only`) | **`False`** | **`False`** | **`False`** | **`False`** | Pure `all-MiniLM-L6-v2` over `NORMALIZED_EXAMPLES_37` + `dev` OOS threshold. |

System B-Safe (`research/system_b_safe/`) is **not** merged into this ablation matrix; its 9-layer router contribution is separate from `SystemBClassifier`'s 4 NLU components.
