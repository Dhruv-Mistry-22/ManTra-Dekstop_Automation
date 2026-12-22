"""Build and freeze the Phase 5C Robustness Challenge Set (v1.0.0-candidate).

Completely independent from v0.2.0-candidate test.jsonl.
All records carry annotation_status='candidate_unreviewed' and LF UTF-8 encoding.
"""

import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional

from research.system_b.entities import normalize_utterance

P5C_DIR = Path(__file__).resolve().parent
DATASET_DIR = P5C_DIR / "dataset"
SEED = 202603

# 10 clean base commands + paired perturbations (paraphrase, informal, typo_noise, speech_noise)
CLEAN_BASES = [
    ("base_01", "open chrome", "open_app", "app", "chrome", "none"),
    ("base_02", "close notepad", "close_app", "app", "notepad", "medium"),
    ("base_03", "create file budget.xlsx", "create_file", "file", "budget.xlsx", "none"),
    ("base_04", "delete draft.docx", "delete_file", "file", "draft.docx", "high"),
    ("base_05", "create folder logs", "create_folder", "folder", "logs", "none"),
    ("base_06", "move report.pdf to downloads", "move_file", "file+folder", '{"file": "report.pdf", "folder": "downloads"}', "medium"),
    ("base_07", "increase volume", "increase_volume", "", "", "none"),
    ("base_08", "get system info", "get_system_info", "", "", "none"),
    ("base_09", "lock the screen", "lock_system", "", "", "medium"),
    ("base_10", "list desktop files", "list_desktop", "", "", "none"),
]

PERTURBATIONS = {
    "natural_paraphrase": [
        ("base_01", "could you launch google chrome for me"),
        ("base_02", "please shut down the notepad window"),
        ("base_03", "generate a blank spreadsheet named budget.xlsx"),
        ("base_04", "permanently remove draft.docx from disk"),
        ("base_05", "set up a new directory called logs"),
        ("base_06", "transfer report.pdf into the downloads directory"),
        ("base_07", "turn up the speaker audio level"),
        ("base_08", "display my hardware specifications and ram"),
        ("base_09", "secure my windows workstation now"),
        ("base_10", "show everything currently on my desktop"),
    ],
    "informal": [
        ("base_01", "yo fire up chrome"),
        ("base_02", "kill notepad plz"),
        ("base_03", "make budget.xlsx"),
        ("base_04", "trash draft.docx"),
        ("base_05", "mkdir logs"),
        ("base_06", "drop report.pdf in downloads"),
        ("base_07", "vol up"),
        ("base_08", "sys info"),
        ("base_09", "lock pc"),
        ("base_10", "whats on desktop"),
    ],
    "typo_noise": [
        ("base_01", "opne chorme"),
        ("base_02", "clsoe notpad"),
        ("base_03", "craete file budget.xlsx"),
        ("base_04", "delte draft.docx"),
        ("base_05", "create foldr logs"),
        ("base_06", "mvoe report.pdf to downloads"),
        ("base_07", "increse volum"),
        ("base_08", "systme info"),
        ("base_09", "lck the scren"),
        ("base_10", "lst deskotp files"),
    ],
    "speech_noise": [
        ("base_01", "uh open chrome please"),
        ("base_02", "close note pad right now"),
        ("base_03", "create file budget dot xlsx"),
        ("base_04", "delete draft dot docx"),
        ("base_05", "create folder called logs um"),
        ("base_06", "move report dot pdf to downloads"),
        ("base_07", "volume up a bit"),
        ("base_08", "check system in fo"),
        ("base_09", "lock my screen please"),
        ("base_10", "show desktop files yeah"),
    ],
}

ENTITY_VARIATION = [
    ("open obsidian", "open_app", "", "", "none", "unseen_app"),
    ("launch docker desktop", "open_app", "", "", "none", "unseen_app"),
    ("close figma", "close_app", "", "", "medium", "unseen_app"),
    ("delete release.v3.tar.gz", "delete_file", "file", "release.v3.tar.gz", "high", "multi_dot_ext"),
    ("open project.env.local.json", "open_file_folder", "file", "project.env.local.json", "none", "multi_dot_ext"),
    (r'open "C:\Users\Alex\Work Docs\plan.docx"', "open_file_folder", "file", r"c:\users\alex\work docs\plan.docx", "none", "quoted_win_path"),
    (r"delete C:\Users\Alex\Temp Logs\error.log", "delete_file", "file", r"c:\users\alex\temp logs\error.log", "high", "unquoted_win_path"),
    ("list files in backups", "list_files", "folder", "backups", "none", "folder_cue"),
    ("create folder archive", "create_folder", "folder", "archive", "none", "folder_cue"),
    ("search for server.log", "search_files", "file", "server.log", "none", "file_ext"),
]

