"""Independent entity extraction and placeholder normalization for System B."""

import re
from typing import Dict, Tuple

KNOWN_APPS = {
    "chrome", "google chrome", "firefox", "edge", "microsoft edge", "opera", "brave",
    "notepad", "wordpad", "word", "excel", "powerpoint", "outlook",
    "vlc", "discord", "telegram", "whatsapp", "slack", "teams",
    "spotify", "steam", "blender", "gimp", "pycharm", "intellij",
    "calculator", "paint", "zoom", "skype", "obs", "audacity",
    "7zip", "winrar", "putty", "filezilla", "thunderbird", "vscode", "code",
}

FOLDER_NAMES = {
    "downloads", "documents", "desktop", "pictures", "music", "videos",
    "projects", "backup", "backups", "archive", "temp", "work", "notes", "new_folder",
}

_FOLDER_CONTEXT_CUES = re.compile(
    r"\b(?:folder|folders|directory|dir|mkdir|create|make|delete|remove|rename|open|move|transfer|relocate|list|contents|browse|in|to|into|from)\b",
    re.IGNORECASE,
)

_EXT_GROUP = r"(?:tar\.gz|sql\.gz|tar\.bz2|tar\.xz|txt|pdf|docx|doc|xlsx|csv|py|md|json|log|png|jpg|jpeg|zip|gz|yaml|yml|xml)"

_QUOTED_WIN_PATH_RE = re.compile(r'(["\'])((?:[a-zA-Z]:\\|\\\\)[^"\']+)\1')
_UNQUOTED_WIN_FILE_RE = re.compile(
    rf"((?:[a-zA-Z]:\\|\\\\)[^\r\n\"'<>|]*?\.{_EXT_GROUP})(?=\s|$|[\"',;!?])",
    re.IGNORECASE,
)
_UNQUOTED_WIN_DIR_RE = re.compile(
    r"((?:[a-zA-Z]:\\|\\\\)[^\r\n\"'<>|]+?)(?=\s+(?:to|into|from)\b|$|[\"',;!?])",
    re.IGNORECASE,
)

_FILE_RE = re.compile(
    rf"\b([a-zA-Z0-9_\-]+(?:\.[a-zA-Z0-9_\-]+)*\.{_EXT_GROUP})\b",
    re.IGNORECASE,
)


def extract_entities(utterance: str) -> Dict[str, str]:
    """Extract app, file, and folder entities with explicit boundary & overlap guards."""
    raw = utterance.strip()
    u = raw.lower()
    entities: Dict[str, str] = {"app": "", "file": "", "folder": ""}
    if not u:
        return entities

    masked = u

    # 1. Quoted Windows paths first
    q_match = _QUOTED_WIN_PATH_RE.search(raw)
    if q_match:
        path_val = q_match.group(2).strip()
        if re.search(rf"\.{_EXT_GROUP}$", path_val, re.IGNORECASE):
            entities["file"] = path_val.lower()
        else:
            entities["folder"] = path_val.lower()
        masked = masked.replace(q_match.group(0).lower(), " ", 1)

    # 2. Unquoted Windows file paths (supports spaces in nested directories)
    if not entities["file"]:
        wf_match = _UNQUOTED_WIN_FILE_RE.search(raw)
        if wf_match:
            entities["file"] = wf_match.group(1).strip().lower()
            masked = masked.replace(entities["file"], " ", 1)

    # 3. Standalone filenames (including multi-dot extensions)
    if not entities["file"]:
        file_match = _FILE_RE.search(masked)
        if file_match:
            entities["file"] = file_match.group(1).lower()
            masked = masked.replace(entities["file"], " ", 1)

    # 4. Apps (longest first)
    for app in sorted(KNOWN_APPS, key=len, reverse=True):
        if re.search(rf"\b{re.escape(app)}\b", masked):
            entities["app"] = app
            masked = re.sub(rf"\b{re.escape(app)}\b", " ", masked, count=1)
            break

    # 5. Unquoted Windows directory paths (if no folder yet)
    if not entities["folder"]:
        wd_match = _UNQUOTED_WIN_DIR_RE.search(masked)
        if wd_match:
            entities["folder"] = wd_match.group(1).strip().lower()

    # 6. Known folder names — ONLY when contextual folder/file cues are present
    if not entities["folder"] and _FOLDER_CONTEXT_CUES.search(u):
        for folder in sorted(FOLDER_NAMES, key=len, reverse=True):
            if re.search(rf"(?<![.\w\\]){re.escape(folder)}(?![.\w])", masked):
                entities["folder"] = folder
                break

    return entities


def normalize_utterance(utterance: str) -> Tuple[str, Dict[str, str]]:
    """Replace detected entities with canonical placeholders [APP], [FILE], [FOLDER]."""
    entities = extract_entities(utterance)
    normalized = " ".join(utterance.lower().strip().split())

    if entities["file"]:
        normalized = normalized.replace(f'"{entities["file"]}"', "[FILE]").replace(
            f"'{entities['file']}'", "[FILE]"
        )
        normalized = normalized.replace(entities["file"], "[FILE]")
    if entities["app"]:
        normalized = re.sub(rf"\b{re.escape(entities['app'])}\b", "[APP]", normalized)
    if entities["folder"]:
        normalized = normalized.replace(f'"{entities["folder"]}"', "[FOLDER]").replace(
            f"'{entities['folder']}'", "[FOLDER]"
        )
        if "\\" in entities["folder"] or "/" in entities["folder"]:
            normalized = normalized.replace(entities["folder"], "[FOLDER]")
        else:
            normalized = re.sub(rf"\b{re.escape(entities['folder'])}\b", "[FOLDER]", normalized)

    return normalized, entities
