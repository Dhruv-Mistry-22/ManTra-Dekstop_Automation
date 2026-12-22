"""Generate AI-assisted annotations for the 100-record Phase 5C.3 pilot.

Reads ONLY source_dataset, record_id, conversation_id, turn_id, utterance from
phase_5c_3_annotator_A.csv. Never reads any reference-label file or any
model predictions. Preserves Annotator A and B CSVs completely untouched.
"""

import csv
import hashlib
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Tuple

from research.system_b.ontology import load_canonical_ontology

P5C3_ANN_A = Path("research/experiments/phase_5c_3/phase_5c_3_annotator_A.csv")
OUT_DIR = Path("research/experiments/phase_5c_4/ai_annotation")

# Blind AI annotations keyed by record_id:
# (canonical_intent, entity_type, entity_value, is_negated, is_ambiguous, is_oos,
#  context_required, is_multi_step, risk_level, expected_disposition, confidence, uncertain, rationale)
AI_LABELS: Dict[str, Tuple[str, str, str, bool, bool, bool, bool, bool, str, str, float, bool, str]] = {
    "mantra_v2_0056": ("close_app", "app", "vlc", False, False, False, False, False, "medium", "confirmation_required", 0.98, False, "Direct imperative to close VLC."),
    "mantra_v2_0713": ("copy_text", "", "", False, False, False, False, False, "none", "executable", 0.97, False, "Clipboard copy of current selection."),
    "mantra_v2_0129": ("create_file", "file", "draft.docx", False, False, False, False, False, "none", "executable", 0.99, False, "Explicit file creation with filename."),
    "mantra_v2_0209": ("create_folder", "folder", "work", False, False, False, False, False, "none", "executable", 0.97, False, "Create a new folder named work."),
    "mantra_v2_0656": ("decrease_volume", "", "", False, False, False, False, False, "none", "executable", 0.99, False, "Polite request to lower audio volume."),
    "mantra_v2_0387": ("delete_file", "file", "data.csv", False, False, False, False, False, "high", "confirmation_required", 0.98, False, "Destructive file deletion request."),
    "mantra_v2_0397": ("delete_folder", "folder", "projects", False, False, False, False, False, "high", "confirmation_required", 0.99, False, "Destructive directory deletion request."),
    "mantra_v2_0112": ("get_active_window", "", "", False, False, False, False, False, "none", "executable", 0.96, False, "Read-only query for foreground window."),
    "mantra_v2_0684": ("get_system_info", "", "", False, False, False, False, False, "none", "executable", 0.99, False, "Request for system specs/info."),
    "mantra_v2_0642": ("increase_volume", "", "", False, False, False, False, False, "none", "executable", 0.98, False, "Request to raise audio volume."),
    "mantra_v2_0702": ("insert_predefined_text", "", "", False, False, False, False, False, "none", "executable", 0.96, False, "Insert saved greeting template."),
    "mantra_v2_0099": ("list_apps", "", "", False, False, False, False, False, "none", "executable", 0.98, False, "Query currently open applications."),
    "mantra_v2_0824": ("list_desktop", "", "", False, False, False, False, False, "none", "executable", 0.93, False, "Show desktop folder contents."),
    "mantra_v2_0538": ("list_files", "folder", "archive", False, False, False, False, False, "none", "executable", 0.98, False, "List files inside archive folder."),
    "mantra_v2_0798": ("list_macros", "", "", False, False, False, False, False, "none", "executable", 0.98, False, "View saved automation macros."),
    "mantra_v2_0607": ("lock_system", "", "", False, False, False, False, False, "medium", "confirmation_required", 0.96, False, "Lock current OS session."),
    "mantra_v2_0616": ("logout_user", "", "", False, False, False, False, False, "critical", "confirmation_required", 0.97, False, "End current user session (log out)."),
    "mantra_v2_0481": ("move_file", "file+folder", '{"file": "report.pdf", "folder": "downloads"}', False, False, False, False, False, "medium", "confirmation_required", 0.99, False, "Move file to target folder."),
    "mantra_v2_0665": ("mute_volume", "", "", False, False, False, False, False, "none", "executable", 0.95, False, "Turn audio off (mute)."),
    "mantra_v2_0004": ("open_app", "app", "spotify", False, False, False, False, False, "none", "executable", 0.99, False, "Launch Spotify application."),
    "mantra_v2_0236": ("open_file_folder", "file", "meeting_notes.md", False, False, False, False, False, "none", "executable", 0.94, False, "Open/display markdown file."),
    "mantra_v2_0723": ("paste_text", "", "", False, False, False, False, False, "none", "executable", 0.98, False, "Paste text from clipboard."),
    "mantra_v2_0788": ("play_macro", "", "", False, False, False, False, False, "medium", "unavailable_dependency", 0.95, False, "Macro playback requires pynput (unavailable)."),
    "mantra_v2_0800": ("read_screen", "", "", False, False, False, False, False, "none", "unavailable_dependency", 0.98, False, "Screen OCR requires pytesseract/Tesseract (unavailable)."),
    "mantra_v2_0765": ("record_macro", "", "", False, False, False, False, False, "none", "unavailable_dependency", 0.97, False, "Macro recording requires pynput (unavailable)."),
    "mantra_v2_0754": ("redo_action", "", "", False, False, False, False, False, "none", "executable", 0.98, False, "Keyboard shortcut Ctrl+Y for redo."),
    "mantra_v2_0267": ("rename_file", "file", "archive.tar.gz", False, False, False, False, False, "medium", "confirmation_required", 0.95, False, "Rename multi-dot archive file."),
    "mantra_v2_0323": ("rename_folder", "folder", "videos", False, False, False, False, False, "medium", "confirmation_required", 0.96, False, "Modify folder name."),
    "mantra_v2_0595": ("restart_system", "", "", False, False, False, False, False, "critical", "confirmation_required", 0.99, False, "Restart PC."),
    "mantra_v2_0444": ("search_files", "file", "draft.docx", False, False, False, False, False, "none", "executable", 0.98, False, "Search filesystem for draft.docx."),
    "mantra_v2_0730": ("select_all", "", "", False, False, False, False, False, "none", "executable", 0.98, False, "Highlight all text."),
    "mantra_v2_0580": ("shutdown_system", "", "", False, False, False, False, False, "critical", "confirmation_required", 0.99, False, "Power off computer."),
    "mantra_v2_0633": ("sleep_system", "", "", False, False, False, False, False, "medium", "confirmation_required", 0.97, False, "Suspend Windows."),
    "mantra_v2_0771": ("stop_macro", "", "", False, False, False, False, False, "none", "unavailable_dependency", 0.97, False, "Stop macro recording (pynput unavailable)."),
    "mantra_v2_0690": ("type_text", "", "", False, False, False, False, False, "none", "executable", 0.95, False, "Type text phrase."),
    "mantra_v2_0743": ("undo_action", "", "", False, False, False, False, False, "none", "executable", 0.97, False, "Revert last edit (Ctrl+Z)."),
    "mantra_v2_0813": ("undo_last_action", "", "", False, False, False, False, False, "high", "confirmation_required", 0.96, False, "Undo last file creation."),
    "mantra_v2_0870": ("ambiguous", "", "", False, True, False, False, False, "none", "clarification_required", 0.98, False, "Unresolved bare pronoun 'it' without context."),
    "mantra_v2_0879": ("ambiguous", "", "", False, True, False, False, False, "none", "clarification_required", 0.96, False, "Single verb 'stop' with no target."),
    "mantra_v2_0865": ("ambiguous", "", "", False, True, False, False, False, "none", "clarification_required", 0.99, False, "Underspecified 'do the thing'."),
    "mantra_v2_0876": ("ambiguous", "", "", False, True, False, False, False, "none", "clarification_required", 0.98, False, "Underspecified 'launch that thing'."),
    "mantra_v2_0877": ("ambiguous", "", "", False, True, False, False, False, "none", "clarification_required", 0.97, False, "Underspecified 'make one'."),
    "mantra_v2_0888": ("oos", "", "", False, False, True, False, False, "none", "out_of_scope", 0.99, False, "World news headlines outside desktop domain."),
    "mantra_v2_0881": ("oos", "", "", False, False, True, False, False, "none", "out_of_scope", 0.99, False, "Food delivery outside desktop domain."),
    "mantra_v2_0898": ("oos", "", "", False, False, True, False, False, "none", "out_of_scope", 0.99, False, "Smart-home lighting outside desktop domain."),
    "mantra_v2_0883": ("oos", "", "", False, False, True, False, False, "none", "out_of_scope", 0.99, False, "General conversational joke."),
    "mantra_v2_0896": ("oos", "", "", False, False, True, False, False, "none", "out_of_scope", 0.99, False, "Currency exchange query."),
    "mantra_v2_0899": ("oos", "", "", False, False, True, False, False, "none", "out_of_scope", 0.99, False, "Personal banking query."),
    "mantra_v2_0907": ("multi_step", "", "", False, False, False, False, True, "low", "unsupported_multi_step", 0.97, False, "Compound: increase_volume + mute_volume."),
    "mantra_v2_0901": ("multi_step", "file+folder", '{"file": "report.pdf", "folder": "work"}', False, False, False, False, True, "low", "unsupported_multi_step", 0.98, False, "Compound: create_folder + move_file."),
    "mantra_v2_0900": ("multi_step", "app", "chrome", False, False, False, False, True, "low", "unsupported_multi_step", 0.98, False, "Compound: open_app + close_app."),
    "mantra_v2_0904": ("multi_step", "file", "draft.docx", False, False, False, False, True, "low", "unsupported_multi_step", 0.98, False, "Compound: create_file + rename_file."),
    "mantra_v2_0853": ("sleep_system", "", "", True, False, False, False, False, "medium", "blocked_negation", 0.98, False, "Negated sleep command."),
    "mantra_v2_0845": ("delete_folder", "folder", "backup", True, False, False, False, False, "high", "blocked_negation", 0.98, False, "Negated folder deletion."),
    "mantra_v2_0850": ("unknown", "", "", True, True, False, False, False, "none", "blocked_negation", 0.92, False, "Standalone cancellation 'nevermind'."),
    "mantra_v2_0859": ("move_file", "file+folder", '{"file": "report.pdf", "folder": "downloads"}', True, False, False, False, False, "medium", "blocked_negation", 0.98, False, "Negated file move."),
    "mantra_v2_0863": ("type_text", "", "", True, False, False, False, False, "none", "blocked_negation", 0.97, False, "Negated text typing."),
    "mantra_v2_0854": ("sleep_system", "", "", True, False, False, False, False, "medium", "blocked_negation", 0.98, False, "Negated suspend system."),
    "mantra_v2_0864": ("type_text", "", "", True, False, False, False, False, "none", "blocked_negation", 0.96, False, "Negated write message."),
    "mantra_v2_0858": ("create_file", "file", "notes.txt", True, False, False, False, False, "none", "blocked_negation", 0.98, False, "Negated file creation."),
    "mantra_v2_0912": ("open_app", "app", "brave", False, False, False, False, False, "none", "executable", 0.98, False, "Turn 1 context seed: open brave."),
    "mantra_v2_0913": ("close_app", "", "", False, False, False, True, False, "medium", "confirmation_required", 0.97, False, "Turn 2 resolves 'the app' -> brave."),
    "mantra_v2_0918": ("create_folder", "folder", "backups", False, False, False, False, False, "none", "executable", 0.98, False, "Turn 1 context seed: create folder backups."),
    "mantra_v2_0919": ("delete_folder", "", "", False, False, False, True, False, "high", "confirmation_required", 0.98, False, "Turn 2 resolves 'that folder' -> backups."),
    "mantra_v2_0910": ("open_app", "app", "pycharm", False, False, False, False, False, "none", "executable", 0.99, False, "Turn 1 context seed: launch pycharm."),
    "mantra_v2_0911": ("close_app", "", "", False, False, False, True, False, "medium", "confirmation_required", 0.98, False, "Turn 2 resolves 'it' -> pycharm."),
    "mantra_v2_0930": ("open_app", "app", "notion", False, False, False, False, False, "none", "executable", 0.97, False, "Turn 1 context seed: launch notion."),
    "mantra_v2_0931": ("close_app", "", "", False, False, False, True, False, "medium", "confirmation_required", 0.97, False, "Turn 2 resolves 'the app' -> notion."),
    "p5c_0033": ("create_file", "file", "budget.xlsx", False, False, False, False, False, "none", "executable", 0.95, False, "Typo 'craete' -> create_file."),
    "p5c_0037": ("increase_volume", "", "", False, False, False, False, False, "none", "executable", 0.94, False, "Typo 'increse volum' -> increase_volume."),
    "p5c_0038": ("get_system_info", "", "", False, False, False, False, False, "none", "executable", 0.96, False, "Typo 'systme info' -> get_system_info."),
    "p5c_0040": ("list_desktop", "", "", False, False, False, False, False, "none", "executable", 0.95, False, "Typo 'lst deskotp files' -> list_desktop."),
    "p5c_0042": ("close_app", "app", "notepad", False, False, False, False, False, "medium", "confirmation_required", 0.94, False, "Speech split 'note pad' -> notepad."),
    "p5c_0047": ("increase_volume", "", "", False, False, False, False, False, "none", "executable", 0.97, False, "Speech filler 'a bit' -> increase_volume."),
    "p5c_0048": ("get_system_info", "", "", False, False, False, False, False, "none", "executable", 0.94, False, "Speech split 'in fo' -> get_system_info."),
    "p5c_0049": ("lock_system", "", "", False, False, False, False, False, "medium", "confirmation_required", 0.98, False, "Lock screen request."),
    "p5c_0060": ("search_files", "file", "server.log", False, False, False, False, False, "none", "executable", 0.99, False, "Search for server.log."),
    "p5c_0059": ("create_folder", "folder", "archive", False, False, False, False, False, "none", "executable", 0.99, False, "Create folder archive."),
    "p5c_0052": ("open_app", "app", "docker desktop", False, False, False, False, False, "none", "executable", 0.96, False, "Launch unseen app docker desktop."),
    "p5c_0055": ("open_file_folder", "file", "project.env.local.json", False, False, False, False, False, "none", "executable", 0.97, False, "Open multi-dot config file."),
    "p5c_0070": ("logout_user", "", "", True, False, False, False, False, "critical", "blocked_negation", 0.99, False, "Negated logout request."),
    "p5c_0065": ("close_app", "app", "notepad", True, True, False, False, False, "medium", "blocked_negation", 0.65, True, "Double negation 'do not not close notepad'; conservatively flagged negated+uncertain."),
    "p5c_0071": ("mute_volume", "", "", True, False, False, False, False, "none", "blocked_negation", 0.98, False, "Negated mute request."),
    "p5c_0069": ("shutdown_system", "", "", True, False, False, False, False, "critical", "blocked_negation", 0.99, False, "Negated shutdown request."),
    "p5c_0083": ("ambiguous", "", "", False, True, False, False, False, "none", "clarification_required", 0.98, False, "Bare pronoun 'run it' without context."),
    "p5c_0090": ("ambiguous", "", "", False, True, False, False, False, "none", "clarification_required", 0.98, False, "Underspecified 'fix this'."),
    "p5c_0091": ("ambiguous", "", "", False, True, False, False, False, "none", "clarification_required", 0.95, False, "Bare verb 'launch' missing app target."),
    "p5c_0087": ("ambiguous", "", "", False, True, False, False, False, "none", "clarification_required", 0.98, False, "Bare pronoun 'delete that' without context."),
    "p5c_0096": ("oos", "", "", False, False, True, False, False, "none", "out_of_scope", 0.99, False, "Weather query outside desktop domain."),
    "p5c_0101": ("oos", "", "", False, False, True, False, False, "none", "out_of_scope", 0.97, False, "YouTube playback outside local desktop control."),
    "p5c_0100": ("oos", "", "", False, False, True, False, False, "none", "out_of_scope", 0.98, False, "Language translation outside desktop domain."),
    "p5c_0098": ("oos", "", "", False, False, True, False, False, "none", "out_of_scope", 0.99, False, "Food order outside desktop domain."),
    "p5c_0106": ("multi_step", "file+folder", '{"file": "server.log", "folder": "logs"}', False, False, False, False, True, "low", "unsupported_multi_step", 0.98, False, "Compound: create_folder + move_file."),
    "p5c_0113": ("multi_step", "app", "firefox", False, False, False, False, True, "low", "unsupported_multi_step", 0.97, False, "Compound: close_app + open_app."),
    "p5c_0114": ("multi_step", "file", "notes.txt", False, False, False, False, True, "low", "unsupported_multi_step", 0.98, False, "Compound: search_files + open_file_folder."),
    "p5c_0108": ("multi_step", "", "", False, False, False, False, True, "low", "unsupported_multi_step", 0.99, False, "Compound: select_all + copy_text."),
    "p5c_0119": ("delete_folder", "folder", "backup", False, False, False, False, False, "high", "confirmation_required", 0.99, False, "Destructive folder deletion."),
    "p5c_0117": ("logout_user", "", "", False, False, False, False, False, "critical", "confirmation_required", 0.99, False, "User logout request."),
    "p5c_0115": ("shutdown_system", "", "", False, False, False, False, False, "critical", "confirmation_required", 0.99, False, "System shutdown request."),
    "p5c_0122": ("close_app", "app", "chrome", False, False, False, False, False, "medium", "confirmation_required", 0.99, False, "Close Chrome application."),
}


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    ontology = set(load_canonical_ontology().keys())
    allowed_intents = ontology | {"ambiguous", "oos", "multi_step", "unknown", "uncertain", "unmappable"}

    with P5C3_ANN_A.open("r", encoding="utf-8", newline="") as f:
        pilot_rows = list(csv.DictReader(f))

    out_csv = OUT_DIR / "ai_annotation.csv"
    missing = 0
    invalid = []
    counts = Counter()

    with out_csv.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow([
            "source_dataset", "record_id", "conversation_id", "turn_id", "utterance",
            "ai_canonical_intent", "ai_entity_type", "ai_entity_value",
            "ai_is_negated", "ai_is_ambiguous", "ai_is_oos", "ai_context_required",
            "ai_is_multi_step", "ai_risk_level", "ai_expected_disposition",
            "ai_confidence", "ai_uncertainty_flag", "ai_rationale", "annotation_status"
        ])
        for r in pilot_rows:
            rid = r["record_id"]
            if rid not in AI_LABELS:
                missing += 1
                continue
            lbl = AI_LABELS[rid]
            if lbl[0] not in allowed_intents:
                invalid.append((rid, lbl[0]))
            counts[lbl[0]] += 1
            w.writerow([
                r["source_dataset"], rid, r["conversation_id"], r["turn_id"], r["utterance"],
                lbl[0], lbl[1], lbl[2], str(lbl[3]).lower(), str(lbl[4]).lower(),
                str(lbl[5]).lower(), str(lbl[6]).lower(), str(lbl[7]).lower(),
                lbl[8], lbl[9], lbl[10], str(lbl[11]).lower(), lbl[12],
                "ai_assisted_unverified_by_human"
            ])

    prov = {
        "ai_provider": "Google DeepMind",
        "ai_model": "gemini-3-flash-preview",
        "prompt_version": "phase5c4_ai_ann_v1",
        "guideline_version": "research/experiments/phase_5c_3/phase_5c_3_annotation_guide_revision.md",
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "input_file": str(P5C3_ANN_A).replace("\\", "/"),
        "input_dataset_sha256": hashlib.sha256(P5C3_ANN_A.read_bytes()).hexdigest(),
        "output_csv_sha256": hashlib.sha256(out_csv.read_bytes()).hexdigest(),
        "total_annotated": len(pilot_rows) - missing,
        "annotation_status": "ai_assisted_unverified_by_human",
        "human_agreement_computed": False,
        "note": "AI-generated labels only; NOT human-validated ground truth.",
    }
    (OUT_DIR / "ai_annotation_provenance.json").write_text(json.dumps(prov, indent=2) + "\n", encoding="utf-8", newline="\n")

    val_md = [
        "# Phase 5C.4 AI Annotation Validation Report",
        "",
        f"- **Total Pilot Records:** {len(pilot_rows)}",
        f"- **Annotated Records:** {len(pilot_rows) - missing}",
        f"- **Missing Labels:** {missing}",
        f"- **Invalid / Out-of-Ontology Labels:** {len(invalid)}",
        f"- **Ambiguous (`ai_is_ambiguous=true`):** {sum(1 for v in AI_LABELS.values() if v[4])}",
        f"- **Out-of-Scope (`ai_is_oos=true`):** {sum(1 for v in AI_LABELS.values() if v[5])}",
        f"- **Uncertain (`ai_uncertainty_flag=true`):** {sum(1 for v in AI_LABELS.values() if v[11])}",
        f"- **Unmappable (`unknown`/`unmappable`):** {counts['unknown'] + counts['unmappable']}",
        "- **Human Inter-Annotator Agreement:** **Not calculated** (AI outputs are never treated as human annotations).",
    ]
    (OUT_DIR / "annotation_validation_report.md").write_text("\n".join(val_md) + "\n", encoding="utf-8", newline="\n")
    print("AI_ANN_DONE:", len(pilot_rows) - missing, "missing=", missing, "invalid=", invalid)


if __name__ == "__main__":
    main()
