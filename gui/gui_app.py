# -*- coding: utf-8 -*-
"""gui_app.py — ManTra Obsidian Studio (Phases 1 & 2: Shell + Overview)."""

import os
import sys
import threading
import time
from datetime import datetime

# Ensure project root is on sys.path when invoked as `python gui\gui_app.py`
_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

# CRITICAL WINDOWS FIX: Pre-import input_module on the main GUI thread.
# Forces PyTorch to initialize its DLLs safely before any QThread runs.
import modules.input_module  # noqa: F401

import pyautogui
pyautogui.FAILSAFE = False

from PyQt5.QtCore import QPoint, Qt, QThread, QTimer, pyqtSignal
from PyQt5.QtGui import QFont
from PyQt5.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QScrollArea,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from gui.components import (
    AnimationManager,
    AppTheme,
    CommandBar,
    IconButton,
    SidebarNavigation,
    StatusIndicator,
    ToastNotification,
    VoiceWaveform,
    render_svg_pixmap,
)
from gui.pages import (
    AppsPage,
    AutomationPage,
    FilesPage,
    HistoryPage,
    IntelligencePage,
    OverviewPage,
    SettingsPage,
    SystemPage,
    VoicePage,
)

# ---- Safe backend imports ---------------------------------------------------
try:
    from modules.db_manager import log_command
    DB_OK = True
except Exception:
    DB_OK = False

    def log_command(*_args, **_kwargs):
        return 0


# =============================================================================
# BACKGROUND WORKERS
# =============================================================================
class VoiceThread(QThread):
    """Background Whisper voice listener preserving existing wake-word flow."""

    heard = pyqtSignal(str)
    command = pyqtSignal(str)
    status = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self._stop_event = threading.Event()

    def start_listening(self):
        self._stop_event.clear()
        if not self.isRunning():
            self.start()

    def stop_listening(self):
        self._stop_event.set()

    def run(self):
        try:
            from modules.input_module import (
                FOLLOWUP_SECONDS,
                extract_command_from_wake,
                get_voice_command,
                is_wake_word,
            )
            from modules.tts_module import speak

            self.status.emit("LISTENING")

            while not self._stop_event.is_set():
                try:
                    transcript = get_voice_command(stop_event=self._stop_event)
                    if self._stop_event.is_set():
                        break
                    if not transcript:
                        continue

                    self.heard.emit(transcript)
                    if not is_wake_word(transcript):
                        continue

                    self.status.emit("ACTIVATED")
                    cmd = extract_command_from_wake(transcript)
                    if cmd:
                        self.heard.emit(f"[CMD] {cmd}")
                        self.command.emit(cmd)
                        if not self._stop_event.is_set():
                            self.status.emit("LISTENING")
                        continue

                    speak("I am listening.")
                    if self._stop_event.is_set():
                        break
                    self.status.emit("WAITING")
                    follow_up = get_voice_command(
                        duration=FOLLOWUP_SECONDS,
                        stop_event=self._stop_event,
                    )
                    if self._stop_event.is_set():
                        break
                    if follow_up:
                        self.heard.emit(f"[CMD] {follow_up}")
                        self.command.emit(follow_up)
                    else:
                        speak("I didn't hear anything.")
                    if not self._stop_event.is_set():
                        self.status.emit("LISTENING")
                except Exception as ex:
                    if self._stop_event.is_set():
                        break
                    self.status.emit(f"ERROR: {ex}")
                    self._stop_event.wait(0.3)
        except Exception as ex:
            self.status.emit(f"FATAL: {ex}")
        finally:
            self.status.emit("OFFLINE")


