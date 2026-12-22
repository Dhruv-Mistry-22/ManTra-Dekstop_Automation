# -*- coding: utf-8 -*-
"""Overview page — Command Center, System Health, Quick Actions, and Recent Activity."""

from datetime import datetime
import psutil

from PyQt5.QtCore import QEasingCurve, QPropertyAnimation, Qt, QTimer, pyqtSignal
from PyQt5.QtGui import QColor
from PyQt5.QtWidgets import (
    QFrame,
    QGraphicsDropShadowEffect,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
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
    PageHeader,
    PrimaryButton,
    SecondaryButton,
    StatusIndicator,
)


def _greeting_text() -> str:
    hour = datetime.now().hour
    if hour < 12:
        return "Good morning"
    if hour < 17:
        return "Good afternoon"
    return "Good evening"


def _progress_bar(color: str) -> QProgressBar:
    bar = QProgressBar()
    bar.setRange(0, 100)
    bar.setTextVisible(False)
    bar.setFixedHeight(6)
    bar.setStyleSheet(f"""
        QProgressBar {{
            background-color: {AppTheme.BACKGROUND};
            border: 1px solid {AppTheme.BORDER_SUBTLE};
            border-radius: 3px;
        }}
        QProgressBar::chunk {{
            background-color: {color};
            border-radius: 2px;
        }}
    """)
    return bar


class _FocusLineEdit(QLineEdit):
    """Command input with subtle 150ms sage focus glow."""

    def __init__(self, placeholder: str, parent=None):
        super().__init__(parent)
        self.setPlaceholderText(placeholder)
        self._glow = QGraphicsDropShadowEffect(self)
        self._glow.setOffset(0, 0)
        self._glow.setBlurRadius(0)
        c = QColor(AppTheme.ACCENT_PRIMARY)
        c.setAlpha(65)
        self._glow.setColor(c)
        self.setGraphicsEffect(self._glow)

        self._glow_anim = QPropertyAnimation(self._glow, b"blurRadius", self)
        self._glow_anim.setDuration(150)
        self._glow_anim.setEasingCurve(QEasingCurve.OutCubic)

    def focusInEvent(self, event) -> None:
        super().focusInEvent(event)
        if AnimationManager.is_enabled() and not AnimationManager.is_reduced_motion():
            self._glow_anim.stop()
            self._glow_anim.setStartValue(self._glow.blurRadius())
            self._glow_anim.setEndValue(14.0)
            self._glow_anim.start()
        else:
            self._glow.setBlurRadius(8.0)

    def focusOutEvent(self, event) -> None:
        super().focusOutEvent(event)
        if AnimationManager.is_enabled() and not AnimationManager.is_reduced_motion():
            self._glow_anim.stop()
            self._glow_anim.setStartValue(self._glow.blurRadius())
            self._glow_anim.setEndValue(0.0)
            self._glow_anim.start()
        else:
            self._glow.setBlurRadius(0.0)


