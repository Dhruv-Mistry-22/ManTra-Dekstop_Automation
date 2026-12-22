# -*- coding: utf-8 -*-
"""Files & Explorer page — integrated with modules/file_manager.py."""

import os
from datetime import datetime

from PyQt5.QtCore import QEasingCurve, QPropertyAnimation, Qt, QThread, pyqtSignal
from PyQt5.QtGui import QColor
from PyQt5.QtWidgets import (
    QDialog,
    QFileDialog,
    QFrame,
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


def _format_size(num_bytes: int) -> str:
    if num_bytes < 1024:
        return f"{num_bytes} B"
    if num_bytes < 1024 ** 2:
        return f"{num_bytes / 1024:.1f} KB"
    if num_bytes < 1024 ** 3:
        return f"{num_bytes / (1024 ** 2):.1f} MB"
    return f"{num_bytes / (1024 ** 3):.2f} GB"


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


class _TextPromptDialog(QDialog):
    """Minimal Obsidian Studio single-input modal for New File / New Folder / Rename."""

    def __init__(self, title: str, label: str, initial: str = "", confirm_text: str = "Confirm", parent=None):
        super().__init__(parent)
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Dialog)
        self.setModal(True)
        self.setFixedWidth(420)
        self.setStyleSheet(f"""
            QDialog {{
                background-color: {AppTheme.SURFACE};
                border: 1px solid {AppTheme.BORDER};
                border-radius: {AppTheme.RADIUS_LG}px;
            }}
        """)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(22, 20, 22, 18)
        lay.setSpacing(12)

        t_lbl = QLabel(title)
        t_lbl.setStyleSheet(
            f"color: {AppTheme.TEXT_PRIMARY}; font-size: 16px; font-weight: 600; background: transparent;"
        )
        l_lbl = QLabel(label)
        l_lbl.setStyleSheet(
            f"color: {AppTheme.TEXT_SECONDARY}; font-size: 12px; background: transparent;"
        )

        self._edit = QLineEdit(initial)
        self._edit.setFixedHeight(36)
        self._edit.setStyleSheet(f"""
            QLineEdit {{
                background-color: {AppTheme.BACKGROUND};
                color: {AppTheme.TEXT_PRIMARY};
                border: 1px solid {AppTheme.BORDER};
                border-radius: {AppTheme.RADIUS_SM}px;
                padding: 0px 10px;
                font-family: {AppTheme.FONT_MONO};
                font-size: 12px;
            }}
            QLineEdit:focus {{ border-color: {AppTheme.ACCENT_PRIMARY}; }}
        """)
        self._edit.returnPressed.connect(self.accept)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)
        btn_row.addStretch()
        cancel_btn = SecondaryButton("Cancel")
        cancel_btn.clicked.connect(self.reject)
        ok_btn = PrimaryButton(confirm_text)
        ok_btn.clicked.connect(self.accept)
        btn_row.addWidget(cancel_btn)
        btn_row.addWidget(ok_btn)

        lay.addWidget(t_lbl)
        lay.addWidget(l_lbl)
        lay.addWidget(self._edit)
        lay.addLayout(btn_row)

    def value(self) -> str:
        return self._edit.text().strip()


