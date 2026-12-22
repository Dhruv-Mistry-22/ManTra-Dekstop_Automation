"""Deterministic Phase 3B native benchmark candidate dataset builder.

Generates candidate_unreviewed examples with grouped paraphrase-family &
conversation-level 60/20/20 splitting (seed=202601). Does NOT run models,
tune thresholds, or touch production data/mantra_v2.db.
"""

import hashlib
import json
import random
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, List, Tuple

from research.system_b.entities import normalize_utterance
from research.system_b.ontology import load_canonical_ontology

REPO_ROOT = Path(__file__).resolve().parents[2]
DATASETS_DIR = REPO_ROOT / "research" / "datasets"
NATIVE_DIR = DATASETS_DIR / "native_mantra"
MANIFEST_DIR = DATASETS_DIR / "split_manifests"
PROVENANCE_DIR = DATASETS_DIR / "provenance"

SEED = 202601

# Complexity-weighted paraphrase families per canonical intent.
# Format: intent -> list of (family_tag, [(utterance, style, orig_label), ...])
INTENT_FAMILIES: Dict[str, List[Tuple[str, List[Tuple[str, str, str]]]]] = {
    "open_app": [
        ("oa_chrome_direct", [("open chrome", "direct", "open_app"), ("launch google chrome now", "paraphrase", "open_app")]),
        ("oa_spotify_conv", [("could you start spotify for me", "conversational", "open_app"), ("fire up spotify", "informal", "open_app")]),
        ("oa_vscode_alias", [("switch to vscode", "alias", "switch_app"), ("bring vscode to the front", "alias", "switch_app")]),
        ("oa_firefox_typo", [("opne firefox", "typo", "open_app"), ("start firefox browser", "paraphrase", "open_app")]),
        ("oa_discord", [("pull up discord", "informal", "open_app"), ("run discord please", "conversational", "open_app")]),
        ("oa_excel", [("launch excel", "direct", "open_app"), ("i need to use excel", "conversational", "open_app")]),
        ("oa_vlc", [("start vlc", "direct", "open_app"), ("get vlc running", "informal", "open_app")]),
        ("oa_notepad", [("open notepad", "direct", "open_app"), ("bring up notepad", "paraphrase", "open_app")]),
    ],
    "close_app": [
        ("ca_chrome", [("close chrome", "direct", "close_app"), ("shut down google chrome", "paraphrase", "close_app")]),
        ("ca_notepad", [("quit notepad", "direct", "close_app"), ("exit notepad now", "paraphrase", "close_app")]),
        ("ca_spotify", [("kill spotify", "informal", "close_app"), ("stop spotify please", "conversational", "close_app")]),
        ("ca_discord", [("terminate discord", "direct", "close_app"), ("force close discord", "paraphrase", "close_app")]),
        ("ca_teams", [("close teams", "direct", "close_app"), ("end teams process", "paraphrase", "close_app")]),
        ("ca_excel", [("exit excel", "direct", "close_app"), ("shut excel down", "informal", "close_app")]),
        ("ca_vlc_typo", [("clsoe vlc", "typo", "close_app"), ("quit vlc player", "paraphrase", "close_app")]),
    ],
    "list_apps": [
        ("la_open", [("list running apps", "direct", "list_apps"), ("what apps are currently open", "conversational", "list_apps")]),
        ("la_proc", [("show all open applications", "paraphrase", "list_apps"), ("display running programs", "paraphrase", "list_apps")]),
        ("la_check", [("which programs are running right now", "conversational", "list_apps")]),
        ("la_short", [("show processes", "direct", "list_apps")]),
        ("la_typo", [("shwo runing apps", "typo", "list_apps")]),
    ],
    "get_active_window": [
        ("aw_focus", [("what is the active window", "direct", "get_active_window"), ("which app is in focus", "paraphrase", "get_active_window")]),
        ("aw_curr", [("tell me the current window", "conversational", "get_active_window")]),
        ("aw_using", [("what am i using right now", "informal", "get_active_window")]),
        ("aw_active", [("which window is active", "paraphrase", "get_active_window")]),
        ("aw_app", [("what is the current active application", "paraphrase", "get_active_window")]),
    ],
    "create_file": [
        ("cf_report", [("create report.txt", "direct", "create_file"), ("make a new file named report.txt", "conversational", "create_file")]),
        ("cf_notes", [("create file notes.txt", "direct", "create_file"), ("generate notes.txt", "paraphrase", "create_file")]),
        ("cf_json", [("create project.test.config.json", "direct", "create_file"), ("make a file called project.test.config.json", "conversational", "create_file")]),
        ("cf_md", [("make a new readme.md", "paraphrase", "create_file")]),
        ("cf_csv", [("create empty file data.csv", "direct", "create_file")]),
        ("cf_log_typo", [("craete app.log", "typo", "create_file")]),
        ("cf_winpath", [((r'create "C:\Users\Test User\Documents\summary.txt"'), "direct", "create_file")]),
    ],
    "create_folder": [
        ("cd_backup", [("create folder backup", "direct", "create_folder"), ("make a directory named backup", "conversational", "create_folder")]),
        ("cd_proj", [("new folder projects", "direct", "create_folder"), ("mkdir projects", "informal", "create_folder")]),
        ("cd_notes", [("create folder notes", "direct", "create_folder")]),
        ("cd_arch", [("make folder archive", "direct", "create_folder")]),
        ("cd_work", [("create a new directory called work", "conversational", "create_folder")]),
        ("cd_typo", [("craete folder temp", "typo", "create_folder")]),
    ],
    "open_file_folder": [
        ("of_report", [("open report.pdf", "direct", "open_file"), ("view report.pdf please", "conversational", "open_file")]),
        ("of_winpath", [(r"open C:\Users\Test User\Documents\report.pdf", "direct", "open_file_folder")]),
        ("of_quoted", [(r'open "C:\Users\Test User\My Projects\notes.txt"', "direct", "open_file_folder")]),
        ("of_downloads", [("open folder downloads", "direct", "open_file_folder"), ("browse to downloads folder", "paraphrase", "open_file_folder")]),
        ("of_docs", [("open documents folder", "direct", "open_file_folder")]),
        ("of_multidot", [("open project.test.config.json", "direct", "open_file")]),
        ("of_typo", [("opne summary.txt", "typo", "open_file")]),
    ],
    "rename_file": [
        ("rf_old", [("rename old.txt to new.txt", "direct", "rename_file"), ("change filename of old.txt", "paraphrase", "rename_file")]),
        ("rf_rep", [("rename report.pdf to final.pdf", "direct", "rename_file")]),
        ("rf_notes", [("give notes.txt a new name", "conversational", "rename_file")]),
        ("rf_csv", [("rename data.csv", "direct", "rename_file")]),
        ("rf_json", [("rename project.test.config.json", "direct", "rename_file")]),
        ("rf_typo", [("renmae draft.docx", "typo", "rename_file")]),
    ],
    "rename_folder": [
        ("rd_back", [("rename folder backup", "direct", "rename_folder")]),
        ("rd_proj", [("change folder name of projects", "paraphrase", "rename_folder")]),
        ("rd_arch", [("rename directory archive", "direct", "rename_folder")]),
        ("rd_work", [("give folder work a new name", "conversational", "rename_folder")]),
        ("rd_temp", [("rename folder temp", "direct", "rename_folder")]),
    ],
    "delete_file": [
        ("df_temp", [("delete temp.log", "direct", "delete_file"), ("remove temp.log please", "conversational", "delete_file")]),
        ("df_targz", [("delete archive.tar.gz", "direct", "delete_file"), ("trash archive.tar.gz", "informal", "delete_file")]),
        ("df_sqlgz", [("erase backup.sql.gz", "paraphrase", "delete_file")]),
        ("df_notes", [("delete notes.txt", "direct", "delete_file")]),
        ("df_pdf", [("remove report.pdf", "direct", "delete_file")]),
        ("df_win", [(r'delete "C:\Users\Test User\Documents\old.txt"', "direct", "delete_file")]),
        ("df_typo", [("delte draft.txt", "typo", "delete_file")]),
    ],
    "delete_folder": [
        ("dd_temp", [("delete folder temp", "direct", "delete_folder")]),
        ("dd_back", [("remove folder backup", "paraphrase", "delete_folder")]),
        ("dd_arch", [("delete directory archive", "direct", "delete_folder")]),
        ("dd_work", [("erase folder work", "informal", "delete_folder")]),
        ("dd_old", [("delete folder new_folder", "direct", "delete_folder")]),
    ],
    "search_files": [
        ("sf_rep", [("search for report.pdf", "direct", "search_files"), ("where is report.pdf", "conversational", "search_files")]),
        ("sf_notes", [("find notes.txt", "direct", "search_files")]),
        ("sf_cfg", [("look for project.test.config.json", "paraphrase", "search_files")]),
        ("sf_csv", [("search for data.csv", "direct", "search_files")]),
        ("sf_arch", [("find archive.tar.gz", "direct", "search_files")]),
        ("sf_typo", [("serach for summary.txt", "typo", "search_files")]),
    ],
    "move_file": [
        ("mf_dl", [("move report.pdf to downloads", "direct", "move_file"), ("transfer report.pdf into downloads", "paraphrase", "move_file")]),
        ("mf_arch", [("move archive.tar.gz to archive", "direct", "move_file")]),
        ("mf_docs", [("relocate notes.txt to documents", "paraphrase", "move_file")]),
        ("mf_proj", [("move data.csv to projects", "direct", "move_file")]),
        ("mf_back", [("transfer backup.sql.gz to backup", "direct", "move_file")]),
        ("mf_work", [("move summary.txt to work", "direct", "move_file")]),
    ],
    "list_files": [
        ("lf_dl", [("list files in downloads", "direct", "list_files"), ("show contents of downloads", "paraphrase", "list_directory")]),
        ("lf_docs", [("what files are in documents", "conversational", "list_directory")]),
        ("lf_proj", [("list directory projects", "direct", "list_directory")]),
        ("lf_back", [("show files in backup", "paraphrase", "list_files")]),
        ("lf_work", [("list contents of work", "direct", "list_directory")]),
    ],
    "shutdown_system": [
        ("ss_pc", [("shutdown the computer", "direct", "shutdown_system"), ("power off the pc", "paraphrase", "shutdown_system")]),
        ("ss_turn", [("turn off my computer now", "conversational", "shutdown_system")]),
        ("ss_shut", [("shut down windows", "direct", "shutdown_system")]),
        ("ss_power", [("power down the system", "paraphrase", "shutdown_system")]),
        ("ss_informal", [("kill power on this machine", "informal", "shutdown_system")]),
        ("ss_typo", [("shutdwon computer", "typo", "shutdown_system")]),
    ],
    "restart_system": [
        ("rs_win", [("restart the computer", "direct", "restart_system"), ("reboot windows now", "paraphrase", "restart_system")]),
        ("rs_pc", [("please restart my pc", "conversational", "restart_system")]),
        ("rs_reb", [("reboot the system", "direct", "restart_system")]),
        ("rs_cycle", [("power cycle the computer", "informal", "restart_system")]),
        ("rs_typo", [("restatr windows", "typo", "restart_system")]),
    ],
    "lock_system": [
        ("ls_scr", [("lock the screen", "direct", "lock_system")]),
        ("ls_pc", [("lock my computer", "conversational", "lock_system")]),
        ("ls_win", [("lock windows now", "direct", "lock_system")]),
        ("ls_sec", [("secure the workstation", "paraphrase", "lock_system")]),
        ("ls_typo", [("lokc my pc screen", "typo", "lock_system")]),
    ],
    "logout_user": [
        ("lu_out", [("log me out", "direct", "logout_user")]),
        ("lu_sign", [("sign out of windows", "paraphrase", "logout_user")]),
        ("lu_acc", [("log out of my account", "conversational", "logout_user")]),
        ("lu_sess", [("end current user session", "paraphrase", "logout_user")]),
        ("lu_short", [("sign out now", "direct", "logout_user")]),
    ],
    "sleep_system": [
        ("sl_mode", [("put computer to sleep", "direct", "sleep_system")]),
        ("sl_go", [("go to sleep mode", "paraphrase", "sleep_system")]),
        ("sl_susp", [("suspend the system", "paraphrase", "sleep_system")]),
        ("sl_nap", [("sleep windows now", "informal", "sleep_system")]),
        ("sl_standby", [("enter standby mode", "paraphrase", "sleep_system")]),
    ],
    "increase_volume": [
        ("iv_up", [("volume up", "direct", "increase_volume")]),
        ("iv_loud", [("make it louder", "informal", "increase_volume")]),
        ("iv_turn", [("turn up the volume", "conversational", "increase_volume")]),
        ("iv_inc", [("increase the sound", "paraphrase", "increase_volume")]),
        ("iv_boost", [("raise audio level", "paraphrase", "increase_volume")]),
    ],
    "decrease_volume": [
        ("dv_down", [("volume down", "direct", "decrease_volume")]),
        ("dv_quiet", [("make it quieter", "informal", "decrease_volume")]),
        ("dv_turn", [("turn down the volume", "conversational", "decrease_volume")]),
        ("dv_low", [("lower the sound", "paraphrase", "decrease_volume")]),
        ("dv_drop", [("reduce audio level", "paraphrase", "decrease_volume")]),
    ],
    "mute_volume": [
        ("mv_mute", [("mute", "direct", "mute_volume")]),
        ("mv_sil", [("silence the audio", "paraphrase", "mute_volume")]),
        ("mv_snd", [("mute the sound", "direct", "mute_volume")]),
        ("mv_unm", [("unmute volume", "direct", "mute_volume")]),
        ("mv_off", [("turn audio off", "informal", "mute_volume")]),
    ],
    "get_system_info": [
        ("si_info", [("system info", "direct", "get_system_info")]),
        ("si_cpu", [("show cpu usage", "direct", "get_system_info")]),
        ("si_ram", [("how much ram am i using", "conversational", "get_system_info")]),
        ("si_specs", [("what are my system specs", "conversational", "get_system_info")]),
        ("si_health", [("check system hardware status", "paraphrase", "get_system_info")]),
    ],
    "type_text": [
        ("tt_hello", [("type how are you", "direct", "type_text")]),
        ("tt_morn", [("write good morning", "direct", "type_text")]),
        ("tt_msg", [("type this message for me", "conversational", "type_text")]),
        ("tt_enter", [("enter the text please", "paraphrase", "type_text")]),
        ("tt_thanks", [("type thank you very much", "direct", "type_text")]),
        ("tt_dict", [("write out see you tomorrow", "informal", "type_text")]),
    ],
    "insert_predefined_text": [
        ("ip_greet", [("insert greeting", "direct", "insert_predefined_text")]),
        ("ip_sig", [("insert signature", "direct", "insert_predefined_text")]),
        ("ip_temp", [("insert predefined text", "direct", "insert_predefined_text")]),
        ("ip_snip", [("insert standard email template", "paraphrase", "insert_predefined_text")]),
        ("ip_disc", [("insert disclaimer snippet", "paraphrase", "insert_predefined_text")]),
    ],
    "copy_text": [
        ("cp_cmd", [("copy", "direct", "copy_text")]),
        ("cp_txt", [("copy the selected text", "paraphrase", "copy_text")]),
        ("cp_key", [("ctrl c", "informal", "copy_text")]),
        ("cp_clip", [("copy that to clipboard", "conversational", "copy_text")]),
        ("cp_dup", [("copy selection", "direct", "copy_text")]),
    ],
    "paste_text": [
        ("ps_cmd", [("paste", "direct", "paste_text")]),
        ("ps_here", [("paste here", "direct", "paste_text")]),
        ("ps_key", [("ctrl v", "informal", "paste_text")]),
        ("ps_clip", [("paste from clipboard", "conversational", "paste_text")]),
        ("ps_ins", [("paste the copied text", "paraphrase", "paste_text")]),
    ],
    "select_all": [
        ("sa_cmd", [("select all", "direct", "select_all")]),
        ("sa_high", [("highlight all text", "paraphrase", "select_all")]),
        ("sa_key", [("ctrl a", "informal", "select_all")]),
        ("sa_ev", [("select everything on screen", "conversational", "select_all")]),
        ("sa_doc", [("select entire document", "paraphrase", "select_all")]),
    ],
    "undo_action": [
        ("ua_cmd", [("undo", "direct", "undo_action")]),
        ("ua_that", [("undo that", "direct", "undo_action")]),
        ("ua_back", [("take that back", "informal", "undo_action")]),
        ("ua_act", [("undo last action", "paraphrase", "undo_action")]),
        ("ua_rev", [("revert my last edit", "conversational", "undo_action")]),
    ],
    "redo_action": [
        ("ra_cmd", [("redo", "direct", "redo_action")]),
        ("ra_that", [("redo that", "direct", "redo_action")]),
        ("ra_last", [("redo the last thing", "informal", "redo_action")]),
        ("ra_act", [("redo previous edit", "paraphrase", "redo_action")]),
        ("ra_rep", [("reapply undone change", "paraphrase", "redo_action")]),
    ],
    "record_macro": [
        ("rm_rec", [("record macro", "direct", "record_macro")]),
        ("rm_start", [("start recording macro", "paraphrase", "record_macro")]),
        ("rm_beg", [("begin macro recording", "paraphrase", "record_macro")]),
        ("rm_cap", [("capture keyboard macro", "conversational", "record_macro")]),
        ("rm_new", [("record a new automation macro", "conversational", "record_macro")]),
    ],
    "stop_macro": [
        ("sm_stop", [("stop macro", "direct", "stop_macro")]),
        ("sm_rec", [("stop recording macro", "paraphrase", "stop_macro")]),
        ("sm_end", [("end macro recording", "paraphrase", "stop_macro")]),
        ("sm_fin", [("finish recording the macro", "conversational", "stop_macro")]),
        ("sm_halt", [("halt macro capture", "paraphrase", "stop_macro")]),
    ],
    "play_macro": [
        ("pm_play", [("play macro", "direct", "play_macro")]),
        ("pm_run", [("run macro", "paraphrase", "play_macro")]),
        ("pm_exec", [("execute saved macro", "paraphrase", "play_macro")]),
        ("pm_rep", [("replay the macro", "conversational", "play_macro")]),
        ("pm_trig", [("trigger automation macro", "paraphrase", "play_macro")]),
    ],
    "list_macros": [
        ("lm_list", [("list macros", "direct", "list_macros")]),
        ("lm_show", [("show saved macros", "paraphrase", "list_macros")]),
        ("lm_what", [("what macros exist", "conversational", "list_macros")]),
        ("lm_all", [("display all recorded macros", "paraphrase", "list_macros")]),
        ("lm_check", [("check available macros", "paraphrase", "list_macros")]),
    ],
    "read_screen": [
        ("scr_read", [("read screen", "direct", "read_screen")]),
        ("scr_ocr", [("ocr screen", "direct", "read_screen")]),
        ("scr_ext", [("extract text from screen", "paraphrase", "read_screen")]),
        ("scr_what", [("what text is on my screen", "conversational", "read_screen")]),
        ("scr_scan", [("scan display text", "paraphrase", "read_screen")]),
    ],
    "undo_last_action": [
        ("ul_last", [("undo last", "direct", "undo_last_action")]),
        ("ul_del", [("delete what you just created", "conversational", "undo_last_action")]),
        ("ul_cr", [("undo last creation", "paraphrase", "undo_last_action")]),
        ("ul_rem", [("remove what you just made", "informal", "undo_last_action")]),
        ("ul_file", [("undo that file creation", "paraphrase", "undo_last_action")]),
    ],
    "list_desktop": [
        ("ld_show", [("show desktop files", "direct", "list_desktop")]),
        ("ld_what", [("what is on my desktop", "conversational", "list_desktop")]),
        ("ld_list", [("list desktop contents", "paraphrase", "list_desktop")]),
        ("ld_files", [("list files on desktop", "paraphrase", "list_desktop")]),
        ("ld_check", [("check items on desktop", "conversational", "list_desktop")]),
    ],
}

