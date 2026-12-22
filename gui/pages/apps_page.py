# -*- coding: utf-8 -*-
"""Applications & Processes page — integrated with modules/app_controller.py."""

import os
import psutil

from PyQt5.QtCore import QEasingCurve, QFileInfo, QPropertyAnimation, Qt, QThread, pyqtSignal
from PyQt5.QtGui import QColor
from PyQt5.QtWidgets import (
    QFileIconProvider,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMenu,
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
    render_svg_icon,
)

# Critical Windows OS processes protected from accidental termination in the UI
_CRITICAL_SYSTEM_PROCESSES = frozenset({
    "system",
    "system idle process",
    "registry",
    "smss.exe",
    "csrss.exe",
    "wininit.exe",
    "services.exe",
    "lsass.exe",
    "lsm.exe",
    "winlogon.exe",
    "svchost.exe",
    "dwm.exe",
    "explorer.exe",
    "audiodg.exe",
    "fontdrvhost.exe",
})


class _SearchLineEdit(QLineEdit):
    """Search input with subtle 150ms sage focus glow."""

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


class _AppsScanWorker(QThread):
    """Scans installed apps (app_controller) and running processes (psutil) off the UI thread."""

    loaded = pyqtSignal(list, list, dict)  # installed_apps, running_procs, active_win_info

    def __init__(self, rescan_registry: bool = False, parent=None):
        super().__init__(parent)
        self._rescan_registry = rescan_registry

    def run(self):
        from modules.app_controller import APP_PATHS, BLOCKLIST, build_app_index, get_active_window

        if self._rescan_registry or not APP_PATHS:
            build_app_index()

        # Collect running processes once
        procs = []
        running_exe_names = set()
        for proc in psutil.process_iter(["pid", "name", "cpu_percent", "memory_info", "status"]):
            try:
                info = proc.info
                name = info.get("name") or ""
                if not name:
                    continue
                running_exe_names.add(name.lower())
                mem_info = info.get("memory_info")
                mem_mb = f"{mem_info.rss / (1024 * 1024):.1f} MB" if mem_info else "—"
                cpu_val = info.get("cpu_percent")
                cpu_str = f"{cpu_val:.1f}%" if cpu_val is not None else "—"
                procs.append({
                    "name": name,
                    "pid": info.get("pid", 0),
                    "cpu": cpu_str,
                    "memory": mem_mb,
                    "status": str(info.get("status") or "running").capitalize(),
                    "critical": name.lower() in _CRITICAL_SYSTEM_PROCESSES,
                })
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                continue
        procs.sort(key=lambda p: p["name"].lower())

        # Build installed apps list from APP_PATHS
        installed = []
        block_set = {b.lower() for b in BLOCKLIST}
        for app_name in sorted(APP_PATHS.keys()):
            exe_path = APP_PATHS[app_name]
            exe_base = os.path.basename(exe_path) if not exe_path.endswith(":") else exe_path
            is_running = (
                exe_base.lower() in running_exe_names
                or f"{app_name.lower()}.exe" in running_exe_names
            )
            if app_name.lower() in block_set:
                status = "Protected"
            elif is_running:
                status = "Running"
            else:
                status = "Installed"
            installed.append({
                "name": app_name,
                "executable": exe_base,
                "status": status,
                "location": exe_path,
                "is_running": is_running,
            })

        # Active window info
        win_info = self._read_active_window(get_active_window)
        self.loaded.emit(installed, procs, win_info)

    @staticmethod
    def _read_active_window(get_active_window_fn) -> dict:
        raw_title = get_active_window_fn()
        title = raw_title.replace("Active window: ", "", 1) if raw_title.startswith("Active window: ") else raw_title
        app_name = "—"
        pid_str = "—"
        try:
            import win32gui
            import win32process
            hwnd = win32gui.GetForegroundWindow()
            if hwnd:
                _, pid = win32process.GetWindowThreadProcessId(hwnd)
                if pid:
                    pid_str = str(pid)
                    app_name = psutil.Process(pid).name()
        except Exception:
            pass
        return {"title": title, "app": app_name, "pid": pid_str}