class _DirScanWorker(QThread):
    """Loads directory entries or RapidFuzz search results off the UI thread."""

    loaded = pyqtSignal(list, int, int, str)  # rows, folder_count, file_count, status_msg

    def __init__(self, mode: str, target: str, parent=None):
        super().__init__(parent)
        self._mode = mode  # "dir" | "search"
        self._target = target

    def run(self):
        rows = []
        folders = 0
        files = 0
        try:
            if self._mode == "dir":
                path = self._target
                if not os.path.isdir(path):
                    self.loaded.emit([], 0, 0, f"Folder not found: {path}")
                    return
                entries = sorted(
                    os.listdir(path),
                    key=lambda n: (not os.path.isdir(os.path.join(path, n)), n.lower()),
                )
                for name in entries:
                    full = os.path.join(path, name)
                    is_dir = os.path.isdir(full)
                    try:
                        st = os.stat(full)
                        size_str = "—" if is_dir else _format_size(st.st_size)
                        mod_str = datetime.fromtimestamp(st.st_mtime).strftime("%Y-%m-%d %H:%M")
                    except OSError:
                        size_str = "—"
                        mod_str = "—"
                    if is_dir:
                        folders += 1
                        ftype = "Folder"
                    else:
                        files += 1
                        ext = os.path.splitext(name)[1].upper().lstrip(".")
                        ftype = f"{ext} File" if ext else "File"
                    rows.append({
                        "name": name,
                        "type": ftype,
                        "size": size_str,
                        "modified": mod_str,
                        "location": path,
                        "full_path": full,
                        "is_dir": is_dir,
                    })
                self.loaded.emit(rows, folders, files, "")
            else:
                from modules.file_manager import search_files
                res = search_files(self._target)
                if res.startswith(("Still indexing", "Could not find", "Search failed", "rapidfuzz")):
                    self.loaded.emit([], 0, 0, res)
                    return
                lines = [ln.strip() for ln in res.splitlines()[1:] if ln.strip()]
                for full in lines:
                    is_dir = os.path.isdir(full)
                    name = os.path.basename(full)
                    parent_dir = os.path.dirname(full)
                    try:
                        st = os.stat(full)
                        size_str = "—" if is_dir else _format_size(st.st_size)
                        mod_str = datetime.fromtimestamp(st.st_mtime).strftime("%Y-%m-%d %H:%M")
                    except OSError:
                        size_str = "—"
                        mod_str = "—"
                    if is_dir:
                        folders += 1
                        ftype = "Folder"
                    else:
                        files += 1
                        ext = os.path.splitext(name)[1].upper().lstrip(".")
                        ftype = f"{ext} File" if ext else "File"
                    rows.append({
                        "name": name,
                        "type": ftype,
                        "size": size_str,
                        "modified": mod_str,
                        "location": parent_dir,
                        "full_path": full,
                        "is_dir": is_dir,
                    })
                self.loaded.emit(rows, folders, files, "")
        except PermissionError:
            self.loaded.emit([], 0, 0, f"Permission denied accessing: {self._target}")
        except Exception as ex:
            self.loaded.emit([], 0, 0, f"Error: {ex}")


class _FileOpWorker(QThread):
    """Runs file CRUD/open/undo operations off the UI thread."""

    finished_op = pyqtSignal(str, bool, str)  # message, is_error, opened_or_created_path

    def __init__(self, fn, track_path: str = "", parent=None):
        super().__init__(parent)
        self._fn = fn
        self._track_path = track_path

    def run(self):
        try:
            res = str(self._fn())
            is_err = any(
                tok in res
                for tok in ("Failed", "not found", "Not found", "Permission", "❌", "Cannot undo", "Nothing to undo")
            )
            self.finished_op.emit(res, is_err, self._track_path if not is_err else "")
        except PermissionError as ex:
            self.finished_op.emit(f"Permission denied: {ex}", True, "")
        except Exception as ex:
            self.finished_op.emit(f"Operation failed: {ex}", True, "")