class CommandWorker(QThread):
    """Executes NLP parsing, intent detection, and task execution off the UI thread."""

    completed = pyqtSignal(str, str, str, bool)  # cmd, intent, result, is_error

    def __init__(self, raw_command: str, parent=None):
        super().__init__(parent)
        self._raw_command = raw_command

    def run(self):
        start_ms = int(time.time() * 1000)
        try:
            from modules.execution_module import execute_task
            from modules.intent_module import detect_intent
            from modules.nlp_module import process_command

            parsed = process_command(self._raw_command)
            intent = detect_intent(parsed)

            if intent.startswith("negated_"):
                real_intent = intent.replace("negated_", "").replace("_", " ")
                result = f"Cancelled — NOT doing: {real_intent}"
                self._safe_log("cancelled", parsed, intent, 0, start_ms)
                self.completed.emit(self._raw_command, intent, result, False)
                return

            keywords = parsed.get("keywords", [])
            result = str(execute_task(intent, keywords, self._raw_command))
            is_err = result.startswith(("Error", "Failed", "❌", "⚠️")) or "cannot be opened" in result
            self._safe_log(
                self._raw_command,
                parsed,
                intent,
                0 if is_err else 1,
                start_ms,
            )
            self.completed.emit(self._raw_command, intent, result, is_err)
        except Exception as ex:
            self.completed.emit(self._raw_command, "error", str(ex), True)

    @staticmethod
    def _safe_log(action: str, parsed: dict, intent: str, success: int, start_ms: int) -> None:
        if not DB_OK:
            return
        try:
            entities = parsed.get("entities", {})
            entity_type = (
                "app" if entities.get("app")
                else "file" if entities.get("file")
                else "folder" if entities.get("folder")
                else "text" if (entities.get("path") or entities.get("text"))
                else None
            )
            entity_value = (
                entities.get("app")
                or entities.get("file")
                or entities.get("folder")
                or entities.get("path")
                or entities.get("text")
            )
            elapsed_ms = int(time.time() * 1000) - start_ms
            log_command(
                action=action,
                entity_type=entity_type,
                entity_value=entity_value,
                intent=intent,
                success=success,
                latency_ms=elapsed_ms,
            )
        except Exception:
            pass


class TaskWorker(QThread):
    """Executes direct quick-action backend callables off the UI thread."""

    completed = pyqtSignal(str, str, str, bool)  # label, intent_tag, result, is_error

    def __init__(self, label: str, fn, parent=None):
        super().__init__(parent)
        self._label = label
        self._fn = fn

    def run(self):
        start_ms = int(time.time() * 1000)
        try:
            res = str(self._fn())
            is_err = any(w in res for w in ("Failed", "Could not find", "❌", "⚠️", "cannot be opened"))
            if DB_OK:
                try:
                    log_command(
                        action=self._label.lower(),
                        entity_type="command",
                        entity_value=self._label,
                        intent="quick_action",
                        success=0 if is_err else 1,
                        latency_ms=int(time.time() * 1000) - start_ms,
                    )
                except Exception:
                    pass
            self.completed.emit(self._label, "quick_action", res, is_err)
        except Exception as ex:
            self.completed.emit(self._label, "quick_action", str(ex), True)