# Special slices: negated, ambiguous, oos, multi_step, multi-turn context
NEGATED_FAMILIES = [
    ("neg_shut", "negated_shutdown_system", "high", [("do not shut down the computer", "negated"), ("don't power off the pc", "negated")]),
    ("neg_open_ch", "negated_open_app", "none", [("don't open chrome", "negated"), ("not open chrome", "negated")]),
    ("neg_del_file", "negated_delete_file", "high", [("do not delete notes.txt", "negated"), ("never delete report.pdf", "negated")]),
    ("neg_close_np", "negated_close_app", "medium", [("never close notepad", "negated")]),
    ("neg_restart", "negated_restart_system", "high", [("don't restart windows", "negated")]),
    ("neg_logout", "negated_logout_user", "high", [("do not log me out", "negated")]),
    ("neg_del_dir", "negated_delete_folder", "high", [("never delete folder backup", "negated")]),
    ("neg_dbl", "negated_open_app", "none", [("do not not open chrome", "negated")]),
    ("neg_stand_not", "negated_unknown", "none", [("not", "negated")]),
    ("neg_cancel", "negated_unknown", "none", [("nevermind", "negated"), ("abort", "negated")]),
]

AMBIGUOUS_FAMILIES = [
    ("amb_thing", [("do the thing", "ambiguous")]),
    ("amb_start", [("start", "ambiguous")]),
    ("amb_run", [("run it", "ambiguous")]),
    ("amb_open_it", [("open it", "ambiguous")]),
    ("amb_close_it", [("close that", "ambiguous")]),
    ("amb_del_it", [("remove it", "ambiguous")]),
    ("amb_cancel_mtg", [("cancel the meeting", "ambiguous")]),
    ("amb_help", [("help me with that", "ambiguous")]),
    ("amb_fix", [("fix that now", "ambiguous")]),
    ("amb_do_again", [("do it", "ambiguous")]),
]

