# -*- coding: utf-8 -*-
"""Intelligence & Memory Workspace — 7-Stage NLP Pipeline Inspector, MemoryBank, CorrectionStore, and Activity."""

from PyQt5.QtCore import QEasingCurve, QPropertyAnimation, Qt, QThread, pyqtSignal
from PyQt5.QtGui import QColor
from PyQt5.QtWidgets import (
    QComboBox,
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


class _InspectWorker(QThread):
    """Runs read-only 7-stage NLP + Intent inspection off the UI thread (never executes commands)."""

    inspected = pyqtSignal(dict, str)  # result_dict, error_msg

    def __init__(self, command_text: str, parent=None):
        super().__init__(parent)
        self._cmd = command_text

    def run(self):
        try:
            from modules.entity_aware_intent import hybrid_predict, normalize_utterance
            from modules.intent_module import (
                _check_corrections,
                _load_model,
                detect_intent,
            )
            from modules.nlp_module import process_command

            parsed = process_command(self._cmd)
            normalized, norm_entities = normalize_utterance(self._cmd)
            intent = detect_intent(parsed)

            override = _check_corrections(parsed.get("cleaned") or self._cmd)
            source = "Adaptive CorrectionStore (rapidfuzz >= 85, freq >= 2)"
            score_str = "Override"
            if not override:
                try:
                    model = _load_model()
                    from modules import intent_module as im
                    _h_int, _h_ent, conf = hybrid_predict(
                        parsed.get("cleaned") or self._cmd,
                        model,
                        im._intent_embeddings,
                        im._intent_labels,
                    )
                    source = "all-MiniLM-L6-v2 (Entity-Aware Cosine)"
                    score_str = f"{conf:.3f}"
                except Exception:
                    source = "Keyword Fallback"
                    score_str = "Unavailable"

            if parsed.get("negated"):
                source = f"Negation Gate -> {source}"

            merged_entities = dict(parsed.get("entities") or {})
            for k, v in norm_entities.items():
                if v and not merged_entities.get(k):
                    merged_entities[k] = v

            self.inspected.emit({
                "raw": parsed.get("raw", self._cmd),
                "cleaned": parsed.get("cleaned", self._cmd.strip().lower()),
                "normalized": normalized,
                "intent": intent,
                "source": source,
                "score": score_str,
                "negated": parsed.get("negated", False),
                "negation_target": parsed.get("negation_target"),
                "entities": merged_entities,
                "keywords": parsed.get("keywords", []),
            }, "")
        except Exception as ex:
            self.inspected.emit({}, str(ex))


class IntelligencePage(QScrollArea):
    """Complete Intelligence & Memory workspace connected to ManTra's NLP, Memory, and Learning backends."""

    notify = pyqtSignal(str, str)  # message, level

    _EXAMPLES = [
        "open spotify",
        "don't delete report.txt",
        "system info",
        "create folder backup",
    ]

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)

        self._inspect_worker = None

        container = QWidget()
        container.setStyleSheet("background: transparent;")
        self.setWidget(container)

        self._root = QVBoxLayout(container)
        self._root.setContentsMargins(24, 16, 24, 24)
        self._root.setSpacing(12)

        self._build_header()
        self._build_stats_row()
        self._build_overview_card()
        self._build_inspector_card()
        self._build_memory_learning_row()
        self._build_activity_card()

        self.refresh_all()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self.refresh_all()

    def hideEvent(self, event) -> None:
        super().hideEvent(event)
        if self._inspect_worker is not None and self._inspect_worker.isRunning():
            self._inspect_worker.wait(500)

    def cleanup(self) -> None:
        if self._inspect_worker is not None and self._inspect_worker.isRunning():
            self._inspect_worker.wait(2000)

    # ---- Header -------------------------------------------------------------
    def _build_header(self) -> None:
        header = PageHeader(
            "Intelligence & Memory",
            "Inspect offline NLP pipeline stages, contextual memory, adaptive learning, and activity logs.",
        )
        ref_btn = SecondaryButton("Refresh")
        ref_btn.clicked.connect(self.refresh_all)
        header.add_action(ref_btn)
        self._root.addWidget(header)

    # ---- Intelligence Statistics Strip --------------------------------------
    def _build_stats_row(self) -> None:
        row = QHBoxLayout()
        row.setSpacing(12)

        self._stat_corr_lbl = self._make_stat_card(row, "Total Corrections", "0", AppTheme.ACCENT_PRIMARY)
        self._stat_override_lbl = self._make_stat_card(row, "Active Overrides (freq >= 2)", "0", AppTheme.ACCENT_SECONDARY)
        self._stat_mem_lbl = self._make_stat_card(row, "Memory Entries", "0 / 10", AppTheme.TEXT_PRIMARY)
        self._stat_model_lbl = self._make_stat_card(row, "Embedding Model", "all-MiniLM-L6-v2", AppTheme.TEXT_PRIMARY, small=True)

        self._root.addLayout(row)

    @staticmethod
    def _make_stat_card(parent_row: QHBoxLayout, title: str, initial: str, accent: str, small: bool = False) -> QLabel:
        card = CardFrame()
        card.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Maximum)
        lay = card.body_layout()
        lay.setContentsMargins(16, 12, 16, 12)
        lay.setSpacing(4)

        k_lbl = QLabel(title)
        k_lbl.setStyleSheet(f"color: {AppTheme.TEXT_SECONDARY}; font-size: 11px; background: transparent;")
        v_lbl = QLabel(initial)
        fs = 14 if small else 20
        v_lbl.setStyleSheet(
            f"color: {accent}; font-size: {fs}px; font-weight: 600; "
            f"font-family: {AppTheme.FONT_MONO}; background: transparent;"
        )
        lay.addWidget(k_lbl)
        lay.addWidget(v_lbl)
        parent_row.addWidget(card, 1)
        return v_lbl

    # ---- Intelligence Overview ----------------------------------------------
    def _build_overview_card(self) -> None:
        card = CardFrame("Engine Health")
        card.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Maximum)
        grid = QGridLayout()
        grid.setSpacing(8)

        self._nlp_pill = StatusIndicator("Checking...", "offline")
        self._emb_pill = StatusIndicator("Checking...", "offline")
        self._intent_pill = StatusIndicator("Checking...", "offline")
        self._learn_pill = StatusIndicator("Checking...", "offline")
        self._mem_pill = StatusIndicator("Checking...", "offline")

        items = [
            ("NLP Engine (spaCy)", self._nlp_pill),
            ("Embedding Model (MiniLM)", self._emb_pill),
            ("Intent Classification", self._intent_pill),
            ("Adaptive Learning", self._learn_pill),
            ("Contextual Memory", self._mem_pill),
        ]
        for idx, (label_txt, pill) in enumerate(items):
            cell = QWidget()
            cell.setStyleSheet(f"""
                background-color: {AppTheme.BACKGROUND};
                border: 1px solid {AppTheme.BORDER_SUBTLE};
                border-radius: {AppTheme.RADIUS_SM}px;
            """)
            c_lay = QHBoxLayout(cell)
            c_lay.setContentsMargins(12, 7, 12, 7)
            lbl = QLabel(label_txt)
            lbl.setStyleSheet(f"color: {AppTheme.TEXT_SECONDARY}; font-size: 12px; border: none; background: transparent;")
            c_lay.addWidget(lbl)
            c_lay.addStretch()
            c_lay.addWidget(pill)
            grid.addWidget(cell, idx // 3, idx % 3)

        card.body_layout().addLayout(grid)
        self._root.addWidget(card)

    # ---- 7-Stage NLP Pipeline Inspector -------------------------------------
    def _build_inspector_card(self) -> None:
        card = CardFrame("NLP Pipeline Inspector (Analysis Only — Does Not Execute)")
        card.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Maximum)
        lay = card.body_layout()

        in_row = QHBoxLayout()
        in_row.setSpacing(8)
        self._inspect_inp = _FocusLineEdit("Enter a command to inspect (e.g. 'don't delete report.txt', 'open spotify')...")
        self._inspect_inp.setFixedHeight(36)
        self._inspect_inp.setStyleSheet(f"""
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
        self._inspect_inp.returnPressed.connect(self.inspect_command)

        self._inspect_btn = PrimaryButton("Inspect Command")
        self._inspect_btn.setFixedHeight(36)
        self._inspect_btn.clicked.connect(self.inspect_command)

        in_row.addWidget(self._inspect_inp, 1)
        in_row.addWidget(self._inspect_btn)
        lay.addLayout(in_row)

        # Representative example buttons
        ex_row = QHBoxLayout()
        ex_row.setSpacing(6)
        ex_lbl = QLabel("Examples:")
        ex_lbl.setStyleSheet(f"color: {AppTheme.TEXT_MUTED}; font-size: 11px; background: transparent;")
        ex_row.addWidget(ex_lbl)
        for sample in self._EXAMPLES:
            btn = SecondaryButton(sample)
            btn.setFixedHeight(26)
            btn.clicked.connect(lambda _=False, s=sample: self._run_example(s))
            ex_row.addWidget(btn)
        ex_row.addStretch()
        lay.addLayout(ex_row)

        self._inspect_bar = QProgressBar()
        self._inspect_bar.setRange(0, 100)
        self._inspect_bar.setValue(0)
        self._inspect_bar.setFixedHeight(2)
        self._inspect_bar.setTextVisible(False)
        self._inspect_bar.setStyleSheet(f"""
            QProgressBar {{ background-color: transparent; border: none; }}
            QProgressBar::chunk {{ background-color: {AppTheme.ACCENT_PRIMARY}; border-radius: 1px; }}
        """)
        lay.addWidget(self._inspect_bar)

        res_grid = QGridLayout()
        res_grid.setSpacing(8)
        self._ins_fields: dict[str, QLabel] = {}
        stage_defs = [
            ("raw",      "1. User Input"),
            ("preproc",  "2. Preprocessing & Normalization"),
            ("entities", "3. Entity Extraction (Type & Value)"),
            ("negation", "4. Negation Detection"),
            ("intent",   "5. Intent Classification"),
            ("score",    "6. Confidence / Match Score"),
            ("handoff",  "7. Execution Handoff (Dry-Run)"),
            ("keywords", "Protected Keywords"),
        ]
        for idx, (key, title) in enumerate(stage_defs):
            box = QWidget()
            box.setStyleSheet(f"""
                background-color: {AppTheme.BACKGROUND};
                border: 1px solid {AppTheme.BORDER_SUBTLE};
                border-radius: {AppTheme.RADIUS_SM}px;
            """)
            b_lay = QVBoxLayout(box)
            b_lay.setContentsMargins(10, 7, 10, 7)
            b_lay.setSpacing(2)
            t_lbl = QLabel(title)
            t_lbl.setStyleSheet(f"color: {AppTheme.TEXT_SECONDARY}; font-size: 11px; border: none; background: transparent;")
            v_lbl = QLabel("—")
            v_lbl.setWordWrap(True)
            v_lbl.setStyleSheet(
                f"color: {AppTheme.TEXT_PRIMARY}; font-size: 12px; "
                f"font-family: {AppTheme.FONT_MONO}; border: none; background: transparent;"
            )
            b_lay.addWidget(t_lbl)
            b_lay.addWidget(v_lbl)
            self._ins_fields[key] = v_lbl
            res_grid.addWidget(box, idx // 2, idx % 2)

        lay.addLayout(res_grid)
        self._root.addWidget(card)

    def _run_example(self, sample: str) -> None:
        self._inspect_inp.setText(sample)
        self.inspect_command()

    # ---- Contextual Memory + Adaptive Learning Row --------------------------
    def _build_memory_learning_row(self) -> None:
        row = QHBoxLayout()
        row.setSpacing(12)

        # Left: Contextual Memory
        mem_card = CardFrame("Contextual Memory (Temporary Session Window)")
        mem_card.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Expanding)
        m_lay = mem_card.body_layout()

        m_top = QHBoxLayout()
        self._mem_usage_lbl = QLabel("Capacity: 0 / 10 slots   ·   Persistent SQLite history is unaffected by clearing.")
        self._mem_usage_lbl.setWordWrap(True)
        self._mem_usage_lbl.setStyleSheet(
            f"color: {AppTheme.TEXT_SECONDARY}; font-size: 11px; background: transparent;"
        )
        self._clr_mem_btn = SecondaryButton("Clear Memory", danger=True)
        self._clr_mem_btn.setFixedHeight(30)
        self._clr_mem_btn.setEnabled(False)
        self._clr_mem_btn.clicked.connect(self.clear_context_memory)
        m_top.addWidget(self._mem_usage_lbl, 1)
        m_top.addWidget(self._clr_mem_btn)
        m_lay.addLayout(m_top)

        self._pronoun_lbl = QLabel("Pronoun Refs: No active reference")
        self._pronoun_lbl.setWordWrap(True)
        self._pronoun_lbl.setStyleSheet(
            f"color: {AppTheme.ACCENT_PRIMARY}; font-size: 11px; "
            f"font-family: {AppTheme.FONT_MONO}; background: transparent;"
        )
        m_lay.addWidget(self._pronoun_lbl)

        self._mem_table = self._make_table(["Action", "Type", "Target", "Time"])
        self._mem_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self._mem_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self._mem_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self._mem_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)

        self._mem_empty = EmptyState(
            "intelligence",
            "Contextual memory is empty",
            "Execute commands to populate the 10-slot rolling context window for pronoun resolution.",
        )
        self._mem_empty.layout().setContentsMargins(20, 16, 20, 16)
        self._mem_empty.setMinimumHeight(180)
        self._mem_empty.setVisible(False)
        m_lay.addWidget(self._mem_table, 1)
        m_lay.addWidget(self._mem_empty, 1)

        # Right: Adaptive Learning
        learn_card = CardFrame("Adaptive Learning (CorrectionStore)")
        learn_card.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Expanding)
        l_lay = learn_card.body_layout()

        l_top = QHBoxLayout()
        self._learn_stats_lbl = QLabel("Stored Corrections: 0   ·   Active Overrides (freq >= 2): 0")
        self._learn_stats_lbl.setStyleSheet(
            f"color: {AppTheme.TEXT_SECONDARY}; font-size: 11px; background: transparent;"
        )
        self._del_corr_btn = SecondaryButton("Delete Selected", danger=True)
        self._del_corr_btn.setFixedHeight(30)
        self._del_corr_btn.setEnabled(False)
        self._del_corr_btn.clicked.connect(self.delete_selected_correction)
        l_top.addWidget(self._learn_stats_lbl, 1)
        l_top.addWidget(self._del_corr_btn)
        l_lay.addLayout(l_top)

        # Add Correction bar (backed by CorrectionStore.store_correction)
        add_r = QHBoxLayout()
        add_r.setSpacing(6)
        self._corr_utt_inp = _FocusLineEdit("Command utterance...")
        self._corr_utt_inp.setFixedHeight(30)
        self._corr_utt_inp.setStyleSheet(f"""
            QLineEdit {{
                background-color: {AppTheme.BACKGROUND};
                color: {AppTheme.TEXT_PRIMARY};
                border: 1px solid {AppTheme.BORDER};
                border-radius: {AppTheme.RADIUS_SM}px;
                padding: 0px 8px;
                font-family: {AppTheme.FONT_MONO};
                font-size: 11px;
            }}
        """)

        self._corr_intent_combo = QComboBox()
        self._corr_intent_combo.setFixedHeight(30)
        self._corr_intent_combo.setStyleSheet(f"""
            QComboBox {{
                background-color: {AppTheme.BACKGROUND};
                color: {AppTheme.TEXT_PRIMARY};
                border: 1px solid {AppTheme.BORDER};
                border-radius: {AppTheme.RADIUS_SM}px;
                padding: 0px 8px;
                font-size: 11px;
            }}
            QComboBox QAbstractItemView {{
                background-color: {AppTheme.SURFACE_ELEVATED};
                color: {AppTheme.TEXT_PRIMARY};
            }}
        """)
        try:
            from modules.intent_module import INTENT_EXAMPLES
            self._corr_intent_combo.addItems(sorted(INTENT_EXAMPLES.keys()))
        except Exception:
            self._corr_intent_combo.addItems(["open_app", "create_file", "delete_file", "get_system_info"])

        add_corr_btn = SecondaryButton("Store Correction")
        add_corr_btn.setFixedHeight(30)
        add_corr_btn.clicked.connect(self.add_correction_record)

        add_r.addWidget(self._corr_utt_inp, 1)
        add_r.addWidget(self._corr_intent_combo)
        add_r.addWidget(add_corr_btn)
        l_lay.addLayout(add_r)

        self._learn_table = self._make_table(["Utterance", "Wrong", "Correct", "Freq", "Last Seen"])
        self._learn_table.itemSelectionChanged.connect(self._sync_learning_controls)
        self._learn_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self._learn_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self._learn_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self._learn_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self._learn_table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeToContents)

        self._learn_empty = EmptyState(
            "intelligence",
            "No learned corrections yet",
            "Corrections stored via CorrectionStore appear here. Overrides activate at frequency >= 2.",
        )
        self._learn_empty.layout().setContentsMargins(20, 16, 20, 16)
        self._learn_empty.setMinimumHeight(160)
        self._learn_empty.setVisible(False)
        l_lay.addWidget(self._learn_table, 1)
        l_lay.addWidget(self._learn_empty, 1)

        row.addWidget(mem_card, 1)
        row.addWidget(learn_card, 1)
        self._root.addLayout(row, 1)

    # ---- Intelligence Activity ----------------------------------------------
    def _build_activity_card(self) -> None:
        card = CardFrame("Intelligence Activity (SQLite command_log)")
        card.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Expanding)
        lay = card.body_layout()

        self._act_table = self._make_table(["Timestamp", "Action", "Entity", "Type", "Intent", "Status", "Latency"])
        self._act_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self._act_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self._act_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self._act_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self._act_table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeToContents)
        self._act_table.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeToContents)
        self._act_table.horizontalHeader().setSectionResizeMode(6, QHeaderView.ResizeToContents)

        self._act_empty = EmptyState(
            "history",
            "No logged intelligence activity",
            "Executed commands and latencies recorded in SQLite command_log will appear here.",
        )
        self._act_empty.setVisible(False)

        lay.addWidget(self._act_table, 1)
        lay.addWidget(self._act_empty, 1)
        self._root.addWidget(card, 1)

    @staticmethod
    def _make_table(headers: list[str]) -> QTableWidget:
        tbl = QTableWidget(0, len(headers))
        tbl.setHorizontalHeaderLabels(headers)
        tbl.verticalHeader().setVisible(False)
        tbl.setEditTriggers(QTableWidget.NoEditTriggers)
        tbl.setSelectionBehavior(QTableWidget.SelectRows)
        tbl.setSelectionMode(QTableWidget.SingleSelection)
        tbl.setMinimumHeight(140)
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

    # ---- Refresh & Actions --------------------------------------------------
    def refresh_all(self) -> None:
        self._refresh_overview_statuses()
        self._refresh_memory()
        self._refresh_learning()
        self._refresh_activity()

    def _refresh_overview_statuses(self) -> None:
        try:
            import importlib.util
            from modules import intent_module, nlp_module

            if nlp_module._nlp is not None:
                self._nlp_pill.set_status("Online (Loaded)", "ready")
            elif importlib.util.find_spec("spacy") is not None:
                self._nlp_pill.set_status("Lazy (Ready)", "offline")
            else:
                self._nlp_pill.set_status("Unavailable", "error")

            if intent_module._model is not None:
                self._emb_pill.set_status("Online (Loaded)", "ready")
                self._stat_model_lbl.setText("all-MiniLM-L6-v2 (Loaded)")
            elif importlib.util.find_spec("sentence_transformers") is not None:
                self._emb_pill.set_status("Lazy (Ready)", "offline")
                self._stat_model_lbl.setText("all-MiniLM-L6-v2 (Lazy)")
            else:
                self._emb_pill.set_status("Unavailable", "error")
                self._stat_model_lbl.setText("Unavailable")

            if nlp_module._nlp is not None and intent_module._model is not None:
                self._intent_pill.set_status("Online (Verified)", "ready")
            elif hasattr(intent_module, "detect_intent"):
                self._intent_pill.set_status("Standby (Lazy)", "offline")
            else:
                self._intent_pill.set_status("Unavailable", "error")
        except Exception:
            self._nlp_pill.set_status("Error", "error")
            self._emb_pill.set_status("Error", "error")
            self._intent_pill.set_status("Error", "error")

    def _refresh_memory(self) -> None:
        try:
            from modules.execution_module import memory

            items = memory.get_recent(10)
            used = len(items)
            self._mem_pill.set_status(f"Online ({used}/10)", "ready")
            self._stat_mem_lbl.setText(f"{used} / 10")
            self._mem_usage_lbl.setText(
                f"Capacity: {used} / 10 slots   ·   Persistent SQLite history is unaffected by clearing."
            )

            p_it = memory.resolve_pronoun("it")
            p_file = memory.resolve_pronoun("the file")
            p_app = memory.resolve_pronoun("the app")
            p_folder = memory.resolve_pronoun("the folder")
            if not (p_it or p_file or p_app or p_folder):
                self._pronoun_lbl.setText("Pronoun Refs: No active reference")
            else:
                self._pronoun_lbl.setText(
                    f"Pronoun Refs: it → {p_it or '—'}   |   "
                    f"the file → {p_file or '—'}   |   "
                    f"the app → {p_app or '—'}   |   "
                    f"the folder → {p_folder or '—'}"
                )

            self._mem_table.setRowCount(0)
            self._mem_table.setVisible(used > 0)
            self._mem_empty.setVisible(used == 0)
            self._clr_mem_btn.setEnabled(used > 0)

            for entry in reversed(items):
                idx = self._mem_table.rowCount()
                self._mem_table.insertRow(idx)
                self._mem_table.setItem(idx, 0, QTableWidgetItem(str(entry.get("action", ""))))
                self._mem_table.setItem(idx, 1, QTableWidgetItem(str(entry.get("entity_type", ""))))
                self._mem_table.setItem(idx, 2, QTableWidgetItem(str(entry.get("entity_value", ""))))
                self._mem_table.setItem(idx, 3, QTableWidgetItem(str(entry.get("timestamp", ""))[-8:]))
        except Exception as ex:
            self._mem_pill.set_status("Error", "error")
            self.notify.emit(f"Failed to read context memory: {ex}", "error")

    def _refresh_learning(self) -> None:
        try:
            from modules.intent_module import _correction_store

            rows = _correction_store.get_all_corrections()
            active = sum(1 for r in rows if int(r.get("frequency") or 0) >= 2)
            self._learn_pill.set_status(f"Online ({len(rows)})", "ready")
            self._stat_corr_lbl.setText(str(len(rows)))
            self._stat_override_lbl.setText(str(active))
            self._learn_stats_lbl.setText(
                f"Stored Corrections: {len(rows)}   ·   Active Overrides (freq >= 2): {active}"
            )

            self._learn_table.setRowCount(0)
            self._learn_table.setVisible(len(rows) > 0)
            self._learn_empty.setVisible(len(rows) == 0)

            for r in rows:
                idx = self._learn_table.rowCount()
                self._learn_table.insertRow(idx)
                u_item = QTableWidgetItem(str(r.get("utterance", "")))
                u_item.setData(Qt.UserRole, int(r.get("id", 0)))
                self._learn_table.setItem(idx, 0, u_item)
                self._learn_table.setItem(idx, 1, QTableWidgetItem(str(r.get("wrong_intent", "—"))))
                self._learn_table.setItem(idx, 2, QTableWidgetItem(str(r.get("correct_intent", ""))))
                self._learn_table.setItem(idx, 3, QTableWidgetItem(str(r.get("frequency", 1))))
                self._learn_table.setItem(idx, 4, QTableWidgetItem(str(r.get("last_seen", ""))))
            self._sync_learning_controls()
        except Exception as ex:
            self._learn_pill.set_status("Error", "error")
            self.notify.emit(f"Failed to read corrections: {ex}", "error")

    def _sync_learning_controls(self) -> None:
        has_sel = self._learn_table.rowCount() > 0 and self._learn_table.currentRow() >= 0
        self._del_corr_btn.setEnabled(has_sel)

    def add_correction_record(self) -> None:
        utterance = self._corr_utt_inp.text().strip()
        if not utterance:
            self.notify.emit("Enter a command utterance to store a correction.", "warning")
            return
        correct_intent = self._corr_intent_combo.currentText().strip()
        wrong_intent = self._ins_fields["intent"].text().split(" ")[0] if self._ins_fields["intent"].text() != "—" else "unknown"
        try:
            from modules.intent_module import _correction_store
            _correction_store.store_correction(utterance, wrong_intent, correct_intent)
            self._corr_utt_inp.clear()
            self._refresh_learning()
            self.notify.emit(f"Stored correction: '{utterance}' → {correct_intent}.", "success")
        except Exception as ex:
            self.notify.emit(f"Failed to store correction: {ex}", "error")

    def _refresh_activity(self) -> None:
        try:
            from modules.db_manager import get_recent_commands

            rows = get_recent_commands(15)
            self._act_table.setRowCount(0)
            self._act_table.setVisible(len(rows) > 0)
            self._act_empty.setVisible(len(rows) == 0)

            for r in rows:
                idx = self._act_table.rowCount()
                self._act_table.insertRow(idx)
                ok = r.get("success", 1) == 1
                action = str(r.get("action") or "—")
                intent = str(r.get("intent") or "—")
                lat = r.get("latency_ms")

                if "blocked" in action.lower() or intent == "negated_negation":
                    status_txt = "Blocked"
                    status_col = AppTheme.WARNING
                elif action.lower() == "cancelled" or intent.startswith("negated_"):
                    status_txt = "Cancelled"
                    status_col = AppTheme.WARNING
                elif ok:
                    status_txt = "Success"
                    status_col = AppTheme.ACCENT_PRIMARY
                else:
                    status_txt = "Failed"
                    status_col = AppTheme.DANGER

                status_item = QTableWidgetItem(status_txt)
                status_item.setForeground(QColor(status_col))

                self._act_table.setItem(idx, 0, QTableWidgetItem(str(r.get("timestamp", ""))))
                self._act_table.setItem(idx, 1, QTableWidgetItem(action))
                self._act_table.setItem(idx, 2, QTableWidgetItem(str(r.get("entity_value") or "—")))
                self._act_table.setItem(idx, 3, QTableWidgetItem(str(r.get("entity_type") or "—")))
                self._act_table.setItem(idx, 4, QTableWidgetItem(intent))
                self._act_table.setItem(idx, 5, status_item)
                self._act_table.setItem(idx, 6, QTableWidgetItem(f"{lat} ms" if lat is not None else "—"))
        except Exception as ex:
            self.notify.emit(f"Failed to load activity history: {ex}", "error")

    def inspect_command(self) -> None:
        cmd = self._inspect_inp.text().strip()
        if not cmd:
            self.notify.emit("Enter a command to inspect.", "warning")
            return
        if self._inspect_worker is not None and self._inspect_worker.isRunning():
            return

        self._inspect_btn.setEnabled(False)
        self._inspect_bar.setRange(0, 0)
        self._nlp_pill.set_status("Loading...", "busy")
        self._emb_pill.set_status("Loading...", "busy")

        worker = _InspectWorker(cmd, self)

        def _done(data: dict, err: str):
            self._inspect_worker = None
            self._inspect_btn.setEnabled(True)
            self._inspect_bar.setRange(0, 100)
            self._inspect_bar.setValue(0)
            self._refresh_overview_statuses()

            if err:
                self.notify.emit(f"Inspection error: {err}", "error")
                return

            self._ins_fields["raw"].setText(str(data.get("raw", "—")))
            cleaned = str(data.get("cleaned", "—"))
            norm = str(data.get("normalized", "—"))
            self._ins_fields["preproc"].setText(f"{cleaned}  →  {norm}")

            ents = data.get("entities") or {}
            ent_parts = [f"{k}={v}" for k, v in ents.items() if v]
            self._ins_fields["entities"].setText(", ".join(ent_parts) if ent_parts else "None")

            neg = data.get("negated", False)
            neg_tgt = data.get("negation_target")
            if neg and neg_tgt:
                self._ins_fields["negation"].setText(f"True (target: {neg_tgt}) — Execution Blocked")
            elif neg:
                self._ins_fields["negation"].setText("True — Execution Blocked")
            else:
                self._ins_fields["negation"].setText("False")

            intent = str(data.get("intent", "—"))
            source = str(data.get("source", "—"))
            self._ins_fields["intent"].setText(f"{intent}  ({source})")
            self._ins_fields["score"].setText(str(data.get("score", "—")))

            kws = data.get("keywords") or []
            self._ins_fields["keywords"].setText(", ".join(kws) if kws else "None")

            if neg or intent.startswith("negated_"):
                self._ins_fields["handoff"].setText("Blocked by Negation Gate (not executed)")
            else:
                self._ins_fields["handoff"].setText(f"Dry-run: execute_task('{intent}', {kws})")

            self.notify.emit(f"Inspected '{cmd}' (not executed).", "success")

        worker.inspected.connect(_done)
        worker.finished.connect(worker.deleteLater)
        self._inspect_worker = worker
        worker.start()

    def clear_context_memory(self) -> None:
        from modules.execution_module import memory

        if len(memory.get_recent(10)) == 0:
            self.notify.emit("Contextual memory is already empty.", "info")
            return

        dlg = ConfirmationDialog(
            "Clear Contextual Memory",
            "Clear the temporary 10-slot session context window?\n\nPersistent SQLite command history will NOT be deleted.",
            confirm_text="Clear Memory",
            danger=True,
            parent=self.window(),
        )
        if dlg.exec_() != dlg.Accepted:
            return

        with memory._lock:
            memory._memory.clear()
        self._refresh_memory()
        self.notify.emit("Temporary contextual memory cleared.", "success")

    def delete_selected_correction(self) -> None:
        row = self._learn_table.currentRow()
        if row < 0:
            self.notify.emit("Select a stored correction to delete.", "warning")
            return
        item = self._learn_table.item(row, 0)
        corr_id = int(item.data(Qt.UserRole) or 0)
        utterance = item.text()

        dlg = ConfirmationDialog(
            "Delete Stored Correction",
            f"Remove learned correction for '{utterance}'?",
            confirm_text="Delete",
            danger=True,
            parent=self.window(),
        )
        if dlg.exec_() != dlg.Accepted:
            return

        from modules.intent_module import _correction_store
        if _correction_store.delete_correction(corr_id):
            self._refresh_learning()
            self.notify.emit("Correction deleted.", "success")
        else:
            self.notify.emit("Correction not found.", "error")
