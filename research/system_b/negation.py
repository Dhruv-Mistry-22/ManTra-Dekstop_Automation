"""Single-pass negation detection and stripping for System B (SB-5)."""

import re
from dataclasses import dataclass
from typing import Optional

_NEGATION_PATTERNS = [
    r"\bplease\s+do\s+not\b",
    r"\bplease\s+don't\b",
    r"\bdo\s+not\b",
    r"\bdon't\b",
    r"\bdont\b",
    r"\bnever\b",
    r"\bcannot\b",
    r"\bcan't\b",
    r"\bwon't\b",
    r"\bwouldn't\b",
    r"\bshouldn't\b",
    r"\bnot\b",
]

_STANDALONE_CANCEL_WORDS = {"cancel", "abort", "nevermind", "never mind", "forget it", "stop that"}

_NEG_REGEX = re.compile("|".join(_NEGATION_PATTERNS), re.IGNORECASE)


@dataclass(frozen=True)
class NegationResult:
    is_negated: bool
    stripped_utterance: str
    is_double_negation: bool = False
    matched_marker: Optional[str] = None


def analyze_negation(utterance: str) -> NegationResult:
    """Detect negation in a single pass and strip marker to preserve underlying intent.

    Policy:
    - Standalone 'not' and standalone cancellation words ('cancel', 'nevermind', 'abort')
      return ``is_negated=True`` with ``stripped_utterance=''`` so they never execute.
    - Single negation marker ('not open Chrome', 'do not open Chrome', 'don't open Chrome')
      strips the marker and preserves the underlying positive command.
    - Multiple negation markers (e.g. 'do not not open Chrome') flag ``is_double_negation=True``
      and remain ``is_negated=True`` conservatively.
    """
    cleaned = " ".join(utterance.strip().lower().split())
    if not cleaned:
        return NegationResult(is_negated=False, stripped_utterance="")

    if cleaned in _STANDALONE_CANCEL_WORDS:
        return NegationResult(
            is_negated=True,
            stripped_utterance="",
            matched_marker=cleaned,
        )

    matches = list(_NEG_REGEX.finditer(cleaned))
    if matches:
        stripped = _NEG_REGEX.sub(" ", cleaned)
        stripped = " ".join(stripped.split())
        return NegationResult(
            is_negated=True,
            stripped_utterance=stripped,
            is_double_negation=len(matches) >= 2,
            matched_marker=matches[0].group(0),
        )

    return NegationResult(is_negated=False, stripped_utterance=cleaned)
