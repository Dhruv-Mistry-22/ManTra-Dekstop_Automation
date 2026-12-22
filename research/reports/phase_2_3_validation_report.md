# Phase 2.3 Pre-Implementation Validation Report

- **Frozen System A Commit:** `869f5f1b8282d63aab0346df16dc4af32179205d` (`869f5f1 Replace legacy project with finalized ManTra`)
- **Validation Scope:** Read-only verification of Phase 2.2 reports against actual production source code before System B implementation or dataset generation.

## Summary Verdict Table

| Validation Area | Status | Key Finding |
|---|---|---|
| **Task 1 — Embedding-Source Discrepancy** | **PASS** | Resolved with exact file/line citations: production `_load_model()` embeds `NORMALIZED_INTENT_EXAMPLES` (42), not `INTENT_EXAMPLES` (37). |
| **Task 2 — System A Reproducibility** | **PASS (w/ 1 Minor Note)** | Frozen spec accurately captures System A; note that `modules/intent_module.py:29` singleton `_correction_store` binds `data/mantra_v2.db` at import time unless overridden. |
| **Task 3 — System B Testability** | **PASS** | All 7 proposed System B changes map cleanly to concrete requirements, unit tests, metrics, and trade-offs in `system_b_implementation_checklist.md`. |
| **Task 4 — Comparison Fairness** | **PASS** | All 9 systems/ablations receive identical held-out `test` data, `train`-only fitting/corrections, and `dev`-only calibration; public & native metrics remain strictly separated. |
| **Task 5 — Execution Safety** | **PASS** | Sandboxed file ops, mocked destructive/external ops, read-only telemetry, and unavailable dependency flags (`pynput`, `pytesseract`) are strictly separated. |

---

## Task 1 — Embedding-Source Discrepancy Resolution (`PASS`)
- **Variable Used for Embeddings:** `NORMALIZED_INTENT_EXAMPLES` (`modules/entity_aware_intent.py:193`, **42** intent keys).
- **Constructor & Consumer:**
  - Constructor: `build_normalized_embeddings(model)` (`modules/entity_aware_intent.py:271–280`) encodes `NORMALIZED_INTENT_EXAMPLES` and returns `(embeddings, all_labels)`.
  - Loader: `_load_model()` (`modules/intent_module.py:42–58`, specifically line `49`) sets `_intent_embeddings, _intent_labels = build_normalized_embeddings(_model)`.
  - Consumer: `detect_intent()` (`modules/intent_module.py:392–394`) calls `hybrid_predict(classify_text, model, _intent_embeddings, _intent_labels)` (`modules/entity_aware_intent.py:143–185`).
- **Do the Two Collections Differ?** **Yes.** `INTENT_EXAMPLES` (`modules/intent_module.py:65`) has **37** keys matching `execute_task()` (`modules/execution_module.py:165–410`), while `NORMALIZED_INTENT_EXAMPLES` (`modules/entity_aware_intent.py:193`) has **42** keys (11 executable intents missing; 16 non-executable/alias labels added).
- **Actual Production Inference Path:** `process_command()` (`modules/nlp_module.py:65`) → `detect_intent()` (`modules/intent_module.py` Step 0 lines `332–365`, Step 0b lines `369–381`, Step 1 `_check_corrections` line `384`, Step 2 `hybrid_predict` line `392`, Step 3 negation prefix lines `406–408`) → `execute_task()` (`modules/execution_module.py:165`). `_semantic_match()` (`modules/intent_module.py:415`) and `CONFIDENCE_THRESHOLD = 0.40` (`modules/intent_module.py:34`) are **unused** by `detect_intent()`.

## Task 2 — System A Reproducibility Validation (`PASS`)
Verified against source at `869f5f1b8282d63aab0346df16dc4af32179205d`:
- **Models & Offline Flags:** `SentenceTransformer("all-MiniLM-L6-v2", local_files_only=True)` with `HF_HUB_OFFLINE="1"` (`modules/intent_module.py:47–48`, `sentence-transformers==5.6.0`), `spacy.load("en_core_web_md")` (`modules/nlp_module.py:30`, `spacy==3.8.14`).
- **Threshold:** `0.38` inside `hybrid_predict()` (`modules/entity_aware_intent.py:169`).
- **Negation:** Checked in `process_command()` (`modules/nlp_module.py:92–104`) and again in `hybrid_predict()` (`modules/entity_aware_intent.py:157–158`), plus Step 3 prefixing (`modules/intent_module.py:406–408`) yielding `'negated_negation'`.
- **Entity Normalization & Memory:** `normalize_utterance()` (`modules/entity_aware_intent.py`), `MemoryBank(maxlen=10)` (`core/context_memory.py`), `detect_intent()` Step 0 (`modules/intent_module.py:332–365`), `_resolve_keywords()` (`modules/execution_module.py:170`).
- **Adaptive Corrections & Fallback:** `CorrectionStore(db_path="data/mantra_v2.db")` (`core/adaptive_learning.py:98`, `modules/intent_module.py:29, 461`, `threshold=85`, `frequency >= 2`); `_keyword_fallback()` (`modules/intent_module.py:469`) on exception.
- **Reproducibility Note (Not Missing, Must Be Enforced in Runner):** Because `modules/intent_module.py:29` and `modules/execution_module.py` instantiate `CorrectionStore()` and `MemoryBank()` at import time using `data/mantra_v2.db`, System A benchmark runners must override `im._correction_store` and `em.memory` with isolated temp DBs and explicitly close SQLite connections before temp cleanup (per `runtime_trace_failure_analysis.md`).

## Task 3 — System B Testability (`PASS`)
All 7 System B design items are decomposed into testable requirements, expected behaviors, unit tests, metrics, and trade-offs in [system_b_implementation_checklist.md](file:///d:/Visual_Studio/BACK_END/PYTHON/ManTra/research/reports/system_b_implementation_checklist.md).

## Task 4 — Comparison Fairness (`PASS`)
All 9 systems/ablations, data-routing guarantees, leakage guards, missing-class checks, and OOS/ambiguous separation rules are verified and codified in [final_benchmark_protocol.md](file:///d:/Visual_Studio/BACK_END/PYTHON/ManTra/research/reports/final_benchmark_protocol.md).

## Task 5 — Execution Safety (`PASS`)
Confirmed that `execution_safety_protocol.md` and `final_benchmark_protocol.md` enforce strict separation of sandboxed file ops, mocked destructive/external ops, read-only telemetry, and `UNAVAILABLE_DEPENDENCY` reporting (`pynput`, `pytesseract`/Tesseract).
