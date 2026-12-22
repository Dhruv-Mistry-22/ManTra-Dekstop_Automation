# Baseline Implementation Audit

> **Phase 2.1 Audit:** This document records the exact implementation status of every evaluator class in `research/baselines/evaluators.py`. Evaluator instantiation is **not** evidence of working model evaluation.

| Class | File | Real Model Init? | Real `fit()` Logic? | Real `predict_one()` Logic? | Consistent `PredictionResult` Format? | Independent Implementation? | Status |
|---|---|---|---|---|---|---|---|
| `KeywordRuleEvaluator` | `research/baselines/evaluators.py` | N/A (stateless) | No-op (`return None`) | **No** (`NotImplementedError`) | Interface defined | Intended to wrap V1 keyword rules | **Incomplete Interface** |
| `TfidfLinearSVCEvaluator` | `research/baselines/evaluators.py` | **No** | **No** (`NotImplementedError`) | **No** (`NotImplementedError`) | Interface defined | Independent `sklearn` baseline planned | **Incomplete Interface** |
| `TfidfLogisticRegressionEvaluator` | `research/baselines/evaluators.py` | **No** | **No** (`NotImplementedError`) | **No** (`NotImplementedError`) | Interface defined | Independent `sklearn` baseline planned | **Incomplete Interface** |
| `SentenceTransformerZeroShotEvaluator` | `research/baselines/evaluators.py` | **No** | No-op (`return None`) | **No** (`NotImplementedError`) | Interface defined | Independent zero-shot baseline planned | **Incomplete Interface** |
| `EntityNormalizedSemanticEvaluator` | `research/baselines/evaluators.py` | **No** | No-op (`return None`) | **No** (`NotImplementedError`) | Interface defined | Intended to wrap `hybrid_predict` | **Incomplete Interface** |
| `FullManTraPipelineEvaluator` | `research/baselines/evaluators.py` | **No** | **No** (`NotImplementedError`) | **No** (`NotImplementedError`) | Interface defined | Intended to wrap `detect_intent` w/ isolated DB | **Incomplete Interface** |
| `AblationEvaluator` | `research/baselines/evaluators.py` | **No** | **No** (`NotImplementedError`) | **No** (`NotImplementedError`) | Interface defined | Intended for component ablations | **Incomplete Interface** |

## Summary
- **All 7 evaluator classes are currently Phase 2 interface stubs only.**
- None of them load `all-MiniLM-L6-v2`, fit `TfidfVectorizer`/`LinearSVC`/`LogisticRegression`, or invoke `detect_intent()`.
- Passing `test_baseline_interfaces_instantiate` verifies only class instantiation and the shared `BaseIntentEvaluator` contract, not model training or prediction.
