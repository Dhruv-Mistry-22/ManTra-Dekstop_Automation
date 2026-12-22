"""Abstract base interface for all ManTra NLU and pipeline evaluators."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence


@dataclass(frozen=True)
class PredictionResult:
    """Standardized per-sample prediction record for raw result serialization."""

    sample_id: str
    predicted_intent: str
    predicted_entity: str = ""
    confidence: Optional[float] = None
    latency_ms: float = 0.0
    metadata: Dict[str, Any] = field(default_factory=dict)


class BaseIntentEvaluator(ABC):
    """Unified evaluator contract ensuring identical held-out evaluation conditions."""

    name: str = "base"
    requires_training: bool = False

    @abstractmethod
    def fit(self, train_samples: Sequence[Dict[str, Any]]) -> None:
        """Fit model or populate training-only stores. Must NEVER receive dev/test data."""

    @abstractmethod
    def predict_one(self, sample: Dict[str, Any]) -> PredictionResult:
        """Predict intent and entity for a single sample without mutating persistent state."""

    def predict_batch(self, samples: Sequence[Dict[str, Any]]) -> List[PredictionResult]:
        """Predict over a held-out split under identical evaluation conditions."""
        return [self.predict_one(sample) for sample in samples]
