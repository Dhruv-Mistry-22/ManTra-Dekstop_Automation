# -*- coding: utf-8 -*-
"""Minimal persistent command bar for ManTra Obsidian Studio."""

from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtWidgets import QFrame, QHBoxLayout, QLabel, QLineEdit

from gui.components.buttons import IconButton
from gui.components.theme import AppTheme, render_svg_pixmap


class CommandBar(QFrame):
    """Bottom command input bar using monospace typography for commands."""

    commandSubmitted = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(56)
        self.setObjectName("CommandBar")
        self.setStyleSheet(f"""
            QFrame#CommandBar {{
                background-color: {AppTheme.SURFACE};
                border-top: 1px solid {AppTheme.BORDER};
            }}
        """)

        outer = QHBoxLayout(self)
        outer.setContentsMargins(20, 9, 20, 9)
        outer.setSpacing(10)

        input_wrap = QFrame()
        input_wrap.setObjectName("CommandInputWrap")
        input_wrap.setStyleSheet(f"""
            QFrame#CommandInputWrap {{
                background-color: {AppTheme.BACKGROUND};
                border: 1px solid {AppTheme.BORDER};
                border-radius: {AppTheme.RADIUS_SM}px;
            }}
        """)
        row = QHBoxLayout(input_wrap)
        row.setContentsMargins(12, 0, 6, 0)
        row.setSpacing(8)

        icon_lbl = QLabel()
        icon_lbl.setPixmap(render_svg_pixmap("command", AppTheme.ACCENT_PRIMARY, 16))
        icon_lbl.setStyleSheet("background: transparent;")

        self._input = QLineEdit()
        self._input.setPlaceholderText("Type a command (e.g. open chrome, create file notes, system info)...")
        self._input.setStyleSheet(f"""
            QLineEdit {{
                background: transparent;
                border: none;
                color: {AppTheme.TEXT_PRIMARY};
                font-family: {AppTheme.FONT_MONO};
                font-size: 12px;
                selection-background-color: {AppTheme.ACCENT_SECONDARY};
            }}
        """)
        self._input.returnPressed.connect(self._submit)

        self._send_btn = IconButton("send", "Execute command", size=28, icon_size=15)
        self._send_btn.clicked.connect(self._submit)

        row.addWidget(icon_lbl)
        row.addWidget(self._input, 1)
        row.addWidget(self._send_btn)

        outer.addWidget(input_wrap, 1)

    def _submit(self) -> None:
        text = self._input.text().strip()
        if not text:
            return
        self._input.clear()
        self.commandSubmitted.emit(text)

    def set_busy(self, busy: bool) -> None:
        self._input.setEnabled(not busy)
        self._send_btn.setEnabled(not busy)
