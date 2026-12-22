# ManTra — Offline Desktop Intelligence

**ManTra** is an offline, privacy-preserving Windows desktop automation system powered by semantic natural language processing, contextual memory, adaptive learning, offline speech recognition, and a custom PyQt5 **Obsidian Studio** interface.

---

## 1. Project Overview

ManTra translates natural-language typed or spoken commands into local Windows actions without relying on cloud APIs, internet connectivity, or external API keys. Developed as a ground-up neural upgrade over keyword-only desktop scripts, it combines:

- **Linguistic Understanding:** spaCy dependency parsing (`en_core_web_md`) for negation detection and keyword protection, plus entity-aware `SentenceTransformer` (`all-MiniLM-L6-v2`) cosine classification.
- **Offline Voice Control:** Local OpenAI Whisper (`small`) speech-to-text with `rapidfuzz` wake-word matching, interruptible `sounddevice` capture, and Windows SAPI5 spoken feedback.
- **Safe Deterministic Execution:** Negation safety gates, confirmation dialogs for destructive file/power/history actions, and local SQLite WAL persistence (`data/mantra_v2.db`).

---

## 2. ManTra Features — All Nine Workspaces

ManTra's Obsidian Studio GUI (`gui/gui_app.py`) provides nine dedicated workspaces:

1. **Overview** — Central Command Center, live CPU/RAM/disk/process telemetry, Intelligence & Runtime summary, 8 Quick Actions, and recent session activity.
2. **Files** — Local directory browser, indexed fuzzy file search, file/folder creation, open, rename, move, delete (with confirmation), and undo.
3. **Applications** — Windows Registry (`HKLM`/`HKCU`) application scanner, search, launch, active foreground window display, running process inspection, and termination (system-critical processes protected).
4. **System** — Live CPU/RAM/storage/battery telemetry, Windows audio volume/mute controls, system diagnostics, and confirmation-guarded power actions (`Lock`, `Sleep`, `Restart`, `Shutdown`, `Logout`).
5. **Automation** — Keyboard macro recording and playback (requires optional `pynput`), SQLite macro library (`macros`), and offline Screen OCR (requires optional `pytesseract` + Tesseract OCR).
6. **Intelligence** — Read-only 7-stage NLP Pipeline Inspector, 10-slot session `MemoryBank` with pronoun resolution, `CorrectionStore` adaptive learning management, and SQLite activity view.
7. **Voice** — JARVIS-inspired `NeuralCore` state visualizer, interruptible Whisper `small` listener (`7s` wake-word window, `4s` follow-up window), structured live activity feed, and Windows SAPI5 TTS controls.
8. **History** — Persistent SQLite `command_log` viewer with 4 summary stat cards, status/category/intent filters, Command Inspector panel, and confirmation-guarded clear.
9. **Settings** — Persisted startup, animation/reduced-motion, and SAPI5 TTS preferences with `Save Settings`, `Reset`, and `Restore Defaults`, plus read-only Automation, Privacy, and About summaries.

---

## 3. Cinematic Landing Page

Launching `gui/gui_app.py` opens `CinematicAwakeningWindow` (`gui/components/cinematic_landing.py`), a frameless 60 FPS PyQt5 `QPainter` introduction built around four visual reference stages in `logo/`:

1. **Scene 01 (0–2 s) — Black Screen & Particle Awakening:** Deep `#030506` void with drifting emerald/cyan particles.
2. **Scene 02 (2–7 s) — Neural Globe (`logo/1.jpeg`):** Rotating 3D-projected Fibonacci-sphere neural network (`56` nodes, geometric edges, depth-scaled bokeh particles).
3. **Scene 03 (7–11 s) — Globe Activation (`logo/3.jpeg`):** Accelerated particles, edge energy pulses, and central radial pulse.
4. **Scene 04 (11–15 s) — Neural Brain Reveal (`logo/2.jpeg`):** Horizontal flowing energy streams, dissolving globe, and emerging holographic side-profile brain.
5. **Scene 05 (15–19 s) — Final Brain Materialization (`logo/4.jpeg`):** Front holographic brain with cyan-emerald aura, scanlines, and sweeping scan beam.
6. **Scene 06 (19–22.5 s+) — Cinematic Ending:** Particles converge into the ManTra neural hexagon emblem, revealing `MANTRA`, `OFFLINE DESKTOP INTELLIGENCE`, HUD corner brackets, and a glowing `ENTER` button (`CinematicEnterButton` with travelling border light) that transitions smoothly into `MantraGUI`.

