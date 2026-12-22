"""Evaluator interface stubs for the 6 baselines, Full ManTra, and Ablations.

Phase 2 provides clean interfaces only; concrete benchmark runs and comparisons
are deferred to later phases.
"""

from typing import Any, Dict, Sequence

from research.baselines.base_evaluator import BaseIntentEvaluator, PredictionResult


class KeywordRuleEvaluator(BaseIntentEvaluator):
    """Baseline 1: V1 keyword/rule matching (`_keyword_fallback` / `_V1_RULES`)."""

    name = "keyword_rule"
    requires_training = False

    def fit(self, train_samples: Sequence[Dict[str, Any]]) -> None:
        return None

    def predict_one(self, sample: Dict[str, Any]) -> PredictionResult:
        raise NotImplementedError("Phase 2 interface only; execution deferred to Phase 4.")


class TfidfLinearSVCEvaluator(BaseIntentEvaluator):
    """Baseline 2: TF-IDF character/word n-grams + LinearSVC (trained on train split only)."""

    name = "tfidf_linear_svc"
    requires_training = True

    def fit(self, train_samples: Sequence[Dict[str, Any]]) -> None:
        raise NotImplementedError("Phase 2 interface only; training deferred to Phase 4.")

    def predict_one(self, sample: Dict[str, Any]) -> PredictionResult:
        raise NotImplementedError("Phase 2 interface only; execution deferred to Phase 4.")


class TfidfLogisticRegressionEvaluator(BaseIntentEvaluator):
    """Baseline 3: TF-IDF + Logistic Regression (trained on train split only)."""

    name = "tfidf_logreg"
    requires_training = True

    def fit(self, train_samples: Sequence[Dict[str, Any]]) -> None:
        raise NotImplementedError("Phase 2 interface only; training deferred to Phase 4.")

    def predict_one(self, sample: Dict[str, Any]) -> PredictionResult:
        raise NotImplementedError("Phase 2 interface only; execution deferred to Phase 4.")


class SentenceTransformerZeroShotEvaluator(BaseIntentEvaluator):
    """Baseline 4: all-MiniLM-L6-v2 cosine similarity WITHOUT entity normalization."""

    name = "minilm_no_entity_norm"
    requires_training = False

    def fit(self, train_samples: Sequence[Dict[str, Any]]) -> None:
        return None

    def predict_one(self, sample: Dict[str, Any]) -> PredictionResult:
        raise NotImplementedError("Phase 2 interface only; execution deferred to Phase 4.")


class EntityNormalizedSemanticEvaluator(BaseIntentEvaluator):
    """Baseline 5: Entity-normalized semantic classifier (`hybrid_predict` without memory/learning)."""

    name = "entity_normalized_semantic"
    requires_training = False

    def fit(self, train_samples: Sequence[Dict[str, Any]]) -> None:
        return None

    def predict_one(self, sample: Dict[str, Any]) -> PredictionResult:
        raise NotImplementedError("Phase 2 interface only; execution deferred to Phase 4.")


class FullManTraPipelineEvaluator(BaseIntentEvaluator):
    """Baseline 6: Full ManTra pipeline (memory + undo disambiguation + train-only CorrectionStore + hybrid_predict + negation)."""

    name = "full_mantra_pipeline"
    requires_training = True  # Fits CorrectionStore on train split only using an isolated DB path

    def __init__(self, isolated_db_path: str) -> None:
        self.isolated_db_path = isolated_db_path

    def fit(self, train_samples: Sequence[Dict[str, Any]]) -> None:
        raise NotImplementedError("Phase 2 interface only; isolated DB fitting deferred to Phase 4.")

    def predict_one(self, sample: Dict[str, Any]) -> PredictionResult:
        raise NotImplementedError("Phase 2 interface only; execution deferred to Phase 4.")


class AblationEvaluator(BaseIntentEvaluator):
    """Baseline 7: Configurable component ablation over Full ManTra pipeline."""

    requires_training = True

    def __init__(self, disabled_component: str, isolated_db_path: str) -> None:
        self.disabled_component = disabled_component
        self.isolated_db_path = isolated_db_path
        self.name = f"ablation_no_{disabled_component}"

    def fit(self, train_samples: Sequence[Dict[str, Any]]) -> None:
        raise NotImplementedError("Phase 2 interface only; ablation runs deferred to Phase 5.")

    def predict_one(self, sample: Dict[str, Any]) -> PredictionResult:
        raise NotImplementedError("Phase 2 interface only; ablation runs deferred to Phase 5.")
