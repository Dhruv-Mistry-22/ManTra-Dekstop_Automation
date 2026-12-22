# -*- coding: utf-8 -*-
"""Voice Assistant workspace — Neural Voice Core, Voice Configuration, and Live Voice Activity."""

from datetime import datetime

from PyQt5.QtCore import Qt, QTimer, pyqtSignal
from PyQt5.QtGui import QColor, QFont
from PyQt5.QtWidgets import (
    QAbstractItemView,
    QBoxLayout,
    QComboBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QScrollArea,
    QSizePolicy,
    QSlider,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from gui.components import (
    AppTheme,
    CardFrame,
    EmptyState,
    NeuralCore,
    PageHeader,
    PrimaryButton,
    SecondaryButton,
    StatusIndicator,
)


class VoicePage(QScrollArea):
    """Dedicated Voice Assistant workspace for ManTra Obsidian Studio."""

    startRequested = pyqtSignal()
    stopRequested = pyqtSignal()
    notify = pyqtSignal(str, str)  # message, level

    _CATEGORY_COLORS = {
        "HEARD": AppTheme.ACCENT_PRIMARY,
        "CMD": AppTheme.ACCENT_SECONDARY,
        "RESULT": "#10B981",
        "ERROR": AppTheme.DANGER,
        "SYSTEM": AppTheme.WARNING,
    }

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)

        self._tts_enabled = True
        self._last_voice_state = "OFFLINE"
        self._last_is_running = False
        self._is_stacked = False

        container = QWidget()
        container.setStyleSheet("background: transparent;")
        self.setWidget(container)

        self._root = QVBoxLayout(container)
        self._root.setContentsMargins(24, 16, 24, 24)
        self._root.setSpacing(14)

        self._build_header()
        self._build_main_columns()
        self._build_activity_card()

        self._refresh_device_and_model_info()
        self._refresh_tts_info()

    # ---- Level 1: Compact Page Header ---------------------------------------
    def _build_header(self) -> None:
        header = PageHeader(
            "Voice Assistant",
            "Offline speech recognition and neural voice interface.",
        )
        self._header_pill = StatusIndicator("Offline", "offline")
        header.add_action(self._header_pill)
        self._root.addWidget(header)

    # ---- Level 2: Two-Column Main Workspace (60 / 40) -----------------------
    def _build_main_columns(self) -> None:
        self._columns_layout = QBoxLayout(QBoxLayout.LeftToRight)
        self._columns_layout.setSpacing(16)

        # Left Column (~60%): Neural Voice Console
        self._console_card = CardFrame("Neural Voice Core")
        self._console_card.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        c_lay = self._console_card.body_layout()
        c_lay.setContentsMargins(18, 14, 18, 16)
        c_lay.setSpacing(10)

        self._neural_core = NeuralCore()
        c_lay.addWidget(self._neural_core, 1)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)
        btn_row.addStretch()
        self._start_btn = PrimaryButton("Start Listening")
        self._start_btn.setFixedHeight(34)
        self._start_btn.clicked.connect(self.startRequested.emit)

        self._stop_btn = SecondaryButton("Stop Listening", danger=True)
        self._stop_btn.setFixedHeight(34)
        self._stop_btn.setEnabled(False)
        self._stop_btn.clicked.connect(self.stopRequested.emit)

        btn_row.addWidget(self._start_btn)
        btn_row.addWidget(self._stop_btn)
        btn_row.addStretch()
        c_lay.addLayout(btn_row)

        # Compact device & engine footer inside Neural Voice Core
        self._console_mic_lbl = QLabel("Checking...")
        self._console_model_lbl = QLabel("Checking...")
        for title, v_lbl in [
            ("Microphone", self._console_mic_lbl),
            ("Whisper Engine", self._console_model_lbl),
        ]:
            v_lbl.setStyleSheet(
                f"color: {AppTheme.TEXT_PRIMARY}; font-size: 11px; "
                f"font-family: {AppTheme.FONT_MONO}; background: transparent;"
            )
            line = QHBoxLayout()
            line.setSpacing(10)
            k_lbl = QLabel(title)
            k_lbl.setFixedWidth(104)
            k_lbl.setStyleSheet(
                f"color: {AppTheme.TEXT_SECONDARY}; font-size: 12px; background: transparent;"
            )
            line.addWidget(k_lbl)
            line.addWidget(v_lbl, 1)
            c_lay.addLayout(line)

        # Right Column (~40%): Stacked Speech Output + Audio Configuration
        self._right_col = QWidget()
        self._right_col.setStyleSheet("background: transparent;")
        r_lay = QVBoxLayout(self._right_col)
        r_lay.setContentsMargins(0, 0, 0, 0)
        r_lay.setSpacing(14)

        r_lay.addWidget(self._build_speech_output_card())
        r_lay.addWidget(self._build_audio_config_card())
        r_lay.addStretch(1)

        self._columns_layout.addWidget(self._console_card, 60)
        self._columns_layout.addWidget(self._right_col, 40)
        self._root.addLayout(self._columns_layout)

    def _build_speech_output_card(self) -> CardFrame:
        card = CardFrame("Speech Output")
        card.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Maximum)
        t_lay = card.body_layout()
        t_lay.setContentsMargins(18, 14, 18, 14)
        t_lay.setSpacing(10)

        t_top = QHBoxLayout()
        t_top.setSpacing(8)
        self._tts_toggle_btn = SecondaryButton("Disable TTS")
        self._tts_toggle_btn.setFixedHeight(30)
        self._tts_toggle_btn.clicked.connect(self._toggle_tts)

        test_btn = PrimaryButton("Test Speech")
        test_btn.setFixedHeight(30)
        test_btn.clicked.connect(self._test_speech)

        silence_btn = SecondaryButton("Silence Queue")
        silence_btn.setFixedHeight(30)
        silence_btn.clicked.connect(self._silence_tts)

        self._tts_pill = StatusIndicator("Enabled", "ready")

        t_top.addWidget(self._tts_toggle_btn)
        t_top.addWidget(test_btn)
        t_top.addWidget(silence_btn)
        t_top.addStretch()
        t_top.addWidget(self._tts_pill)
        t_lay.addLayout(t_top)

        slider_qss = f"""
            QSlider::groove:horizontal {{
                background: {AppTheme.BACKGROUND};
                border: 1px solid {AppTheme.BORDER_SUBTLE};
                height: 6px;
                border-radius: 3px;
            }}
            QSlider::sub-page:horizontal {{
                background: {AppTheme.ACCENT_PRIMARY};
                border-radius: 3px;
            }}
            QSlider::handle:horizontal {{
                background: {AppTheme.TEXT_PRIMARY};
                border: 1px solid {AppTheme.ACCENT_PRIMARY};
                width: 14px;
                height: 14px;
                margin: -5px 0;
                border-radius: 7px;
            }}
        """

        r_row = QHBoxLayout()
        r_row.setSpacing(10)
        r_lbl = QLabel("Speech Rate")
        r_lbl.setFixedWidth(96)
        r_lbl.setStyleSheet(f"color: {AppTheme.TEXT_SECONDARY}; font-size: 12px; background: transparent;")
        self._rate_slider = QSlider(Qt.Horizontal)
        self._rate_slider.setRange(80, 300)
        self._rate_slider.setValue(175)
        self._rate_slider.setStyleSheet(slider_qss)
        self._rate_slider.valueChanged.connect(self._on_rate_changed)
        self._rate_val_lbl = QLabel("175 WPM")
        self._rate_val_lbl.setFixedWidth(58)
        self._rate_val_lbl.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self._rate_val_lbl.setStyleSheet(
            f"color: {AppTheme.TEXT_PRIMARY}; font-size: 11px; font-family: {AppTheme.FONT_MONO}; background: transparent;"
        )
        r_row.addWidget(r_lbl)
        r_row.addWidget(self._rate_slider, 1)
        r_row.addWidget(self._rate_val_lbl)
        t_lay.addLayout(r_row)

        v_row = QHBoxLayout()
        v_row.setSpacing(10)
        v_lbl = QLabel("Speech Volume")
        v_lbl.setFixedWidth(96)
        v_lbl.setStyleSheet(f"color: {AppTheme.TEXT_SECONDARY}; font-size: 12px; background: transparent;")
        self._vol_slider = QSlider(Qt.Horizontal)
        self._vol_slider.setRange(0, 100)
        self._vol_slider.setValue(95)
        self._vol_slider.setStyleSheet(slider_qss)
        self._vol_slider.valueChanged.connect(self._on_volume_changed)
        self._vol_val_lbl = QLabel("95%")
        self._vol_val_lbl.setFixedWidth(58)
        self._vol_val_lbl.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self._vol_val_lbl.setStyleSheet(
            f"color: {AppTheme.TEXT_PRIMARY}; font-size: 11px; font-family: {AppTheme.FONT_MONO}; background: transparent;"
        )
        v_row.addWidget(v_lbl)
        v_row.addWidget(self._vol_slider, 1)
        v_row.addWidget(self._vol_val_lbl)
        t_lay.addLayout(v_row)

        return card

    def _build_audio_config_card(self) -> CardFrame:
        card = CardFrame("Audio Configuration")
        card.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Maximum)
        a_lay = card.body_layout()
        a_lay.setContentsMargins(18, 14, 18, 14)
        a_lay.setSpacing(8)

        self._cfg_mic_lbl = QLabel("Checking...")
        self._cfg_avail_lbl = QLabel("Checking...")
        self._cfg_model_lbl = QLabel("Checking...")
        self._cfg_mode_lbl = QLabel("Wake-word + follow-up (4s window)")
        self._cfg_wake_lbl = QLabel("—")
        self._cfg_wake_lbl.setWordWrap(True)

        for title, v_lbl in [
            ("Input Device", self._cfg_mic_lbl),
            ("Availability", self._cfg_avail_lbl),
            ("Whisper Model", self._cfg_model_lbl),
            ("Mode", self._cfg_mode_lbl),
            ("Wake Words", self._cfg_wake_lbl),
        ]:
            v_lbl.setStyleSheet(
                f"color: {AppTheme.TEXT_PRIMARY}; font-size: 11px; "
                f"font-family: {AppTheme.FONT_MONO}; background: transparent;"
            )
            line = QHBoxLayout()
            line.setSpacing(10)
            k_lbl = QLabel(title)
            k_lbl.setFixedWidth(96)
            k_lbl.setStyleSheet(
                f"color: {AppTheme.TEXT_SECONDARY}; font-size: 12px; background: transparent;"
            )
            line.addWidget(k_lbl, 0, Qt.AlignTop)
            line.addWidget(v_lbl, 1)
            a_lay.addLayout(line)

        vo_row = QHBoxLayout()
        vo_row.setSpacing(10)
        vo_lbl = QLabel("SAPI5 Voice")
        vo_lbl.setFixedWidth(96)
        vo_lbl.setStyleSheet(
            f"color: {AppTheme.TEXT_SECONDARY}; font-size: 12px; background: transparent;"
        )
        self._voice_combo = QComboBox()
        self._voice_combo.setEnabled(False)
        self._voice_combo.setToolTip(
            "Read-only: tts_module._tts_worker uses the default system SAPI5 voice."
        )
        self._voice_combo.setStyleSheet(f"""
            QComboBox {{
                background-color: {AppTheme.BACKGROUND};
                color: {AppTheme.TEXT_MUTED};
                border: 1px solid {AppTheme.BORDER_SUBTLE};
                border-radius: {AppTheme.RADIUS_SM}px;
                padding: 3px 10px;
                font-size: 11px;
            }}
        """)
        vo_row.addWidget(vo_lbl)
        vo_row.addWidget(self._voice_combo, 1)
        a_lay.addLayout(vo_row)

        return card

    # ---- Level 3: Structured Live Voice Activity ----------------------------
    def _build_activity_card(self) -> None:
        card = CardFrame("Live Voice Activity")
        card.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        lay = card.body_layout()
        lay.setContentsMargins(18, 14, 18, 14)
        lay.setSpacing(10)

        top = QHBoxLayout()
        sub = QLabel("Recognized speech, extracted commands and execution results.")
        sub.setStyleSheet(f"color: {AppTheme.TEXT_SECONDARY}; font-size: 12px; background: transparent;")
        self._clr_btn = SecondaryButton("Clear Log")
        self._clr_btn.setFixedHeight(30)
        self._clr_btn.setEnabled(False)
        self._clr_btn.clicked.connect(self.clear_log)
        top.addWidget(sub, 1)
        top.addWidget(self._clr_btn)
        lay.addLayout(top)

        self._activity_table = QTableWidget(0, 3)
        self._activity_table.setMinimumHeight(140)
        self._activity_table.setShowGrid(False)
        self._activity_table.setWordWrap(True)
        self._activity_table.setSelectionMode(QAbstractItemView.NoSelection)
        self._activity_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self._activity_table.setFocusPolicy(Qt.NoFocus)
        self._activity_table.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self._activity_table.verticalHeader().setVisible(False)
        self._activity_table.horizontalHeader().setVisible(False)
        self._activity_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Fixed)
        self._activity_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Fixed)
        self._activity_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self._activity_table.setColumnWidth(0, 96)
        self._activity_table.setColumnWidth(1, 84)
        self._activity_table.setStyleSheet(f"""
            QTableWidget {{
                background-color: {AppTheme.BACKGROUND};
                border: 1px solid {AppTheme.BORDER_SUBTLE};
                border-radius: {AppTheme.RADIUS_SM}px;
                color: {AppTheme.TEXT_PRIMARY};
                font-size: 12px;
                padding: 4px;
            }}
            QTableWidget::item {{
                padding: 6px 8px;
                border-bottom: 1px solid {AppTheme.BORDER_SUBTLE};
            }}
        """)

        self._log_empty = EmptyState(
            "voice",
            "No voice activity yet",
            "Click 'Start Listening' and say 'Hey ManTra' to see recognized speech, commands, and results.",
        )
        self._log_empty.layout().setContentsMargins(20, 14, 20, 14)
        self._log_empty.setMinimumHeight(140)
        self._activity_table.setVisible(False)

        lay.addWidget(self._activity_table, 1)
        lay.addWidget(self._log_empty, 1)
        self._root.addWidget(card, 1)

    # ---- Responsive Column Stacking -----------------------------------------
    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        w = self.viewport().width() if self.viewport() else self.width()
        should_stack = w < 940
        if should_stack != self._is_stacked:
            self._is_stacked = should_stack
            self._columns_layout.setDirection(
                QBoxLayout.TopToBottom if should_stack else QBoxLayout.LeftToRight
            )

    # ---- Subsystem Refreshers -----------------------------------------------
    def _refresh_device_and_model_info(self) -> None:
        try:
            from modules import input_module
            loaded = input_module._whisper_model is not None
            model_txt = f"Whisper {input_module.WHISPER_MODEL_SIZE} ({'Loaded' if loaded else 'Lazy — loads on listen'})"
            self._console_model_lbl.setText(model_txt)
            self._cfg_model_lbl.setText(model_txt)
            self._cfg_wake_lbl.setText(", ".join(input_module.WAKE_WORDS[:6]))
        except Exception:
            self._console_model_lbl.setText("Unavailable")
            self._cfg_model_lbl.setText("Unavailable")

        try:
            import sounddevice as sd
            default_in = sd.query_devices(kind="input")
            dev_name = str(default_in.get("name", "Default Input"))
            self._console_mic_lbl.setText(dev_name)
            self._cfg_mic_lbl.setText(dev_name)
            self._cfg_avail_lbl.setText("Available")
            self._cfg_avail_lbl.setStyleSheet(
                f"color: {AppTheme.ACCENT_PRIMARY}; font-size: 11px; "
                f"font-family: {AppTheme.FONT_MONO}; background: transparent;"
            )
        except Exception:
            self._console_mic_lbl.setText("No input device detected")
            self._cfg_mic_lbl.setText("No input device detected")
            self._cfg_avail_lbl.setText("Unavailable")
            self._cfg_avail_lbl.setStyleSheet(
                f"color: {AppTheme.DANGER}; font-size: 11px; "
                f"font-family: {AppTheme.FONT_MONO}; background: transparent;"
            )

    def _refresh_tts_info(self) -> None:
        try:
            from modules import tts_module
            cfg = tts_module._config
            self._tts_enabled = bool(cfg.get("enabled", True))
            self._rate_slider.blockSignals(True)
            self._rate_slider.setValue(int(cfg.get("rate", 175)))
            self._rate_slider.blockSignals(False)
            self._rate_val_lbl.setText(f"{self._rate_slider.value()} WPM")

            vol_pct = int(round(float(cfg.get("volume", 0.95)) * 100))
            self._vol_slider.blockSignals(True)
            self._vol_slider.setValue(vol_pct)
            self._vol_slider.blockSignals(False)
            self._vol_val_lbl.setText(f"{vol_pct}%")

            self._tts_pill.set_status(
                "Enabled" if self._tts_enabled else "Disabled",
                "ready" if self._tts_enabled else "offline",
            )
            self._tts_toggle_btn.setText("Disable TTS" if self._tts_enabled else "Enable TTS")
            self._rate_slider.setEnabled(self._tts_enabled)
            self._vol_slider.setEnabled(self._tts_enabled)

            self._voice_combo.clear()
            voices = tts_module.list_voices()
            if voices:
                self._voice_combo.addItems(voices)
            else:
                self._voice_combo.addItem("No SAPI5 voices found")
        except Exception:
            self._tts_pill.set_status("Unavailable", "error")

    # ---- Voice State & Activity Slots ---------------------------------------
    def set_voice_state(self, state_text: str, is_running: bool) -> None:
        self._last_voice_state = state_text
        self._last_is_running = is_running
        upper = state_text.upper()
        self._refresh_device_and_model_info()

        if upper.startswith("STOPPING"):
            self._header_pill.set_status("Stopping...", "busy")
            self._neural_core.set_state("STOPPING", "Finishing current audio window...")
            self._start_btn.setEnabled(False)
            self._stop_btn.setEnabled(False)
        elif upper.startswith("LISTENING"):
            self._header_pill.set_status("Listening", "listening")
            self._neural_core.set_state("LISTENING", "Say 'Hey ManTra' + command")
            self._start_btn.setEnabled(False)
            self._stop_btn.setEnabled(True)
        elif upper.startswith("ACTIVATED"):
            self._header_pill.set_status("Processing", "ready")
            self._neural_core.set_state("PROCESSING", "Wake word detected — processing")
            self._start_btn.setEnabled(False)
            self._stop_btn.setEnabled(True)
        elif upper.startswith("WAITING"):
            self._header_pill.set_status("Waiting", "busy")
            self._neural_core.set_state("LISTENING", "Listening for follow-up command")
            self._start_btn.setEnabled(False)
            self._stop_btn.setEnabled(True)
        elif upper.startswith(("ERROR", "FATAL")):
            self._header_pill.set_status("Error", "error")
            self._neural_core.set_state("ERROR", state_text[:48])
            self._start_btn.setEnabled(not is_running)
            self._stop_btn.setEnabled(is_running)
        else:
            self._header_pill.set_status("Offline", "offline")
            self._neural_core.set_state("IDLE", "Microphone inactive")
            self._start_btn.setEnabled(True)
            self._stop_btn.setEnabled(False)

    def set_speaking_state(self, speaking: bool) -> None:
        if speaking:
            self._header_pill.set_status("Speaking", "ready")
            self._neural_core.set_state("SPEAKING", "Synthesizing SAPI5 response")

    def append_transcript(self, kind: str, text: str) -> None:
        cat = (kind or "SYSTEM").strip().upper()
        ts = datetime.now().strftime("%H:%M:%S")

        self._activity_table.insertRow(0)
        ts_item = QTableWidgetItem(ts)
        ts_item.setFont(QFont(AppTheme.FONT_MONO, 10))
        ts_item.setForeground(QColor(AppTheme.TEXT_MUTED))

        cat_item = QTableWidgetItem(cat)
        cat_item.setFont(QFont(AppTheme.FONT_MONO, 10, QFont.Bold))
        cat_item.setForeground(QColor(self._CATEGORY_COLORS.get(cat, AppTheme.TEXT_SECONDARY)))

        msg_item = QTableWidgetItem(text)
        msg_item.setFont(QFont(AppTheme.FONT_MONO if cat in ("CMD", "ERROR") else AppTheme.FONT_UI, 10))
        msg_item.setForeground(QColor(AppTheme.TEXT_PRIMARY))

        self._activity_table.setItem(0, 0, ts_item)
        self._activity_table.setItem(0, 1, cat_item)
        self._activity_table.setItem(0, 2, msg_item)
        self._activity_table.resizeRowToContents(0)

        while self._activity_table.rowCount() > 200:
            self._activity_table.removeRow(200)

        self._activity_table.setVisible(True)
        self._log_empty.setVisible(False)
        self._clr_btn.setEnabled(True)
        self._activity_table.scrollToTop()

        if cat == "HEARD":
            self._neural_core.set_level(1.0)

    def clear_log(self) -> None:
        self._activity_table.setRowCount(0)
        self._activity_table.setVisible(False)
        self._log_empty.setVisible(True)
        self._clr_btn.setEnabled(False)

    def cleanup(self) -> None:
        self._neural_core.cleanup()

    # ---- TTS Controls -------------------------------------------------------
    def _toggle_tts(self) -> None:
        from modules import tts_module
        if self._tts_enabled:
            tts_module.disable()
            self._tts_enabled = False
            self._tts_pill.set_status("Disabled", "offline")
            self._tts_toggle_btn.setText("Enable TTS")
            self._rate_slider.setEnabled(False)
            self._vol_slider.setEnabled(False)
            self.notify.emit("Text-to-speech disabled.", "info")
        else:
            tts_module.enable()
            self._tts_enabled = True
            self._tts_pill.set_status("Enabled", "ready")
            self._tts_toggle_btn.setText("Disable TTS")
            self._rate_slider.setEnabled(True)
            self._vol_slider.setEnabled(True)
            self.notify.emit("Text-to-speech enabled.", "success")

    def _test_speech(self) -> None:
        from modules import tts_module
        if not self._tts_enabled:
            self.notify.emit("Enable TTS first to test speech.", "warning")
            return
        self.set_speaking_state(True)
        tts_module.speak("ManTra voice system ready.")
        QTimer.singleShot(
            1400,
            lambda: self.set_voice_state(self._last_voice_state, self._last_is_running),
        )

    def _silence_tts(self) -> None:
        from modules import tts_module
        tts_module.silence()
        self.notify.emit("Pending TTS speech queue cleared.", "info")

    def _on_rate_changed(self, value: int) -> None:
        from modules import tts_module
        tts_module.set_rate(value)
        self._rate_val_lbl.setText(f"{value} WPM")

    def _on_volume_changed(self, value: int) -> None:
        from modules import tts_module
        tts_module.set_volume(value / 100.0)
        self._vol_val_lbl.setText(f"{value}%")
