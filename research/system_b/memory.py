"""Isolated in-memory contextual memory for System B experiments."""

from collections import deque
from typing import Deque, Dict, Optional

VALID_ENTITY_TYPES = {"app", "file", "folder", "command", "text"}

_PRONOUN_TO_TYPE = {
    "the app": "app",
    "that app": "app",
    "the file": "file",
    "that file": "file",
    "the folder": "folder",
    "that folder": "folder",
    "the command": "command",
    "that command": "command",
}


class ResearchMemoryBank:
    """Resettable, in-memory-only context store with conflicting-type ambiguity guard.

    Ambiguity Policy:
    - Typed phrases ('the app', 'the file', 'the folder', 'the command') resolve to the
      most recent entry matching that exact entity type.
    - Untyped bare pronouns ('it', 'that') resolve ONLY when all active entries in memory
      share a single unambiguous entity type. If memory is empty OR contains conflicting
      entity types (e.g., both 'app' and 'file'), ``resolve_pronoun()`` returns ``None``
      so downstream classification marks the command ambiguous rather than guessing.
    """

    def __init__(self, maxlen: int = 10) -> None:
        self._history: Deque[Dict[str, str]] = deque(maxlen=maxlen)

    def update(self, action: str, entity_type: str, entity_value: str) -> None:
        if entity_type not in VALID_ENTITY_TYPES or not entity_value:
            return
        self._history.append(
            {"action": action, "entity_type": entity_type, "entity_value": entity_value}
        )

    def get_last(self, entity_type: Optional[str] = None) -> Optional[Dict[str, str]]:
        for entry in reversed(self._history):
            if entity_type is None or entry["entity_type"] == entity_type:
                return entry
        return None

    def resolve_pronoun(self, phrase: str) -> Optional[str]:
        norm = phrase.strip().lower()
        target_type = _PRONOUN_TO_TYPE.get(norm)
        if target_type is not None:
            entry = self.get_last(target_type)
            return entry["entity_value"] if entry else None

        active_types = {entry["entity_type"] for entry in self._history}
        if len(active_types) != 1:
            return None
        entry = self.get_last(None)
        return entry["entity_value"] if entry else None

    def reset(self) -> None:
        self._history.clear()

    def __len__(self) -> int:
        return len(self._history)
