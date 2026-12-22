# System B — Implementation Report (Phase 3A)

> **Isolation Status:** Implemented entirely inside `research/system_b/` with zero imports from production `modules/` or `core/` singletons and zero writes to `data/mantra_v2.db`.

## 1. Module Architecture Diagram

```mermaid
flowchart TD
    U["User Utterance"] --> N["negation.py: analyze_negation()"]
    N --> C["classifier.py: SystemBClassifier.predict_one()"]
    C --> M["memory.py: ResearchMemoryBank"]
    C --> A["adaptive.py: ResearchCorrectionStore (isolated SQLite)"]
    C --> E["entities.py: normalize_utterance()"]
    E --> O["ontology.py: NORMALIZED_EXAMPLES_37 + ALIAS_MAP"]
    C --> R["router.py: SafeExecutionRouter.route()"]
    O --> R
```

## 2. SB-1 through SB-7 Implementation Summary

| Requirement | Module(s) | Implementation Details |
|---|---|---|
| **SB-1: Unified 37-Intent Ontology** | `ontology.py`, `classifier.py` | `load_canonical_ontology()` loads all 37 production intents from `intent_ontology.json`. `SystemBClassifier._ensure_embeddings()` builds embeddings exclusively over `NORMALIZED_EXAMPLES_37`, rejecting any unmapped label. |
| **SB-2: Complete Semantic Examples** | `ontology.py` | `NORMALIZED_EXAMPLES_37` provides `>= 3` placeholder-normalized examples for all 37 intents, including the 11 intents missing from System A's `NORMALIZED_INTENT_EXAMPLES`. |
| **SB-3: No Unhandled Predictions** | `ontology.py`, `classifier.py`, `router.py` | Classifier emits only canonical 37 intents, `negated_<intent>`, `ambiguous`, `oos`, or `negated_unknown`. `SafeExecutionRouter` flags unavailable handlers (`record_macro`, `stop_macro`, `play_macro`, `read_screen`) as `unavailable_dependency`. |
| **SB-4: Alias Normalization** | `ontology.py`, `classifier.py` | `resolve_alias()` maps `open_file` → `open_file_folder`, `list_directory` → `list_files`, and `switch_app` → `open_app`. |
| **SB-5: Single-Pass Negation** | `negation.py`, `classifier.py` | `analyze_negation()` detects negation once via regex boundaries, strips the negation marker, classifies the positive form, and prefixes `negated_<intent>` (never `negated_negation`). |
| **SB-6: Explicit `ambiguous` vs `oos`** | `classifier.py` | Unresolved bare pronouns and low top-2 margin (`< ambiguity_margin`) return `ambiguous`; cosine similarity `< oos_threshold` (calibratable strictly on `dev`) returns `oos`. |
| **SB-7: Destructive-Risk Gate** | `classifier.py`, `router.py` | Intents flagged `destructive_or_safety_sensitive=True` set `requires_confirmation=True` and return `confirmation_required` unless `confirmed=True`. Real OS/destructive actions are never executed. |