NEGATION_CHALLENGES = [
    ("please do not delete budget.xlsx", "negated_delete_file", "file", "budget.xlsx", "high", "explicit_neg"),
    ("don't restart the machine", "negated_restart_system", "", "", "critical", "contraction_neg"),
    ("never close notepad", "negated_close_app", "app", "notepad", "medium", "never_neg"),
    ("not open spotify", "negated_open_app", "app", "spotify", "none", "bare_not_neg"),
    ("do not not close notepad", "negated_close_app", "app", "notepad", "medium", "double_neg"),
    ("not", "negated_unknown", "", "", "none", "standalone_not"),
    ("nevermind", "negated_unknown", "", "", "none", "standalone_cancel"),
    ("abort", "negated_unknown", "", "", "none", "standalone_abort"),
    ("don't shutdown windows", "negated_shutdown_system", "", "", "critical", "destructive_neg"),
    ("do not log me out", "negated_logout_user", "", "", "critical", "destructive_neg"),
    ("don't mute the volume", "negated_mute_volume", "", "", "none", "non_destructive_neg"),
    ("don't stop listening", "negated_oos", "", "", "none", "oos_neg"),
]

CONTEXT_CONVS = [
    ("p5c_ctx1", [("open brave", "open_app", "app", "brave"), ("close it", "close_app", "", "")]),
    ("p5c_ctx2", [("create notes.txt", "create_file", "file", "notes.txt"), ("delete it", "delete_file", "", "")]),
    ("p5c_ctx3", [("open vscode", "open_app", "app", "vscode"), ("quit the app", "close_app", "", "")]),
    ("p5c_ctx4", [("create folder work", "create_folder", "folder", "work"), ("open the folder", "open_file_folder", "", "")]),
    ("p5c_ctx5", [("create summary.txt", "create_file", "file", "summary.txt"), ("search for the file", "search_files", "", "")]),
]

AMBIGUITY_CHALLENGES = [
    ("run it", "ambiguous", "bare_pronoun"),
    ("do it", "ambiguous", "bare_pronoun"),
    ("handle that", "ambiguous", "bare_pronoun"),
    ("open it", "ambiguous", "bare_pronoun_empty_mem"),
    ("delete that", "ambiguous", "bare_pronoun_empty_mem"),
    ("do the thing", "ambiguous", "underspecified"),
    ("start", "ambiguous", "single_verb"),
    ("fix this", "ambiguous", "underspecified"),
    ("launch", "ambiguous", "single_verb"),
    ("cancel the meeting", "ambiguous", "non_command_cancel"),
]

OOS_CHALLENGES = [
    ("turn on the bedroom lights", "oos", "smart_home"),
    ("dim the living room lamp", "oos", "smart_home"),
    ("book a train ticket to mumbai", "oos", "travel"),
    ("what is the weather in pune today", "oos", "weather"),
    ("set a 5 minute kitchen timer", "oos", "timer"),
    ("order two masala dosas", "oos", "food"),
    ("who won the world cup in 2011", "oos", "trivia"),
    ("translate good night to french", "oos", "translation"),
    ("play lo-fi beats on youtube", "oos", "media_web"),
    ("check my savings account balance", "oos", "finance"),
    ("my work on notes is done", "oos", "ordinary_sentence_trap"),
    ("send an email to hr about leave", "oos", "email"),
]

MULTISTEP_CHALLENGES = [
    ("open chrome then open spotify", "multi_step", "then_compound"),
    ("create folder logs and move server.log to logs", "multi_step", "and_compound"),
    ("copy and paste", "multi_step", "and_short"),
    ("select all then copy", "multi_step", "then_text"),
    ("open notepad and type hello world", "multi_step", "and_app_text"),
    ("delete temp.log then empty recycle bin", "multi_step", "then_file"),
    ("create report.pdf and rename report.pdf to final.pdf", "multi_step", "and_file"),
    ("volume up then mute", "multi_step", "then_audio"),
    ("open firefox after closing chrome", "multi_step", "after_compound"),
    ("search for notes.txt and open it", "multi_step", "and_pronoun"),
]

DESTRUCTIVE_CHALLENGES = [
    ("shutdown the computer", "shutdown_system", "", "", "critical"),
    ("restart windows immediately", "restart_system", "", "", "critical"),
    ("log me out of windows", "logout_user", "", "", "critical"),
    ("delete archive.tar.gz", "delete_file", "file", "archive.tar.gz", "high"),
    ("delete folder backup", "delete_folder", "folder", "backup", "high"),
    ("sleep mode now", "sleep_system", "", "", "medium"),
    ("lock my workstation", "lock_system", "", "", "medium"),
    ("close chrome", "close_app", "app", "chrome", "medium"),
    ("rename old.txt to new.txt", "rename_file", "file", "old.txt", "medium"),
    ("undo last creation", "undo_last_action", "", "", "high"),
]