A **Skip Intro** button is available at any time, and `--skip-intro` bypasses the landing page from the CLI.

---

## 4. System Architecture

ManTra uses a **5-layer modular pipeline**:

1. **Presentation & Input Layer:** `gui/gui_app.py` (`MantraGUI`, `VoiceThread`, `CommandWorker`, `TaskWorker`), `main.py` (CLI loop), `mantra.py` (legacy launcher), `modules/input_module.py`.
2. **Linguistic Pre-Processing Layer:** `modules/nlp_module.py` (spaCy `en_core_web_md` dependency parse, negation detection, protected-word filtering, entity extraction).
3. **Intent & Adaptive Learning Layer:** `core/adaptive_learning.py` (`CorrectionStore`), `modules/entity_aware_intent.py` (`normalize_utterance`, `hybrid_predict`), `modules/intent_module.py` (`all-MiniLM-L6-v2` + `_keyword_fallback`).
4. **Execution & Context Memory Layer:** `modules/execution_module.py`, `core/context_memory.py` (`MemoryBank`), and domain controllers (`app_controller.py`, `file_manager.py`, `system_control.py`, `text_input_assistant.py`).
5. **Feedback & Persistence Layer:** `modules/tts_module.py` (Windows SAPI5 queue worker), `modules/response_module.py`, `modules/db_manager.py` (SQLite WAL).

### Threading & Windows DLL Safety

- **Main-Thread PyTorch Pre-Import:** `gui/gui_app.py` imports `modules.input_module` (which imports `torch`) on the main GUI thread before any `QThread` starts, preventing Windows `c10.dll` `WinError 1114`.
- **Background Workers:** GUI commands run in `CommandWorker`/`TaskWorker` (`QThread`), history loads in `_HistoryLoadWorker`, NLP inspection in `_InspectWorker`, OCR in `_OcrWorker`, and macro playback in `_MacroPlayWorker`.
- **TTS Worker (`TTS-Worker`):** Daemon thread calling `pythoncom.CoInitialize()` / `CoUninitialize()` around `SAPI.SpVoice`.
- **File Indexer (`FileIndexer`):** Daemon thread scanning user folders under `_indexing_lock`.

---

## 5. Technology Stack and Dependencies

| Layer | Technologies |
|---|---|
| **Desktop UI** | Python 3.12, PyQt5 (`QPainter`, `QPropertyAnimation`, `QThread`, `QGraphicsDropShadowEffect`) |
| **NLP & Semantics** | `spacy` (`en_core_web_md`), `sentence-transformers` (`all-MiniLM-L6-v2`), `rapidfuzz` |
| **Voice & Audio** | `openai-whisper` (`small`), `sounddevice`, `numpy`, `pywin32` (Windows SAPI5) |
| **OS Automation** | `psutil`, `pyautogui`, `win32gui`/`win32con`, `ctypes` |
| **Optional Automation** | `pynput` (keyboard macros), `pytesseract` + Tesseract OCR (Screen OCR) |
| **Storage** | SQLite 3 (WAL mode, parameterized queries) |

---

## 6. Project Directory Structure

```text
ManTra/
├── .gitignore
├── main.py                        # Headless CLI & voice daemon entrypoint
├── mantra.py                      # Legacy launcher dialog
├── README.md                      # Consolidated project & user documentation
├── requirements.txt               # Python package dependencies
├── assets/                        # WAV audio cues (activate.wav, error.wav, success.wav)
├── core/
│   ├── __init__.py
│   ├── adaptive_learning.py       # CorrectionStore (SQLite corrections)
│   └── context_memory.py          # MemoryBank (10-slot rolling deque + SQLite)
├── data/
│   └── mantra_v2.db               # Live SQLite WAL database
├── evaluation/
│   ├── benchmark.py               # Intent classification benchmark
│   └── test_utterances.csv        # Evaluation dataset
├── gui/
│   ├── __init__.py
│   ├── gui_app.py                 # Main Obsidian Studio shell & workers
│   ├── components/                # Theme, AnimationManager, NeuralCore, CinematicLanding, etc.
│   └── pages/                     # 9 workspace pages (Overview..Settings)
├── logo/                          # Visual reference images (1.jpeg..4.jpeg)
├── modules/
│   ├── __init__.py
│   ├── app_controller.py          # Registry scan, app launch/close, process list
│   ├── db_manager.py              # Single SQLite WAL manager
│   ├── entity_aware_intent.py     # Entity stripping & hybrid prediction
│   ├── execution_module.py        # Command dispatcher, macros & OCR
│   ├── file_manager.py            # Async file indexer, fuzzy search, CRUD & undo
│   ├── input_module.py            # Interruptible Whisper capture & wake-word extraction
│   ├── intent_module.py           # MiniLM intent classification & overrides
│   ├── nlp_module.py              # spaCy parsing & negation detection
│   ├── response_module.py         # Console feedback helper
│   ├── system_control.py          # Windows power, volume & system specs
│   ├── text_input_assistant.py    # Keyboard typing, templates & shortcuts
│   └── tts_module.py              # Asynchronous Windows SAPI5 speech queue
├── scripts/                       # Diagnostic & health-check scripts
└── tests/                         # System & microphone test scripts
```