class FilesPage(QScrollArea):
    """Complete Files & Explorer screen connected to modules/file_manager.py."""

    notify = pyqtSignal(str, str)  # message, level

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)

        self._current_dir = os.path.join(os.path.expanduser("~"), "Desktop")
        if not os.path.isdir(self._current_dir):
            self._current_dir = os.path.expanduser("~")
        self._search_active = False
        self._scan_worker = None
        self._op_worker = None
        self._recent_files: list[str] = []
        self._entered = False

        container = QWidget()
        container.setStyleSheet("background: transparent;")
        self.setWidget(container)

        self._root = QVBoxLayout(container)
        self._root.setContentsMargins(24, 16, 24, 28)
        self._root.setSpacing(12)

        self._build_header()
        self._build_toolbar()
        self._build_explorer_card()
        self._build_recent_card()

        self.load_directory(self._current_dir)

    def showEvent(self, event) -> None:
        super().showEvent(event)

    def hideEvent(self, event) -> None:
        super().hideEvent(event)
        if self._scan_worker is not None and self._scan_worker.isRunning():
            self._scan_worker.wait(500)

    # ---- Header -------------------------------------------------------------
    def _build_header(self) -> None:
        header = PageHeader(
            "Files & Explorer",
            "Search indexed folders, browse directories, and manage local files safely.",
        )
        browse_btn = SecondaryButton("Browse Folder")
        browse_btn.clicked.connect(self._browse_folder)
        refresh_btn = SecondaryButton("Refresh")
        refresh_btn.clicked.connect(self._refresh)
        undo_btn = SecondaryButton("Undo Last")
        undo_btn.clicked.connect(self._undo_last)

        header.add_action(browse_btn)
        header.add_action(refresh_btn)
        header.add_action(undo_btn)
        self._root.addWidget(header)

    # ---- Toolbar (Search + Path + Stats) ------------------------------------
    def _build_toolbar(self) -> None:
        self._toolbar_card = CardFrame()
        self._toolbar_card.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Maximum)
        lay = self._toolbar_card.body_layout()

        # Row 1: Search
        s_row = QHBoxLayout()
        s_row.setSpacing(8)
        self._search_inp = _SearchLineEdit("Search indexed files across Desktop, Documents, Downloads...")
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
        self._search_inp.returnPressed.connect(self._run_search)

        search_btn = PrimaryButton("Search")
        search_btn.setFixedHeight(36)
        search_btn.clicked.connect(self._run_search)

        clear_btn = SecondaryButton("Clear")
        clear_btn.setFixedHeight(36)
        clear_btn.clicked.connect(self._clear_search)

        s_row.addWidget(self._search_inp, 1)
        s_row.addWidget(search_btn)
        s_row.addWidget(clear_btn)
        lay.addLayout(s_row)

        # Row 2: Current Path + Quick Locations
        p_row = QHBoxLayout()
        p_row.setSpacing(8)

        self._path_lbl = QLabel(self._current_dir)
        self._path_lbl.setStyleSheet(f"""
            background-color: {AppTheme.BACKGROUND};
            color: {AppTheme.TEXT_SECONDARY};
            border: 1px solid {AppTheme.BORDER_SUBTLE};
            border-radius: {AppTheme.RADIUS_SM}px;
            padding: 6px 10px;
            font-family: {AppTheme.FONT_MONO};
            font-size: 11px;
        """)
        p_row.addWidget(self._path_lbl, 1)

        up_btn = SecondaryButton("Up")
        up_btn.setFixedHeight(32)
        up_btn.clicked.connect(self._go_up)
        p_row.addWidget(up_btn)

        for label, folder_name in [("Desktop", "Desktop"), ("Documents", "Documents"), ("Downloads", "Downloads")]:
            target = os.path.join(os.path.expanduser("~"), folder_name)
            btn = SecondaryButton(label)
            btn.setFixedHeight(32)
            btn.clicked.connect(lambda _=False, p=target: self.load_directory(p))
            p_row.addWidget(btn)

        lay.addLayout(p_row)

        # Row 3: File & Folder Stats + Loading Indicator
        st_row = QHBoxLayout()
        st_row.setSpacing(16)
        self._stats_lbl = QLabel("Loading directory...")
        self._stats_lbl.setStyleSheet(
            f"color: {AppTheme.TEXT_SECONDARY}; font-size: 12px; background: transparent;"
        )
        st_row.addWidget(self._stats_lbl)
        st_row.addStretch()
        lay.addLayout(st_row)

        self._loading_bar = QProgressBar()
        self._loading_bar.setRange(0, 100)
        self._loading_bar.setValue(0)
        self._loading_bar.setFixedHeight(2)
        self._loading_bar.setTextVisible(False)
        self._loading_bar.setStyleSheet(f"""
            QProgressBar {{ background-color: transparent; border: none; }}
            QProgressBar::chunk {{ background-color: {AppTheme.ACCENT_PRIMARY}; border-radius: 1px; }}
        """)
        lay.addWidget(self._loading_bar)

        self._root.addWidget(self._toolbar_card)

    # ---- Explorer Table + Actions -------------------------------------------
    def _build_explorer_card(self) -> None:
        self._explorer_card = CardFrame("Directory & File Operations")
        lay = self._explorer_card.body_layout()

        # Operations toolbar
        ops = QHBoxLayout()
        ops.setSpacing(8)
        for label, fn, danger in [
            ("Open",       self._open_selected_or_pick, False),
            ("New File",   self._create_file_prompt,    False),
            ("New Folder", self._create_folder_prompt,  False),
            ("Rename",     self._rename_selected,       False),
            ("Move",       self._move_selected,         False),
            ("Delete",     self._delete_selected,       True),
        ]:
            b = SecondaryButton(label, danger=danger)
            b.setFixedHeight(32)
            b.clicked.connect(fn)
            ops.addWidget(b)
        ops.addStretch()
        lay.addLayout(ops)

        # File Table
        self._table = QTableWidget(0, 5)
        self._table.setHorizontalHeaderLabels(["Name", "Type", "Size", "Modified", "Location"])
        self._table.verticalHeader().setVisible(False)
        self._table.setEditTriggers(QTableWidget.NoEditTriggers)
        self._table.setSelectionBehavior(QTableWidget.SelectRows)
        self._table.setSelectionMode(QTableWidget.SingleSelection)
        self._table.setContextMenuPolicy(Qt.CustomContextMenu)
        self._table.customContextMenuRequested.connect(self._show_context_menu)
        self._table.itemDoubleClicked.connect(self._on_double_click)
        self._table.setMinimumHeight(250)
        self._table.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self._table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self._table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self._table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self._table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self._table.horizontalHeader().setSectionResizeMode(4, QHeaderView.Stretch)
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
            QTableWidget::item {{ padding: 5px 10px; }}
            QTableWidget::item:selected {{
                background-color: {AppTheme.SURFACE_ELEVATED};
                color: {AppTheme.ACCENT_PRIMARY};
            }}
        """)

        self._empty_widget = EmptyState(
            "files",
            "No files or folders found",
            "This directory is empty or no indexed items matched your search query.",
        )
        self._empty_widget.setVisible(False)

        lay.addWidget(self._table, 1)
        lay.addWidget(self._empty_widget, 1)
        self._explorer_card.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Expanding)
        self._root.addWidget(self._explorer_card, 1)

    # ---- Recently Accessed Files --------------------------------------------
    def _build_recent_card(self) -> None:
        self._recent_card = CardFrame("Recently Accessed Files")
        self._recent_card.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Maximum)
        lay = self._recent_card.body_layout()

        self._recent_row = QHBoxLayout()
        self._recent_row.setSpacing(8)
        self._recent_empty = QLabel("No files accessed in this session yet. Double-click or open a file above.")
        self._recent_empty.setStyleSheet(
            f"color: {AppTheme.TEXT_SECONDARY}; font-size: 12px; background: transparent;"
        )
        lay.addWidget(self._recent_empty)
        lay.addLayout(self._recent_row)
        self._root.addWidget(self._recent_card)

    def _add_recent_file(self, path: str) -> None:
        if not path or not os.path.isfile(path):
            return
        if path in self._recent_files:
            self._recent_files.remove(path)
        self._recent_files.insert(0, path)
        self._recent_files = self._recent_files[:5]

        while self._recent_row.count():
            item = self._recent_row.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        self._recent_empty.setVisible(len(self._recent_files) == 0)
        for fp in self._recent_files:
            btn = SecondaryButton(os.path.basename(fp))
            btn.setFixedHeight(30)
            btn.setToolTip(fp)
            btn.clicked.connect(lambda _=False, p=fp: self._open_path(p))
            self._recent_row.addWidget(btn)
        if self._recent_files:
            self._recent_row.addStretch()

    # ---- Loading & Search ---------------------------------------------------
    def _set_loading(self, loading: bool) -> None:
        self._loading_bar.setRange(0, 0 if loading else 100)
        if not loading:
            self._loading_bar.setValue(0)

    def load_directory(self, path: str) -> None:
        if not os.path.isdir(path):
            self.notify.emit(f"Folder not found: {path}", "error")
            return
        self._current_dir = os.path.abspath(path)
        self._search_active = False
        self._path_lbl.setText(self._current_dir)
        self._start_scan("dir", self._current_dir)

    def _run_search(self) -> None:
        term = self._search_inp.text().strip()
        if not term:
            self._clear_search()
            return
        self._search_active = True
        self._path_lbl.setText(f"Search results for: {term}")
        self._start_scan("search", term)

    def _clear_search(self) -> None:
        self._search_inp.clear()
        self.load_directory(self._current_dir)

    def _refresh(self) -> None:
        if self._search_active and self._search_inp.text().strip():
            self._run_search()
        else:
            self.load_directory(self._current_dir)

    def _go_up(self) -> None:
        parent = os.path.dirname(self._current_dir)
        if parent and parent != self._current_dir:
            self.load_directory(parent)

    def _browse_folder(self) -> None:
        chosen = QFileDialog.getExistingDirectory(self, "Select Folder", self._current_dir)
        if chosen:
            self.load_directory(chosen)

    def _start_scan(self, mode: str, target: str) -> None:
        if self._scan_worker is not None and self._scan_worker.isRunning():
            return
        self._set_loading(True)
        worker = _DirScanWorker(mode, target, self)
        worker.loaded.connect(self._on_scan_loaded)
        worker.finished.connect(worker.deleteLater)
        self._scan_worker = worker
        worker.start()

    def _on_scan_loaded(self, rows: list, folders: int, files: int, status_msg: str) -> None:
        self._set_loading(False)
        self._scan_worker = None

        from modules.file_manager import FILE_INDEX, _index_ready
        idx_info = f"Indexed: {len(FILE_INDEX)} files" if _index_ready else "Indexing..."
        self._stats_lbl.setText(f"Folders: {folders}   ·   Files: {files}   ·   {idx_info}")

        self._table.setRowCount(0)
        has_rows = len(rows) > 0
        self._table.setVisible(has_rows)
        self._empty_widget.setVisible(not has_rows)

        if status_msg:
            self.notify.emit(status_msg, "warning" if "indexing" in status_msg.lower() else "info")

        for r in rows:
            idx = self._table.rowCount()
            self._table.insertRow(idx)

            icon_name = "files" if r["is_dir"] else "file"
            icon_col = AppTheme.ACCENT_PRIMARY if r["is_dir"] else AppTheme.TEXT_SECONDARY
            name_item = QTableWidgetItem(r["name"])
            name_item.setIcon(render_svg_icon(icon_name, icon_col, 15))
            name_item.setData(Qt.UserRole, r["full_path"])
            name_item.setData(Qt.UserRole + 1, r["is_dir"])

            self._table.setItem(idx, 0, name_item)
            self._table.setItem(idx, 1, QTableWidgetItem(r["type"]))
            self._table.setItem(idx, 2, QTableWidgetItem(r["size"]))
            self._table.setItem(idx, 3, QTableWidgetItem(r["modified"]))
            self._table.setItem(idx, 4, QTableWidgetItem(r["location"]))

    # ---- Selection Helpers --------------------------------------------------
    def _selected_entry(self) -> tuple[str, bool]:
        row = self._table.currentRow()
        if row < 0:
            return "", False
        item = self._table.item(row, 0)
        if not item:
            return "", False
        return str(item.data(Qt.UserRole) or ""), bool(item.data(Qt.UserRole + 1))

    def _on_double_click(self, item: QTableWidgetItem) -> None:
        row = item.row()
        first = self._table.item(row, 0)
        if not first:
            return
        full_path = str(first.data(Qt.UserRole) or "")
        is_dir = bool(first.data(Qt.UserRole + 1))
        if is_dir:
            self.load_directory(full_path)
        else:
            self._open_path(full_path)

    def _show_context_menu(self, pos) -> None:
        full_path, is_dir = self._selected_entry()
        if not full_path:
            return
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
        act_open = menu.addAction("Open" if not is_dir else "Open Folder")
        act_rename = menu.addAction("Rename")
        act_move = menu.addAction("Move to...")
        act_explorer = menu.addAction("Show in Windows Explorer")
        menu.addSeparator()
        act_delete = menu.addAction("Delete")

        chosen = menu.exec_(self._table.viewport().mapToGlobal(pos))
        if chosen == act_open:
            if is_dir:
                self.load_directory(full_path)
            else:
                self._open_path(full_path)
        elif chosen == act_rename:
            self._rename_selected()
        elif chosen == act_move:
            self._move_selected()
        elif chosen == act_explorer:
            from modules.file_manager import open_folder
            self._run_file_op(lambda: open_folder(os.path.dirname(full_path)))
        elif chosen == act_delete:
            self._delete_selected()

    # ---- CRUD Operations (via modules/file_manager.py) ----------------------
    def _run_file_op(self, fn, track_path: str = "", refresh_after: bool = True) -> None:
        if self._op_worker is not None and self._op_worker.isRunning():
            self.notify.emit("Another file operation is already running.", "warning")
            return
        self._set_loading(True)
        worker = _FileOpWorker(fn, track_path, self)

        def _done(msg: str, is_err: bool, opened: str):
            self._set_loading(False)
            self._op_worker = None
            clean = msg.splitlines()[0][:140]
            self.notify.emit(clean, "error" if is_err else "success")
            if opened:
                self._add_recent_file(opened)
            if refresh_after and not is_err:
                self._refresh()

        worker.finished_op.connect(_done)
        worker.finished.connect(worker.deleteLater)
        self._op_worker = worker
        worker.start()

    def _open_path(self, full_path: str) -> None:
        from modules.file_manager import open_file
        if not os.path.exists(full_path):
            self.notify.emit(f"File not found: {full_path}", "error")
            return
        self._run_file_op(lambda: open_file(full_path), track_path=full_path, refresh_after=False)

    def _open_selected_or_pick(self) -> None:
        full_path, is_dir = self._selected_entry()
        if full_path:
            if is_dir:
                self.load_directory(full_path)
            else:
                self._open_path(full_path)
            return
        picked, _ = QFileDialog.getOpenFileName(self, "Open File", self._current_dir)
        if picked:
            self._open_path(picked)

    def _create_file_prompt(self) -> None:
        dlg = _TextPromptDialog("Create New File", "Enter filename (created in current directory):", "notes.txt", "Create File", self)
        if dlg.exec_() != dlg.Accepted or not dlg.value():
            return
        name = dlg.value()
        target = name if os.path.isabs(name) else os.path.join(self._current_dir, name)
        if os.path.exists(target):
            self.notify.emit(f"Refusing to overwrite existing file: {os.path.basename(target)}", "warning")
            return

        from modules.execution_module import memory
        from modules.file_manager import create_file

        def _op():
            res = create_file(target)
            memory.update("created", "file", target)
            return res

        self._run_file_op(_op, track_path=target)

    def _create_folder_prompt(self) -> None:
        dlg = _TextPromptDialog("Create New Folder", "Enter folder name (created in current directory):", "new_folder", "Create Folder", self)
        if dlg.exec_() != dlg.Accepted or not dlg.value():
            return
        name = dlg.value()
        target = name if os.path.isabs(name) else os.path.join(self._current_dir, name)
        if os.path.exists(target):
            self.notify.emit(f"Folder already exists: {os.path.basename(target)}", "warning")
            return

        from modules.execution_module import memory
        from modules.file_manager import create_folder

        def _op():
            res = create_folder(target)
            memory.update("created", "folder", target)
            return res

        self._run_file_op(_op)

    def _rename_selected(self) -> None:
        full_path, is_dir = self._selected_entry()
        if not full_path:
            self.notify.emit("Select a file or folder to rename.", "warning")
            return
        old_name = os.path.basename(full_path)
        dlg = _TextPromptDialog("Rename Item", f"Rename '{old_name}' to:", old_name, "Rename", self)
        if dlg.exec_() != dlg.Accepted or not dlg.value() or dlg.value() == old_name:
            return
        new_path = os.path.join(os.path.dirname(full_path), dlg.value())
        if os.path.exists(new_path):
            self.notify.emit(f"Target already exists: {dlg.value()}", "warning")
            return

        from modules.file_manager import rename_file, rename_folder
        fn = (lambda: rename_folder(full_path, new_path)) if is_dir else (lambda: rename_file(full_path, new_path))
        self._run_file_op(fn)

    def _move_selected(self) -> None:
        full_path, _is_dir = self._selected_entry()
        if not full_path:
            self.notify.emit("Select a file or folder to move.", "warning")
            return
        dest_dir = QFileDialog.getExistingDirectory(self, "Select Destination Folder", self._current_dir)
        if not dest_dir:
            return
        dest_path = os.path.join(dest_dir, os.path.basename(full_path))
        if os.path.exists(dest_path):
            self.notify.emit(f"Destination already has '{os.path.basename(full_path)}'.", "warning")
            return

        from modules.file_manager import move_file
        self._run_file_op(lambda: move_file(full_path, dest_dir))

    def _delete_selected(self) -> None:
        full_path, is_dir = self._selected_entry()
        if not full_path:
            self.notify.emit("Select a file or folder to delete.", "warning")
            return
        name = os.path.basename(full_path)
        kind = "folder and all its contents" if is_dir else "file"
        dlg = ConfirmationDialog(
            "Confirm Permanent Deletion",
            f"Permanently delete {kind} '{name}'?\n\nThis action cannot be undone.",
            confirm_text="Delete",
            danger=True,
            parent=self.window(),
        )
        if dlg.exec_() != dlg.Accepted:
            return

        from modules.file_manager import delete_file, delete_folder
        fn = (lambda: delete_folder(full_path)) if is_dir else (lambda: delete_file(full_path))
        self._run_file_op(fn)

    def _undo_last(self) -> None:
        from modules.execution_module import memory
        from modules.file_manager import undo_last_creation
        self._run_file_op(lambda: undo_last_creation(memory))