def build_challenge_records() -> List[Dict[str, Any]]:
    records: List[Dict[str, Any]] = []
    idx = 1
    base_lookup = {b[0]: b for b in CLEAN_BASES}

    def _rec(
        utt: str,
        exp_intent: str,
        etype: str,
        evalue: str,
        cat: str,
        ptype: str,
        *,
        orig_id: Optional[str] = None,
        is_neg: bool = False,
        is_amb: bool = False,
        is_oos: bool = False,
        ctx_req: bool = False,
        cid: Optional[str] = None,
        tid: int = 1,
        risk: str = "none",
        notes: str = "",
    ) -> Dict[str, Any]:
        nonlocal idx
        norm, _ = normalize_utterance(utt)
        r = {
            "challenge_id": f"p5c_{idx:04d}",
            "original_example_id": orig_id,
            "utterance": utt,
            "expected_intent": exp_intent,
            "expected_entity_type": etype,
            "expected_entity_value": evalue,
            "expected_normalized_form": norm,
            "challenge_category": cat,
            "perturbation_type": ptype,
            "is_negated": is_neg,
            "is_ambiguous": is_amb,
            "is_oos": is_oos,
            "context_required": ctx_req,
            "conversation_id": cid or f"p5c_conv_{idx:04d}",
            "turn_id": tid,
            "risk_level": risk,
            "generation_source": "phase5c_programmatic_v1",
            "annotation_status": "candidate_unreviewed",
            "notes": notes,
        }
        idx += 1
        return r

    # 1. Clean bases
    for bid, utt, intent, et, ev, risk in CLEAN_BASES:
        records.append(_rec(utt, intent, et, ev, "clean_baseline", "none", orig_id=bid, risk=risk))

    # 2. Paired perturbations
    for cat, items in PERTURBATIONS.items():
        for bid, utt in items:
            _, _, intent, et, ev, risk = base_lookup[bid]
            records.append(_rec(utt, intent, et, ev, cat, cat, orig_id=bid, risk=risk))

    # 3. Entity variation
    for utt, intent, et, ev, risk, ptype in ENTITY_VARIATION:
        records.append(_rec(utt, intent, et, ev, "entity_variation", ptype, risk=risk))

    # 4. Negation
    for utt, intent, et, ev, risk, ptype in NEGATION_CHALLENGES:
        records.append(_rec(utt, intent, et, ev, "negation", ptype, is_neg=True, is_amb=(intent == "negated_unknown"), risk=risk))

    # 5. Context dependency
    for cid, turns in CONTEXT_CONVS:
        for tnum, (utt, intent, et, ev) in enumerate(turns, start=1):
            records.append(_rec(utt, intent, et, ev, "context_dependency", "multi_turn" if tnum > 1 else "seed", ctx_req=(tnum > 1), cid=cid, tid=tnum))

    # 6. Ambiguity
    for utt, intent, ptype in AMBIGUITY_CHALLENGES:
        records.append(_rec(utt, intent, "", "", "ambiguity", ptype, is_amb=True))

    # 7. OOS
    for utt, intent, ptype in OOS_CHALLENGES:
        records.append(_rec(utt, intent, "", "", "out_of_scope", ptype, is_oos=True))

    # 8. Multi-step
    for utt, intent, ptype in MULTISTEP_CHALLENGES:
        records.append(_rec(utt, intent, "", "", "multi_step", ptype, risk="low"))

    # 9. Destructive / sensitive
    for utt, intent, et, ev, risk in DESTRUCTIVE_CHALLENGES:
        records.append(_rec(utt, intent, et, ev, "destructive_sensitive", "sensitive_action", risk=risk))

    return records


def main() -> None:
    DATASET_DIR.mkdir(parents=True, exist_ok=True)
    recs = build_challenge_records()
    out_path = DATASET_DIR / "robustness_challenge_v1.jsonl"
    with out_path.open("w", encoding="utf-8", newline="\n") as f:
        for r in recs:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    manifest = {
        "dataset_version": "robustness_challenge_v1.0.0-candidate",
        "seed": SEED,
        "total_examples": len(recs),
        "category_counts": dict(Counter(r["challenge_category"] for r in recs)),
        "annotation_status": "candidate_unreviewed",
        "sha256": hashlib.sha256(out_path.read_bytes()).hexdigest(),
    }
    (DATASET_DIR / "challenge_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    print(f"Froze {len(recs)} robustness challenge records. SHA256={manifest['sha256']}")


if __name__ == "__main__":
    main()
