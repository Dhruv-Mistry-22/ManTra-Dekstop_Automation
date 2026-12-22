"""Canonical 37-intent ontology, alias normalization, and normalized examples (SB-1 to SB-4)."""

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Set

ONTOLOGY_PATH = Path(__file__).resolve().parents[1] / "reports" / "intent_ontology.json"

SPECIAL_LABELS: Set[str] = {"ambiguous", "oos", "multi_step"}

# SB-4: Alias mapping from System A's unmapped normalized labels to canonical handlers
ALIAS_MAP: Dict[str, str] = {
    "open_file": "open_file_folder",
    "list_directory": "list_files",
    "switch_app": "open_app",
}


@dataclass(frozen=True)
class IntentSpec:
    intent: str
    category: str
    execution_handler: str
    required_entities: List[str]
    execution_available: bool
    destructive_or_safety_sensitive: bool


def load_canonical_ontology(ontology_path: Path = ONTOLOGY_PATH) -> Dict[str, IntentSpec]:
    """Load the verified 37-intent ontology from research/reports/intent_ontology.json."""
    data = json.loads(ontology_path.read_text(encoding="utf-8"))
    specs: Dict[str, IntentSpec] = {}
    for item in data["intents"]:
        specs[item["intent"]] = IntentSpec(
            intent=item["intent"],
            category=item["category"],
            execution_handler=item["execution_handler"],
            required_entities=list(item["required_entities"]),
            execution_available=bool(item["execution_available"]),
            destructive_or_safety_sensitive=bool(item["destructive_or_safety_sensitive"]),
        )
    return specs


def resolve_alias(label: str) -> str:
    """Normalize known alias labels onto canonical production intents (SB-4)."""
    return ALIAS_MAP.get(label, label)


# SB-1 & SB-2: Complete placeholder-normalized examples for ALL 37 canonical intents
# (including the 11 intents missing from System A's NORMALIZED_INTENT_EXAMPLES).
NORMALIZED_EXAMPLES_37: Dict[str, List[str]] = {
    # Application Management (4)
    "open_app": [
        "open [APP]", "launch [APP]", "start [APP]", "run [APP]",
        "switch to [APP]", "bring [APP] to front", "focus on [APP]",
    ],
    "close_app": [
        "close [APP]", "quit [APP]", "exit [APP]", "kill [APP]", "terminate [APP]",
    ],
    "list_apps": [
        "list running apps", "show all open apps", "what apps are running", "show processes",
    ],
    "get_active_window": [
        "what is the active window", "which app is in focus", "current active window", "what am i using right now",
    ],
    # File & Folder Management (10)
    "create_file": [
        "create [FILE]", "make a new file [FILE]", "create a file [FILE]", "generate [FILE]",
    ],
    "create_folder": [
        "create [FOLDER]", "make a directory [FOLDER]", "new folder [FOLDER]", "mkdir [FOLDER]",
    ],
    "open_file_folder": [
        "open [FILE]", "view [FILE]", "show me [FILE]", "open folder [FOLDER]", "browse to [FOLDER]",
    ],
    "rename_file": [
        "rename [FILE]", "rename [FILE] to [FILE]", "change the file name of [FILE]",
    ],
    "rename_folder": [
        "rename [FOLDER]", "rename folder [FOLDER]", "change folder name of [FOLDER]",
    ],
    "delete_file": [
        "delete [FILE]", "remove [FILE]", "trash [FILE]", "erase [FILE]",
    ],
    "delete_folder": [
        "delete folder [FOLDER]", "remove folder [FOLDER]", "delete directory [FOLDER]",
    ],
    "search_files": [
        "search for [FILE]", "find [FILE]", "look for [FILE]", "where is [FILE]",
    ],
    "move_file": [
        "move [FILE] to [FOLDER]", "transfer [FILE] to [FOLDER]", "relocate [FILE] to [FOLDER]",
    ],
    "list_files": [
        "list files in [FOLDER]", "show contents of [FOLDER]", "what files are in [FOLDER]", "list directory [FOLDER]",
    ],
    # System Control (9)
    "shutdown_system": ["shutdown the computer", "power off", "turn off the pc"],
    "restart_system": ["restart the computer", "reboot windows", "restart now"],
    "lock_system": ["lock the screen", "lock my computer", "lock windows"],
    "logout_user": ["log me out", "sign out", "log out of windows"],
    "sleep_system": ["sleep mode", "go to sleep", "put computer to sleep"],
    "increase_volume": ["volume up", "make it louder", "turn up the volume", "increase the sound"],
    "decrease_volume": ["volume down", "make it quieter", "turn down the volume", "lower the sound"],
    "mute_volume": ["mute", "silence the audio", "mute the sound", "unmute"],
    "get_system_info": ["system info", "what are my specs", "show cpu usage", "how much ram am i using"],
    # Text Input Assistance (7)
    "type_text": ["type how are you", "write good morning", "type this message", "enter the text"],
    "insert_predefined_text": ["insert greeting", "insert signature", "insert predefined text", "insert template"],
    "copy_text": ["copy", "copy the text", "ctrl c", "copy that"],
    "paste_text": ["paste", "paste here", "ctrl v", "paste the text"],
    "select_all": ["select all", "highlight all text", "ctrl a", "select everything"],
    "undo_action": ["undo", "undo that", "take that back", "undo last action"],
    "redo_action": ["redo", "redo that", "redo the last thing"],
    # Macro Recorder (4)
    "record_macro": ["record macro", "start recording macro", "begin macro recording"],
    "stop_macro": ["stop macro", "stop recording macro", "end macro recording"],
    "play_macro": ["play macro", "run macro", "execute macro", "replay macro"],
    "list_macros": ["list macros", "show saved macros", "what macros exist"],
    # Screen Vision (1)
    "read_screen": ["read screen", "ocr screen", "extract text from screen", "what is on screen"],
    # Undo / Context Delete (1)
    "undo_last_action": ["undo last", "delete what you just created", "undo last creation", "remove what you just made"],
    # Desktop Listing (1)
    "list_desktop": ["show desktop files", "what is on my desktop", "list desktop contents", "list files on desktop"],
}