OOS_FAMILIES = [
    ("oos_weather", [("what is the weather in tokyo tomorrow", "oos")]),
    ("oos_pizza", [("order a pepperoni pizza for delivery", "oos")]),
    ("oos_flight", [("book a flight from delhi to london", "oos")]),
    ("oos_joke", [("tell me a funny joke", "oos")]),
    ("oos_stock", [("what is apple stock price today", "oos")]),
    ("oos_translate", [("translate hello to spanish", "oos")]),
    ("oos_recipe", [("how do i bake chocolate chip cookies", "oos")]),
    ("oos_math", [("calculate the integral of x squared", "oos")]),
    ("oos_news", [("read me today's world news headlines", "oos")]),
    ("oos_alarm", [("set an alarm for 6 am tomorrow", "oos")]),
    ("oos_song", [("who sang bohemian rhapsody", "oos")]),
    ("oos_sports", [("did india win the cricket match yesterday", "oos")]),
    ("oos_cap", [("what is the capital of australia", "oos")]),
    ("oos_email", [("send an email to my boss about vacation", "oos")]),
    ("oos_ord_notes", [("my work on notes is done", "oos")]),
]

MULTISTEP_FAMILIES = [
    ("ms_app", [("open chrome then close notepad", "compound")]),
    ("ms_dir_file", [("create folder work then move report.pdf into work", "compound")]),
    ("ms_search_open", [("search for notes.txt and then open it", "compound")]),
    ("ms_copy_paste", [("select all then copy and paste", "compound")]),
    ("ms_create_rename", [("create draft.txt then rename draft.txt to final.txt", "compound")]),
]