# =============================================================================
# MAIN APPLICATION SHELL
# =============================================================================
class MantraGUI(QMainWindow):
    """ManTra — Offline Desktop Intelligence (Obsidian Studio)."""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("ManTra — Offline Desktop Intelligence")
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Window)
        self.setFont(QFont("Segoe UI", 10))
        self.resize(1366, 768)
        self.setMinimumSize(1024, 680)
        self.setStyleSheet(AppTheme.global_stylesheet())

        self._drag_pos = None
        self._active_worker = None
        self.history = []

        self._voice = VoiceThread()
        self._voice.heard.connect(self._on_voice_heard)
        self._voice.command.connect(self._on_voice_command)
        self._voice.status.connect(self._on_voice_status)
        self._voice.finished.connect(self._on_voice_finished)

        self._apply_saved_preferences()
        self._build_ui()
        self._maybe_start_voice_on_launch()

    # ---- Window Dragging ----------------------------------------------------
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton and event.y() <= AppTheme.TITLEBAR_HEIGHT:
            self._drag_pos = event.globalPos() - self.frameGeometry().topLeft()

    def mouseMoveEvent(self, event):
        if event.buttons() == Qt.LeftButton and self._drag_pos is not None:
            self.move(event.globalPos() - self._drag_pos)

    def mouseReleaseEvent(self, _event):
        self._drag_pos = None

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.LeftButton and event.y() <= AppTheme.TITLEBAR_HEIGHT:
            self._toggle_maximize()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "_toast") and self._toast.isVisible():
            self._toast._reposition()

    # ---- Shell Layout -------------------------------------------------------
    def _build_ui(self):
        root = QWidget()
        root.setObjectName("ShellRoot")
        root.setStyleSheet(f"QWidget#ShellRoot {{ background-color: {AppTheme.BACKGROUND}; }}")
        self.setCentralWidget(root)

        outer = QVBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        outer.addWidget(self._build_titlebar())

        body = QWidget()
        body_row = QHBoxLayout(body)
        body_row.setContentsMargins(0, 0, 0, 0)
        body_row.setSpacing(0)

        self._sidebar = SidebarNavigation()
        self._sidebar.sectionChanged.connect(self._goto)
        body_row.addWidget(self._sidebar)

        self._stack = QStackedWidget()
        self._stack.setStyleSheet(f"background-color: {AppTheme.BACKGROUND};")

        # Index 0: Complete Overview Page
        self._overview_page = OverviewPage()
        self._overview_page.commandRequested.connect(self._execute_command)
        self._overview_page.quickActionRequested.connect(self._execute_quick_action)
        self._stack.addWidget(self._overview_page)

        # Index 1: Complete Files & Explorer Page
        self._files_page = FilesPage()
        self._stack.addWidget(self._files_page)

        # Index 2: Complete Applications & Processes Page
        self._apps_page = AppsPage()
        self._stack.addWidget(self._apps_page)

        # Index 3: Complete System & Controls Page
        self._system_page = SystemPage()
        self._stack.addWidget(self._system_page)

        # Index 4: Complete Automation Studio Page
        self._automation_page = AutomationPage()
        self._stack.addWidget(self._automation_page)

        # Index 5: Complete Intelligence & Memory Page
        self._intelligence_page = IntelligencePage()
        self._stack.addWidget(self._intelligence_page)

        # Index 6: Complete Voice Assistant Page
        self._voice_page = VoicePage()
        self._voice_page.startRequested.connect(self._start_voice_listening)
        self._voice_page.stopRequested.connect(self._stop_voice_listening)
        self._stack.addWidget(self._voice_page)

        # Index 7: Complete Command History Page
        self._history_page = HistoryPage()
        self._stack.addWidget(self._history_page)

        # Index 8: Complete Settings Page
        self._settings_page = SettingsPage()
        self._stack.addWidget(self._settings_page)

        body_row.addWidget(self._stack, 1)
        outer.addWidget(body, 1)

        self._command_bar = CommandBar()
        self._command_bar.commandSubmitted.connect(self._execute_command)
        outer.addWidget(self._command_bar)

        self._toast = ToastNotification(root)
        self._files_page.notify.connect(self._toast.show_message)
        self._apps_page.notify.connect(self._toast.show_message)
        self._system_page.notify.connect(self._toast.show_message)
        self._automation_page.notify.connect(self._toast.show_message)
        self._intelligence_page.notify.connect(self._toast.show_message)
        self._voice_page.notify.connect(self._toast.show_message)
        self._history_page.notify.connect(self._toast.show_message)
        self._settings_page.notify.connect(self._toast.show_message)

    def _build_titlebar(self) -> QFrame:
        bar = QFrame()
        bar.setFixedHeight(AppTheme.TITLEBAR_HEIGHT)
        bar.setObjectName("TopTitleBar")
        bar.setStyleSheet(f"""
            QFrame#TopTitleBar {{
                background-color: {AppTheme.SURFACE};
                border-bottom: 1px solid {AppTheme.BORDER};
            }}
        """)

        row = QHBoxLayout(bar)
        row.setContentsMargins(18, 0, 12, 0)
        row.setSpacing(10)

        logo_icon = QLabel()
        logo_icon.setPixmap(render_svg_pixmap("brand", AppTheme.ACCENT_PRIMARY, 20))
        logo_icon.setStyleSheet("background: transparent;")

        brand_title = QLabel("ManTra")
        brand_title.setStyleSheet(
            f"color: {AppTheme.TEXT_PRIMARY}; font-size: 14px; "
            f"font-weight: 600; background: transparent;"
        )

        brand_sep = QLabel("·")
        brand_sep.setStyleSheet(f"color: {AppTheme.TEXT_MUTED}; background: transparent;")

        brand_sub = QLabel("Offline Desktop Intelligence")
        brand_sub.setStyleSheet(
            f"color: {AppTheme.TEXT_SECONDARY}; font-size: 12px; background: transparent;"
        )

        row.addWidget(logo_icon)
        row.addWidget(brand_title)
        row.addWidget(brand_sep)
        row.addWidget(brand_sub)
        row.addStretch()

        self._voice_waveform = VoiceWaveform(bar_count=12)
        row.addWidget(self._voice_waveform)
        row.addSpacing(6)

        self._voice_status = StatusIndicator("Offline Mode", "offline")
        row.addWidget(self._voice_status)
        row.addSpacing(8)

        min_btn = IconButton("minimize", "Minimize", size=30, icon_size=14)
        min_btn.clicked.connect(self.showMinimized)

        self._max_btn = IconButton("maximize", "Maximize", size=30, icon_size=14)
        self._max_btn.clicked.connect(self._toggle_maximize)

        close_btn = IconButton("close", "Close", size=30, icon_size=14, danger=True)
        close_btn.clicked.connect(self.close)

        row.addWidget(min_btn)
        row.addWidget(self._max_btn)
        row.addWidget(close_btn)
        return bar

    # ---- Navigation & Window Actions ----------------------------------------
    def _goto(self, idx: int) -> None:
        if 0 <= idx < self._stack.count() and idx != self._stack.currentIndex():
            self._stack.setCurrentIndex(idx)
            page = self._stack.currentWidget()
            target = page.widget() if hasattr(page, "widget") and page.widget() is not None else page
            AnimationManager.slide_in(target, start_offset=QPoint(0, 8), duration=220, fade=True)

    def _toggle_maximize(self) -> None:
        if self.isMaximized():
            self.showNormal()
            self._max_btn.set_icon_name("maximize")
            self._max_btn.setToolTip("Maximize")
        else:
            self.showMaximized()
            self._max_btn.set_icon_name("restore")
            self._max_btn.setToolTip("Restore")

    # ---- Command, Quick Action & Voice Handlers -----------------------------
    def _set_busy(self, busy: bool) -> None:
        self._command_bar.set_busy(busy)
        self._overview_page.set_busy(busy)
        self._sidebar.set_engine_status("Processing..." if busy else "Offline Engine", "busy" if busy else "ready")
        if busy:
            self._voice_waveform.set_state("processing")
        elif not self._voice.isRunning():
            self._voice_waveform.set_state("idle")

    def _execute_command(self, cmd: str) -> None:
        if self._active_worker is not None and self._active_worker.isRunning():
            self._toast.show_message("A command is already running.", "warning")
            return

        self._set_busy(True)
        worker = CommandWorker(cmd, self)
        worker.completed.connect(self._on_worker_completed)
        worker.finished.connect(worker.deleteLater)
        self._active_worker = worker
        worker.start()

    def _execute_quick_action(self, label: str, fn) -> None:
        if self._active_worker is not None and self._active_worker.isRunning():
            self._toast.show_message("A command is already running.", "warning")
            return

        self._set_busy(True)
        worker = TaskWorker(label, fn, self)
        worker.completed.connect(self._on_worker_completed)
        worker.finished.connect(worker.deleteLater)
        self._active_worker = worker
        worker.start()

    def _on_worker_completed(self, cmd: str, intent: str, result: str, is_err: bool) -> None:
        self._set_busy(False)
        self._active_worker = None

        ts = datetime.now().strftime("%H:%M:%S")
        self.history.insert(0, {"t": ts, "cmd": cmd, "intent": intent, "r": result})
        if len(self.history) > 300:
            self.history.pop()

        self._overview_page.show_command_result(intent, result, is_err)
        self._overview_page.refresh_activity()
        if hasattr(self, "_history_page") and self._stack.currentWidget() is self._history_page:
            self._history_page.refresh_history()
        if hasattr(self, "_voice_page"):
            self._voice_page.append_transcript("RESULT", f"[{intent}] {result.splitlines()[0][:120]}")

        preview = result.splitlines()[0][:140] if result else "Done."
        self._toast.show_message(preview, "error" if is_err else "success")

        try:
            from modules.tts_module import speak
            self._voice_waveform.set_state("speaking")
            self._voice_page.set_speaking_state(True)
            if is_err:
                speak("I am not able to do that.")
            elif intent.startswith("negated_"):
                speak(result)
            else:
                speak("Done.")
            QTimer.singleShot(
                1400,
                self._restore_voice_after_tts,
            )
        except Exception:
            pass

    def _restore_voice_after_tts(self) -> None:
        if getattr(self, "_voice_stopping", False) and self._voice.isRunning():
            self._voice_waveform.set_state("processing")
            self._voice_page.set_voice_state("STOPPING", True)
            return
        self._voice_waveform.set_state("listening" if self._voice.isRunning() else "idle")
        self._voice_page.set_voice_state(
            "LISTENING" if self._voice.isRunning() else "OFFLINE",
            self._voice.isRunning(),
        )

    def _start_voice_listening(self) -> None:
        if self._voice.isRunning():
            return
        self._voice_stopping = False
        self._voice.start_listening()
        self._toast.show_message("Voice listener starting...", "info")

    def _stop_voice_listening(self) -> None:
        if not self._voice.isRunning():
            self._voice_stopping = False
            self._on_voice_status("OFFLINE")
            return
        self._voice_stopping = True
        self._voice.stop_listening()
        self._voice_status.set_status("Stopping...", "busy")
        self._overview_page.set_voice_label("Whisper small (Stopping...)")
        self._voice_waveform.set_state("processing")
        self._voice_page.set_voice_state("STOPPING", True)
        self._toast.show_message("Stopping voice listener after current audio window...", "info")

    def _on_voice_finished(self) -> None:
        self._voice_stopping = False
        self._on_voice_status("OFFLINE")

    def _on_voice_command(self, cmd: str) -> None:
        self._voice_page.append_transcript("CMD", cmd)
        self._execute_command(cmd)

    def _on_voice_heard(self, transcript: str) -> None:
        self._voice_waveform.set_level(1.0)
        if not transcript.startswith("[CMD]"):
            self._voice_page.append_transcript("HEARD", transcript)

    def _on_voice_status(self, state_text: str) -> None:
        upper = state_text.upper()
        if upper.startswith("STOPPING") or (getattr(self, "_voice_stopping", False) and self._voice.isRunning() and upper == "OFFLINE"):
            self._voice_status.set_status("Stopping...", "busy")
            self._overview_page.set_voice_label("Whisper small (Stopping...)")
            self._voice_waveform.set_state("processing")
            if hasattr(self, "_voice_page"):
                self._voice_page.set_voice_state("STOPPING", True)
            return
        if upper.startswith("LISTENING"):
            self._voice_status.set_status("Listening", "listening")
            self._overview_page.set_voice_label("Whisper small (Listening)")
            self._voice_waveform.set_state("listening")
        elif upper.startswith("ACTIVATED"):
            self._voice_status.set_status("Activated", "ready")
            self._overview_page.set_voice_label("Whisper small (Activated)")
            self._voice_waveform.set_state("processing")
        elif upper.startswith("WAITING"):
            self._voice_status.set_status("Waiting", "busy")
            self._voice_waveform.set_state("listening")
        elif upper.startswith(("ERROR", "FATAL")):
            self._voice_status.set_status("Voice Error", "error")
            self._voice_waveform.set_state("idle")
        else:
            self._voice_status.set_status("Offline Mode", "offline")
            self._overview_page.set_voice_label("Whisper small (Offline)")
            self._voice_waveform.set_state("idle")
        if hasattr(self, "_voice_page"):
            self._voice_page.set_voice_state(state_text, self._voice.isRunning())

    def _apply_saved_preferences(self) -> None:
        if not DB_OK:
            return
        try:
            from modules import tts_module
            from modules.db_manager import get_preference

            AnimationManager.set_enabled(get_preference("animations_enabled", "true") == "true")
            AnimationManager.set_reduced_motion(get_preference("reduced_motion", "false") == "true")

            if get_preference("tts_enabled", "true") == "true":
                tts_module.enable()
            else:
                tts_module.disable()
            rate = int(get_preference("tts_rate", "175") or 175)
            vol = int(get_preference("tts_volume", "95") or 95)
            tts_module.set_rate(max(80, min(300, rate)))
            tts_module.set_volume(max(0, min(100, vol)) / 100.0)
        except Exception:
            pass

    def _maybe_start_voice_on_launch(self) -> None:
        if not DB_OK:
            return
        try:
            from modules.db_manager import get_preference
            if get_preference("startup_voice_listen", "false") == "true":
                self._start_voice_listening()
        except Exception:
            pass

    def closeEvent(self, event) -> None:
        AnimationManager.stop_all()
        self._voice_stopping = True
        self._voice.stop_listening()
        deadline = time.monotonic() + 3.0
        while self._voice.isRunning() and time.monotonic() < deadline:
            QApplication.processEvents()
            self._voice.wait(40)
        if self._active_worker is not None and self._active_worker.isRunning():
            self._active_worker.wait(3000)
        self._overview_page._timer.stop()
        self._system_page._timer.stop()
        self._automation_page.cleanup()
        self._intelligence_page.cleanup()
        self._voice_page.cleanup()
        self._history_page.cleanup()
        super().closeEvent(event)


# =============================================================================
# ENTRY
# =============================================================================
if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setFont(QFont("Segoe UI", 10))

    if "--skip-intro" in sys.argv:
        win = MantraGUI()
        win.show()
    else:
        from gui.components.cinematic_landing import CinematicAwakeningWindow

        landing = CinematicAwakeningWindow()
        win_holder = {"win": None}

        def _launch_dashboard():
            w = MantraGUI()
            w.resize(landing.size())
            w.move(landing.pos())
            w.show()
            win_holder["win"] = w

        landing.entered.connect(_launch_dashboard)
        landing.show()

    sys.exit(app.exec_())