---

## 7. Installation and Local Setup

> **Supported OS:** Windows 10 / Windows 11.

1. **Open PowerShell in the project root and activate `venv`:**
   ```powershell
   cd d:\Visual_Studio\BACK_END\PYTHON\ManTra
   .\venv\Scripts\Activate.ps1
   ```
2. **Install Python dependencies and spaCy model:**
   ```powershell
   pip install -r requirements.txt
   python -m spacy download en_core_web_md
   ```
3. **Ensure local AI models are cached:** `all-MiniLM-L6-v2` (HuggingFace/SentenceTransformers) and Whisper `small` load from local cache (`local_files_only=True` for MiniLM).

---

## 8. Running ManTra

- **GUI with Cinematic AI Awakening Landing Page:**
  ```powershell
  cd d:\Visual_Studio\BACK_END\PYTHON\ManTra
  .\venv\Scripts\python.exe gui\gui_app.py
  ```
- **GUI Direct to Dashboard (Skip Intro):**
  ```powershell
  .\venv\Scripts\python.exe gui\gui_app.py --skip-intro
  ```
- **CLI / Headless Voice Mode:**
  ```powershell
  .\venv\Scripts\python.exe main.py
  ```
- **Closing Safely:** Click **×** in the top-right title bar. ManTra stops active voice capture, animation timers, and background workers before exiting.

---

## 9. Detailed Workspace Guide

- **Overview:** Type natural-language commands in the Command Center, trigger 8 one-click Quick Actions (`Open Chrome`, `Open Notepad`, `List Running Apps`, `System Info`, `List Desktop Files`, `Read Screen (OCR)`, `Mute Audio`, `Lock Screen`), monitor live CPU/RAM/storage/process telemetry, and inspect recent session activity.
- **Files:** Browse directories, search the async `FILE_INDEX`, open files, create files/folders, rename, move, delete (with confirmation), and undo supported operations.
- **Applications:** Scan installed Windows apps, filter by name, launch apps, inspect the active window, view running processes, and terminate non-critical processes (with confirmation).
- **System:** View live CPU/RAM/storage/battery metrics, adjust Windows volume or mute/unmute, run diagnostics, and execute confirmation-guarded power actions (`Lock`, `Sleep`, `Restart`, `Shutdown`, `Logout`).
- **Automation:** Record/save/play/delete keyboard macros (when `pynput` is installed; validates unique macro names `[A-Za-z0-9_][A-Za-z0-9 _-]{0,63}`) and run offline Screen OCR (when Tesseract OCR is installed).
- **Intelligence:** Inspect any command across 7 NLP stages without executing it (using the input bar or 1-click example buttons), monitor/clear the 10-slot session `MemoryBank`, store/delete `CorrectionStore` overrides, and review recent SQLite `command_log` records.
- **Voice:** Start/stop Whisper wake-word listening via the `NeuralCore` console, monitor real states (`IDLE`, `LISTENING`, `PROCESSING`, `SPEAKING`, `STOPPING`, `ERROR`), review the `Live Voice Activity` table (`HEARD`, `CMD`, `RESULT`), and control SAPI5 TTS (`Enable/Disable`, `Test Speech`, `Silence Queue`, rate `80–300 WPM`, volume `0–100%`).
- **History:** Search and filter persistent SQLite `command_log` records by Status (`Success`, `Blocked`, `Cancelled`, `Failed`), Category, or Intent; inspect full record details in the Command Inspector; or clear history with confirmation.
- **Settings:** Configure startup voice listening, interface animations, reduced motion, and SAPI5 TTS defaults with `Save Settings`, `Reset` (discard unsaved edits), and `Restore Defaults`.