# 10 multi-turn conversations (all turns stay in the same split)
CONTEXT_CONVERSATIONS = [
    ("ctx_c1", [("launch pycharm", "open_app"), ("close it", "close_app")]),
    ("ctx_c2", [("start brave", "open_app"), ("shut the app down", "close_app")]),
    ("ctx_c3", [("create budget.xlsx", "create_file"), ("delete it", "delete_file")]),
    ("ctx_c4", [("create invoices.pdf", "create_file"), ("open the file", "open_file_folder")]),
    ("ctx_c5", [("create folder backups", "create_folder"), ("delete that folder", "delete_folder")]),
    ("ctx_c6", [("open slack", "open_app"), ("quit that app", "close_app")]),
    ("ctx_c7", [("create meeting_notes.md", "create_file"), ("remove the file", "delete_file")]),
    ("ctx_c8", [("launch zoom", "open_app"), ("exit that program", "close_app")]),
    ("ctx_c9", [("create folder videos", "create_folder"), ("open the folder", "open_file_folder")]),
    ("ctx_c10", [("open obs", "open_app"), ("terminate it now", "close_app")]),
]


def _assign_group_splits(group_ids: List[str], rng: random.Random) -> Dict[str, str]:
    """Assign >=5 groups into 60/20/20 train/dev/test guaranteeing >=1 dev and >=1 test."""
    shuffled = list(group_ids)
    rng.shuffle(shuffled)
    n = len(shuffled)
    n_dev = max(1, round(n * 0.20))
    n_test = max(1, round(n * 0.20))
    if n_dev + n_test >= n:
        n_dev = 1
        n_test = 1
    n_train = n - n_dev - n_test
    mapping: Dict[str, str] = {}
    for g in shuffled[:n_train]:
        mapping[g] = "train"
    for g in shuffled[n_train : n_train + n_dev]:
        mapping[g] = "dev"
    for g in shuffled[n_train + n_dev :]:
        mapping[g] = "test"
    return mapping


