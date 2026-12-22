# Confidence Threshold Audit

> **Phase 2.1 Audit:** Verification of which confidence threshold governs production predictions (`0.38` vs `0.40`).

## 1. Which Function Applies Which Threshold
- **`0.38` (`modules/entity_aware_intent.py:169`):** Applied by `hybrid_predict()`. Because `detect_intent()` (`modules/intent_module.py:392`) calls `hybrid_predict()`, **`0.38` is the active production threshold**. Any cosine similarity `< 0.38` returns `("ambiguous", "", confidence)`.
- **`0.40` (`modules/intent_module.py:34, 440`):** Defined as `CONFIDENCE_THRESHOLD = 0.40` and used only inside `_semantic_match()`, which is **never called** by `detect_intent()`.

## 2. Fallback Behavior & Threshold Bypassing
- **Step 0 (Pronoun Check):** Bare pronouns in the 8-phrase tuple bypass embedding similarity and return `"ambiguous"` / `"negated_ambiguous"` directly.
- **Step 0b (`_UNDO_LAST_PHRASES`):** Exact phrase matches bypass embedding similarity and return `"undo_last_action"`.
- **Step 1 (`_check_corrections`):** `CorrectionStore.check_correction(..., threshold=85)` uses `rapidfuzz.fuzz.partial_ratio >= 85` (with `frequency >= 2`) and bypasses cosine similarity completely.
- **Exception Fallback (`_keyword_fallback`):** If `_load_model()` or `hybrid_predict()` raises an exception, `_keyword_fallback()` runs deterministic keyword rules with **no** confidence threshold (`"unknown"` if no rule matches).

## 3. Cross-Classifier Comparability
- **Not directly comparable:**
  - `hybrid_predict()` / `SentenceTransformerZeroShotEvaluator`: cosine similarity in `[-1, 1]`.
  - `TfidfLinearSVCEvaluator`: unbounded `decision_function` margin scores (unless calibrated).
  - `TfidfLogisticRegressionEvaluator`: calibrated softmax probabilities in `[0, 1]`.
  - `KeywordRuleEvaluator`: binary rule match (no continuous score).
- Therefore, OOS/rejection comparisons across baselines must use threshold-independent metrics (e.g., AUROC / FPR@95TPR where continuous scores exist) or per-method dev-calibrated operating points—never the `0.38` cosine threshold on non-cosine models.

## 4. Distinction Between `ambiguous` and `unknown`
- In live `detect_intent()` + `hybrid_predict()`, low-confidence inputs (`< 0.38`, e.g., `"blorp xyzzy frobnicate"` at `0.2683`) return **`"ambiguous"`**, NOT `"unknown"`.
- `"unknown"` is only returned by `_keyword_fallback()` (on model exception) or `_semantic_match()` (unused).
- Neither `"ambiguous"` nor `"unknown"` has a dedicated `ambiguous` handler in `execute_task()`; `"ambiguous"` falls into `else: return "❌ Unknown command..."`.
