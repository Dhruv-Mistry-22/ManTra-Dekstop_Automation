# -*- coding: utf-8 -*-
"""System & Controls page — integrated with modules/system_control.py."""

from datetime import datetime
import psutil

from PyQt5.QtCore import Qt, QThread, QTimer, pyqtSignal
from PyQt5.QtWidgets import (
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QProgressBar,
    QScrollArea,
    QSizePolicy,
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


class _SystemOpWorker(QThread):
    """Runs a system control callable off the UI thread."""

    finished_op = pyqtSignal(str, bool)  # message, is_error

    def __init__(self, fn, parent=None):
        super().__init__(parent)
        self._fn = fn

    def run(self):
        try:
            res = str(self._fn())
            is_err = any(tok in res for tok in ("Failed", "Error", "❌", "Permission"))
            self.finished_op.emit(res, is_err)
        except Exception as ex:
            self.finished_op.emit(f"System action failed: {ex}", True)


class _DiagnosticsWorker(QThread):
    """Collects non-blocking system & ManTra runtime diagnostics."""

    completed = pyqtSignal(str, bool)  # report_text, is_error

    def run(self):
        try:
            from modules.app_controller import APP_PATHS
            from modules.db_manager import get_command_stats
            from modules.file_manager import FILE_INDEX, _index_ready
            from modules.system_control import get_system_info

            sys_info = get_system_info()
            stats = get_command_stats()
            vm = psutil.virtual_memory()
            disk = psutil.disk_usage("C:\\" if hasattr(psutil, "disk_usage") else "/")
            bat = psutil.sensors_battery() if hasattr(psutil, "sensors_battery") else None
            net = psutil.net_io_counters()

            lines = [
                f"Timestamp       : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
                *[f"Host            : {ln}" for ln in sys_info.splitlines()],
                f"CPU Cores       : {psutil.cpu_count(logical=True)} logical / {psutil.cpu_count(logical=False)} physical",
                f"Memory          : {vm.percent:.1f}% ({vm.used / (1024**3):.2f} / {vm.total / (1024**3):.2f} GB)",
                f"System Drive    : {disk.percent:.1f}% ({disk.free / (1024**3):.1f} GB free)",
                f"Battery         : {f'{bat.percent:.0f}% (Plugged In)' if (bat and bat.power_plugged) else (f'{bat.percent:.0f}% (On Battery)' if bat else 'Not available')}",
                f"Network I/O     : Sent {net.bytes_sent / (1024**2):.1f} MB | Recv {net.bytes_recv / (1024**2):.1f} MB",
                f"SQLite WAL DB   : {stats.get('total', 0)} logged commands ({stats.get('success_rate_pct') or 0}% success)",
                f"File Index      : {'Ready' if _index_ready else 'Indexing'} ({len(FILE_INDEX)} files)",
                f"App Registry    : {len(APP_PATHS)} indexed applications",
            ]
            self.completed.emit("\n".join(lines), False)
        except Exception as ex:
            self.completed.emit(f"Diagnostics failed: {ex}", True)


class SystemPage(QScrollArea):
    """Complete System & Controls workspace connected to modules/system_control.py."""

    notify = pyqtSignal(str, str)  # message, level

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)

        self._op_worker = None
        self._diag_worker = None

        container = QWidget()
        container.setStyleSheet("background: transparent;")
        self.setWidget(container)

        self._root = QVBoxLayout(container)
        self._root.setContentsMargins(24, 16, 24, 28)
        self._root.setSpacing(12)

        self._build_header()
        self._build_telemetry_row()
        self._build_controls_row()
        self._build_diagnostics_card()

        self._timer = QTimer(self)
        self._timer.timeout.connect(self.refresh_telemetry)
        self.refresh_telemetry()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self.refresh_telemetry()
        if not self._timer.isActive():
            self._timer.start(2000)

    def hideEvent(self, event) -> None:
        super().hideEvent(event)
        self._timer.stop()

    # ---- Header -------------------------------------------------------------
    def _build_header(self) -> None:
        header = PageHeader(
            "System & Controls",
            "Monitor hardware telemetry, control Windows power and audio, and run system diagnostics.",
        )
        ref_btn = SecondaryButton("Refresh Telemetry")
        ref_btn.clicked.connect(self.refresh_telemetry)
        header.add_action(ref_btn)
        self._root.addWidget(header)

    # ---- Telemetry Row ------------------------------------------------------
    def _build_telemetry_row(self) -> None:
        row = QHBoxLayout()
        row.setSpacing(12)

        # Left: Hardware Resources
        res_card = CardFrame("Resource Utilization")
        r_lay = res_card.body_layout()

        self._cpu_val = QLabel("0%")
        self._cpu_bar = _progress_bar(AppTheme.ACCENT_PRIMARY)
        r_lay.addLayout(self._kv_row("CPU Utilization", self._cpu_val))
        r_lay.addWidget(self._cpu_bar)

        self._ram_val = QLabel("0%")
        self._ram_bar = _progress_bar(AppTheme.ACCENT_SECONDARY)
        r_lay.addLayout(self._kv_row("Memory Usage", self._ram_val))
        r_lay.addWidget(self._ram_bar)

        self._disk_val = QLabel("0%")
        self._disk_bar = _progress_bar(AppTheme.ACCENT_PRIMARY)
        r_lay.addLayout(self._kv_row("Storage (C:\\)", self._disk_val))
        r_lay.addWidget(self._disk_bar)

        self._proc_val = QLabel("0")
        r_lay.addLayout(self._kv_row("Active Processes", self._proc_val))

        # Right: Battery, Network & Host Summary
        env_card = CardFrame("Environment & Host")
        e_lay = env_card.body_layout()

        self._bat_val = QLabel("Checking...")
        self._net_val = QLabel("Checking...")
        self._os_val = QLabel("Windows")
        self._uptime_val = QLabel("—")

        for k, v_lbl in [
            ("Battery Status", self._bat_val),
            ("Network", self._net_val),
            ("Operating System", self._os_val),
            ("System Uptime", self._uptime_val),
        ]:
            v_lbl.setStyleSheet(
                f"color: {AppTheme.TEXT_PRIMARY}; font-size: 12px; "
                f"font-family: {AppTheme.FONT_MONO}; background: transparent;"
            )
            e_lay.addLayout(self._kv_row(k, v_lbl))
        e_lay.addStretch()

        row.addWidget(res_card, 1)
        row.addWidget(env_card, 1)
        self._root.addLayout(row)

    @staticmethod
    def _kv_row(title: str, value_lbl: QLabel) -> QHBoxLayout:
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

    # ---- Power & Audio Controls Row -----------------------------------------
    def _build_controls_row(self) -> None:
        from modules.system_control import (
            decrease_volume,
            increase_volume,
            lock_system,
            logout_user,
            mute_volume,
            restart_system,
            shutdown_system,
            sleep_system,
        )

        row = QHBoxLayout()
        row.setSpacing(12)

        # Left: Power Controls
        power_card = CardFrame("Power Controls")
        power_card.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Maximum)
        p_lay = power_card.body_layout()

        note = QLabel("All power actions require explicit confirmation before execution.")
        note.setStyleSheet(f"color: {AppTheme.TEXT_SECONDARY}; font-size: 12px; background: transparent;")
        p_lay.addWidget(note)

        p_grid = QGridLayout()
        p_grid.setSpacing(8)
        power_specs = [
            ("Lock Windows", lock_system,     False, "Lock your Windows session immediately?"),
            ("Sleep",        sleep_system,    False, "Put the computer into sleep mode?"),
            ("Log Out",      logout_user,     True,  "Log out of the current Windows user session? Unsaved work will be closed."),
            ("Restart",      restart_system,  True,  "Restart Windows (5-second delay)? Unsaved work may be lost."),
            ("Shut Down",    shutdown_system, True,  "Shut down Windows (5-second delay)? Unsaved work may be lost."),
        ]
        for idx, (label, fn, danger, prompt_msg) in enumerate(power_specs):
            btn = SecondaryButton(label, danger=danger)
            btn.setAutoDefault(False)
            btn.setDefault(False)
            btn.clicked.connect(
                lambda _=False, l=label, f=fn, d=danger, m=prompt_msg: self._confirm_power_action(l, f, d, m)
            )
            p_grid.addWidget(btn, idx // 3, idx % 3)

        p_lay.addLayout(p_grid)

        # Right: Audio Controls
        audio_card = CardFrame("Audio Controls")
        audio_card.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Maximum)
        a_lay = audio_card.body_layout()

        self._audio_status = QLabel("System audio controls ready (10% step per click).")
        self._audio_status.setStyleSheet(
            f"color: {AppTheme.TEXT_SECONDARY}; font-size: 12px; background: transparent;"
        )
        a_lay.addWidget(self._audio_status)

        a_row = QHBoxLayout()
        a_row.setSpacing(8)
        for label, fn in [
            ("Volume Down (-10%)", decrease_volume),
            ("Volume Up (+10%)",   increase_volume),
            ("Mute / Unmute",      mute_volume),
        ]:
            btn = SecondaryButton(label)
            btn.setAutoDefault(False)
            btn.setDefault(False)
            btn.clicked.connect(lambda _=False, l=label, f=fn: self._run_audio_action(l, f))
            a_row.addWidget(btn)
        a_lay.addLayout(a_row)
        a_lay.addStretch()

        row.addWidget(power_card, 3)
        row.addWidget(audio_card, 2)
        self._root.addLayout(row)

    # ---- Diagnostics Card ---------------------------------------------------
    def _build_diagnostics_card(self) -> None:
        diag_card = CardFrame("System Diagnostics")
        diag_card.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Expanding)
        lay = diag_card.body_layout()

        top = QHBoxLayout()
        top.setSpacing(10)
        run_btn = PrimaryButton("Run Diagnostics")
        run_btn.clicked.connect(self.run_diagnostics)
        self._diag_status = StatusIndicator("Ready", "ready")
        top.addWidget(run_btn)
        top.addStretch()
        top.addWidget(self._diag_status)
        lay.addLayout(top)

        self._diag_bar = QProgressBar()
        self._diag_bar.setRange(0, 100)
        self._diag_bar.setValue(0)
        self._diag_bar.setFixedHeight(2)
        self._diag_bar.setTextVisible(False)
        self._diag_bar.setStyleSheet(f"""
            QProgressBar {{ background-color: transparent; border: none; }}
            QProgressBar::chunk {{ background-color: {AppTheme.ACCENT_PRIMARY}; border-radius: 1px; }}
        """)
        lay.addWidget(self._diag_bar)

        self._diag_output = QPlainTextEdit()
        self._diag_output.setReadOnly(True)
        self._diag_output.setMinimumHeight(170)
        self._diag_output.setPlaceholderText("Click 'Run Diagnostics' to inspect OS, storage, network, and ManTra runtime health.")
        self._diag_output.setStyleSheet(f"""
            QPlainTextEdit {{
                background-color: {AppTheme.BACKGROUND};
                color: {AppTheme.TEXT_PRIMARY};
                border: 1px solid {AppTheme.BORDER_SUBTLE};
                border-radius: {AppTheme.RADIUS_SM}px;
                padding: 10px 12px;
                font-family: {AppTheme.FONT_MONO};
                font-size: 12px;
            }}
        """)
        lay.addWidget(self._diag_output, 1)
        self._root.addWidget(diag_card, 1)

    # ---- Actions & Telemetry Refresh ----------------------------------------
    def refresh_telemetry(self) -> None:
        try:
            import platform

            cpu = psutil.cpu_percent(interval=None)
            vm = psutil.virtual_memory()
            disk = psutil.disk_usage("C:\\" if hasattr(psutil, "disk_usage") else "/")
            procs = len(psutil.pids())

            self._cpu_val.setText(f"{cpu:.0f}%")
            AnimationManager.animate_progress(self._cpu_bar, int(cpu), duration=480)

            self._ram_val.setText(f"{vm.percent:.0f}% ({vm.used / (1024**3):.1f}/{vm.total / (1024**3):.1f} GB)")
            AnimationManager.animate_progress(self._ram_bar, int(vm.percent), duration=480)

            self._disk_val.setText(f"{disk.percent:.0f}% ({disk.free / (1024**3):.0f} GB free)")
            AnimationManager.animate_progress(self._disk_bar, int(disk.percent), duration=480)

            self._proc_val.setText(str(procs))

            bat = psutil.sensors_battery() if hasattr(psutil, "sensors_battery") else None
            if bat is not None:
                state = "Plugged in" if bat.power_plugged else "On battery"
                self._bat_val.setText(f"{bat.percent:.0f}% ({state})")
            else:
                self._bat_val.setText("Not available")

            stats = psutil.net_if_stats()
            up_ifaces = [name for name, st in stats.items() if st.isup]
            net = psutil.net_io_counters()
            if up_ifaces:
                self._net_val.setText(f"{len(up_ifaces)} active ({net.bytes_recv / (1024**2):.0f} MB recv)")
            else:
                self._net_val.setText("Offline / No active interface")

            self._os_val.setText(f"{platform.system()} {platform.release()} (Py {platform.python_version()})")

            uptime_sec = int(datetime.now().timestamp() - psutil.boot_time())
            hrs, rem = divmod(max(0, uptime_sec), 3600)
            mins = rem // 60
            self._uptime_val.setText(f"{hrs}h {mins}m")
        except Exception:
            pass

    def _confirm_power_action(self, label: str, fn, danger: bool, prompt_msg: str) -> None:
        dlg = ConfirmationDialog(
            f"Confirm {label}",
            prompt_msg,
            confirm_text=label,
            danger=danger,
            parent=self.window(),
        )
        if dlg.exec_() != dlg.Accepted:
            return
        self._run_system_op(fn)

    def _run_audio_action(self, label: str, fn) -> None:
        self._run_system_op(fn, update_audio_label=True)

    def _run_system_op(self, fn, update_audio_label: bool = False) -> None:
        if self._op_worker is not None and self._op_worker.isRunning():
            self.notify.emit("Another system operation is running.", "warning")
            return
        worker = _SystemOpWorker(fn, self)

        def _done(msg: str, is_err: bool):
            self._op_worker = None
            if update_audio_label:
                self._audio_status.setText(msg)
            self.notify.emit(msg.splitlines()[0][:140], "error" if is_err else "success")

        worker.finished_op.connect(_done)
        worker.finished.connect(worker.deleteLater)
        self._op_worker = worker
        worker.start()

    def run_diagnostics(self) -> None:
        if self._diag_worker is not None and self._diag_worker.isRunning():
            return
        self._diag_bar.setRange(0, 0)
        self._diag_status.set_status("Running...", "busy")

        worker = _DiagnosticsWorker(self)

        def _done(report: str, is_err: bool):
            self._diag_worker = None
            self._diag_bar.setRange(0, 100)
            self._diag_bar.setValue(0)
            self._diag_output.setPlainText(report)
            self._diag_status.set_status("Failed" if is_err else "Healthy", "error" if is_err else "ready")
            self.notify.emit(
                "Diagnostics failed." if is_err else "System diagnostics completed.",
                "error" if is_err else "success",
            )

        worker.completed.connect(_done)
        worker.finished.connect(worker.deleteLater)
        self._diag_worker = worker
        worker.start()