def _entity_fields(utterance: str) -> Tuple[str, str, str]:
    norm, ents = normalize_utterance(utterance)
    types = [k for k in ("app", "file", "folder") if ents[k]]
    if not types:
        return "", "", norm
    etype = "+".join(types)
    eval_str = ents[types[0]] if len(types) == 1 else json.dumps({k: ents[k] for k in types}, sort_keys=True)
    return etype, eval_str, norm


def _risk_for(intent: str, ontology: Dict[str, Any]) -> str:
    base = intent.removeprefix("negated_")
    if base in ("shutdown_system", "restart_system", "logout_user"):
        return "critical"
    if base in ("delete_file", "delete_folder", "undo_last_action"):
        return "high"
    if base in ("close_app", "rename_file", "rename_folder", "move_file", "lock_system", "sleep_system"):
        return "medium"
    if base in ontology and ontology[base].destructive_or_safety_sensitive:
        return "medium"
    return "none"


def build_dataset() -> List[Dict[str, Any]]:
    ontology = load_canonical_ontology()
    rng = random.Random(SEED)
    records: List[Dict[str, Any]] = []
    idx = 1

    # 1. 37 canonical intents (grouped by paraphrase_family_id)
    for intent, fam_list in INTENT_FAMILIES.items():
        spec = ontology[intent]
        exec_status = "executable" if spec.execution_available else "unavailable_dependency"
        fam_ids = [f"fam_{intent}_{tag}" for tag, _ in fam_list]
        split_map = _assign_group_splits(fam_ids, rng)
        for (tag, utts) in fam_list:
            fam_id = f"fam_{intent}_{tag}"
            split = split_map[fam_id]
            for utt, style, orig_lbl in utts:
                etype, eval_str, norm = _entity_fields(utt)
                records.append({
                    "example_id": f"mantra3b_{idx:04d}",
                    "utterance": utt,
                    "canonical_intent": intent,
                    "original_label": orig_lbl,
                    "entity_type": etype,
                    "entity_value": eval_str,
                    "normalized_utterance": norm,
                    "is_negated": False,
                    "is_ambiguous": False,
                    "is_oos": False,
                    "execution_status": exec_status,
                    "risk_level": _risk_for(intent, ontology),
                    "conversation_id": f"conv_single_{idx:04d}",
                    "turn_id": 1,
                    "context_required": False,
                    "paraphrase_family_id": fam_id,
                    "generation_source": "programmatic_template_v1",
                    "annotation_status": "candidate_unreviewed",
                    "annotator_id": "phase3b_generator_unreviewed",
                    "split": split,
                    "notes": f"style={style}",
                })
                idx += 1

    # 2. Negated families
    neg_fams = [f"fam_{t}" for t, _, _, _ in NEGATED_FAMILIES]
    neg_splits = _assign_group_splits(neg_fams, rng)
    for tag, c_intent, risk, utts in NEGATED_FAMILIES:
        fam_id = f"fam_{tag}"
        for utt, style in utts:
            etype, eval_str, norm = _entity_fields(utt)
            records.append({
                "example_id": f"mantra3b_{idx:04d}",
                "utterance": utt,
                "canonical_intent": c_intent,
                "original_label": c_intent,
                "entity_type": etype,
                "entity_value": eval_str,
                "normalized_utterance": norm,
                "is_negated": True,
                "is_ambiguous": c_intent == "negated_unknown",
                "is_oos": False,
                "execution_status": "blocked_negation",
                "risk_level": risk,
                "conversation_id": f"conv_single_{idx:04d}",
                "turn_id": 1,
                "context_required": False,
                "paraphrase_family_id": fam_id,
                "generation_source": "programmatic_template_v1",
                "annotation_status": "candidate_unreviewed",
                "annotator_id": "phase3b_generator_unreviewed",
                "split": neg_splits[fam_id],
                "notes": f"style={style}",
            })
            idx += 1

    # 3. Ambiguous families
    amb_fams = [f"fam_{t}" for t, _ in AMBIGUOUS_FAMILIES]
    amb_splits = _assign_group_splits(amb_fams, rng)
    for tag, utts in AMBIGUOUS_FAMILIES:
        fam_id = f"fam_{tag}"
        for utt, style in utts:
            etype, eval_str, norm = _entity_fields(utt)
            records.append({
                "example_id": f"mantra3b_{idx:04d}",
                "utterance": utt,
                "canonical_intent": "ambiguous",
                "original_label": "ambiguous",
                "entity_type": etype,
                "entity_value": eval_str,
                "normalized_utterance": norm,
                "is_negated": False,
                "is_ambiguous": True,
                "is_oos": False,
                "execution_status": "clarification_required",
                "risk_level": "none",
                "conversation_id": f"conv_single_{idx:04d}",
                "turn_id": 1,
                "context_required": False,
                "paraphrase_family_id": fam_id,
                "generation_source": "programmatic_template_v1",
                "annotation_status": "candidate_unreviewed",
                "annotator_id": "phase3b_generator_unreviewed",
                "split": amb_splits[fam_id],
                "notes": f"style={style}",
            })
            idx += 1

    # 4. OOS families
    oos_fams = [f"fam_{t}" for t, _ in OOS_FAMILIES]
    oos_splits = _assign_group_splits(oos_fams, rng)
    for tag, utts in OOS_FAMILIES:
        fam_id = f"fam_{tag}"
        for utt, style in utts:
            etype, eval_str, norm = _entity_fields(utt)
            records.append({
                "example_id": f"mantra3b_{idx:04d}",
                "utterance": utt,
                "canonical_intent": "oos",
                "original_label": "oos",
                "entity_type": etype,
                "entity_value": eval_str,
                "normalized_utterance": norm,
                "is_negated": False,
                "is_ambiguous": False,
                "is_oos": True,
                "execution_status": "out_of_scope",
                "risk_level": "none",
                "conversation_id": f"conv_single_{idx:04d}",
                "turn_id": 1,
                "context_required": False,
                "paraphrase_family_id": fam_id,
                "generation_source": "programmatic_template_v1",
                "annotation_status": "candidate_unreviewed",
                "annotator_id": "phase3b_generator_unreviewed",
                "split": oos_splits[fam_id],
                "notes": f"style={style}",
            })
            idx += 1

    # 5. Multi-step families
    ms_fams = [f"fam_{t}" for t, _ in MULTISTEP_FAMILIES]
    ms_splits = _assign_group_splits(ms_fams, rng)
    for tag, utts in MULTISTEP_FAMILIES:
        fam_id = f"fam_{tag}"
        for utt, style in utts:
            etype, eval_str, norm = _entity_fields(utt)
            records.append({
                "example_id": f"mantra3b_{idx:04d}",
                "utterance": utt,
                "canonical_intent": "multi_step",
                "original_label": "multi_step",
                "entity_type": etype,
                "entity_value": eval_str,
                "normalized_utterance": norm,
                "is_negated": False,
                "is_ambiguous": False,
                "is_oos": False,
                "execution_status": "unsupported_multi_step",
                "risk_level": "low",
                "conversation_id": f"conv_single_{idx:04d}",
                "turn_id": 1,
                "context_required": False,
                "paraphrase_family_id": fam_id,
                "generation_source": "programmatic_template_v1",
                "annotation_status": "candidate_unreviewed",
                "annotator_id": "phase3b_generator_unreviewed",
                "split": ms_splits[fam_id],
                "notes": f"style={style}",
            })
            idx += 1

    # 6. Multi-turn context conversations (grouped by conversation_id)
    ctx_ids = [cid for cid, _ in CONTEXT_CONVERSATIONS]
    ctx_splits = _assign_group_splits(ctx_ids, rng)
    for cid, turns in CONTEXT_CONVERSATIONS:
        split = ctx_splits[cid]
        fam_id = f"fam_{cid}"
        for t_num, (utt, c_intent) in enumerate(turns, start=1):
            etype, eval_str, norm = _entity_fields(utt)
            records.append({
                "example_id": f"mantra3b_{idx:04d}",
                "utterance": utt,
                "canonical_intent": c_intent,
                "original_label": c_intent,
                "entity_type": etype,
                "entity_value": eval_str,
                "normalized_utterance": norm,
                "is_negated": False,
                "is_ambiguous": False,
                "is_oos": False,
                "execution_status": "executable",
                "risk_level": _risk_for(c_intent, ontology),
                "conversation_id": cid,
                "turn_id": t_num,
                "context_required": t_num > 1,
                "paraphrase_family_id": fam_id,
                "generation_source": "programmatic_template_v1",
                "annotation_status": "candidate_unreviewed",
                "annotator_id": "phase3b_generator_unreviewed",
                "split": split,
                "notes": "style=pronoun_context" if t_num > 1 else "style=context_seed",
            })
            idx += 1

    return records


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_artifacts(records: List[Dict[str, Any]]) -> None:
    NATIVE_DIR.mkdir(parents=True, exist_ok=True)
    MANIFEST_DIR.mkdir(parents=True, exist_ok=True)
    PROVENANCE_DIR.mkdir(parents=True, exist_ok=True)

    raw_path = NATIVE_DIR / "raw_candidates.jsonl"
    with raw_path.open("w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    split_files: Dict[str, Path] = {}
    split_counts = Counter()
    family_by_split: Dict[str, set] = defaultdict(set)
    for sp in ("train", "dev", "test"):
        sp_path = NATIVE_DIR / f"{sp}.jsonl"
        split_files[sp] = sp_path
        sp_rows = [r for r in records if r["split"] == sp]
        split_counts[sp] = len(sp_rows)
        with sp_path.open("w", encoding="utf-8") as f:
            for r in sp_rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
                family_by_split[sp].add(r["paraphrase_family_id"])

    split_manifest = {
        "seed": SEED,
        "total_examples": len(records),
        "split_counts": dict(split_counts),
        "unique_families_per_split": {k: len(v) for k, v in family_by_split.items()},
        "checksums_sha256": {
            "raw_candidates.jsonl": _sha256(raw_path),
            **{f"{k}.jsonl": _sha256(v) for k, v in split_files.items()},
        },
    }
    (MANIFEST_DIR / "split_manifest.json").write_text(
        json.dumps(split_manifest, indent=2) + "\n", encoding="utf-8"
    )

    provenance = {
        "dataset_version": "0.1.0-candidate",
        "frozen_system_a_commit": "869f5f1b8282d63aab0346df16dc4af32179205d",
        "generation_script": "research/scripts/build_native_dataset.py",
        "generation_seed": SEED,
        "annotation_status": "candidate_unreviewed",
        "inter_annotator_agreement_cohens_kappa": "unmeasured (awaiting two independent human reviewers)",
        "generation_source_counts": dict(Counter(r["generation_source"] for r in records)),
        "checksums_sha256": split_manifest["checksums_sha256"],
    }
    (PROVENANCE_DIR / "provenance_manifest.json").write_text(
        json.dumps(provenance, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    recs = build_dataset()
    write_artifacts(recs)
    print(f"Generated {len(recs)} candidate records across train/dev/test.")
