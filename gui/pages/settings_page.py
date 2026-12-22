# -*- coding: utf-8 -*-
"""Settings Workspace — Startup, General, Appearance, Voice & Audio, Automation, Privacy, and About."""

import platform

from PyQt5.QtCore import Qt, PYQT_VERSION_STR, pyqtSignal
from PyQt5.QtWidgets import (
    QCheckBox,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QSizePolicy,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from gui.components import (
    AnimationManager,
    AppTheme,
    CardFrame,
    PageHeader,
    PrimaryButton,
    SecondaryButton,
    StatusIndicator,
)


def _checkbox(label: str) -> QCheckBox:
    cb = QCheckBox(label)
    cb.setCursor(Qt.PointingHandCursor)
    cb.setStyleSheet(f"""
        QCheckBox {{
            color: {AppTheme.TEXT_PRIMARY};
            font-size: 13px;
            spacing: 10px;
            background: transparent;
        }}
        QCheckBox::indicator {{
            width: 16px;
            height: 16px;
            border-radius: 4px;
            border: 1px solid {AppTheme.BORDER};
            background-color: {AppTheme.BACKGROUND};
        }}
        QCheckBox::indicator:checked {{
            background-color: {AppTheme.ACCENT_PRIMARY};
            border-color: {AppTheme.ACCENT_PRIMARY};
        }}
    """)
    return cb


class SettingsPage(QScrollArea):
    """Settings workspace persisting real preferences via db_manager.user_preferences."""

    notify = pyqtSignal(str, str)  # message, level

    _DEFAULTS = {
        "startup_voice_listen": "false",
        "animations_enabled": "true",
        "reduced_motion": "false",
        "tts_enabled": "true",
        "tts_rate": "175",
        "tts_volume": "95",
    }

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)

        self._dirty = False

        container = QWidget()
        container.setStyleSheet("background: transparent;")
        self.setWidget(container)

        self._root = QVBoxLayout(container)
        self._root.setContentsMargins(24, 16, 24, 24)
        self._root.setSpacing(12)

        self._build_header()
        self._build_row_general_appearance()
        self._build_row_voice_automation()
        self._build_row_privacy_about()

        self.load_preferences()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self._refresh_privacy_counts()
        self._refresh_automation_status()

    # ---- Header -------------------------------------------------------------
    def _build_header(self) -> None:
        header = PageHeader(
            "Settings",
            "Configure startup, voice, appearance, automation, and local privacy preferences.",
        )
        self._save_pill = StatusIndicator("Saved", "ready")

        self._reset_btn = SecondaryButton("Reset")
        self._reset_btn.setToolTip("Discard unsaved changes and reload saved preferences.")
        self._reset_btn.setEnabled(False)
        self._reset_btn.clicked.connect(self.reset_unsaved)

        defaults_btn = SecondaryButton("Restore Defaults")
        defaults_btn.clicked.connect(self.reset_defaults)

        self._save_btn = PrimaryButton("Save Settings")
        self._save_btn.setEnabled(False)
        self._save_btn.clicked.connect(self.save_preferences)

        header.add_action(self._save_pill)
        header.add_action(self._reset_btn)
        header.add_action(defaults_btn)
        header.add_action(self._save_btn)
        self._root.addWidget(header)

    # ---- Row 1: General & Startup + Appearance ------------------------------
    def _build_row_general_appearance(self) -> None:
        row = QHBoxLayout()
        row.setSpacing(12)

        gen_card = CardFrame("General & Startup")
        gen_card.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        g_lay = gen_card.body_layout()
        g_lay.setContentsMargins(18, 14, 18, 14)
        g_lay.setSpacing(10)

        self._auto_listen_cb = _checkbox("Automatically start voice listener on launch")
        self._auto_listen_cb.toggled.connect(self._mark_dirty)
        g_lay.addWidget(self._auto_listen_cb)

        g_lay.addLayout(self._kv_row("Preference Store", "SQLite (user_preferences)"))
        g_lay.addLayout(self._kv_row("Execution Mode", "100% Local / Offline"))
        g_lay.addStretch(1)

        app_card = CardFrame("Appearance")
        app_card.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        a_lay = app_card.body_layout()
        a_lay.setContentsMargins(18, 14, 18, 14)
        a_lay.setSpacing(10)

        a_lay.addLayout(self._kv_row("Active Theme", "Obsidian Studio (Dark)"))

        self._anim_cb = _checkbox("Enable interface animations")
        self._anim_cb.toggled.connect(self._mark_dirty)
        self._reduced_cb = _checkbox("Use reduced motion (shorter transitions)")
        self._reduced_cb.toggled.connect(self._mark_dirty)

        a_lay.addWidget(self._anim_cb)
        a_lay.addWidget(self._reduced_cb)
        a_lay.addStretch(1)

        row.addWidget(gen_card, 1)
        row.addWidget(app_card, 1)
        self._root.addLayout(row)

    # ---- Row 2: Voice & Audio + Automation & Safety -------------------------
    def _build_row_voice_automation(self) -> None:
        row = QHBoxLayout()
        row.setSpacing(12)

        voice_card = CardFrame("Voice & Audio")
        voice_card.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        v_lay = voice_card.body_layout()
        v_lay.setContentsMargins(18, 14, 18, 14)
        v_lay.setSpacing(10)

        self._tts_cb = _checkbox("Enable Windows SAPI5 spoken feedback (TTS)")
        self._tts_cb.toggled.connect(self._on_tts_checkbox_changed)
        v_lay.addWidget(self._tts_cb)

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
        r_lbl = QLabel("Default Speech Rate")
        r_lbl.setFixedWidth(136)
        r_lbl.setStyleSheet(f"color: {AppTheme.TEXT_SECONDARY}; font-size: 12px; background: transparent;")
        self._rate_slider = QSlider(Qt.Horizontal)
        self._rate_slider.setRange(80, 300)
        self._rate_slider.setStyleSheet(slider_qss)
        self._rate_slider.valueChanged.connect(self._on_rate_slider)
        self._rate_val = QLabel("175 WPM")
        self._rate_val.setFixedWidth(58)
        self._rate_val.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self._rate_val.setStyleSheet(
            f"color: {AppTheme.TEXT_PRIMARY}; font-size: 11px; font-family: {AppTheme.FONT_MONO}; background: transparent;"
        )
        r_row.addWidget(r_lbl)
        r_row.addWidget(self._rate_slider, 1)
        r_row.addWidget(self._rate_val)
        v_lay.addLayout(r_row)

        vol_row = QHBoxLayout()
        vol_row.setSpacing(10)
        v_lbl = QLabel("Default Speech Volume")
        v_lbl.setFixedWidth(136)
        v_lbl.setStyleSheet(f"color: {AppTheme.TEXT_SECONDARY}; font-size: 12px; background: transparent;")
        self._vol_slider = QSlider(Qt.Horizontal)
        self._vol_slider.setRange(0, 100)
        self._vol_slider.setStyleSheet(slider_qss)
        self._vol_slider.valueChanged.connect(self._on_vol_slider)
        self._vol_val = QLabel("95%")
        self._vol_val.setFixedWidth(58)
        self._vol_val.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self._vol_val.setStyleSheet(
            f"color: {AppTheme.TEXT_PRIMARY}; font-size: 11px; font-family: {AppTheme.FONT_MONO}; background: transparent;"
        )
        vol_row.addWidget(v_lbl)
        vol_row.addWidget(self._vol_slider, 1)
        vol_row.addWidget(self._vol_val)
        v_lay.addLayout(vol_row)

        try:
            from modules import input_module
            whisper_info = (
                f"{input_module.WHISPER_MODEL_SIZE}  ·  "
                f"Wake {input_module.RECORD_SECONDS}s / Follow-up {getattr(input_module, 'FOLLOWUP_SECONDS', 4)}s"
            )
        except Exception:
            whisper_info = "Unavailable"
        v_lay.addLayout(self._kv_row("Whisper Engine", whisper_info))

        # Right: Automation & Safety (real backend capabilities, no fake controls)
        auto_card = CardFrame("Automation & Safety")
        auto_card.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        au_lay = auto_card.body_layout()
        au_lay.setContentsMargins(18, 14, 18, 14)
        au_lay.setSpacing(8)

        self._auto_macro_lbl = QLabel("Checking...")
        self._auto_input_lbl = QLabel("Checking...")
        self._auto_ocr_lbl = QLabel("Checking...")
        for lbl in (self._auto_macro_lbl, self._auto_input_lbl, self._auto_ocr_lbl):
            lbl.setStyleSheet(
                f"color: {AppTheme.TEXT_PRIMARY}; font-size: 11px; "
                f"font-family: {AppTheme.FONT_MONO}; background: transparent;"
            )

        au_lay.addLayout(self._kv_row_lbl("Saved Macros", self._auto_macro_lbl))
        au_lay.addLayout(self._kv_row_lbl("Macro Recorder (pynput)", self._auto_input_lbl))
        au_lay.addLayout(self._kv_row_lbl("Screen OCR (Tesseract)", self._auto_ocr_lbl))
        au_lay.addLayout(self._kv_row("Destructive Safety", "Confirmation required"))
        au_lay.addStretch(1)

        row.addWidget(voice_card, 1)
        row.addWidget(auto_card, 1)
        self._root.addLayout(row)

    # ---- Row 3: Privacy & Local Data + About ManTra -------------------------
    def _build_row_privacy_about(self) -> None:
        row = QHBoxLayout()
        row.setSpacing(12)

        priv_card = CardFrame("Privacy & Local Data")
        priv_card.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        p_lay = priv_card.body_layout()
        p_lay.setContentsMargins(18, 14, 18, 14)
        p_lay.setSpacing(8)

        self._db_path_lbl = QLabel("data/mantra_v2.db")
        self._counts_lbl = QLabel("Commands: 0  ·  Corrections: 0  ·  Macros: 0")
        for lbl in (self._db_path_lbl, self._counts_lbl):
            lbl.setWordWrap(True)
            lbl.setStyleSheet(
                f"color: {AppTheme.TEXT_PRIMARY}; font-size: 11px; "
                f"font-family: {AppTheme.FONT_MONO}; background: transparent;"
            )

        p_lay.addLayout(self._kv_row("Operation Mode", "100% Offline (No Cloud APIs)"))
        p_lay.addLayout(self._kv_row_lbl("SQLite Database", self._db_path_lbl))
        p_lay.addLayout(self._kv_row_lbl("Stored Records", self._counts_lbl))

        about_card = CardFrame("About ManTra")
        about_card.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        ab_lay = about_card.body_layout()
        ab_lay.setContentsMargins(18, 14, 18, 14)
        ab_lay.setSpacing(8)

        ab_lay.addLayout(self._kv_row("Product", "ManTra — Offline Desktop Intelligence"))
        ab_lay.addLayout(self._kv_row("Operating System", f"{platform.system()} {platform.release()}"))
        ab_lay.addLayout(self._kv_row("Runtime", f"Python {platform.python_version()}  ·  PyQt5 {PYQT_VERSION_STR}"))

        row.addWidget(priv_card, 1)
        row.addWidget(about_card, 1)
        self._root.addLayout(row)

    @staticmethod
    def _kv_row(key: str, val: str) -> QHBoxLayout:
        v_lbl = QLabel(val)
        v_lbl.setStyleSheet(
            f"color: {AppTheme.TEXT_PRIMARY}; font-size: 11px; "
            f"font-family: {AppTheme.FONT_MONO}; background: transparent;"
        )
        return SettingsPage._kv_row_lbl(key, v_lbl)

    @staticmethod
    def _kv_row_lbl(key: str, v_lbl: QLabel) -> QHBoxLayout:
        line = QHBoxLayout()
        k_lbl = QLabel(key)
        k_lbl.setStyleSheet(f"color: {AppTheme.TEXT_SECONDARY}; font-size: 12px; background: transparent;")
        line.addWidget(k_lbl)
        line.addStretch()
        line.addWidget(v_lbl)
        return line

    # ---- Dirty State & Control Handlers -------------------------------------
    def _set_dirty(self, dirty: bool) -> None:
        self._dirty = dirty
        self._save_btn.setEnabled(dirty)
        self._reset_btn.setEnabled(dirty)
        if dirty:
            self._save_pill.set_status("Unsaved changes", "busy")
        else:
            self._save_pill.set_status("Saved", "ready")

    def _mark_dirty(self, *_args) -> None:
        self._set_dirty(True)

    def _on_tts_checkbox_changed(self, checked: bool) -> None:
        self._rate_slider.setEnabled(checked)
        self._vol_slider.setEnabled(checked)
        self._set_dirty(True)

    def _on_rate_slider(self, value: int) -> None:
        self._rate_val.setText(f"{value} WPM")
        self._set_dirty(True)

    def _on_vol_slider(self, value: int) -> None:
        self._vol_val.setText(f"{value}%")
        self._set_dirty(True)

    # ---- Persistence Logic --------------------------------------------------
    def load_preferences(self) -> None:
        try:
            from modules.db_manager import get_preference

            auto_listen = get_preference("startup_voice_listen", self._DEFAULTS["startup_voice_listen"]) == "true"
            anim_en = get_preference("animations_enabled", self._DEFAULTS["animations_enabled"]) == "true"
            red_mot = get_preference("reduced_motion", self._DEFAULTS["reduced_motion"]) == "true"
            tts_en = get_preference("tts_enabled", self._DEFAULTS["tts_enabled"]) == "true"
            tts_rate = int(get_preference("tts_rate", self._DEFAULTS["tts_rate"]) or 175)
            tts_vol = int(get_preference("tts_volume", self._DEFAULTS["tts_volume"]) or 95)

            for w in (self._auto_listen_cb, self._anim_cb, self._reduced_cb, self._tts_cb, self._rate_slider, self._vol_slider):
                w.blockSignals(True)

            self._auto_listen_cb.setChecked(auto_listen)
            self._anim_cb.setChecked(anim_en)
            self._reduced_cb.setChecked(red_mot)
            self._tts_cb.setChecked(tts_en)
            self._rate_slider.setValue(max(80, min(300, tts_rate)))
            self._rate_val.setText(f"{self._rate_slider.value()} WPM")
            self._vol_slider.setValue(max(0, min(100, tts_vol)))
            self._vol_val.setText(f"{self._vol_slider.value()}%")
            self._rate_slider.setEnabled(tts_en)
            self._vol_slider.setEnabled(tts_en)

            for w in (self._auto_listen_cb, self._anim_cb, self._reduced_cb, self._tts_cb, self._rate_slider, self._vol_slider):
                w.blockSignals(False)

            self._set_dirty(False)
            self._refresh_privacy_counts()
            self._refresh_automation_status()
        except Exception as ex:
            self.notify.emit(f"Failed to load settings: {ex}", "error")

    def save_preferences(self) -> None:
        try:
            from modules import tts_module
            from modules.db_manager import set_preference

            auto_listen = "true" if self._auto_listen_cb.isChecked() else "false"
            anim_en = self._anim_cb.isChecked()
            red_mot = self._reduced_cb.isChecked()
            tts_en = self._tts_cb.isChecked()
            rate = self._rate_slider.value()
            vol = self._vol_slider.value()

            set_preference("startup_voice_listen", auto_listen)
            set_preference("animations_enabled", "true" if anim_en else "false")
            set_preference("reduced_motion", "true" if red_mot else "false")
            set_preference("tts_enabled", "true" if tts_en else "false")
            set_preference("tts_rate", str(rate))
            set_preference("tts_volume", str(vol))

            AnimationManager.set_enabled(anim_en)
            AnimationManager.set_reduced_motion(red_mot)
            if tts_en:
                tts_module.enable()
            else:
                tts_module.disable()
            tts_module.set_rate(rate)
            tts_module.set_volume(vol / 100.0)

            self._set_dirty(False)
            self.notify.emit("Settings saved.", "success")
        except Exception as ex:
            self.notify.emit(f"Failed to save settings: {ex}", "error")

    def reset_unsaved(self) -> None:
        self.load_preferences()
        self.notify.emit("Unsaved changes discarded.", "info")

    def reset_defaults(self) -> None:
        try:
            from modules import tts_module
            from modules.db_manager import set_preference

            for k, v in self._DEFAULTS.items():
                set_preference(k, v)
            AnimationManager.set_enabled(True)
            AnimationManager.set_reduced_motion(False)
            tts_module.enable()
            tts_module.set_rate(175)
            tts_module.set_volume(0.95)
            self.load_preferences()
            self.notify.emit("Settings restored to defaults.", "success")
        except Exception as ex:
            self.notify.emit(f"Failed to restore defaults: {ex}", "error")

    def _refresh_privacy_counts(self) -> None:
        try:
            from modules.db_manager import DB_PATH, get_command_stats, list_macros
            from modules.intent_module import _correction_store

            self._db_path_lbl.setText(DB_PATH)
            cmd_total = get_command_stats().get("total", 0)
            corr_total = len(_correction_store.get_all_corrections())
            macro_total = len(list_macros())
            self._counts_lbl.setText(f"Commands: {cmd_total}  ·  Corrections: {corr_total}  ·  Macros: {macro_total}")
        except Exception:
            pass

    def _refresh_automation_status(self) -> None:
        try:
            from modules.db_manager import list_macros
            self._auto_macro_lbl.setText(f"{len(list_macros())} stored in SQLite")
        except Exception:
            self._auto_macro_lbl.setText("Unavailable")

        try:
            import pynput  # noqa: F401
            self._auto_input_lbl.setText("Available (keyboard)")
        except Exception:
            self._auto_input_lbl.setText("Unavailable (pynput missing)")

        try:
            import pytesseract
            pytesseract.get_tesseract_version()
            self._auto_ocr_lbl.setText("Available")
        except Exception:
            self._auto_ocr_lbl.setText("Unavailable (Tesseract missing)")
