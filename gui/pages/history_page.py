# -*- coding: utf-8 -*-
"""History Workspace — persistent SQLite command_log viewer with summary stats, filters, and detail inspector."""

from PyQt5.QtCore import QEasingCurve, QPropertyAnimation, Qt, QThread, pyqtSignal
from PyQt5.QtGui import QColor, QFont
from PyQt5.QtWidgets import (
    QComboBox,
    QGraphicsDropShadowEffect,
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
    EmptyState,
    PageHeader,
    SecondaryButton,
)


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


class _HistoryLoadWorker(QThread):
    """Loads SQLite command_log rows and aggregate stats off the UI thread."""

    loaded = pyqtSignal(list, dict, str)  # rows, stats, error_msg

    def run(self):
        try:
            from modules.db_manager import get_command_stats, get_recent_commands
            rows = get_recent_commands(250)
            stats = get_command_stats()
            self.loaded.emit(rows, stats, "")
        except Exception as ex:
            self.loaded.emit([], {}, str(ex))


class HistoryPage(QScrollArea):
    """Persistent SQLite command_log viewer for ManTra Obsidian Studio."""

    notify = pyqtSignal(str, str)  # message, level

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)

        self._all_rows: list[dict] = []
        self._filtered_rows: list[dict] = []
        self._load_worker = None
        self._pending_refresh = False

        container = QWidget()
        container.setStyleSheet("background: transparent;")
        self.setWidget(container)

        self._root = QVBoxLayout(container)
        self._root.setContentsMargins(24, 16, 24, 24)
        self._root.setSpacing(12)

        self._build_header()
        self._build_summary_row()
        self._build_filter_card()
        self._build_table_and_inspector()

        self.refresh_history()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self.refresh_history()

    def hideEvent(self, event) -> None:
        super().hideEvent(event)
        if self._load_worker is not None and self._load_worker.isRunning():
            self._load_worker.wait(500)

    def cleanup(self) -> None:
        self._pending_refresh = False
        if self._load_worker is not None and self._load_worker.isRunning():
            self._load_worker.wait(1500)

    # ---- Header -------------------------------------------------------------
    def _build_header(self) -> None:
        header = PageHeader(
            "Command History",
            "Persistent execution audit trail, filtering, and command inspection backed by SQLite.",
        )
        ref_btn = SecondaryButton("Refresh")
        ref_btn.clicked.connect(self.refresh_history)
        self._clr_btn = SecondaryButton("Clear History", danger=True)
        self._clr_btn.setEnabled(False)
        self._clr_btn.clicked.connect(self.clear_history)

        header.add_action(ref_btn)
        header.add_action(self._clr_btn)
        self._root.addWidget(header)

    # ---- Summary Stat Cards -------------------------------------------------
    def _build_summary_row(self) -> None:
        row = QHBoxLayout()
        row.setSpacing(12)

        self._stat_total_lbl = self._make_stat_card(row, "Total Commands", "0", AppTheme.TEXT_PRIMARY)
        self._stat_rate_lbl = self._make_stat_card(row, "Success Rate", "—", AppTheme.ACCENT_PRIMARY)
        self._stat_lat_lbl = self._make_stat_card(row, "Avg Latency", "—", AppTheme.ACCENT_SECONDARY)
        self._stat_fail_lbl = self._make_stat_card(row, "Failed / Blocked", "0", AppTheme.WARNING)

        self._root.addLayout(row)

    @staticmethod
    def _make_stat_card(parent_row: QHBoxLayout, title: str, initial: str, accent: str) -> QLabel:
        card = CardFrame()
        card.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Maximum)
        lay = card.body_layout()
        lay.setContentsMargins(16, 12, 16, 12)
        lay.setSpacing(4)

        k_lbl = QLabel(title)
        k_lbl.setStyleSheet(f"color: {AppTheme.TEXT_SECONDARY}; font-size: 11px; background: transparent;")
        v_lbl = QLabel(initial)
        v_lbl.setStyleSheet(
            f"color: {accent}; font-size: 20px; font-weight: 600; "
            f"font-family: {AppTheme.FONT_MONO}; background: transparent;"
        )
        lay.addWidget(k_lbl)
        lay.addWidget(v_lbl)
        parent_row.addWidget(card, 1)
        return v_lbl

    # ---- Filter Card --------------------------------------------------------
    def _build_filter_card(self) -> None:
        card = CardFrame("Search & Filters")
        card.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Maximum)
        lay = card.body_layout()
        lay.setContentsMargins(16, 12, 16, 10)
        lay.setSpacing(8)

        row = QHBoxLayout()
        row.setSpacing(8)

        self._search_inp = _SearchLineEdit("Search by command, entity, intent, or category...")
        self._search_inp.setFixedHeight(34)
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
        self._search_inp.textChanged.connect(self._apply_filters)

        combo_qss = f"""
            QComboBox {{
                background-color: {AppTheme.BACKGROUND};
                color: {AppTheme.TEXT_PRIMARY};
                border: 1px solid {AppTheme.BORDER};
                border-radius: {AppTheme.RADIUS_SM}px;
                padding: 0px 10px;
                font-size: 12px;
            }}
            QComboBox QAbstractItemView {{
                background-color: {AppTheme.SURFACE_ELEVATED};
                color: {AppTheme.TEXT_PRIMARY};
                selection-background-color: {AppTheme.BORDER};
            }}
        """

        self._status_filter = QComboBox()
        self._status_filter.setFixedHeight(34)
        self._status_filter.addItems(["All Statuses", "Success", "Blocked", "Cancelled", "Failed"])
        self._status_filter.setStyleSheet(combo_qss)
        self._status_filter.currentTextChanged.connect(self._apply_filters)

        self._category_filter = QComboBox()
        self._category_filter.setFixedHeight(34)
        self._category_filter.setMinimumWidth(145)
        self._category_filter.addItems([
            "All Categories",
            "App Management",
            "File Management",
            "System Control",
            "Automation",
            "Text & Input",
            "Safety / Negation",
            "Quick Action",
            "General",
        ])
        self._category_filter.setStyleSheet(combo_qss)
        self._category_filter.currentTextChanged.connect(self._apply_filters)

        self._intent_filter = QComboBox()
        self._intent_filter.setFixedHeight(34)
        self._intent_filter.setMinimumWidth(150)
        self._intent_filter.addItem("All Intents")
        self._intent_filter.setStyleSheet(combo_qss)
        self._intent_filter.currentTextChanged.connect(self._apply_filters)

        clear_f_btn = SecondaryButton("Reset")
        clear_f_btn.setFixedHeight(34)
        clear_f_btn.clicked.connect(self._reset_filters)

        row.addWidget(self._search_inp, 1)
        row.addWidget(self._status_filter)
        row.addWidget(self._category_filter)
        row.addWidget(self._intent_filter)
        row.addWidget(clear_f_btn)
        lay.addLayout(row)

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

        self._root.addWidget(card)

    # ---- Execution Table & Detail Inspector ---------------------------------
    def _build_table_and_inspector(self) -> None:
        table_card = CardFrame("Execution Records")
        table_card.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Expanding)
        lay = table_card.body_layout()
        lay.setContentsMargins(16, 12, 16, 14)
        lay.setSpacing(10)

        self._table = QTableWidget(0, 6)
        self._table.setHorizontalHeaderLabels([
            "Timestamp", "Command", "Intent", "Result / Target", "Status", "Latency"
        ])
        self._table.verticalHeader().setVisible(False)
        self._table.setEditTriggers(QTableWidget.NoEditTriggers)
        self._table.setSelectionBehavior(QTableWidget.SelectRows)
        self._table.setSelectionMode(QTableWidget.SingleSelection)
        self._table.setMinimumHeight(210)
        self._table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self._table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self._table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self._table.horizontalHeader().setSectionResizeMode(3, QHeaderView.Stretch)
        self._table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeToContents)
        self._table.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeToContents)
        self._table.itemSelectionChanged.connect(self._on_selection_changed)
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

        self._empty = EmptyState(
            "history",
            "No command history found",
            "Executed commands logged to SQLite command_log will appear here.",
        )
        self._empty.layout().setContentsMargins(20, 20, 20, 20)
        self._empty.setMinimumHeight(180)
        self._empty.setVisible(False)

        lay.addWidget(self._table, 1)
        lay.addWidget(self._empty, 1)
        self._root.addWidget(table_card, 1)

        # Command Detail Inspector Card
        insp_card = CardFrame("Command Inspector")
        insp_card.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Maximum)
        i_lay = insp_card.body_layout()
        i_lay.setContentsMargins(16, 12, 16, 12)
        i_lay.setSpacing(6)

        self._insp_placeholder = QLabel("Select any row in Execution Records to inspect its full SQLite record.")
        self._insp_placeholder.setStyleSheet(
            f"color: {AppTheme.TEXT_MUTED}; font-size: 12px; background: transparent;"
        )
        i_lay.addWidget(self._insp_placeholder)

        self._insp_grid = QWidget()
        self._insp_grid.setStyleSheet("background: transparent;")
        g_lay = QVBoxLayout(self._insp_grid)
        g_lay.setContentsMargins(0, 0, 0, 0)
        g_lay.setSpacing(5)

        self._insp_fields: dict[str, QLabel] = {}
        pairs = [
            ("Record ID", "id", "Timestamp", "timestamp"),
            ("Command", "action", "Category", "category"),
            ("Intent", "intent", "Status", "status"),
            ("Entity Type", "entity_type", "Target / Entity", "entity_value"),
            ("Latency", "latency", "", ""),
        ]
        for k1, f1, k2, f2 in pairs:
            r = QHBoxLayout()
            r.setSpacing(16)
            v1 = self._add_insp_pair(r, k1)
            self._insp_fields[f1] = v1
            if k2:
                v2 = self._add_insp_pair(r, k2)
                self._insp_fields[f2] = v2
            else:
                r.addStretch(1)
            g_lay.addLayout(r)

        self._insp_grid.setVisible(False)
        i_lay.addWidget(self._insp_grid)
        self._root.addWidget(insp_card)

    @staticmethod
    def _add_insp_pair(row: QHBoxLayout, title: str) -> QLabel:
        pair = QHBoxLayout()
        pair.setSpacing(8)
        k_lbl = QLabel(title)
        k_lbl.setFixedWidth(92)
        k_lbl.setStyleSheet(f"color: {AppTheme.TEXT_SECONDARY}; font-size: 11px; background: transparent;")
        v_lbl = QLabel("—")
        v_lbl.setWordWrap(True)
        v_lbl.setStyleSheet(
            f"color: {AppTheme.TEXT_PRIMARY}; font-size: 11px; "
            f"font-family: {AppTheme.FONT_MONO}; background: transparent;"
        )
        pair.addWidget(k_lbl, 0, Qt.AlignTop)
        pair.addWidget(v_lbl, 1)
        row.addLayout(pair, 1)
        return v_lbl

    # ---- Categorization & Status Helpers ------------------------------------
    @staticmethod
    def _derive_status(row: dict) -> tuple[str, str]:
        ok = row.get("success", 1) == 1
        action = str(row.get("action") or "")
        intent = str(row.get("intent") or "")
        if "blocked" in action.lower() or intent == "negated_negation":
            return "Blocked", AppTheme.WARNING
        if action.lower() == "cancelled" or intent.startswith("negated_"):
            return "Cancelled", AppTheme.WARNING
        if ok:
            return "Success", AppTheme.ACCENT_PRIMARY
        return "Failed", AppTheme.DANGER

    @staticmethod
    def _derive_category(row: dict) -> str:
        intent = str(row.get("intent") or "").lower()
        etype = str(row.get("entity_type") or "").lower()
        if intent.startswith("negated_") or "blocked" in str(row.get("action") or "").lower():
            return "Safety / Negation"
        if intent.startswith("quick_action"):
            return "Quick Action"
        if "app" in intent or etype == "app":
            return "App Management"
        if any(k in intent for k in ("file", "folder", "create", "delete", "rename", "move", "search")) or etype in ("file", "folder"):
            return "File Management"
        if any(k in intent for k in ("system", "volume", "lock", "sleep", "shutdown", "restart", "battery", "info")):
            return "System Control"
        if any(k in intent for k in ("macro", "ocr", "screen", "record")):
            return "Automation"
        if any(k in intent for k in ("type", "text", "write")) or etype == "text":
            return "Text & Input"
        return "General"

    @staticmethod
    def _format_target(row: dict, status_txt: str) -> str:
        ev = row.get("entity_value")
        if ev:
            return str(ev)
        if status_txt in ("Blocked", "Cancelled"):
            return f"{status_txt} by safety guard"
        return "Completed" if row.get("success", 1) == 1 else "Execution failed"

    # ---- Data Loading & Filtering -------------------------------------------
    def refresh_history(self) -> None:
        if self._load_worker is not None and self._load_worker.isRunning():
            self._pending_refresh = True
            return
        self._pending_refresh = False
        self._loading_bar.setRange(0, 0)
        worker = _HistoryLoadWorker(self)
        worker.loaded.connect(self._on_loaded)
        worker.finished.connect(worker.deleteLater)
        self._load_worker = worker
        worker.start()

    def _on_loaded(self, rows: list, stats: dict, err: str) -> None:
        self._loading_bar.setRange(0, 100)
        self._loading_bar.setValue(0)
        self._load_worker = None

        if err:
            self._pending_refresh = False
            self.notify.emit(f"Failed to load history: {err}", "error")
            return

        self._all_rows = rows
        self._clr_btn.setEnabled(len(rows) > 0)

        total = stats.get("total", 0)
        rate = stats.get("success_rate_pct")
        avg_lat = stats.get("avg_latency_ms")
        fail_cnt = stats.get("fail_count", 0)

        self._stat_total_lbl.setText(str(total))
        self._stat_rate_lbl.setText(f"{rate:.1f}%" if rate is not None else "—")
        self._stat_lat_lbl.setText(f"{avg_lat:.0f} ms" if avg_lat is not None else "—")
        self._stat_fail_lbl.setText(str(fail_cnt))

        current_int = self._intent_filter.currentText()
        intents = sorted({str(r.get("intent")) for r in rows if r.get("intent")})
        self._intent_filter.blockSignals(True)
        self._intent_filter.clear()
        self._intent_filter.addItem("All Intents")
        self._intent_filter.addItems(intents)
        idx = self._intent_filter.findText(current_int)
        self._intent_filter.setCurrentIndex(idx if idx >= 0 else 0)
        self._intent_filter.blockSignals(False)

        self._apply_filters()

        if self._pending_refresh:
            self._pending_refresh = False
            self.refresh_history()

    def _reset_filters(self) -> None:
        self._search_inp.clear()
        self._status_filter.setCurrentIndex(0)
        self._category_filter.setCurrentIndex(0)
        self._intent_filter.setCurrentIndex(0)

    def _apply_filters(self) -> None:
        q = self._search_inp.text().strip().lower()
        status_sel = self._status_filter.currentText()
        cat_sel = self._category_filter.currentText()
        intent_sel = self._intent_filter.currentText()

        filtered = []
        for r in self._all_rows:
            action = str(r.get("action") or "")
            entity = str(r.get("entity_value") or "")
            intent = str(r.get("intent") or "")
            category = self._derive_category(r)
            status_txt, status_col = self._derive_status(r)

            if q and (
                q not in action.lower()
                and q not in entity.lower()
                and q not in intent.lower()
                and q not in category.lower()
            ):
                continue
            if status_sel != "All Statuses" and status_txt != status_sel:
                continue
            if cat_sel != "All Categories" and category != cat_sel:
                continue
            if intent_sel != "All Intents" and intent != intent_sel:
                continue
            filtered.append((r, category, status_txt, status_col))

        self._filtered_rows = [item[0] for item in filtered]
        self._table.setRowCount(0)
        has_rows = len(filtered) > 0
        self._table.setVisible(has_rows)
        self._empty.setVisible(not has_rows)

        for r, _category, status_txt, status_col in filtered:
            idx = self._table.rowCount()
            self._table.insertRow(idx)
            lat = r.get("latency_ms")

            ts_item = QTableWidgetItem(str(r.get("timestamp", "")))
            ts_item.setFont(QFont(AppTheme.FONT_MONO, 9))
            cmd_item = QTableWidgetItem(str(r.get("action") or "—"))
            int_item = QTableWidgetItem(str(r.get("intent") or "—"))
            int_item.setFont(QFont(AppTheme.FONT_MONO, 9))
            tgt_item = QTableWidgetItem(self._format_target(r, status_txt))
            status_item = QTableWidgetItem(status_txt)
            status_item.setForeground(QColor(status_col))
            lat_item = QTableWidgetItem(f"{lat} ms" if lat is not None else "—")
            lat_item.setFont(QFont(AppTheme.FONT_MONO, 9))

            self._table.setItem(idx, 0, ts_item)
            self._table.setItem(idx, 1, cmd_item)
            self._table.setItem(idx, 2, int_item)
            self._table.setItem(idx, 3, tgt_item)
            self._table.setItem(idx, 4, status_item)
            self._table.setItem(idx, 5, lat_item)

        if has_rows:
            self._table.selectRow(0)
        else:
            self._clear_inspector()

    def _on_selection_changed(self) -> None:
        sel = self._table.selectedItems()
        if not sel:
            self._clear_inspector()
            return
        row_idx = sel[0].row()
        if row_idx < 0 or row_idx >= len(self._filtered_rows):
            self._clear_inspector()
            return

        r = self._filtered_rows[row_idx]
        status_txt, status_col = self._derive_status(r)
        lat = r.get("latency_ms")

        self._insp_fields["id"].setText(str(r.get("id", "—")))
        self._insp_fields["timestamp"].setText(str(r.get("timestamp", "—")))
        self._insp_fields["action"].setText(str(r.get("action") or "—"))
        self._insp_fields["category"].setText(self._derive_category(r))
        self._insp_fields["intent"].setText(str(r.get("intent") or "—"))
        self._insp_fields["status"].setText(status_txt)
        self._insp_fields["status"].setStyleSheet(
            f"color: {status_col}; font-size: 11px; font-weight: 600; "
            f"font-family: {AppTheme.FONT_MONO}; background: transparent;"
        )
        self._insp_fields["entity_type"].setText(str(r.get("entity_type") or "—"))
        self._insp_fields["entity_value"].setText(self._format_target(r, status_txt))
        self._insp_fields["latency"].setText(f"{lat} ms" if lat is not None else "—")

        self._insp_placeholder.setVisible(False)
        self._insp_grid.setVisible(True)

    def _clear_inspector(self) -> None:
        self._insp_grid.setVisible(False)
        self._insp_placeholder.setVisible(True)

    def clear_history(self) -> None:
        if not self._all_rows:
            return
        dlg = ConfirmationDialog(
            "Clear Persistent Command History",
            "Permanently delete all records from SQLite command_log?\n\nTemporary session context memory will not be cleared.",
            confirm_text="Clear History",
            danger=True,
            parent=self.window(),
        )
        if dlg.exec_() != dlg.Accepted:
            return
        try:
            from modules.db_manager import _execute
            _execute("DELETE FROM command_log")
            self.notify.emit("Persistent command history cleared.", "success")
            self.refresh_history()
        except Exception as ex:
            self.notify.emit(f"Failed to clear history: {ex}", "error")
