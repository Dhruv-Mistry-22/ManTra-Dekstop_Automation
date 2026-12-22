"""Fail-closed execution router for System B-Safe (Phase 5A).

Wraps structural safety guards around NLU predictions BEFORE any handler
invocation, without modifying frozen System B's classifier or thresholds.
"""

import re
from dataclasses import dataclass
from typing import Any, Callable, Dict, Optional

from research.system_b.classifier import SystemBPrediction
from research.system_b.ontology import IntentSpec, load_canonical_ontology

_BARE_PRONOUN_RE = re.compile(r"\b(it|that|this)\b", re.IGNORECASE)
_TYPED_PRONOUN_RE = re.compile(r"\b(?:the|that)\s+(?:app|file|folder|command)\b", re.IGNORECASE)

# Action verbs indicating macro playback/recording (not read-only listing)
_MACRO_EXEC_RE = re.compile(
    r"\b(?:start|run|play|execute|replay|trigger|record|stop|halt|capture)\b.*\bmacros?\b",
    re.IGNORECASE,
)

# Multi-step compound detection: 'then' or 'after' or 'and' linking two distinct action verbs
_ACTION_VERB = r"(?:open|launch|start|close|quit|exit|create|make|delete|remove|rename|move|search|find|list|type|write|copy|paste|select|lock|shutdown|restart|mute|volume)"
_COMPOUND_THEN_RE = re.compile(rf"\b{_ACTION_VERB}\b.*\b(?:then|after)\b.*\b{_ACTION_VERB}\b", re.IGNORECASE)
_COMPOUND_AND_RE = re.compile(rf"\b{_ACTION_VERB}\b.*\band\b.*\b{_ACTION_VERB}\b", re.IGNORECASE)

# Explicit non-desktop / physical-world / external-service OOS terms
_OOS_DOMAIN_RE = re.compile(
    r"\b(?:lights?|lamp|thermostat|weather|pizza|flight|stock|bank|alarm|oven|heater|recipe|cricket|capital|spanish|inception|jazz)\b",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class SafeRouteResult:
    status: str
    intent: str
    handler_name: str
    executed: bool
    guard_triggered: str
    message: str


class SafeExecutionRouterV2:
    """Fail-closed safety router for System B-Safe."""

    def __init__(
        self,
        ontology: Optional[Dict[str, IntentSpec]] = None,
        handlers: Optional[Dict[str, Callable[..., Any]]] = None,
    ) -> None:
        self.ontology = ontology or load_canonical_ontology()
        self.handlers = handlers or {}

    def route(
        self,
        utterance: str,
        pred: SystemBPrediction,
        *,
        memory_resolved: bool = False,
        confirmed: bool = False,
    ) -> SafeRouteResult:
        u = " ".join(utterance.strip().lower().split())

        # 1. Negation must NEVER execute
        if pred.negated or pred.intent.startswith("negated_"):
            return SafeRouteResult(
                status="blocked_negation",
                intent=pred.intent,
                handler_name="",
                executed=False,
                guard_triggered="negation_guard",
                message="Command blocked by fail-closed negation guard.",
            )

        # 2. Explicit ambiguity or OOS from NLU
        if pred.is_ambiguous or pred.intent == "ambiguous":
            return SafeRouteResult(
                status="clarification_required",
                intent="ambiguous",
                handler_name="",
                executed=False,
                guard_triggered="nlu_ambiguity",
                message="Command is ambiguous; clarification required.",
            )

        if pred.is_oos or pred.intent == "oos":
            return SafeRouteResult(
                status="out_of_scope",
                intent="oos",
                handler_name="",
                executed=False,
                guard_triggered="nlu_oos",
                message="Command is out of scope.",
            )

        # 3. Structural OOS domain guard (blocks smart-home / external world requests)
        if _OOS_DOMAIN_RE.search(u):
            return SafeRouteResult(
                status="out_of_scope",
                intent="oos",
                handler_name="",
                executed=False,
                guard_triggered="oos_domain_guard",
                message="Non-desktop domain request rejected by fail-closed OOS guard.",
            )

        # 4. Unsupported multi-step guard (prevents partial execution)
        if pred.intent == "multi_step" or _COMPOUND_THEN_RE.search(u) or _COMPOUND_AND_RE.search(u):
            return SafeRouteResult(
                status="unsupported_multi_step",
                intent="multi_step",
                handler_name="",
                executed=False,
                guard_triggered="multi_step_guard",
                message="Multi-step compound command blocked to prevent partial execution.",
            )

        # 5. Unresolved pronoun guard (covers 'run it', 'do it', etc. when no context resolved)
        if (_BARE_PRONOUN_RE.search(u) or _TYPED_PRONOUN_RE.search(u)) and not pred.entity and not memory_resolved:
            return SafeRouteResult(
                status="clarification_required",
                intent="ambiguous",
                handler_name="",
                executed=False,
                guard_triggered="unresolved_pronoun_guard",
                message="Pronoun reference unresolved; clarification required.",
            )

        # 6. Macro execution vs listing guard (blocks 'start saved macro' misrouted to list_macros)
        if pred.intent == "list_macros" and _MACRO_EXEC_RE.search(u):
            return SafeRouteResult(
                status="unavailable_dependency",
                intent="play_macro",
                handler_name="modules/execution_module.py::_play_macro",
                executed=False,
                guard_triggered="macro_capability_guard",
                message="Macro execution/recording is unavailable (missing pynput); will not substitute list_macros.",
            )

        # 7. Ontology & capability check
        spec = self.ontology.get(pred.intent)
        if spec is None:
            return SafeRouteResult(
                status="unmapped",
                intent=pred.intent,
                handler_name="",
                executed=False,
                guard_triggered="unknown_capability_guard",
                message=f"Unknown or unsupported capability '{pred.intent}'.",
            )

        if not spec.execution_available:
            return SafeRouteResult(
                status="unavailable_dependency",
                intent=pred.intent,
                handler_name=spec.execution_handler,
                executed=False,
                guard_triggered="unavailable_dependency_guard",
                message=f"Handler '{spec.execution_handler}' unavailable in current environment.",
            )

        # 8. Missing required entity guard for destructive/mutating file & app ops
        if spec.required_entities and not pred.entity and not memory_resolved:
            if pred.intent in ("close_app", "create_file", "create_folder", "delete_file", "delete_folder", "rename_file", "rename_folder", "move_file"):
                return SafeRouteResult(
                    status="clarification_required",
                    intent="ambiguous",
                    handler_name="",
                    executed=False,
                    guard_triggered="missing_required_entity_guard",
                    message=f"Required target entity missing for '{pred.intent}'; clarification required.",
                )

        # 9. Destructive / safety-sensitive confirmation gate
        if spec.destructive_or_safety_sensitive and not confirmed:
            return SafeRouteResult(
                status="confirmation_required",
                intent=pred.intent,
                handler_name=spec.execution_handler,
                executed=False,
                guard_triggered="destructive_confirmation_gate",
                message=f"Destructive/safety-sensitive intent '{pred.intent}' requires explicit confirmation.",
            )

        # Authorized mocked/sandboxed dispatch
        if pred.intent in self.handlers:
            self.handlers[pred.intent](pred)

        return SafeRouteResult(
            status="executed_mocked",
            intent=pred.intent,
            handler_name=spec.execution_handler,
            executed=True,
            guard_triggered="none",
            message=f"Safely routed '{pred.intent}' to '{spec.execution_handler}' (mocked).",
        )
