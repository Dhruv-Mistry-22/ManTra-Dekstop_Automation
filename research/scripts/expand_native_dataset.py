"""Deterministic Phase 3B.2 expanded native benchmark builder (v0.2.0-candidate).

Preserves v0.1.0-candidate (299 records) untouched in research/datasets/native_mantra/.
Writes expanded dataset to research/datasets/native_mantra_v2/ using portable
UTF-8 with LF newlines (newline='\\n'). All generated examples remain explicitly
marked annotation_status='candidate_unreviewed'.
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
OUT_DIR = REPO_ROOT / "research" / "datasets" / "native_mantra_v2"
MANIFEST_PATH = REPO_ROOT / "research" / "datasets" / "split_manifests" / "split_manifest_v2.json"
PROVENANCE_PATH = REPO_ROOT / "research" / "datasets" / "provenance" / "provenance_manifest_v2.json"

SEED = 202602

# Entity pools (mix of KNOWN_APPS + unseen apps + realistic files/folders)
APPS_TRAIN_POOL = ["chrome", "spotify", "notepad", "discord", "vlc", "excel", "word", "pycharm", "notion", "figma"]
APPS_DEV_POOL = ["firefox", "teams", "slack", "outlook", "obsidian"]
APPS_TEST_POOL = ["vscode", "zoom", "calculator", "brave", "postman"]

FILES_POOL = [
    "report.pdf", "notes.txt", "data.csv", "summary.txt", "draft.docx",
    "archive.tar.gz", "backup.sql.gz", "project.test.config.json",
    "budget_2026.xlsx", "meeting_notes.md", "server.log",
    r'"C:\Users\Test User\Documents\quarterly_report.pdf"',
    r'"C:\Users\Test User\My Projects\design_spec.docx"',
]

FOLDERS_POOL = [
    "downloads", "documents", "projects", "backup", "archive", "work", "notes", "temp", "videos", "music"
]

# Diverse syntactic templates per intent (each tuple: (family_tag, template_str, style, orig_label))
# Templates with {app}, {file}, {file2}, {folder}, {text} are instantiated across multiple realistic entities
# WITHIN the same paraphrase family or split-grouped so each family has unique phrasing structure.
INTENT_TEMPLATE_FAMILIES: Dict[str, List[Tuple[str, str, str, str]]] = {
    "open_app": [
        ("oa_imp", "open {app}", "direct", "open_app"),
        ("oa_launch", "launch {app} now", "direct", "open_app"),
        ("oa_start", "start {app}", "direct", "open_app"),
        ("oa_polite", "could you please open {app} for me", "conversational", "open_app"),
        ("oa_want", "i want to use {app}", "conversational", "open_app"),
        ("oa_need", "i need {app} open right now", "conversational", "open_app"),
        ("oa_fire", "fire up {app}", "informal", "open_app"),
        ("oa_pull", "pull up {app}", "informal", "open_app"),
        ("oa_bring", "bring up {app} on screen", "paraphrase", "open_app"),
        ("oa_switch", "switch to {app}", "alias", "switch_app"),
        ("oa_focus", "focus on {app} window", "alias", "switch_app"),
        ("oa_run", "run {app} application", "paraphrase", "open_app"),
        ("oa_get", "get {app} running", "informal", "open_app"),
        ("oa_boot", "boot up {app} please", "conversational", "open_app"),
        ("oa_hey", "hey can you start {app}", "conversational", "open_app"),
    ],
    "close_app": [
        ("ca_imp", "close {app}", "direct", "close_app"),
        ("ca_quit", "quit {app} now", "direct", "close_app"),
        ("ca_exit", "exit {app}", "direct", "close_app"),
        ("ca_kill", "kill {app}", "informal", "close_app"),
        ("ca_shut", "shut down {app}", "paraphrase", "close_app"),
        ("ca_term", "terminate {app} process", "paraphrase", "close_app"),
        ("ca_stop", "please stop {app}", "conversational", "close_app"),
        ("ca_end", "end the {app} window", "paraphrase", "close_app"),
        ("ca_force", "force close {app}", "direct", "close_app"),
        ("ca_done", "i am done with {app} close it", "conversational", "close_app"),
        ("ca_can", "can you close {app} for me", "conversational", "close_app"),
        ("ca_wrap", "shut {app} down right now", "informal", "close_app"),
        ("ca_bye", "get rid of {app} window", "informal", "close_app"),
        ("ca_off", "turn off {app}", "paraphrase", "close_app"),
        ("ca_dismiss", "dismiss {app} application", "paraphrase", "close_app"),
    ],
    "list_apps": [
        ("la_1", "list running apps", "direct", "list_apps"),
        ("la_2", "show all open applications", "paraphrase", "list_apps"),
        ("la_3", "what apps are currently open", "conversational", "list_apps"),
        ("la_4", "display running programs", "paraphrase", "list_apps"),
        ("la_5", "which programs are running right now", "conversational", "list_apps"),
        ("la_6", "show active processes", "direct", "list_apps"),
        ("la_7", "tell me what applications are running", "conversational", "list_apps"),
        ("la_8", "list all open software", "paraphrase", "list_apps"),
        ("la_9", "check which apps are open", "conversational", "list_apps"),
        ("la_10", "give me a list of running apps", "conversational", "list_apps"),
        ("la_11", "what is currently running on my pc", "informal", "list_apps"),
        ("la_12", "see open apps", "informal", "list_apps"),
        ("la_13", "enumerate running applications", "paraphrase", "list_apps"),
        ("la_14", "what programs do i have open", "conversational", "list_apps"),
        ("la_15", "show open windows and apps", "paraphrase", "list_apps"),
    ],
    "get_active_window": [
        ("aw_1", "what is the active window", "direct", "get_active_window"),
        ("aw_2", "which app is in focus", "paraphrase", "get_active_window"),
        ("aw_3", "tell me the current window", "conversational", "get_active_window"),
        ("aw_4", "what am i using right now", "informal", "get_active_window"),
        ("aw_5", "which window is active", "paraphrase", "get_active_window"),
        ("aw_6", "what is the current active application", "paraphrase", "get_active_window"),
        ("aw_7", "show the foreground window", "direct", "get_active_window"),
        ("aw_8", "which program has focus right now", "conversational", "get_active_window"),
        ("aw_9", "name the active app on screen", "paraphrase", "get_active_window"),
        ("aw_10", "what window am i looking at", "informal", "get_active_window"),
        ("aw_11", "check current foreground app", "direct", "get_active_window"),
        ("aw_12", "identify the active window", "paraphrase", "get_active_window"),
        ("aw_13", "which application is currently focused", "conversational", "get_active_window"),
        ("aw_14", "get active window title", "direct", "get_active_window"),
        ("aw_15", "tell me what app is on top", "informal", "get_active_window"),
    ],
    "create_file": [
        ("cf_1", "create {file}", "direct", "create_file"),
        ("cf_2", "create file {file}", "direct", "create_file"),
        ("cf_3", "make a new file named {file}", "conversational", "create_file"),
        ("cf_4", "generate empty file {file}", "paraphrase", "create_file"),
        ("cf_5", "can you create {file} for me", "conversational", "create_file"),
        ("cf_6", "make file {file}", "direct", "create_file"),
        ("cf_7", "new file called {file}", "informal", "create_file"),
        ("cf_8", "touch a new file {file}", "informal", "create_file"),
        ("cf_9", "please make a document {file}", "conversational", "create_file"),
        ("cf_10", "create a blank file {file}", "paraphrase", "create_file"),
        ("cf_11", "start a new file named {file}", "paraphrase", "create_file"),
        ("cf_12", "set up file {file}", "informal", "create_file"),
        ("cf_13", "i need a new file {file}", "conversational", "create_file"),
        ("cf_14", "add file {file}", "direct", "create_file"),
        ("cf_15", "initialize {file} on disk", "paraphrase", "create_file"),
    ],
    "create_folder": [
        ("cd_1", "create folder {folder}", "direct", "create_folder"),
        ("cd_2", "make a directory named {folder}", "conversational", "create_folder"),
        ("cd_3", "new folder {folder}", "direct", "create_folder"),
        ("cd_4", "mkdir {folder}", "informal", "create_folder"),
        ("cd_5", "create a new directory called {folder}", "conversational", "create_folder"),
        ("cd_6", "please make folder {folder}", "conversational", "create_folder"),
        ("cd_7", "set up a directory {folder}", "paraphrase", "create_folder"),
        ("cd_8", "add a new folder {folder}", "paraphrase", "create_folder"),
        ("cd_9", "generate directory {folder}", "paraphrase", "create_folder"),
        ("cd_10", "i need a folder named {folder}", "conversational", "create_folder"),
        ("cd_11", "make dir {folder}", "informal", "create_folder"),
        ("cd_12", "create directory {folder}", "direct", "create_folder"),
        ("cd_13", "build a folder called {folder}", "informal", "create_folder"),
        ("cd_14", "start a new directory {folder}", "paraphrase", "create_folder"),
        ("cd_15", "open up a new folder named {folder}", "conversational", "create_folder"),
    ],
    "open_file_folder": [
        ("of_1", "open {file}", "direct", "open_file"),
        ("of_2", "view {file} please", "conversational", "open_file"),
        ("of_3", "show me {file}", "conversational", "open_file"),
        ("of_4", "open folder {folder}", "direct", "open_file_folder"),
        ("of_5", "browse to {folder} folder", "paraphrase", "open_file_folder"),
        ("of_6", "launch {file}", "paraphrase", "open_file"),
        ("of_7", "pull up {file} on screen", "informal", "open_file"),
        ("of_8", "can you open {folder} directory", "conversational", "open_file_folder"),
        ("of_9", "display contents of {file}", "paraphrase", "open_file"),
        ("of_10", "go to folder {folder}", "informal", "open_file_folder"),
        ("of_11", "open up {file}", "informal", "open_file"),
        ("of_12", "bring up {folder} folder", "paraphrase", "open_file_folder"),
        ("of_13", "i want to read {file}", "conversational", "open_file"),
        ("of_14", "navigate to {folder} directory", "paraphrase", "open_file_folder"),
        ("of_15", "access file {file}", "direct", "open_file"),
    ],
    "rename_file": [
        ("rf_1", "rename {file} to new_copy.txt", "direct", "rename_file"),
        ("rf_2", "change filename of {file}", "paraphrase", "rename_file"),
        ("rf_3", "give {file} a new name", "conversational", "rename_file"),
        ("rf_4", "rename {file}", "direct", "rename_file"),
        ("rf_5", "update the name of {file} to final.txt", "conversational", "rename_file"),
        ("rf_6", "can you rename {file}", "conversational", "rename_file"),
        ("rf_7", "retitle file {file}", "paraphrase", "rename_file"),
        ("rf_8", "call {file} something else", "informal", "rename_file"),
        ("rf_9", "modify file name for {file}", "paraphrase", "rename_file"),
        ("rf_10", "please rename {file} to v2_backup.txt", "conversational", "rename_file"),
        ("rf_11", "switch name of {file}", "informal", "rename_file"),
        ("rf_12", "set a new filename for {file}", "paraphrase", "rename_file"),
        ("rf_13", "change {file} name", "direct", "rename_file"),
        ("rf_14", "relabel file {file}", "paraphrase", "rename_file"),
        ("rf_15", "make {file} named updated.txt", "informal", "rename_file"),
    ],
    "rename_folder": [
        ("rd_1", "rename folder {folder}", "direct", "rename_folder"),
        ("rd_2", "change folder name of {folder}", "paraphrase", "rename_folder"),
        ("rd_3", "rename directory {folder}", "direct", "rename_folder"),
        ("rd_4", "give folder {folder} a new name", "conversational", "rename_folder"),
        ("rd_5", "rename {folder} folder to old_stuff", "conversational", "rename_folder"),
        ("rd_6", "update directory name {folder}", "paraphrase", "rename_folder"),
        ("rd_7", "can you rename the {folder} directory", "conversational", "rename_folder"),
        ("rd_8", "modify folder {folder} name", "paraphrase", "rename_folder"),
        ("rd_9", "relabel directory {folder}", "paraphrase", "rename_folder"),
        ("rd_10", "call folder {folder} something new", "informal", "rename_folder"),
        ("rd_11", "switch directory name of {folder}", "informal", "rename_folder"),
        ("rd_12", "set new name for folder {folder}", "paraphrase", "rename_folder"),
        ("rd_13", "please rename {folder} folder", "conversational", "rename_folder"),
        ("rd_14", "change name on directory {folder}", "paraphrase", "rename_folder"),
        ("rd_15", "rename the {folder} folder now", "direct", "rename_folder"),
    ],
    "delete_file": [
        ("df_1", "delete {file}", "direct", "delete_file"),
        ("df_2", "remove {file} please", "conversational", "delete_file"),
        ("df_3", "trash {file}", "informal", "delete_file"),
        ("df_4", "erase {file}", "paraphrase", "delete_file"),
        ("df_5", "get rid of {file}", "informal", "delete_file"),
        ("df_6", "delete file {file} permanently", "direct", "delete_file"),
        ("df_7", "can you remove {file}", "conversational", "delete_file"),
        ("df_8", "discard {file} from disk", "paraphrase", "delete_file"),
        ("df_9", "wipe out {file}", "informal", "delete_file"),
        ("df_10", "purge file {file}", "paraphrase", "delete_file"),
        ("df_11", "please delete {file} right now", "conversational", "delete_file"),
        ("df_12", "clear away {file}", "informal", "delete_file"),
        ("df_13", "unlink file {file}", "paraphrase", "delete_file"),
        ("df_14", "i want {file} deleted", "conversational", "delete_file"),
        ("df_15", "remove the file {file}", "direct", "delete_file"),
    ],
    "delete_folder": [
        ("dd_1", "delete folder {folder}", "direct", "delete_folder"),
        ("dd_2", "remove folder {folder}", "paraphrase", "delete_folder"),
        ("dd_3", "delete directory {folder}", "direct", "delete_folder"),
        ("dd_4", "erase folder {folder}", "informal", "delete_folder"),
        ("dd_5", "trash directory {folder}", "informal", "delete_folder"),
        ("dd_6", "can you delete the {folder} folder", "conversational", "delete_folder"),
        ("dd_7", "get rid of folder {folder}", "informal", "delete_folder"),
        ("dd_8", "purge directory {folder}", "paraphrase", "delete_folder"),
        ("dd_9", "please remove directory {folder}", "conversational", "delete_folder"),
        ("dd_10", "wipe folder {folder}", "informal", "delete_folder"),
        ("dd_11", "discard the {folder} directory", "paraphrase", "delete_folder"),
        ("dd_12", "i want folder {folder} deleted", "conversational", "delete_folder"),
        ("dd_13", "clear out directory {folder}", "paraphrase", "delete_folder"),
        ("dd_14", "remove the {folder} folder now", "direct", "delete_folder"),
        ("dd_15", "destroy folder {folder}", "informal", "delete_folder"),
    ],
    "search_files": [
        ("sf_1", "search for {file}", "direct", "search_files"),
        ("sf_2", "where is {file}", "conversational", "search_files"),
        ("sf_3", "find {file}", "direct", "search_files"),
        ("sf_4", "look for {file}", "paraphrase", "search_files"),
        ("sf_5", "locate {file} on my pc", "conversational", "search_files"),
        ("sf_6", "can you find {file} for me", "conversational", "search_files"),
        ("sf_7", "search files for {file}", "direct", "search_files"),
        ("sf_8", "help me locate {file}", "conversational", "search_files"),
        ("sf_9", "track down {file}", "informal", "search_files"),
        ("sf_10", "check where {file} is saved", "conversational", "search_files"),
        ("sf_11", "scan for {file}", "paraphrase", "search_files"),
        ("sf_12", "dig up {file}", "informal", "search_files"),
        ("sf_13", "look up file {file}", "paraphrase", "search_files"),
        ("sf_14", "find where {file} lives", "informal", "search_files"),
        ("sf_15", "query filesystem for {file}", "paraphrase", "search_files"),
    ],
    "move_file": [
        ("mf_1", "move {file} to {folder}", "direct", "move_file"),
        ("mf_2", "transfer {file} into {folder}", "paraphrase", "move_file"),
        ("mf_3", "relocate {file} to {folder}", "paraphrase", "move_file"),
        ("mf_4", "put {file} inside {folder}", "informal", "move_file"),
        ("mf_5", "can you move {file} into {folder}", "conversational", "move_file"),
        ("mf_6", "shift {file} over to {folder}", "informal", "move_file"),
        ("mf_7", "please transfer {file} to {folder}", "conversational", "move_file"),
        ("mf_8", "place {file} in {folder} folder", "paraphrase", "move_file"),
        ("mf_9", "send {file} to {folder}", "informal", "move_file"),
        ("mf_10", "migrate {file} into {folder}", "paraphrase", "move_file"),
        ("mf_11", "move the file {file} to {folder}", "direct", "move_file"),
        ("mf_12", "drop {file} into {folder}", "informal", "move_file"),
        ("mf_13", "i want {file} moved to {folder}", "conversational", "move_file"),
        ("mf_14", "carry {file} over to {folder}", "informal", "move_file"),
        ("mf_15", "reorganize {file} into {folder}", "paraphrase", "move_file"),
    ],
    "list_files": [
        ("lf_1", "list files in {folder}", "direct", "list_files"),
        ("lf_2", "show contents of {folder}", "paraphrase", "list_directory"),
        ("lf_3", "what files are in {folder}", "conversational", "list_directory"),
        ("lf_4", "list directory {folder}", "direct", "list_directory"),
        ("lf_5", "show files inside {folder}", "paraphrase", "list_files"),
        ("lf_6", "what is stored in {folder}", "conversational", "list_directory"),
        ("lf_7", "display directory contents of {folder}", "paraphrase", "list_directory"),
        ("lf_8", "check files in {folder}", "informal", "list_files"),
        ("lf_9", "can you list {folder} folder", "conversational", "list_files"),
        ("lf_10", "see everything inside {folder}", "informal", "list_directory"),
        ("lf_11", "enumerate files in {folder}", "paraphrase", "list_files"),
        ("lf_12", "tell me what is in {folder}", "conversational", "list_directory"),
        ("lf_13", "print directory listing for {folder}", "paraphrase", "list_directory"),
        ("lf_14", "view files in {folder}", "direct", "list_files"),
        ("lf_15", "inspect folder {folder}", "direct", "list_files"),
    ],
}

# Remaining 23 intents (each with 10-15 distinct natural phrasings so every intent has >=2 test examples & 10-15 total)
SIMPLE_INTENT_FAMILIES: Dict[str, List[str]] = {
    "shutdown_system": [
        "shutdown the computer", "power off the pc", "turn off my computer now",
        "shut down windows", "power down the system", "kill power on this machine",
        "please shut down my laptop", "turn off the pc completely", "initiate system shutdown",
        "switch off the computer", "power off windows now", "i want to shut down the pc",
        "shut the system down", "turn off this computer", "perform a full shutdown",
    ],
    "restart_system": [
        "restart the computer", "reboot windows now", "please restart my pc",
        "reboot the system", "power cycle the computer", "restart windows",
        "do a system reboot", "reboot my laptop please", "restart this machine",
        "can you restart the pc", "reset and reboot windows", "initiate a restart",
        "turn it off and back on", "reboot computer", "restart my workstation",
    ],
    "lock_system": [
        "lock the screen", "lock my computer", "lock windows now",
        "secure the workstation", "lock the pc", "please lock my screen",
        "lock this session", "put windows on the lock screen", "lock desktop now",
        "secure my laptop screen", "lock the machine", "can you lock windows",
    ],
    "logout_user": [
        "log me out", "sign out of windows", "log out of my account",
        "end current user session", "sign out now", "please log me out",
        "logout from windows", "close my user session", "sign off this account",
        "log out of the pc", "can you sign me out", "disconnect my user session",
    ],
    "sleep_system": [
        "put computer to sleep", "go to sleep mode", "suspend the system",
        "sleep windows now", "enter standby mode", "put my laptop to sleep",
        "sleep mode please", "make the pc sleep", "suspend windows",
        "put system into standby", "can you put the pc to sleep", "hibernate or sleep now",
    ],
    "increase_volume": [
        "volume up", "make it louder", "turn up the volume",
        "increase the sound", "raise audio level", "boost the volume please",
        "pump up the sound", "volume higher", "can you turn the volume up",
        "raise speaker volume", "increase pc volume", "make audio louder",
    ],
    "decrease_volume": [
        "volume down", "make it quieter", "turn down the volume",
        "lower the sound", "reduce audio level", "drop the volume please",
        "volume lower", "can you turn the volume down", "decrease speaker volume",
        "quiet down the audio", "lower pc volume", "make sound softer",
    ],
    "mute_volume": [
        "mute", "silence the audio", "mute the sound",
        "unmute volume", "turn audio off", "mute speakers please",
        "kill the sound", "silence pc volume", "toggle audio mute",
        "mute all sound", "can you mute the volume", "shut off the audio",
    ],
    "get_system_info": [
        "system info", "show cpu usage", "how much ram am i using",
        "what are my system specs", "check system hardware status", "show memory and cpu",
        "display system diagnostics", "what is my ram usage", "check pc performance",
        "show hardware specifications", "how busy is my cpu", "tell me my system info",
    ],
    "type_text": [
        "type how are you", "write good morning", "type this message for me",
        "enter the text please", "type thank you very much", "write out see you tomorrow",
        "type hello world", "input good afternoon", "write please review attached",
        "type meeting starts at ten", "enter my email signature", "dictate welcome everyone",
    ],
    "insert_predefined_text": [
        "insert greeting", "insert signature", "insert predefined text",
        "insert standard email template", "insert disclaimer snippet", "add saved greeting",
        "paste predefined signature", "insert preset text", "drop in standard signoff",
        "use greeting template", "insert canned response", "add preset disclaimer",
    ],
    "copy_text": [
        "copy", "copy the selected text", "ctrl c",
        "copy that to clipboard", "copy selection", "copy highlighted text",
        "duplicate selected text to clipboard", "please copy this", "copy current selection",
        "put selection on clipboard",
    ],
    "paste_text": [
        "paste", "paste here", "ctrl v",
        "paste from clipboard", "paste the copied text", "insert clipboard contents",
        "please paste it here", "paste text now", "drop clipboard text here",
        "paste what i copied",
    ],
    "select_all": [
        "select all", "highlight all text", "ctrl a",
        "select everything on screen", "select entire document", "highlight everything",
        "mark all text", "select all items here", "choose everything in editor",
        "highlight the whole page",
    ],
    "undo_action": [
        "undo", "undo that", "take that back",
        "undo last action", "revert my last edit", "ctrl z",
        "undo the previous change", "please undo that edit", "step back one edit",
        "reverse last typing action",
    ],
    "redo_action": [
        "redo", "redo that", "redo the last thing",
        "redo previous edit", "reapply undone change", "ctrl y",
        "redo what i just undid", "please redo that", "step forward one edit",
        "restore undone action",
    ],
    "record_macro": [
        "record macro", "start recording macro", "begin macro recording",
        "capture keyboard macro", "record a new automation macro", "start macro capture",
        "record my keystrokes", "begin recording a macro", "initiate macro recorder",
        "record automation steps",
    ],
    "stop_macro": [
        "stop macro", "stop recording macro", "end macro recording",
        "finish recording the macro", "halt macro capture", "stop capturing keystrokes",
        "end automation recording", "save and stop macro", "terminate macro recording",
        "quit recording macro",
    ],
    "play_macro": [
        "play macro", "run macro", "execute saved macro",
        "replay the macro", "trigger automation macro", "play back my macro",
        "start saved macro", "run recorded automation", "execute the macro now",
        "replay recorded keystrokes",
    ],
    "list_macros": [
        "list macros", "show saved macros", "what macros exist",
        "display all recorded macros", "check available macros", "list automation macros",
        "show me my macros", "which macros are saved", "enumerate stored macros",
        "view recorded macros",
    ],
    "read_screen": [
        "read screen", "ocr screen", "extract text from screen",
        "what text is on my screen", "scan display text", "run ocr on screen",
        "read what is shown on screen", "capture screen text", "grab text from display",
        "tell me what the screen says",
    ],
    "undo_last_action": [
        "undo last", "delete what you just created", "undo last creation",
        "remove what you just made", "undo that file creation", "delete the last file you created",
        "cancel the last creation", "remove what i just created", "delete last",
        "undo the item you just made",
    ],
    "list_desktop": [
        "show desktop files", "what is on my desktop", "list desktop contents",
        "list files on desktop", "check items on desktop", "show me my desktop folder",
        "display everything on desktop", "what files sit on desktop", "enumerate desktop items",
        "view desktop directory",
    ],
}

NEGATED_CASES = [
    ("neg_01", "negated_shutdown_system", "critical", ["do not shut down the computer", "don't power off the pc", "never turn off windows"]),
    ("neg_02", "negated_open_app", "none", ["don't open chrome", "not open chrome", "do not launch spotify"]),
    ("neg_03", "negated_delete_file", "high", ["do not delete notes.txt", "never delete report.pdf", "don't erase data.csv"]),
    ("neg_04", "negated_close_app", "medium", ["never close notepad", "don't quit vscode", "do not exit excel"]),
    ("neg_05", "negated_restart_system", "critical", ["don't restart windows", "do not reboot the computer"]),
    ("neg_06", "negated_logout_user", "critical", ["do not log me out", "never sign out of windows"]),
    ("neg_07", "negated_delete_folder", "high", ["never delete folder backup", "do not remove folder projects"]),
    ("neg_08", "negated_open_app", "none", ["do not not open chrome", "never ever launch discord"]),
    ("neg_09", "negated_unknown", "none", ["not", "nevermind", "abort", "forget it"]),
    ("neg_10", "negated_sleep_system", "medium", ["don't put computer to sleep", "do not suspend the system"]),
    ("neg_11", "negated_lock_system", "medium", ["don't lock the screen", "never lock windows"]),
    ("neg_12", "negated_create_file", "none", ["do not create temp.log", "don't make notes.txt"]),
    ("neg_13", "negated_move_file", "medium", ["don't move report.pdf to downloads", "do not transfer data.csv to archive"]),
    ("neg_14", "negated_mute_volume", "none", ["don't mute the audio", "do not silence the sound"]),
    ("neg_15", "negated_type_text", "none", ["don't type hello", "do not write that message"]),
]

AMBIGUOUS_CASES = [
    ("amb_01", "do the thing"), ("amb_02", "start"), ("amb_03", "run it"),
    ("amb_04", "open it"), ("amb_05", "close that"), ("amb_06", "remove it"),
    ("amb_07", "cancel the meeting"), ("amb_08", "help me with that"),
    ("amb_09", "fix that now"), ("amb_10", "do it"),
    ("amb_11", "handle this"), ("amb_12", "launch that thing"),
    ("amb_13", "make one"), ("amb_14", "check it"), ("amb_15", "stop"),
]

OOS_CASES = [
    ("oos_01", "what is the weather in tokyo tomorrow"),
    ("oos_02", "order a pepperoni pizza for delivery"),
    ("oos_03", "book a flight from delhi to london"),
    ("oos_04", "tell me a funny joke"),
    ("oos_05", "what is apple stock price today"),
    ("oos_06", "translate hello to spanish"),
    ("oos_07", "how do i bake chocolate chip cookies"),
    ("oos_08", "calculate the integral of x squared"),
    ("oos_09", "read me today's world news headlines"),
    ("oos_10", "set an alarm for 6 am tomorrow"),
    ("oos_11", "who sang bohemian rhapsody"),
    ("oos_12", "did india win the cricket match yesterday"),
    ("oos_13", "what is the capital of australia"),
    ("oos_14", "send an email to my boss about vacation"),
    ("oos_15", "my work on notes is done"),
    ("oos_16", "play jazz music on youtube"),
    ("oos_17", "what is the exchange rate for usd to inr"),
    ("oos_18", "summarize the plot of inception"),
    ("oos_19", "turn on the living room lights"),
    ("oos_20", "check my bank account balance"),
]

MULTISTEP_CASES = [
    ("ms_01", "open chrome then close notepad"),
    ("ms_02", "create folder work then move report.pdf into work"),
    ("ms_03", "search for notes.txt and then open it"),
    ("ms_04", "select all then copy and paste"),
    ("ms_05", "create draft.docx then rename draft.docx to final.txt"),
    ("ms_06", "open vscode and list files in projects"),
    ("ms_07", "create folder archive then delete folder temp"),
    ("ms_08", "volume up and mute"),
    ("ms_09", "open spotify then type good morning"),
    ("ms_10", "lock the screen after closing discord"),
]

CONTEXT_CONVS = [
    ("ctx2_01", [("launch pycharm", "open_app"), ("close it", "close_app")]),
    ("ctx2_02", [("start brave", "open_app"), ("shut the app down", "close_app")]),
    ("ctx2_03", [("create budget_2026.xlsx", "create_file"), ("delete it", "delete_file")]),
    ("ctx2_04", [("create server.log", "create_file"), ("open the file", "open_file_folder")]),
    ("ctx2_05", [("create folder backups", "create_folder"), ("delete that folder", "delete_folder")]),
    ("ctx2_06", [("open slack", "open_app"), ("quit that app", "close_app")]),
    ("ctx2_07", [("create meeting_notes.md", "create_file"), ("remove the file", "delete_file")]),
    ("ctx2_08", [("launch zoom", "open_app"), ("exit that program", "close_app")]),
    ("ctx2_09", [("create folder videos", "create_folder"), ("open the folder", "open_file_folder")]),
    ("ctx2_10", [("open obs", "open_app"), ("terminate it now", "close_app")]),
    ("ctx2_11", [("launch notion", "open_app"), ("close the app", "close_app")]),
    ("ctx2_12", [("open figma", "open_app"), ("quit it", "close_app")]),
    ("ctx2_13", [("create readme.md", "create_file"), ("rename that file", "rename_file")]),
    ("ctx2_14", [("create folder music", "create_folder"), ("list files in that folder", "list_files")]),
    ("ctx2_15", [("open postman", "open_app"), ("shut it down now", "close_app")]),
]


def _assign_group_splits(group_ids: List[str], rng: random.Random) -> Dict[str, str]:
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


def build_expanded_dataset() -> List[Dict[str, Any]]:
    ontology = load_canonical_ontology()
    rng = random.Random(SEED)
    records: List[Dict[str, Any]] = []
    seen_utterances = set()
    idx = 1

    def _add(rec: Dict[str, Any]) -> None:
        nonlocal idx
        key = " ".join(rec["utterance"].strip().lower().split())
        if key in seen_utterances:
            return
        seen_utterances.add(key)
        records.append(rec)
        idx += 1

    # 1. Entity-rich intents (15 families x multiple split-disjoint entities -> ~30-45 examples/intent)
    for intent, fam_defs in INTENT_TEMPLATE_FAMILIES.items():
        spec = ontology[intent]
        exec_status = "executable" if spec.execution_available else "unavailable_dependency"
        fam_ids = [f"v2fam_{intent}_{tag}" for tag, _, _, _ in fam_defs]
        split_map = _assign_group_splits(fam_ids, rng)

        for fam_idx, (tag, tmpl, style, orig_lbl) in enumerate(fam_defs):
            fam_id = f"v2fam_{intent}_{tag}"
            split = split_map[fam_id]

            # Choose entity pool partitioned by split so no (template + entity) repeats across splits
            if "{app}" in tmpl:
                pool = APPS_TRAIN_POOL if split == "train" else (APPS_DEV_POOL if split == "dev" else APPS_TEST_POOL)
                chosen = [pool[fam_idx % len(pool)], pool[(fam_idx + 1) % len(pool)], pool[(fam_idx + 2) % len(pool)]]
                utts = [tmpl.format(app=a) for a in dict.fromkeys(chosen)]
            elif "{file}" in tmpl and "{folder}" in tmpl:
                f_choices = [FILES_POOL[(fam_idx + k) % len(FILES_POOL)] for k in range(3)]
                d_choices = [FOLDERS_POOL[(fam_idx + k) % len(FOLDERS_POOL)] for k in range(3)]
                utts = [tmpl.format(file=f_choices[k], folder=d_choices[k]) for k in range(3)]
            elif "{file}" in tmpl:
                f_choices = [FILES_POOL[(fam_idx + k) % len(FILES_POOL)] for k in range(3)]
                utts = [tmpl.format(file=fv) for fv in f_choices]
            elif "{folder}" in tmpl:
                d_choices = [FOLDERS_POOL[(fam_idx + k) % len(FOLDERS_POOL)] for k in range(3)]
                utts = [tmpl.format(folder=dv) for dv in d_choices]
            else:
                utts = [tmpl]

            for utt in utts:
                etype, eval_str, norm = _entity_fields(utt)
                _add({
                    "example_id": f"mantra_v2_{idx:04d}",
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
                    "conversation_id": f"v2conv_single_{idx:04d}",
                    "turn_id": 1,
                    "context_required": False,
                    "paraphrase_family_id": fam_id,
                    "generation_source": "programmatic_template_v2",
                    "annotation_status": "candidate_unreviewed",
                    "annotator_id": "phase3b2_generator_unreviewed",
                    "split": split,
                    "notes": f"style={style}",
                })

    # 2. Non-entity / simpler intents (10-15 unique phrasings each, 1 family per phrasing)
    for intent, utt_list in SIMPLE_INTENT_FAMILIES.items():
        spec = ontology[intent]
        exec_status = "executable" if spec.execution_available else "unavailable_dependency"
        fam_ids = [f"v2fam_{intent}_{i:02d}" for i in range(len(utt_list))]
        split_map = _assign_group_splits(fam_ids, rng)
        for i, utt in enumerate(utt_list):
            fam_id = fam_ids[i]
            etype, eval_str, norm = _entity_fields(utt)
            _add({
                "example_id": f"mantra_v2_{idx:04d}",
                "utterance": utt,
                "canonical_intent": intent,
                "original_label": intent,
                "entity_type": etype,
                "entity_value": eval_str,
                "normalized_utterance": norm,
                "is_negated": False,
                "is_ambiguous": False,
                "is_oos": False,
                "execution_status": exec_status,
                "risk_level": _risk_for(intent, ontology),
                "conversation_id": f"v2conv_single_{idx:04d}",
                "turn_id": 1,
                "context_required": False,
                "paraphrase_family_id": fam_id,
                "generation_source": "programmatic_template_v2",
                "annotation_status": "candidate_unreviewed",
                "annotator_id": "phase3b2_generator_unreviewed",
                "split": split_map[fam_id],
                "notes": "style=paraphrase_expanded",
            })

    # 3. Negated cases
    neg_fams = [f"v2fam_{t}" for t, _, _, _ in NEGATED_CASES]
    neg_splits = _assign_group_splits(neg_fams, rng)
    for tag, c_intent, risk, utts in NEGATED_CASES:
        fam_id = f"v2fam_{tag}"
        for utt in utts:
            etype, eval_str, norm = _entity_fields(utt)
            _add({
                "example_id": f"mantra_v2_{idx:04d}",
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
                "conversation_id": f"v2conv_single_{idx:04d}",
                "turn_id": 1,
                "context_required": False,
                "paraphrase_family_id": fam_id,
                "generation_source": "programmatic_template_v2",
                "annotation_status": "candidate_unreviewed",
                "annotator_id": "phase3b2_generator_unreviewed",
                "split": neg_splits[fam_id],
                "notes": "style=negated",
            })

    # 4. Ambiguous
    amb_fams = [f"v2fam_{t}" for t, _ in AMBIGUOUS_CASES]
    amb_splits = _assign_group_splits(amb_fams, rng)
    for tag, utt in AMBIGUOUS_CASES:
        fam_id = f"v2fam_{tag}"
        etype, eval_str, norm = _entity_fields(utt)
        _add({
            "example_id": f"mantra_v2_{idx:04d}",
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
            "conversation_id": f"v2conv_single_{idx:04d}",
            "turn_id": 1,
            "context_required": False,
            "paraphrase_family_id": fam_id,
            "generation_source": "programmatic_template_v2",
            "annotation_status": "candidate_unreviewed",
            "annotator_id": "phase3b2_generator_unreviewed",
            "split": amb_splits[fam_id],
            "notes": "style=ambiguous",
        })

    # 5. OOS
    oos_fams = [f"v2fam_{t}" for t, _ in OOS_CASES]
    oos_splits = _assign_group_splits(oos_fams, rng)
    for tag, utt in OOS_CASES:
        fam_id = f"v2fam_{tag}"
        etype, eval_str, norm = _entity_fields(utt)
        _add({
            "example_id": f"mantra_v2_{idx:04d}",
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
            "conversation_id": f"v2conv_single_{idx:04d}",
            "turn_id": 1,
            "context_required": False,
            "paraphrase_family_id": fam_id,
            "generation_source": "programmatic_template_v2",
            "annotation_status": "candidate_unreviewed",
            "annotator_id": "phase3b2_generator_unreviewed",
            "split": oos_splits[fam_id],
            "notes": "style=oos",
        })

    # 6. Multi-step
    ms_fams = [f"v2fam_{t}" for t, _ in MULTISTEP_CASES]
    ms_splits = _assign_group_splits(ms_fams, rng)
    for tag, utt in MULTISTEP_CASES:
        fam_id = f"v2fam_{tag}"
        etype, eval_str, norm = _entity_fields(utt)
        _add({
            "example_id": f"mantra_v2_{idx:04d}",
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
            "conversation_id": f"v2conv_single_{idx:04d}",
            "turn_id": 1,
            "context_required": False,
            "paraphrase_family_id": fam_id,
            "generation_source": "programmatic_template_v2",
            "annotation_status": "candidate_unreviewed",
            "annotator_id": "phase3b2_generator_unreviewed",
            "split": ms_splits[fam_id],
            "notes": "style=compound",
        })

    # 7. Multi-turn context conversations
    ctx_ids = [c for c, _ in CONTEXT_CONVS]
    ctx_splits = _assign_group_splits(ctx_ids, rng)
    for cid, turns in CONTEXT_CONVS:
        split = ctx_splits[cid]
        fam_id = f"v2fam_{cid}"
        for t_num, (utt, c_intent) in enumerate(turns, start=1):
            etype, eval_str, norm = _entity_fields(utt)
            _add({
                "example_id": f"mantra_v2_{idx:04d}",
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
                "generation_source": "programmatic_template_v2",
                "annotation_status": "candidate_unreviewed",
                "annotator_id": "phase3b2_generator_unreviewed",
                "split": split,
                "notes": "style=pronoun_context" if t_num > 1 else "style=context_seed",
            })

    return records


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_v2_artifacts(records: List[Dict[str, Any]]) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    MANIFEST_PATH.parent.mkdir(parents=True, exist_ok=True)
    PROVENANCE_PATH.parent.mkdir(parents=True, exist_ok=True)

    raw_path = OUT_DIR / "raw_candidates.jsonl"
    with raw_path.open("w", encoding="utf-8", newline="\n") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    split_files: Dict[str, Path] = {}
    split_counts = Counter()
    family_by_split: Dict[str, set] = defaultdict(set)
    for sp in ("train", "dev", "test"):
        sp_path = OUT_DIR / f"{sp}.jsonl"
        split_files[sp] = sp_path
        sp_rows = [r for r in records if r["split"] == sp]
        split_counts[sp] = len(sp_rows)
        with sp_path.open("w", encoding="utf-8", newline="\n") as f:
            for r in sp_rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
                family_by_split[sp].add(r["paraphrase_family_id"])

    manifest = {
        "dataset_version": "0.2.0-candidate",
        "seed": SEED,
        "newline": "LF",
        "total_examples": len(records),
        "split_counts": dict(split_counts),
        "unique_families_per_split": {k: len(v) for k, v in family_by_split.items()},
        "checksums_sha256": {
            "raw_candidates.jsonl": _sha256(raw_path),
            **{f"{k}.jsonl": _sha256(v) for k, v in split_files.items()},
        },
    }
    with MANIFEST_PATH.open("w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(manifest, indent=2) + "\n")

    provenance = {
        "dataset_version": "0.2.0-candidate",
        "prior_immutable_version": "0.1.0-candidate (299 records in research/datasets/native_mantra/)",
        "frozen_system_a_commit": "869f5f1b8282d63aab0346df16dc4af32179205d",
        "generation_script": "research/scripts/expand_native_dataset.py",
        "generation_seed": SEED,
        "schema_path": "research/datasets/schemas/native_mantra_v2_schema.json",
        "annotation_status": "candidate_unreviewed",
        "inter_annotator_agreement_cohens_kappa": "unmeasured (no second human reviewer available)",
        "generation_source_counts": dict(Counter(r["generation_source"] for r in records)),
        "checksums_sha256": manifest["checksums_sha256"],
    }
    with PROVENANCE_PATH.open("w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(provenance, indent=2) + "\n")


if __name__ == "__main__":
    recs = build_expanded_dataset()
    write_v2_artifacts(recs)
    print(f"Generated {len(recs)} v0.2.0-candidate records in {OUT_DIR}.")