---

## 10. NLP and Intent Recognition Pipeline

1. **Preprocessing (`modules/nlp_module.py`):** Lowercases and normalizes whitespace (`process_command`), parses tokens with `en_core_web_md`, protects structural words (`_PROTECTED_WORDS`), and extracts entities.
2. **Negation Detection:** Checks spaCy dependency `dep_ == "neg"` and `_NEGATION_WORDS` (`not`, `no`, `never`, `don't`, `cannot`, `won't`, `without`, etc.). Negated commands return `negated_<intent>` and are blocked prior to execution.
3. **Entity Stripping & Cosine Matching (`modules/entity_aware_intent.py`, `modules/intent_module.py`):** `normalize_utterance()` replaces detected apps/files/folders with `[APP]`, `[FILE]`, and `[FOLDER]` so OOV names do not skew `all-MiniLM-L6-v2` cosine similarity (`hybrid_predict`, threshold `0.38` / `0.40`), falling back to `_keyword_fallback()` if needed.

---

## 11. Adaptive Learning and Contextual Memory

- **Contextual Memory (`core/context_memory.py`):** `MemoryBank` keeps a thread-safe 10-slot rolling `deque(maxlen=10)` of `{action, entity_type, entity_value, timestamp}` and resolves pronouns (`"it"`, `"that"`, `"the file"`, `"the app"`, `"the folder"`, `"the command"`). `file_manager.undo_last_creation()` reverses the most recent file/folder creation.
- **Adaptive Learning (`core/adaptive_learning.py`):** `CorrectionStore` persists `(utterance, wrong_intent, correct_intent, frequency, last_seen)` in SQLite `corrections`. Overrides fire only when `rapidfuzz.fuzz.partial_ratio >= 85` **and** `frequency >= 2`.

---

## 12. Voice Recognition and Text-to-Speech

- **Interruptible Capture (`modules/input_module.py`):** `_record_audio()` uses a non-blocking callback `sounddevice.InputStream` (`16 kHz`, mono, `float32`, `CHUNK=1024`) paired with `threading.Event` (`stop_event`), aborting capture cleanly when `Stop Listening` or app shutdown is triggered.
- **Capture Windows:** `RECORD_SECONDS = 7` for initial wake-word listening; `FOLLOWUP_SECONDS = 4` for follow-up commands after wake-word activation (`WAITING` state).
- **Wake-Word Extraction (`extract_command_from_wake`):** Two-pass boundary extraction—longest-first word-boundary regex across `WAKE_WORDS`, followed by `rapidfuzz.fuzz.partial_ratio_alignment` for fuzzy mishearings.
- **TTS (`modules/tts_module.py`):** Non-blocking daemon queue (`_speech_queue`) driving `SAPI.SpVoice` with `speak()`, `silence()`, `enable()`, `disable()`, `set_rate()`, and `set_volume()`.

---

## 13. Database Architecture and SQLite Tables

All persistence uses `data/mantra_v2.db` (`modules/db_manager.py`) with `PRAGMA journal_mode=WAL;`, `PRAGMA foreign_keys=ON;`, and parameterized `?` queries:

| Table | Purpose | Columns |
|---|---|---|
| `command_log` | Persistent command audit trail | `id`, `action`, `entity_type`, `entity_value`, `intent`, `success`, `latency_ms`, `timestamp` |
| `corrections` | Adaptive learning overrides | `id`, `utterance`, `wrong_intent`, `correct_intent`, `frequency`, `last_seen` |
| `app_database` | Scanned application registry | `id`, `display_name`, `exe_path` (UNIQUE), `install_location`, `source`, `last_updated` |
| `macros` | Saved macro JSON workflows | `id`, `macro_name` (UNIQUE), `steps`, `created_at`, `run_count` |
| `user_preferences` | Key-value persisted settings | `key` (PK), `value`, `updated_at` |

---

## 14. Automation and Macro System

- **Macros (`modules/execution_module.py`, `gui/pages/automation_page.py`):** `_start_macro_recording()` captures keyboard `key_press` and `key_release` events with relative timestamps via `pynput.keyboard.Listener` and stores JSON steps in SQLite `macros`. `_play_macro()` replays steps sequentially (gap capped at `2.0 s`).
- **Screen OCR:** `_read_screen()` captures the screen with `PIL.ImageGrab.grab()` and runs `pytesseract.image_to_string()` (up to 500 chars in CLI/voice; full text in Automation UI), falling back to reporting screenshot dimensions if Tesseract is absent.