class _AppActionWorker(QThread):
    """Runs app launch or process termination off the UI thread."""

    finished_op = pyqtSignal(str, bool, str)  # message, is_error, launched_app_name

    def __init__(self, fn, launched_name: str = "", parent=None):
        super().__init__(parent)
        self._fn = fn
        self._launched_name = launched_name

    def run(self):
        try:
            res = str(self._fn())
            is_err = any(tok in res for tok in ("Failed", "Could not find", "❌", "⚠️", "cannot be opened", "Access denied"))
            self.finished_op.emit(res, is_err, self._launched_name if not is_err else "")
        except psutil.AccessDenied:
            self.finished_op.emit("Permission denied: elevated privileges required.", True, "")
        except psutil.NoSuchProcess:
            self.finished_op.emit("Process already exited.", True, "")
        except Exception as ex:
            self.finished_op.emit(f"Operation failed: {ex}", True, "")


class AppsPage(QScrollArea):
    """Complete Applications & Processes workspace connected to modules/app_controller.py."""

    notify = pyqtSignal(str, str)  # message, level

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)

        self._all_apps: list[dict] = []
        self._all_procs: list[dict] = []
        self._recent_apps: list[str] = []
        self._scan_worker = None
        self._op_worker = None
        self._icon_provider = QFileIconProvider()

        container = QWidget()
        container.setStyleSheet("background: transparent;")
        self.setWidget(container)

        self._root = QVBoxLayout(container)
        self._root.setContentsMargins(24, 16, 24, 28)
        self._root.setSpacing(12)

        self._build_header()
        self._build_top_row()
        self._build_installed_card()
        self._build_processes_card()
        self._build_recent_card()

        self.refresh_all(rescan_registry=False)

    def hideEvent(self, event) -> None:
        super().hideEvent(event)
        if self._scan_worker is not None and self._scan_worker.isRunning():
            self._scan_worker.wait(500)

    # ---- Header -------------------------------------------------------------
    def _build_header(self) -> None:
        header = PageHeader(
            "Applications & Processes",
            "Discover installed Windows applications, launch programs, and inspect running processes.",
        )
        scan_btn = SecondaryButton("Scan Applications")
        scan_btn.clicked.connect(lambda: self.refresh_all(rescan_registry=True))
        refresh_btn = SecondaryButton("Refresh")
        refresh_btn.clicked.connect(lambda: self.refresh_all(rescan_registry=False))
        header.add_action(scan_btn)
        header.add_action(refresh_btn)
        self._root.addWidget(header)

    # ---- Top Row: Search/Stats + Active Window ------------------------------
    def _build_top_row(self) -> None:
        row = QHBoxLayout()
        row.setSpacing(12)

        # Left: Search & Statistics
        self._toolbar_card = CardFrame("Search & Overview")
        self._toolbar_card.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Maximum)
        t_lay = self._toolbar_card.body_layout()

        s_row = QHBoxLayout()
        s_row.setSpacing(8)
        self._search_inp = _SearchLineEdit("Filter applications or processes by name...")
        self._search_inp.setFixedHeight(36)
        self._search_inp.setStyleSheet(f"""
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
        self._search_inp.textChanged.connect(self._apply_filter)

        clear_btn = SecondaryButton("Clear")
        clear_btn.setFixedHeight(36)
        clear_btn.clicked.connect(self._search_inp.clear)

        s_row.addWidget(self._search_inp, 1)
        s_row.addWidget(clear_btn)
        t_lay.addLayout(s_row)

        self._stats_lbl = QLabel("Installed Apps: 0   ·   Running Apps: 0   ·   Active Processes: 0")
        self._stats_lbl.setStyleSheet(
            f"color: {AppTheme.TEXT_SECONDARY}; font-size: 12px; background: transparent;"
        )
        t_lay.addWidget(self._stats_lbl)

        self._loading_bar = QProgressBar()
        self._loading_bar.setRange(0, 100)
        self._loading_bar.setValue(0)
        self._loading_bar.setFixedHeight(2)
        self._loading_bar.setTextVisible(False)
        self._loading_bar.setStyleSheet(f"""
            QProgressBar {{ background-color: transparent; border: none; }}
            QProgressBar::chunk {{ background-color: {AppTheme.ACCENT_PRIMARY}; border-radius: 1px; }}
        """)
        t_lay.addWidget(self._loading_bar)

        # Right: Active Window Card
        self._active_card = CardFrame("Active Window")
        self._active_card.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Maximum)
        a_lay = self._active_card.body_layout()

        self._win_title = QLabel("—")
        self._win_title.setWordWrap(True)
        self._win_title.setStyleSheet(
            f"color: {AppTheme.TEXT_PRIMARY}; font-size: 12px; font-weight: 600; background: transparent;"
        )
        self._win_meta = QLabel("App: —   ·   PID: —")
        self._win_meta.setStyleSheet(
            f"color: {AppTheme.TEXT_SECONDARY}; font-size: 11px; "
            f"font-family: {AppTheme.FONT_MONO}; background: transparent;"
        )
        ref_win_btn = SecondaryButton("Refresh Active Window")
        ref_win_btn.setFixedHeight(30)
        ref_win_btn.clicked.connect(self.refresh_active_window)

        a_lay.addWidget(self._win_title)
        a_lay.addWidget(self._win_meta)
        a_lay.addWidget(ref_win_btn, 0, Qt.AlignLeft)

        row.addWidget(self._toolbar_card, 3)
        row.addWidget(self._active_card, 2)
        self._root.addLayout(row)

    # ---- Installed Applications Table ---------------------------------------
    def _build_installed_card(self) -> None:
        self._apps_card = CardFrame("Installed Applications")
        self._apps_card.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Expanding)
        lay = self._apps_card.body_layout()

        act_row = QHBoxLayout()
        act_row.setSpacing(8)
        launch_btn = PrimaryButton("Launch Selected")
        launch_btn.setFixedHeight(32)
        launch_btn.clicked.connect(self._launch_selected)
        act_row.addWidget(launch_btn)
        act_row.addStretch()
        lay.addLayout(act_row)

        self._apps_table = self._make_table(["Application Name", "Executable", "Status", "Location"])
        self._apps_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self._apps_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self._apps_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self._apps_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.Stretch)
        self._apps_table.itemDoubleClicked.connect(lambda _it: self._launch_selected())
        self._apps_table.setContextMenuPolicy(Qt.CustomContextMenu)
        self._apps_table.customContextMenuRequested.connect(self._show_app_context_menu)

        self._apps_empty = EmptyState(
            "apps",
            "No matching applications",
            "Try clearing your search filter or click 'Scan Applications' to refresh the Registry index.",
        )
        self._apps_empty.setVisible(False)

        lay.addWidget(self._apps_table, 1)
        lay.addWidget(self._apps_empty, 1)
        self._root.addWidget(self._apps_card, 1)

    # ---- Running Processes Table --------------------------------------------
    def _build_processes_card(self) -> None:
        self._procs_card = CardFrame("Running Processes")
        self._procs_card.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Expanding)
        lay = self._procs_card.body_layout()

        act_row = QHBoxLayout()
        act_row.setSpacing(8)
        kill_btn = SecondaryButton("Terminate Selected", danger=True)
        kill_btn.setFixedHeight(32)
        kill_btn.clicked.connect(self._terminate_selected)
        act_row.addWidget(kill_btn)
        act_row.addStretch()
        lay.addLayout(act_row)

        self._procs_table = self._make_table(["Process Name", "PID", "CPU Usage", "Memory Usage", "Status"])
        self._procs_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self._procs_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self._procs_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self._procs_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self._procs_table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeToContents)

        self._procs_empty = EmptyState(
            "system",
            "No matching processes",
            "No running processes matched your current filter.",
        )
        self._procs_empty.setVisible(False)

        lay.addWidget(self._procs_table, 1)
        lay.addWidget(self._procs_empty, 1)
        self._root.addWidget(self._procs_card, 1)

    # ---- Recently Launched Applications -------------------------------------
    def _build_recent_card(self) -> None:
        self._recent_card = CardFrame("Recently Launched Applications")
        self._recent_card.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Maximum)
        lay = self._recent_card.body_layout()

        self._recent_row = QHBoxLayout()
        self._recent_row.setSpacing(8)
        self._recent_empty = QLabel("No applications launched from this view yet.")
        self._recent_empty.setStyleSheet(
            f"color: {AppTheme.TEXT_SECONDARY}; font-size: 12px; background: transparent;"
        )
        lay.addWidget(self._recent_empty)
        lay.addLayout(self._recent_row)
        self._root.addWidget(self._recent_card)

    def _add_recent_app(self, app_name: str) -> None:
        if not app_name:
            return
        if app_name in self._recent_apps:
            self._recent_apps.remove(app_name)
        self._recent_apps.insert(0, app_name)
        self._recent_apps = self._recent_apps[:6]

        while self._recent_row.count():
            item = self._recent_row.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        self._recent_empty.setVisible(len(self._recent_apps) == 0)
        for name in self._recent_apps:
            btn = SecondaryButton(name)
            btn.setFixedHeight(30)
            btn.clicked.connect(lambda _=False, a=name: self._launch_app(a))
            self._recent_row.addWidget(btn)
        if self._recent_apps:
            self._recent_row.addStretch()

    @staticmethod
    def _make_table(headers: list[str]) -> QTableWidget:
        tbl = QTableWidget(0, len(headers))
        tbl.setHorizontalHeaderLabels(headers)
        tbl.verticalHeader().setVisible(False)
        tbl.setEditTriggers(QTableWidget.NoEditTriggers)
        tbl.setSelectionBehavior(QTableWidget.SelectRows)
        tbl.setSelectionMode(QTableWidget.SingleSelection)
        tbl.setMinimumHeight(185)
        tbl.setStyleSheet(f"""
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
        return tbl

    # ---- Refresh & Filtering ------------------------------------------------
    def _set_loading(self, loading: bool) -> None:
        self._loading_bar.setRange(0, 0 if loading else 100)
        if not loading:
            self._loading_bar.setValue(0)

    def refresh_all(self, rescan_registry: bool = False) -> None:
        if self._scan_worker is not None and self._scan_worker.isRunning():
            return
        self._set_loading(True)
        worker = _AppsScanWorker(rescan_registry=rescan_registry, parent=self)
        worker.loaded.connect(self._on_scan_loaded)
        worker.finished.connect(worker.deleteLater)
        self._scan_worker = worker
        worker.start()

    def refresh_active_window(self) -> None:
        from modules.app_controller import get_active_window
        info = _AppsScanWorker._read_active_window(get_active_window)
        self._win_title.setText(info["title"])
        self._win_meta.setText(f"App: {info['app']}   ·   PID: {info['pid']}")

    def _on_scan_loaded(self, installed: list, procs: list, win_info: dict) -> None:
        self._set_loading(False)
        self._scan_worker = None
        self._all_apps = installed
        self._all_procs = procs

        running_apps = sum(1 for a in installed if a["is_running"])
        self._stats_lbl.setText(
            f"Installed Apps: {len(installed)}   ·   Running Apps: {running_apps}   ·   Active Processes: {len(procs)}"
        )
        self._win_title.setText(win_info["title"])
        self._win_meta.setText(f"App: {win_info['app']}   ·   PID: {win_info['pid']}")
        self._apply_filter()

    def _apply_filter(self) -> None:
        q = self._search_inp.text().strip().lower()

        # Filter installed apps
        filtered_apps = [
            a for a in self._all_apps
            if not q or q in a["name"].lower() or q in a["executable"].lower()
        ]
        self._apps_table.setRowCount(0)
        self._apps_table.setVisible(len(filtered_apps) > 0)
        self._apps_empty.setVisible(len(filtered_apps) == 0)

        for a in filtered_apps:
            idx = self._apps_table.rowCount()
            self._apps_table.insertRow(idx)

            name_item = QTableWidgetItem(a["name"])
            loc = a["location"]
            if os.path.exists(loc):
                name_item.setIcon(self._icon_provider.icon(QFileInfo(loc)))
            else:
                col = AppTheme.ACCENT_PRIMARY if a["is_running"] else AppTheme.TEXT_SECONDARY
                name_item.setIcon(render_svg_icon("apps", col, 15))
            name_item.setData(Qt.UserRole, a["name"])
            name_item.setData(Qt.UserRole + 1, loc)

            status_item = QTableWidgetItem(a["status"])
            if a["status"] == "Running":
                status_item.setForeground(QColor(AppTheme.ACCENT_PRIMARY))
            elif a["status"] == "Protected":
                status_item.setForeground(QColor(AppTheme.WARNING))

            self._apps_table.setItem(idx, 0, name_item)
            self._apps_table.setItem(idx, 1, QTableWidgetItem(a["executable"]))
            self._apps_table.setItem(idx, 2, status_item)
            self._apps_table.setItem(idx, 3, QTableWidgetItem(loc))

        # Filter running processes
        filtered_procs = [
            p for p in self._all_procs
            if not q or q in p["name"].lower() or q in str(p["pid"])
        ]
        self._procs_table.setRowCount(0)
        self._procs_table.setVisible(len(filtered_procs) > 0)
        self._procs_empty.setVisible(len(filtered_procs) == 0)

        for p in filtered_procs:
            idx = self._procs_table.rowCount()
            self._procs_table.insertRow(idx)

            pname_item = QTableWidgetItem(p["name"])
            pname_item.setData(Qt.UserRole, p["pid"])
            pname_item.setData(Qt.UserRole + 1, p["name"])
            pname_item.setData(Qt.UserRole + 2, p["critical"])

            self._procs_table.setItem(idx, 0, pname_item)
            self._procs_table.setItem(idx, 1, QTableWidgetItem(str(p["pid"])))
            self._procs_table.setItem(idx, 2, QTableWidgetItem(p["cpu"]))
            self._procs_table.setItem(idx, 3, QTableWidgetItem(p["memory"]))
            self._procs_table.setItem(idx, 4, QTableWidgetItem(p["status"]))

    # ---- Actions ------------------------------------------------------------
    def _run_action(self, fn, launched_name: str = "") -> None:
        if self._op_worker is not None and self._op_worker.isRunning():
            self.notify.emit("Another application action is running.", "warning")
            return
        self._set_loading(True)
        worker = _AppActionWorker(fn, launched_name, self)

        def _done(msg: str, is_err: bool, launched: str):
            self._set_loading(False)
            self._op_worker = None
            self.notify.emit(msg.splitlines()[0][:140], "error" if is_err else "success")
            if launched:
                self._add_recent_app(launched)
            self.refresh_all(rescan_registry=False)

        worker.finished_op.connect(_done)
        worker.finished.connect(worker.deleteLater)
        self._op_worker = worker
        worker.start()

    def _launch_selected(self) -> None:
        row = self._apps_table.currentRow()
        if row < 0:
            self.notify.emit("Select an application to launch.", "warning")
            return
        app_name = str(self._apps_table.item(row, 0).data(Qt.UserRole) or "")
        self._launch_app(app_name)

    def _launch_app(self, app_name: str) -> None:
        from modules.app_controller import open_or_switch_app
        self._run_action(lambda: open_or_switch_app(app_name), launched_name=app_name)

    def _show_app_context_menu(self, pos) -> None:
        row = self._apps_table.currentRow()
        if row < 0:
            return
        item = self._apps_table.item(row, 0)
        app_name = str(item.data(Qt.UserRole) or "")
        loc = str(item.data(Qt.UserRole + 1) or "")

        menu = QMenu(self)
        menu.setStyleSheet(f"""
            QMenu {{
                background-color: {AppTheme.SURFACE_ELEVATED};
                color: {AppTheme.TEXT_PRIMARY};
                border: 1px solid {AppTheme.BORDER};
                border-radius: 6px;
                padding: 4px;
            }}
            QMenu::item {{ padding: 6px 16px; border-radius: 4px; }}
            QMenu::item:selected {{ background-color: {AppTheme.BORDER}; }}
        """)
        act_launch = menu.addAction("Launch Application")
        act_folder = menu.addAction("Open Executable Folder") if os.path.exists(loc) else None

        chosen = menu.exec_(self._apps_table.viewport().mapToGlobal(pos))
        if chosen == act_launch:
            self._launch_app(app_name)
        elif act_folder and chosen == act_folder:
            from modules.file_manager import open_folder
            self._run_action(lambda: open_folder(os.path.dirname(loc)))

    def _terminate_selected(self) -> None:
        row = self._procs_table.currentRow()
        if row < 0:
            self.notify.emit("Select a running process to terminate.", "warning")
            return
        item = self._procs_table.item(row, 0)
        pid = int(item.data(Qt.UserRole) or 0)
        proc_name = str(item.data(Qt.UserRole + 1) or "")
        is_critical = bool(item.data(Qt.UserRole + 2))

        if is_critical:
            self.notify.emit(f"'{proc_name}' is a protected Windows system process.", "warning")
            return

        dlg = ConfirmationDialog(
            "Confirm Process Termination",
            f"Terminate '{proc_name}' (PID {pid})?\n\nUnsaved work in this application may be lost.",
            confirm_text="Terminate",
            danger=True,
            parent=self.window(),
        )
        if dlg.exec_() != dlg.Accepted:
            return

        def _kill():
            from modules.app_controller import close_app
            try:
                psutil.Process(pid).terminate()
                return f"{proc_name} (PID {pid}) terminated."
            except psutil.NoSuchProcess:
                return f"{proc_name} is no longer running."
            except psutil.AccessDenied:
                return f"Access denied terminating {proc_name} (PID {pid})."
            except Exception:
                return close_app(proc_name.replace(".exe", ""))

        self._run_action(_kill)
