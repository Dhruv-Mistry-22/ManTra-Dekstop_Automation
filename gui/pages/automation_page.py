# -*- coding: utf-8 -*-
"""Automation Studio page — integrated with execution_module macros, db_manager, and Screen OCR."""

import re
import time
from datetime import datetime

from PyQt5.QtCore import QEasingCurve, QPropertyAnimation, Qt, QThread, QTimer, pyqtSignal
from PyQt5.QtGui import QColor
from PyQt5.QtWidgets import (
    QApplication,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QProgressBar,
    QScrollArea,
    QSizePolicy,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from gui.components import (
    AnimationManager,
    AppTheme,
    CardFrame,
    ConfirmationDialog,
    EmptyState,
    PageHeader,
    PrimaryButton,
    SecondaryButton,
    StatusIndicator,
)


class _FocusLineEdit(QLineEdit):
    """Input field with subtle 150ms sage focus glow."""

    def __init__(self, placeholder: str, parent=None):
        super().__init__(parent)
        self.setPlaceholderText(placeholder)
        self._glow = QGraphicsDropShadowEffect(self)
        self._glow.setOffset(0, 0)
        self._glow.setBlurRadius(0)
        c = QColor(AppTheme.ACCENT_PRIMARY)
        c.setAlpha(60)
        self._glow.setColor(c)
        self.setGraphicsEffect(self._glow)

        self._anim = QPropertyAnimation(self._glow, b"blurRadius", self)
        self._anim.setDuration(150)
        self._anim.setEasingCurve(QEasingCurve.OutCubic)

    def focusInEvent(self, event) -> None:
        super().focusInEvent(event)
        if AnimationManager.is_enabled() and not AnimationManager.is_reduced_motion():
            self._anim.stop()
            self._anim.setStartValue(self._glow.blurRadius())
            self._anim.setEndValue(12.0)
            self._anim.start()

    def focusOutEvent(self, event) -> None:
        super().focusOutEvent(event)
        if AnimationManager.is_enabled() and not AnimationManager.is_reduced_motion():
            self._anim.stop()
            self._anim.setStartValue(self._glow.blurRadius())
            self._anim.setEndValue(0.0)
            self._anim.start()


class _MacroPlayWorker(QThread):
    """Plays a saved macro off the UI thread."""

    finished_play = pyqtSignal(str, bool)  # message, is_error

    def __init__(self, macro_name: str, parent=None):
        super().__init__(parent)
        self._macro_name = macro_name

    def run(self):
        try:
            from modules.execution_module import _play_macro
            res = str(_play_macro(self._macro_name))
            is_err = res.startswith(("❌", "⚠️", "Failed", "Error"))
            self.finished_play.emit(res, is_err)
        except Exception as ex:
            self.finished_play.emit(f"Playback failed: {ex}", True)


class _OcrWorker(QThread):
    """Captures the screen and runs local pytesseract OCR off the UI thread."""

    finished_ocr = pyqtSignal(str, str, str)  # result_text, status_tag, message

    def run(self):
        try:
            from modules.execution_module import _read_screen
            res = str(_read_screen())
            low = res.lower()
            if res.startswith("📺 Screen text:"):
                self.finished_ocr.emit(res, "completed", "OCR Completed")
            elif "install pytesseract" in low or "tesseract" in low or "not in your path" in low:
                self.finished_ocr.emit(res, "unavailable", "OCR Unavailable — install pytesseract & Tesseract OCR.")
            elif res.startswith("❌ No readable text"):
                self.finished_ocr.emit(res, "completed", "OCR Completed — no readable text on screen.")
            else:
                self.finished_ocr.emit(res, "failed", res.splitlines()[0][:120] or "Capture Failed")
        except Exception as ex:
            self.finished_ocr.emit(f"Capture Failed: {ex}", "failed", f"Capture Failed: {ex}")


class AutomationPage(QScrollArea):
    """Complete Automation Studio workspace connected to existing macro & OCR backends."""

    notify = pyqtSignal(str, str)  # message, level

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)

        self._play_worker = None
        self._ocr_worker = None
        self._rec_start_ts = None
        self._has_pynput = self._check_pynput()
        self._has_tesseract = self._check_tesseract()
        self._rec_timer = QTimer(self)
        self._rec_timer.setInterval(200)
        self._rec_timer.timeout.connect(self._update_rec_duration)

        container = QWidget()
        container.setStyleSheet("background: transparent;")
        self.setWidget(container)

        self._root = QVBoxLayout(container)
        self._root.setContentsMargins(24, 16, 24, 28)
        self._root.setSpacing(12)

        self._build_header()
        self._build_top_row()
        self._build_middle_row()
        self._build_ocr_card()
        self._build_activity_card()

        self.refresh_macros()

    def hideEvent(self, event) -> None:
        super().hideEvent(event)
        # Keep recording timer stopped when hidden; listener state remains intact until stopped
        if not self._rec_timer.isActive():
            return
        self._rec_timer.stop()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        from modules import execution_module as em
        if em._macro_recording and not self._rec_timer.isActive():
            self._rec_timer.start()

    @staticmethod
    def _check_pynput() -> bool:
        try:
            import pynput  # noqa: F401
            return True
        except ImportError:
            return False

    @staticmethod
    def _check_tesseract() -> bool:
        try:
            import pytesseract
            pytesseract.get_tesseract_version()
            return True
        except Exception:
            return False

    def cleanup(self) -> None:
        """Stop any active recording listener, timer, or workers on shutdown."""
        self._rec_timer.stop()
        try:
            from modules import execution_module as em
            if em._macro_recording:
                em._macro_recording = False
                if em._macro_listener is not None:
                    em._macro_listener.stop()
                    em._macro_listener = None
        except Exception:
            pass
        if self._play_worker is not None and self._play_worker.isRunning():
            self._play_worker.wait(2000)
        if self._ocr_worker is not None and self._ocr_worker.isRunning():
            self._ocr_worker.wait(2000)

    # ---- Header -------------------------------------------------------------
    def _build_header(self) -> None:
        header = PageHeader(
            "Automation Studio",
            "Create, manage, record, and execute local automation workflows.",
        )
        ref_btn = SecondaryButton("Refresh")
        ref_btn.clicked.connect(self.refresh_macros)
        header.add_action(ref_btn)
        self._root.addWidget(header)

    # ---- Top Row: Macro Overview + Macro Recorder ---------------------------
    def _build_top_row(self) -> None:
        row = QHBoxLayout()
        row.setSpacing(12)

        # Left: Macro Overview
        ov_card = CardFrame("Macro Overview")
        ov_card.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Maximum)
        ov_lay = ov_card.body_layout()

        rec_mode_txt = "Keyboard (pynput ready)" if self._has_pynput else "Unavailable (pip install pynput)"

        self._saved_count_lbl = QLabel("0")
        self._total_runs_lbl = QLabel("0")
        self._rec_mode_lbl = QLabel(rec_mode_txt)
        self._mouse_note_lbl = QLabel("Not hooked in backend")

        for k, v_lbl in [
            ("Saved Automations", self._saved_count_lbl),
            ("Total Playbacks", self._total_runs_lbl),
            ("Input Capture", self._rec_mode_lbl),
            ("Mouse Recording", self._mouse_note_lbl),
        ]:
            v_lbl.setStyleSheet(
                f"color: {AppTheme.TEXT_PRIMARY}; font-size: 12px; "
                f"font-family: {AppTheme.FONT_MONO}; background: transparent;"
            )
            line = QHBoxLayout()
            lbl = QLabel(k)
            lbl.setStyleSheet(f"color: {AppTheme.TEXT_SECONDARY}; font-size: 12px; background: transparent;")
            line.addWidget(lbl)
            line.addStretch()
            line.addWidget(v_lbl)
            ov_lay.addLayout(line)

        # Right: Macro Recorder
        rec_card = CardFrame("Macro Recorder")
        rec_card.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Maximum)
        rec_lay = rec_card.body_layout()

        top_r = QHBoxLayout()
        top_r.setSpacing(8)
        self._macro_name_inp = _FocusLineEdit("Macro name (e.g. quick_greet)...")
        self._macro_name_inp.setFixedHeight(36)
        self._macro_name_inp.setStyleSheet(f"""
            QLineEdit {{
                background-color: {AppTheme.BACKGROUND};
                color: {AppTheme.TEXT_PRIMARY};
                border: 1px solid {AppTheme.BORDER};
                border-radius: {AppTheme.RADIUS_SM}px;
                padding: 0px 12px;
                font-family: {AppTheme.FONT_MONO};
                font-size: 12px;
            }}
            QLineEdit:focus {{ border-color: {AppTheme.ACCENT_PRIMARY}; }}
        """)
        self._rec_status = StatusIndicator("Idle" if self._has_pynput else "Unavailable", "ready" if self._has_pynput else "offline")
        top_r.addWidget(self._macro_name_inp, 1)
        top_r.addWidget(self._rec_status)
        rec_lay.addLayout(top_r)

        btn_r = QHBoxLayout()
        btn_r.setSpacing(8)
        self._start_rec_btn = PrimaryButton("Start Recording")
        self._start_rec_btn.setFixedHeight(34)
        self._start_rec_btn.setEnabled(self._has_pynput)
        self._start_rec_btn.clicked.connect(self.start_recording)

        self._stop_rec_btn = SecondaryButton("Stop & Save", danger=True)
        self._stop_rec_btn.setFixedHeight(34)
        self._stop_rec_btn.setEnabled(False)
        self._stop_rec_btn.clicked.connect(self.stop_recording)

        self._cancel_rec_btn = SecondaryButton("Cancel")
        self._cancel_rec_btn.setFixedHeight(34)
        self._cancel_rec_btn.setEnabled(False)
        self._cancel_rec_btn.clicked.connect(self.cancel_recording)

        self._rec_dur_lbl = QLabel("Duration: 0.0s")
        self._rec_dur_lbl.setStyleSheet(
            f"color: {AppTheme.TEXT_SECONDARY}; font-size: 12px; "
            f"font-family: {AppTheme.FONT_MONO}; background: transparent;"
        )

        btn_r.addWidget(self._start_rec_btn)
        btn_r.addWidget(self._stop_rec_btn)
        btn_r.addWidget(self._cancel_rec_btn)
        btn_r.addStretch()
        btn_r.addWidget(self._rec_dur_lbl)
        rec_lay.addLayout(btn_r)

        row.addWidget(ov_card, 2, Qt.AlignTop)
        row.addWidget(rec_card, 3, Qt.AlignTop)
        self._root.addLayout(row)

    # ---- Middle Row: Saved Automations + Automation Playback ----------------
    def _build_middle_row(self) -> None:
        row = QHBoxLayout()
        row.setSpacing(12)

        # Left: Saved Automations Table
        saved_card = CardFrame("Saved Automations")
        saved_card.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Expanding)
        s_lay = saved_card.body_layout()

        act_r = QHBoxLayout()
        act_r.setSpacing(8)
        self._play_sel_btn = PrimaryButton("Play Selected")
        self._play_sel_btn.setFixedHeight(32)
        self._play_sel_btn.setEnabled(False)
        self._play_sel_btn.clicked.connect(self.play_selected_macro)

        self._del_sel_btn = SecondaryButton("Delete Selected", danger=True)
        self._del_sel_btn.setFixedHeight(32)
        self._del_sel_btn.setEnabled(False)
        self._del_sel_btn.clicked.connect(self.delete_selected_macro)

        act_r.addWidget(self._play_sel_btn)
        act_r.addWidget(self._del_sel_btn)
        act_r.addStretch()
        s_lay.addLayout(act_r)

        self._macro_table = QTableWidget(0, 4)
        self._macro_table.setHorizontalHeaderLabels(["Macro Name", "Created Date", "Replays", "Status"])
        self._macro_table.verticalHeader().setVisible(False)
        self._macro_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self._macro_table.setSelectionBehavior(QTableWidget.SelectRows)
        self._macro_table.setSelectionMode(QTableWidget.SingleSelection)
        self._macro_table.setMinimumHeight(180)
        self._macro_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self._macro_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self._macro_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self._macro_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self._macro_table.itemSelectionChanged.connect(self._on_macro_selected)
        self._macro_table.setStyleSheet(f"""
            QTableWidget {{
                background-color: {AppTheme.BACKGROUND};
                border: 1px solid {AppTheme.BORDER_SUBTLE};
                border-radius: {AppTheme.RADIUS_SM}px;
                gridline-color: {AppTheme.BORDER_SUBTLE};
                color: {AppTheme.TEXT_PRIMARY};
                font-size: 12px;
            }}
            QHeaderView::section {{
                background-color: {AppTheme.SURFACE_ELEVATED};
                color: {AppTheme.TEXT_SECONDARY};
                border: none;
                border-bottom: 1px solid {AppTheme.BORDER};
                padding: 6px 10px;
                font-size: 11px;
                font-weight: 600;
            }}
            QTableWidget::item {{ padding: 5px 10px; }}
            QTableWidget::item:selected {{
                background-color: {AppTheme.SURFACE_ELEVATED};
                color: {AppTheme.ACCENT_PRIMARY};
            }}
        """)

        self._macro_empty = EmptyState(
            "automation",
            "No saved automations",
            "Use the Macro Recorder above to record a keyboard workflow and save it to SQLite.",
        )
        self._macro_empty.setVisible(False)

        s_lay.addWidget(self._macro_table, 1)
        s_lay.addWidget(self._macro_empty, 1)

        # Right: Automation Playback
        play_card = CardFrame("Automation Playback")
        play_card.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Maximum)
        p_lay = play_card.body_layout()

        self._sel_macro_lbl = QLabel("Selected: None")
        self._sel_macro_lbl.setStyleSheet(
            f"color: {AppTheme.TEXT_PRIMARY}; font-size: 13px; "
            f"font-family: {AppTheme.FONT_MONO}; font-weight: 600; background: transparent;"
        )
        self._play_status = StatusIndicator("Idle" if self._has_pynput else "Unavailable", "ready" if self._has_pynput else "offline")

        p_top = QHBoxLayout()
        p_top.addWidget(self._sel_macro_lbl, 1)
        p_top.addWidget(self._play_status)
        p_lay.addLayout(p_top)

        self._play_bar = QProgressBar()
        self._play_bar.setRange(0, 100)
        self._play_bar.setValue(0)
        self._play_bar.setFixedHeight(2)
        self._play_bar.setTextVisible(False)
        self._play_bar.setStyleSheet(f"""
            QProgressBar {{ background-color: transparent; border: none; }}
            QProgressBar::chunk {{ background-color: {AppTheme.ACCENT_PRIMARY}; border-radius: 1px; }}
        """)
        p_lay.addWidget(self._play_bar)

        self._play_btn = PrimaryButton("Play Macro")
        self._play_btn.setFixedHeight(34)
        self._play_btn.setEnabled(False)
        self._play_btn.clicked.connect(self.play_selected_macro)
        p_lay.addWidget(self._play_btn, 0, Qt.AlignLeft)

        note = QLabel("Playback runs sequentially via pynput in a background worker (non-interruptible once started).")
        note.setWordWrap(True)
        note.setStyleSheet(f"color: {AppTheme.TEXT_SECONDARY}; font-size: 11px; background: transparent;")
        p_lay.addWidget(note)

        row.addWidget(saved_card, 3)
        row.addWidget(play_card, 2, Qt.AlignTop)
        self._root.addLayout(row, 1)

    # ---- Screen OCR Card ----------------------------------------------------
    def _build_ocr_card(self) -> None:
        ocr_card = CardFrame("Screen OCR")
        ocr_card.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Expanding)
        lay = ocr_card.body_layout()

        top = QHBoxLayout()
        top.setSpacing(8)
        self._ocr_btn = PrimaryButton("Capture Screen")
        self._ocr_btn.setFixedHeight(32)
        self._ocr_btn.clicked.connect(self.run_screen_ocr)

        self._copy_ocr_btn = SecondaryButton("Copy Text")
        self._copy_ocr_btn.setFixedHeight(32)
        self._copy_ocr_btn.setEnabled(False)
        self._copy_ocr_btn.clicked.connect(self._copy_ocr)

        self._clr_ocr_btn = SecondaryButton("Clear")
        self._clr_ocr_btn.setFixedHeight(32)
        self._clr_ocr_btn.setEnabled(False)
        self._clr_ocr_btn.clicked.connect(lambda: self._ocr_output.clear())

        self._ocr_status = StatusIndicator(
            "Ready" if self._has_tesseract else "OCR Unavailable",
            "ready" if self._has_tesseract else "busy",
        )

        top.addWidget(self._ocr_btn)
        top.addWidget(self._copy_ocr_btn)
        top.addWidget(self._clr_ocr_btn)
        top.addStretch()
        top.addWidget(self._ocr_status)
        lay.addLayout(top)

        self._ocr_bar = QProgressBar()
        self._ocr_bar.setRange(0, 100)
        self._ocr_bar.setValue(0)
        self._ocr_bar.setFixedHeight(2)
        self._ocr_bar.setTextVisible(False)
        self._ocr_bar.setStyleSheet(f"""
            QProgressBar {{ background-color: transparent; border: none; }}
            QProgressBar::chunk {{ background-color: {AppTheme.ACCENT_PRIMARY}; border-radius: 1px; }}
        """)
        lay.addWidget(self._ocr_bar)

        self._ocr_output = QPlainTextEdit()
        self._ocr_output.setReadOnly(True)
        self._ocr_output.setMinimumHeight(110)
        self._ocr_output.textChanged.connect(self._sync_ocr_buttons)
        self._ocr_output.setPlaceholderText(
            "Click 'Capture Screen' to extract visible text offline via PIL + pytesseract."
            if self._has_tesseract
            else "Tesseract OCR not found on PATH — Capture Screen will report screenshot dimensions only."
        )
        self._ocr_output.setStyleSheet(f"""
            QPlainTextEdit {{
                background-color: {AppTheme.BACKGROUND};
                color: {AppTheme.TEXT_PRIMARY};
                border: 1px solid {AppTheme.BORDER_SUBTLE};
                border-radius: {AppTheme.RADIUS_SM}px;
                padding: 8px 10px;
                font-family: {AppTheme.FONT_MONO};
                font-size: 12px;
            }}
        """)
        lay.addWidget(self._ocr_output, 1)
        self._root.addWidget(ocr_card, 1)

    # ---- Recent Automation Activity -----------------------------------------
    def _build_activity_card(self) -> None:
        act_card = CardFrame("Recent Automation Activity")
        act_card.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Maximum)
        lay = act_card.body_layout()

        self._act_label = QLabel("No automation actions run in this session yet.")
        self._act_label.setWordWrap(True)
        self._act_label.setStyleSheet(
            f"color: {AppTheme.TEXT_SECONDARY}; font-size: 12px; "
            f"font-family: {AppTheme.FONT_MONO}; background: transparent;"
        )
        lay.addWidget(self._act_label)
        self._root.addWidget(act_card)

    def _log_activity(self, text: str) -> None:
        ts = datetime.now().strftime("%H:%M:%S")
        self._act_label.setText(f"[{ts}]  {text}")

    # ---- Macro Actions ------------------------------------------------------
    def refresh_macros(self) -> None:
        try:
            from modules.db_manager import list_macros

            macros = list_macros()
            self._saved_count_lbl.setText(str(len(macros)))
            self._total_runs_lbl.setText(str(sum(int(m.get("run_count") or 0) for m in macros)))

            self._macro_table.setRowCount(0)
            has_rows = len(macros) > 0
            self._macro_table.setVisible(has_rows)
            self._macro_empty.setVisible(not has_rows)

            for m in macros:
                idx = self._macro_table.rowCount()
                self._macro_table.insertRow(idx)
                name = str(m.get("macro_name") or "")
                created = str(m.get("created_at") or "—")
                runs = str(m.get("run_count") or 0)
                item = QTableWidgetItem(name)
                item.setData(Qt.UserRole, name)
                self._macro_table.setItem(idx, 0, item)
                self._macro_table.setItem(idx, 1, QTableWidgetItem(created))
                self._macro_table.setItem(idx, 2, QTableWidgetItem(runs))
                self._macro_table.setItem(idx, 3, QTableWidgetItem("Ready"))

            if not has_rows:
                self._sel_macro_lbl.setText("Selected: None")
            self._sync_playback_controls()
        except Exception as ex:
            self.notify.emit(f"Failed to load macros: {ex}", "error")

    def _sync_playback_controls(self) -> None:
        has_sel = bool(self._selected_macro_name())
        can_play = has_sel and self._has_pynput
        self._play_sel_btn.setEnabled(can_play)
        self._play_btn.setEnabled(can_play)
        self._del_sel_btn.setEnabled(has_sel)
        if not self._has_pynput:
            self._play_status.set_status("Unavailable", "offline")
        elif self._play_worker is None and self._play_status._lbl.text() == "Unavailable":
            self._play_status.set_status("Idle", "ready")

    def _sync_ocr_buttons(self) -> None:
        has_text = bool(self._ocr_output.toPlainText().strip())
        self._copy_ocr_btn.setEnabled(has_text)
        self._clr_ocr_btn.setEnabled(has_text)

    @staticmethod
    def _validate_macro_name(name: str) -> tuple[bool, str]:
        if not name:
            return False, "Enter a macro name before saving."
        if not re.match(r"^[A-Za-z0-9_][A-Za-z0-9 _-]{0,63}$", name):
            return False, "Invalid macro name. Use 1–64 letters, numbers, spaces, '-' or '_'."
        try:
            from modules.db_manager import list_macros
            existing = {str(m.get("macro_name") or "").strip().lower() for m in list_macros()}
            if name.lower() in existing:
                return False, f"Macro '{name}' already exists. Choose a unique name."
        except Exception:
            pass
        return True, ""

    def _selected_macro_name(self) -> str:
        row = self._macro_table.currentRow()
        if row < 0:
            return ""
        item = self._macro_table.item(row, 0)
        return str(item.data(Qt.UserRole) or "") if item else ""

    def _on_macro_selected(self) -> None:
        name = self._selected_macro_name()
        self._sel_macro_lbl.setText(f"Selected: {name}" if name else "Selected: None")
        self._sync_playback_controls()

    def start_recording(self) -> None:
        from modules.execution_module import _start_macro_recording

        res = _start_macro_recording([])
        is_err = res.startswith(("❌", "⚠️"))
        if is_err:
            self.notify.emit(res, "warning" if res.startswith("⚠️") else "error")
            return

        self._rec_start_ts = time.time()
        self._rec_dur_lbl.setText("Duration: 0.0s")
        self._rec_timer.start()
        self._start_rec_btn.setEnabled(False)
        self._stop_rec_btn.setEnabled(True)
        self._cancel_rec_btn.setEnabled(True)
        self._rec_status.set_status("Recording", "busy")
        self._log_activity("Started keyboard macro recording.")
        self.notify.emit("Recording keyboard events...", "info")

    def stop_recording(self) -> None:
        name = self._macro_name_inp.text().strip()
        ok, err_msg = self._validate_macro_name(name)
        if not ok:
            self.notify.emit(err_msg, "warning")
            self._macro_name_inp.setFocus()
            return

        from modules.execution_module import _stop_macro_recording

        self._rec_timer.stop()
        res = _stop_macro_recording([name])
        is_err = res.startswith(("❌", "⚠️"))

        self._start_rec_btn.setEnabled(self._has_pynput)
        self._stop_rec_btn.setEnabled(False)
        self._cancel_rec_btn.setEnabled(False)
        self._rec_status.set_status("Error" if is_err else "Completed", "error" if is_err else "ready")
        self._rec_start_ts = None

        self._log_activity(res)
        self.notify.emit(res, "error" if is_err else "success")
        if not is_err:
            self._macro_name_inp.clear()
            self.refresh_macros()

    def cancel_recording(self) -> None:
        self._rec_timer.stop()
        try:
            from modules import execution_module as em
            em._macro_recording = False
            if em._macro_listener is not None:
                em._macro_listener.stop()
                em._macro_listener = None
            em._macro_events = []
        except Exception:
            pass
        self._rec_start_ts = None
        self._rec_dur_lbl.setText("Duration: 0.0s")
        self._start_rec_btn.setEnabled(self._has_pynput)
        self._stop_rec_btn.setEnabled(False)
        self._cancel_rec_btn.setEnabled(False)
        self._rec_status.set_status("Idle" if self._has_pynput else "Unavailable", "ready" if self._has_pynput else "offline")
        self._log_activity("Cancelled macro recording without saving.")
        self.notify.emit("Macro recording cancelled.", "info")

    def _update_rec_duration(self) -> None:
        if self._rec_start_ts is not None:
            elapsed = time.time() - self._rec_start_ts
            self._rec_dur_lbl.setText(f"Duration: {elapsed:.1f}s")

    def play_selected_macro(self) -> None:
        name = self._selected_macro_name()
        if not name:
            self.notify.emit("Select a saved macro to play.", "warning")
            return
        if self._play_worker is not None and self._play_worker.isRunning():
            self.notify.emit("A macro is already playing.", "warning")
            return

        self._play_btn.setEnabled(False)
        self._play_sel_btn.setEnabled(False)
        self._play_bar.setRange(0, 0)
        self._play_status.set_status("Playing", "busy")

        worker = _MacroPlayWorker(name, self)

        def _done(msg: str, is_err: bool):
            self._play_worker = None
            self._play_bar.setRange(0, 100)
            self._play_bar.setValue(0)
            self._play_status.set_status("Error" if is_err else "Completed", "error" if is_err else "ready")
            self._log_activity(msg)
            self.notify.emit(msg, "error" if is_err else "success")
            self.refresh_macros()
            self._sync_playback_controls()

        worker.finished_play.connect(_done)
        worker.finished.connect(worker.deleteLater)
        self._play_worker = worker
        worker.start()

    def delete_selected_macro(self) -> None:
        name = self._selected_macro_name()
        if not name:
            self.notify.emit("Select a saved macro to delete.", "warning")
            return
        dlg = ConfirmationDialog(
            "Confirm Macro Deletion",
            f"Delete saved macro '{name}' from SQLite?",
            confirm_text="Delete",
            danger=True,
            parent=self.window(),
        )
        if dlg.exec_() != dlg.Accepted:
            return

        from modules.db_manager import delete_macro
        ok = delete_macro(name)
        if ok:
            self._log_activity(f"Deleted macro '{name}'.")
            self.notify.emit(f"Macro '{name}' deleted.", "success")
            self.refresh_macros()
        else:
            self.notify.emit(f"Macro '{name}' not found.", "error")

    # ---- Screen OCR Actions -------------------------------------------------
    def run_screen_ocr(self) -> None:
        if self._ocr_worker is not None and self._ocr_worker.isRunning():
            return
        self._ocr_btn.setEnabled(False)
        self._ocr_bar.setRange(0, 0)
        self._ocr_status.set_status("Capturing...", "busy")

        worker = _OcrWorker(self)

        def _done(res: str, status_tag: str, msg: str):
            self._ocr_worker = None
            self._ocr_btn.setEnabled(True)
            self._ocr_bar.setRange(0, 100)
            self._ocr_bar.setValue(0)
            self._ocr_output.setPlainText(res)
            if status_tag == "completed":
                self._ocr_status.set_status("OCR Completed", "ready")
                toast_level = "success"
            elif status_tag == "unavailable":
                self._ocr_status.set_status("OCR Unavailable", "busy")
                toast_level = "warning"
            else:
                self._ocr_status.set_status("Capture Failed", "error")
                toast_level = "error"
            self._log_activity(msg)
            self.notify.emit(msg, toast_level)

        worker.finished_ocr.connect(_done)
        worker.finished.connect(worker.deleteLater)
        self._ocr_worker = worker
        worker.start()

    def _copy_ocr(self) -> None:
        text = self._ocr_output.toPlainText().strip()
        if not text:
            self.notify.emit("No OCR text to copy.", "warning")
            return
        QApplication.clipboard().setText(text)
        self.notify.emit("OCR text copied to clipboard.", "success")