---

## 15. Optional Dependencies

- **`pynput`** (`pip install pynput`) — Required for live macro keyboard recording and playback in Automation Studio. Without it, recording and playback buttons are disabled.
- **`pytesseract` + Tesseract OCR binary** (`pip install pytesseract` + Windows Tesseract installer on `PATH`) — Required for Screen OCR text extraction. Without it, Automation Studio reports `OCR Unavailable`.

---

## 16. Example Commands and Usage

- **Applications:** `open chrome`, `open notepad`, `switch to spotify`, `close notepad`, `list apps`, `active window`
- **Files & Folders:** `create file budget`, `create folder Projects`, `open budget`, `search file report`, `rename file old.txt to new.txt`, `move file report.txt to backup`, `list desktop files`, `undo last`
- **Context / Pronouns:** `create file notes` → `open it` → `delete that`
- **System:** `system info`, `volume up`, `volume down`, `mute`, `lock system`
- **Text Input:** `type good morning team`, `insert greeting`, `select all`, `copy`, `paste`, `undo`, `redo`
- **Voice Wake Words:** `hey mantra system info`, `hi mantra open notepad`, `wake up mantra`, `mantra show battery`
- **Negation Safety:** `don't delete report.txt`, `do not open chrome`

---

## 17. Safety Features and Error Handling

- **Negation Gate:** Commands containing negation (`don't`, `do not`, `never`, `stop`, `not`) are intercepted and cancelled before execution.
- **App Launch Blocklist:** `app_controller.py` blocks launching `powershell`, `regedit`, `taskmgr`, and `explorer` via generic app launch.
- **Confirmation Dialogs:** Required for deleting files/macros/corrections, clearing contextual memory or persistent history, terminating processes, and OS power actions (`Shutdown`, `Restart`, `Logout`, `Sleep`).
- **Non-Blocking Workers & Safe Shutdown:** Long-running tasks run in `QThread` workers; closing the app stops active voice capture, timers, and listeners cleanly.

---

## 18. Testing and Verification

- **Health & Evaluation:** `scripts/health_check.py`, `scripts/deep_check.py`, `evaluation/benchmark.py` (uses `evaluation/test_utterances.csv`), `tests/test_mic.py`, `tests/test_system.py`.
- **Verified Capabilities:** Landing page transition to all 9 Obsidian Studio workspaces, `16/16` wake-word extraction cases, cold/warm NLP inference, negation blocking, single-log `CommandWorker` execution, `VoiceThread` 7 s/4 s windows & interruptible stop, Settings/History SQLite persistence, and zero horizontal overflow at `1366×768`, `1600×900`, and `1920×1080`.

---

## 19. Known Limitations

- Windows-only OS automation and SAPI5 TTS (`voice_index` switching in `_tts_worker` is read-only; uses default system voice).
- Mouse recording is not hooked in `execution_module._start_macro_recording()` (keyboard capture only), and macro playback is non-interruptible once started.
- Whisper speech recognition is configured for English (`language="en"`) and cannot abort mid-inference once an audio capture window finishes.
- `pynput` and `pytesseract`/Tesseract are not installed in the default `venv`.

---

## 20. Troubleshooting

- **First command or voice listen pauses briefly:** `spaCy`, `all-MiniLM-L6-v2`, and Whisper `small` load lazily on first use; subsequent NLP commands run in ~10 ms.
- **Voice stop takes ~0.5–1.0 s on Bluetooth headsets:** PortAudio `InputStream.abort()/close()` waits briefly for Bluetooth HFP driver teardown.
- **Automation / OCR shows `Unavailable`:** Install `pynput` for keyboard macros and `pytesseract` + Tesseract OCR on `PATH` for Screen OCR.
- **No audio cues on events:** `gui/gui_app.py` does not currently play the WAV files in `assets/` (kept as optional audio assets).

---

## 21. Future Improvements

- Hook `pynput.mouse.Listener` and add interruptible macro playback.
- Support runtime SAPI5 voice selection inside `modules/tts_module.py`.
- Add multi-language Whisper configuration and custom wake-word editing in Settings.
- Expand multi-step compound command splitting before `hybrid_predict()`.