class OverviewPage(QScrollArea):
    """Fully functional Overview dashboard connected to live ManTra backends."""

    commandRequested = pyqtSignal(str)
    quickActionRequested = pyqtSignal(str, object)  # label, callable

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self._entered = False

        container = QWidget()
        container.setStyleSheet("background: transparent;")
        self.setWidget(container)

        self._root = QVBoxLayout(container)
        self._root.setContentsMargins(24, 16, 24, 24)
        self._root.setSpacing(12)

        self._build_header()
        self._build_command_card()
        self._build_status_row()
        self._build_quick_actions()
        self._build_recent_activity()
        self._root.addStretch()

        self._timer = QTimer(self)
        self._timer.timeout.connect(self.refresh_telemetry)
        self._timer.start(2000)

        self.refresh_telemetry()
        self.refresh_activity()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        if not self._timer.isActive():
            self._timer.start(2000)
        if not self._entered:
            self._entered = True
            AnimationManager.stagger_entrance(
                [self._cmd_card, self._health_card, self._engine_card, self._quick_card, self._activity_card],
                step_delay=35,
                duration=250,
            )

    def hideEvent(self, event) -> None:
        super().hideEvent(event)
        self._timer.stop()

    # ---- Header -------------------------------------------------------------
    def _build_header(self) -> None:
        greeting = _greeting_text()
        self._header = PageHeader(
            f"{greeting} — Overview",
            "ManTra Offline Desktop Intelligence. Speak or type a command to automate your Windows workspace.",
        )
        self._engine_pill = StatusIndicator("Offline Ready", "ready")
        self._header.add_action(self._engine_pill)
        self._root.addWidget(self._header)

    # ---- Command Card -------------------------------------------------------
    def _build_command_card(self) -> None:
        self._cmd_card = CardFrame("Command Center")
        self._cmd_card.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Maximum)
        lay = self._cmd_card.body_layout()

        row = QHBoxLayout()
        row.setSpacing(10)
        row.setAlignment(Qt.AlignVCenter)

        self._cmd_input = _FocusLineEdit(
            "Enter a natural-language command (e.g. 'open chrome', 'create file notes', 'system info')..."
        )
        self._cmd_input.setFixedHeight(36)
        self._cmd_input.setStyleSheet(f"""
            QLineEdit {{
                background-color: {AppTheme.BACKGROUND};
                color: {AppTheme.TEXT_PRIMARY};
                border: 1px solid {AppTheme.BORDER};
                border-radius: {AppTheme.RADIUS_SM}px;
                padding: 0px 12px;
                font-family: {AppTheme.FONT_MONO};
                font-size: 12px;
            }}
            QLineEdit:focus {{
                border-color: {AppTheme.ACCENT_PRIMARY};
            }}
        """)
        self._cmd_input.returnPressed.connect(self._submit_command)

        self._run_btn = PrimaryButton("Run Command")
        self._run_btn.setFixedHeight(36)
        self._run_btn.clicked.connect(self._submit_command)

        row.addWidget(self._cmd_input, 1)
        row.addWidget(self._run_btn)
        lay.addLayout(row)

        # Fixed-height processing indicator bar (prevents layout jumps)
        self._proc_bar = QProgressBar()
        self._proc_bar.setRange(0, 100)
        self._proc_bar.setValue(0)
        self._proc_bar.setFixedHeight(2)
        self._proc_bar.setTextVisible(False)
        self._proc_bar.setStyleSheet(f"""
            QProgressBar {{
                background-color: transparent;
                border: none;
            }}
            QProgressBar::chunk {{
                background-color: {AppTheme.ACCENT_PRIMARY};
                border-radius: 1px;
            }}
        """)
        lay.addWidget(self._proc_bar)

        # Result strip
        self._result_box = QFrame()
        self._result_box.setObjectName("OverviewResultBox")
        self._result_box.setMinimumHeight(32)
        self._result_box.setStyleSheet(f"""
            QFrame#OverviewResultBox {{
                background-color: {AppTheme.BACKGROUND};
                border: 1px solid {AppTheme.BORDER_SUBTLE};
                border-radius: {AppTheme.RADIUS_SM}px;
            }}
        """)
        r_row = QHBoxLayout(self._result_box)
        r_row.setContentsMargins(10, 6, 10, 6)
        r_row.setSpacing(10)

        self._intent_badge = QLabel("idle")
        self._intent_badge.setStyleSheet(f"""
            background-color: {AppTheme.SURFACE_ELEVATED};
            color: {AppTheme.ACCENT_PRIMARY};
            border: 1px solid {AppTheme.BORDER};
            border-radius: 4px;
            padding: 2px 8px;
            font-family: {AppTheme.FONT_MONO};
            font-size: 11px;
        """)

        self._result_lbl = QLabel("Ready. Commands execute locally using spaCy + MiniLM + SQLite WAL.")
        self._result_lbl.setWordWrap(True)
        self._result_lbl.setStyleSheet(
            f"color: {AppTheme.TEXT_SECONDARY}; font-size: 12px; background: transparent;"
        )

        r_row.addWidget(self._intent_badge)
        r_row.addWidget(self._result_lbl, 1)
        lay.addWidget(self._result_box)

        self._root.addWidget(self._cmd_card)

    # ---- System Health + Engine Status --------------------------------------
    def _build_status_row(self) -> None:
        row = QHBoxLayout()
        row.setSpacing(12)

        # Left: System Health
        self._health_card = CardFrame("System Health")
        h_lay = self._health_card.body_layout()

        self._cpu_val = QLabel("0%")
        self._cpu_bar = _progress_bar(AppTheme.ACCENT_PRIMARY)
        h_lay.addLayout(self._metric_row("CPU Utilization", self._cpu_val))
        h_lay.addWidget(self._cpu_bar)

        self._ram_val = QLabel("0%")
        self._ram_bar = _progress_bar(AppTheme.ACCENT_SECONDARY)
        h_lay.addLayout(self._metric_row("Memory Usage", self._ram_val))
        h_lay.addWidget(self._ram_bar)

        self._disk_val = QLabel("0%")
        self._disk_bar = _progress_bar(AppTheme.ACCENT_PRIMARY)
        h_lay.addLayout(self._metric_row("System Drive", self._disk_val))
        h_lay.addWidget(self._disk_bar)

        self._proc_val = QLabel("0")
        h_lay.addLayout(self._metric_row("Active OS Processes", self._proc_val))

        # Right: Engine & Database Status
        self._engine_card = CardFrame("Intelligence & Runtime")
        e_lay = self._engine_card.body_layout()

        self._nlp_val = QLabel("spaCy + all-MiniLM-L6-v2")
        self._voice_val = QLabel("Whisper small (Offline)")
        self._stats_val = QLabel("0 commands")
        self._db_val = QLabel("SQLite WAL (mantra_v2.db)")

        for label_txt, val_lbl in [
            ("NLP Pipeline", self._nlp_val),
            ("Voice Engine", self._voice_val),
            ("Logged Activity", self._stats_val),
            ("Local Storage", self._db_val),
        ]:
            val_lbl.setStyleSheet(
                f"color: {AppTheme.TEXT_PRIMARY}; font-size: 12px; "
                f"font-family: {AppTheme.FONT_MONO}; background: transparent;"
            )
            e_lay.addLayout(self._metric_row(label_txt, val_lbl))

        e_lay.addStretch()

        row.addWidget(self._health_card, 1)
        row.addWidget(self._engine_card, 1)
        self._root.addLayout(row)

    @staticmethod
    def _metric_row(title: str, value_lbl: QLabel) -> QHBoxLayout:
        line = QHBoxLayout()
        line.setContentsMargins(0, 2, 0, 0)
        lbl = QLabel(title)
        lbl.setStyleSheet(f"color: {AppTheme.TEXT_SECONDARY}; font-size: 12px; background: transparent;")
        if not value_lbl.styleSheet():
            value_lbl.setStyleSheet(
                f"color: {AppTheme.TEXT_PRIMARY}; font-size: 12px; "
                f"font-weight: 600; background: transparent;"
            )
        line.addWidget(lbl)
        line.addStretch()
        line.addWidget(value_lbl)
        return line

    # ---- Quick Actions ------------------------------------------------------
    def _build_quick_actions(self) -> None:
        from modules.app_controller import list_running_apps, open_or_switch_app
        from modules.execution_module import execute_task
        from modules.file_manager import list_desktop_files
        from modules.system_control import get_system_info, lock_system, mute_volume

        self._quick_card = CardFrame("Quick Actions")
        self._quick_card.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Maximum)
        grid = QGridLayout()
        grid.setSpacing(8)

        actions = [
            ("Open Chrome",        lambda: open_or_switch_app("chrome"), False),
            ("Open Notepad",       lambda: open_or_switch_app("notepad"), False),
            ("List Running Apps",  list_running_apps, False),
            ("System Info",        get_system_info, False),
            ("List Desktop Files", list_desktop_files, False),
            ("Read Screen (OCR)",  lambda: execute_task("read_screen", [], "read screen"), False),
            ("Mute Audio",         mute_volume, False),
            ("Lock Screen",        lock_system, True),
        ]

        for idx, (label, fn, confirm) in enumerate(actions):
            btn = SecondaryButton(label)
            if confirm:
                btn.clicked.connect(lambda _=False, l=label, f=fn: self._confirm_action(l, f))
            else:
                btn.clicked.connect(lambda _=False, l=label, f=fn: self.quickActionRequested.emit(l, f))
            grid.addWidget(btn, idx // 4, idx % 4)

        self._quick_card.body_layout().addLayout(grid)
        self._root.addWidget(self._quick_card)

    def _confirm_action(self, label: str, fn) -> None:
        dlg = ConfirmationDialog(
            f"Confirm {label}",
            f"Are you sure you want to execute '{label}'?",
            confirm_text=label,
            parent=self.window(),
        )
        if dlg.exec_() == dlg.Accepted:
            self.quickActionRequested.emit(label, fn)

    # ---- Recent Command Activity --------------------------------------------
    def _build_recent_activity(self) -> None:
        self._activity_card = CardFrame("Recent Command Activity")
        lay = self._activity_card.body_layout()

        self._table = QTableWidget(0, 5)
        self._table.setHorizontalHeaderLabels(["Time", "Action", "Target", "Intent", "Status"])
        self._table.verticalHeader().setVisible(False)
        self._table.setEditTriggers(QTableWidget.NoEditTriggers)
        self._table.setSelectionBehavior(QTableWidget.SelectRows)
        self._table.setFocusPolicy(Qt.NoFocus)
        self._table.setMinimumHeight(180)
        self._table.setMaximumHeight(240)
        self._table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self._table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self._table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self._table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self._table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeToContents)
        self._table.setStyleSheet(f"""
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
            QTableWidget::item {{
                padding: 6px 10px;
            }}
            QTableWidget::item:selected {{
                background-color: {AppTheme.SURFACE_ELEVATED};
            }}
        """)

        self._empty_activity = QLabel("No commands logged yet. Run a command above to record activity.")
        self._empty_activity.setStyleSheet(
            f"color: {AppTheme.TEXT_SECONDARY}; font-size: 12px; padding: 8px 0px; background: transparent;"
        )

        lay.addWidget(self._table)
        lay.addWidget(self._empty_activity)
        self._root.addWidget(self._activity_card)

    # ---- Public Slots & Refreshers ------------------------------------------
    def _submit_command(self) -> None:
        text = self._cmd_input.text().strip()
        if not text:
            return
        self._cmd_input.clear()
        self.commandRequested.emit(text)

    def set_busy(self, busy: bool) -> None:
        self._cmd_input.setEnabled(not busy)
        self._run_btn.setEnabled(not busy)
        if busy:
            self._proc_bar.setRange(0, 0)
        else:
            self._proc_bar.setRange(0, 100)
            self._proc_bar.setValue(0)
        self._engine_pill.set_status("Processing..." if busy else "Offline Ready", "busy" if busy else "ready")

    def show_command_result(self, intent: str, result: str, is_error: bool) -> None:
        self._intent_badge.setText(intent or "unknown")
        color = AppTheme.DANGER if is_error else AppTheme.ACCENT_PRIMARY
        self._intent_badge.setStyleSheet(f"""
            background-color: {AppTheme.SURFACE_ELEVATED};
            color: {color};
            border: 1px solid {AppTheme.BORDER};
            border-radius: 4px;
            padding: 2px 8px;
            font-family: {AppTheme.FONT_MONO};
            font-size: 11px;
        """)
        summary = result.strip().replace("\n", "  |  ")[:220]
        self._result_lbl.setText(summary if summary else "Done.")
        AnimationManager.fade_in(self._result_box, duration=200, start_opacity=0.35)

    def set_voice_label(self, text: str) -> None:
        self._voice_val.setText(text)

    def refresh_telemetry(self) -> None:
        try:
            cpu = psutil.cpu_percent(interval=None)
            vm = psutil.virtual_memory()
            disk = psutil.disk_usage("C:\\" if hasattr(psutil, "disk_usage") else "/")
            procs = len(psutil.pids())

            self._cpu_val.setText(f"{cpu:.0f}%")
            AnimationManager.animate_progress(self._cpu_bar, int(cpu), duration=480)

            used_gb = vm.used / (1024 ** 3)
            total_gb = vm.total / (1024 ** 3)
            self._ram_val.setText(f"{vm.percent:.0f}% ({used_gb:.1f}/{total_gb:.1f} GB)")
            AnimationManager.animate_progress(self._ram_bar, int(vm.percent), duration=480)

            free_gb = disk.free / (1024 ** 3)
            self._disk_val.setText(f"{disk.percent:.0f}% ({free_gb:.0f} GB free)")
            AnimationManager.animate_progress(self._disk_bar, int(disk.percent), duration=480)

            self._proc_val.setText(str(procs))
        except Exception:
            pass

    def refresh_activity(self) -> None:
        try:
            from modules.db_manager import get_command_stats, get_recent_commands

            stats = get_command_stats()
            total = stats.get("total", 0)
            rate = stats.get("success_rate_pct")
            if total and rate is not None:
                self._stats_val.setText(f"{total} commands ({rate:.0f}% ok)")
            else:
                self._stats_val.setText(f"{total} commands")

            rows = get_recent_commands(8)
            self._table.setRowCount(0)
            has_rows = len(rows) > 0
            self._table.setVisible(has_rows)
            self._empty_activity.setVisible(not has_rows)

            for r in rows:
                idx = self._table.rowCount()
                self._table.insertRow(idx)
                ts = str(r.get("timestamp", ""))[-8:]
                action = str(r.get("action") or "")
                target = str(r.get("entity_value") or "—")
                intent = str(r.get("intent") or "—")
                ok = r.get("success", 1) == 1
                lat = r.get("latency_ms")
                status_str = f"OK ({lat}ms)" if (ok and lat is not None) else ("OK" if ok else "Failed")

                self._table.setItem(idx, 0, QTableWidgetItem(ts))
                self._table.setItem(idx, 1, QTableWidgetItem(action))
                self._table.setItem(idx, 2, QTableWidgetItem(target))
                self._table.setItem(idx, 3, QTableWidgetItem(intent))
                self._table.setItem(idx, 4, QTableWidgetItem(status_str))
        except Exception:
            pass
