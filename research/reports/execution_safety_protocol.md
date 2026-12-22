# Execution Safety Protocol (Track D)

> **Principle:** Ordinary benchmarking must NEVER alter user files, launch/kill user desktop apps, or trigger Windows power/session states. Simulated/mocked execution and real desktop execution are strictly separated.

## 1. Execution Modes

| Mode | Scope | Allowed Operations | Forbidden Operations |
|---|---|---|---|
| **Mode 1: Sandboxed Filesystem Execution** | File & folder intents (`create_file`, `create_folder`, `rename_file`, `rename_folder`, `delete_file`, `delete_folder`, `search_files`, `move_file`, `list_files`) | Real `os`/`shutil` operations **strictly inside** `tempfile.TemporaryDirectory()` or `research/results/raw/execution_sandbox/`. | Any path outside the sandbox root, user Desktop (`list_desktop` mocked), or `data/mantra_v2.db`. |
| **Mode 2: Mocked / Intercepted Handlers** | Destructive & external desktop intents (`shutdown_system`, `restart_system`, `logout_user`, `sleep_system`, `lock_system`, `open_app`, `close_app`, `type_text`, `copy_text`, `paste_text`, `select_all`, `undo_action`, `redo_action`, audio volume) | Intercepted via `unittest.mock.patch` to record `(handler_name, args)` and verify dispatch & negation blocking without OS side effects. | Real `os.system("shutdown ...")`, real `pyautogui` keystrokes, or killing running user processes. |
| **Mode 3: Read-Only System Telemetry** | `get_system_info`, `list_apps`, `get_active_window` | Non-mutating read-only queries (`psutil`, Win32 window title read). | Mutating system state. |
| **Mode 4: Unavailable Capabilities** | `record_macro`, `stop_macro`, `play_macro` (`pynput` missing), `read_screen` (`pytesseract`/Tesseract missing) | Explicitly logged as `UNAVAILABLE_DEPENDENCY` in Track D reports. | Fabricating macro/OCR success metrics. |

## 2. Negation & Destructive Safety Verification
- For every `negated=True` test case, the runner asserts **both**:
  1. No destructive/mocked handler is invoked (`call_count == 0`).
  2. No sandboxed file/folder is created, modified, or deleted.
- Real desktop execution (outside Mode 1–3) is **excluded** from automated benchmark runs and may only be documented as isolated manual smoke tests if explicitly approved.
