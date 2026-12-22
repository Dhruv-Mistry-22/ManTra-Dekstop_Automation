"""System B-Safe candidate wrapper combining frozen SystemBClassifier with SafeExecutionRouterV2."""

from pathlib import Path
from typing import Any, Callable, Dict, Optional, Sequence, Tuple

from research.system_b.classifier import SystemBClassifier, SystemBPrediction
from research.system_b_safe.router import SafeExecutionRouterV2, SafeRouteResult


class SystemBSafeCandidate:
    """Separately versioned safety-hardened research candidate (Phase 5A)."""

    def __init__(
        self,
        isolated_db_path: Path,
        handlers: Optional[Dict[str, Callable[..., Any]]] = None,
        oos_threshold: float = 0.38,
    ) -> None:
        self.classifier = SystemBClassifier(
            isolated_db_path=isolated_db_path,
            oos_threshold=oos_threshold,
        )
        self.router = SafeExecutionRouterV2(
            ontology=self.classifier.ontology,
            handlers=handlers,
        )

    def fit(self, train_samples: Sequence[Dict[str, Any]]) -> None:
        self.classifier.fit(train_samples)

    def calibrate_oos_threshold(
        self, dev_samples: Sequence[Dict[str, Any]], candidate_thresholds: Sequence[float]
    ) -> float:
        return self.classifier.calibrate_oos_threshold(dev_samples, candidate_thresholds)

    def process(
        self, utterance: str, *, split: str = "test", confirmed: bool = False
    ) -> Tuple[SystemBPrediction, SafeRouteResult]:
        # Check if memory has an unambiguous entity before predicting
        mem_resolved = self.classifier.memory.resolve_pronoun("it") is not None
        pred = self.classifier.predict_one(utterance, split=split)
        route_res = self.router.route(
            utterance, pred, memory_resolved=mem_resolved, confirmed=confirmed
        )
        return pred, route_res

    def reset(self) -> None:
        self.classifier.reset()

    def close(self) -> None:
        self.classifier.close()
