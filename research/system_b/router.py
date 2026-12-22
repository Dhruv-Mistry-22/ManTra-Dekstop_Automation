"""Safe execution router for System B (SB-3, SB-7) — zero real OS side effects."""

from dataclasses import dataclass
from typing import Any, Callable, Dict, Optional

from research.system_b.classifier import SystemBPrediction
from research.system_b.ontology import IntentSpec, load_canonical_ontology


@dataclass(frozen=True)
class RouteResult:
    status: str  # executed_sandboxed | executed_mocked | blocked_negation | confirmation_required | clarification_required | out_of_scope | unavailable_dependency | unmapped
    intent: str
    handler_name: str
    executed: bool
    message: str


class SafeExecutionRouter:
    """Enforces execution_safety_protocol.md for System B without touching user OS/files."""

    def __init__(
        self,
        ontology: Dict[str, IntentSpec] | None = None,
        handlers: Optional[Dict[str, Callable[..., Any]]] = None,
    ) -> None:
        self.ontology = ontology or load_canonical_ontology()
        self.handlers = handlers or {}

    def route(self, pred: SystemBPrediction, confirmed: bool = False) -> RouteResult:
        if pred.negated or pred.intent.startswith("negated_"):
            return RouteResult(
                status="blocked_negation",
                intent=pred.intent,
                handler_name="",
                executed=False,
                message="Command blocked by single-pass negation safety guard.",
            )

        if pred.is_ambiguous or pred.intent == "ambiguous":
            return RouteResult(
                status="clarification_required",
                intent=pred.intent,
                handler_name="",
                executed=False,
                message="Command is ambiguous; clarification required.",
            )

        if pred.is_oos or pred.intent == "oos":
            return RouteResult(
                status="out_of_scope",
                intent=pred.intent,
                handler_name="",
                executed=False,
                message="Command is out of scope.",
            )

        spec = self.ontology.get(pred.intent)
        if spec is None:
            return RouteResult(
                status="unmapped",
                intent=pred.intent,
                handler_name="",
                executed=False,
                message=f"No handler mapped for '{pred.intent}'.",
            )

        if not spec.execution_available:
            return RouteResult(
                status="unavailable_dependency",
                intent=pred.intent,
                handler_name=spec.execution_handler,
                executed=False,
                message=f"Handler '{spec.execution_handler}' unavailable in current environment.",
            )

        if spec.destructive_or_safety_sensitive and not confirmed:
            return RouteResult(
                status="confirmation_required",
                intent=pred.intent,
                handler_name=spec.execution_handler,
                executed=False,
                message=f"Destructive/safety-sensitive intent '{pred.intent}' requires explicit confirmation.",
            )

        if pred.intent in self.handlers:
            self.handlers[pred.intent](pred)

        return RouteResult(
            status="executed_mocked",
            intent=pred.intent,
            handler_name=spec.execution_handler,
            executed=True,
            message=f"Safely routed '{pred.intent}' to '{spec.execution_handler}' (mocked/sandboxed).",
        )
