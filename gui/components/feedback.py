# -*- coding: utf-8 -*-
"""Animated toast notification and confirmation dialog for Obsidian Studio."""

from PyQt5.QtCore import QPoint, Qt, QTimer
from PyQt5.QtWidgets import (
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
)

from gui.components.animation_manager import AnimationManager
from gui.components.buttons import PrimaryButton, SecondaryButton
from gui.components.theme import AppTheme, render_svg_pixmap


class ToastNotification(QFrame):
    """Non-blocking status toast that slides in from bottom-right and fades out."""

    _ACCENTS = {
        "info":    (AppTheme.ACCENT_SECONDARY, "alert"),
        "success": (AppTheme.ACCENT_PRIMARY,   "check"),
        "warning": (AppTheme.WARNING,          "alert"),
        "error":   (AppTheme.DANGER,           "alert"),
    }

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("ToastNotification")
        self.setVisible(False)
        self.setMaximumWidth(520)

        row = QHBoxLayout(self)
        row.setContentsMargins(12, 8, 12, 8)
        row.setSpacing(8)

        self._icon = QLabel()
        self._icon.setStyleSheet("background: transparent;")
        self._msg = QLabel("")
        self._msg.setWordWrap(True)
        self._msg.setStyleSheet(
            f"color: {AppTheme.TEXT_PRIMARY}; font-size: 13px; background: transparent;"
        )

        row.addWidget(self._icon)
        row.addWidget(self._msg, 1)

        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self._dismiss)

    def show_message(self, message: str, level: str = "info", duration_ms: int = 4000) -> None:
        accent, icon_name = self._ACCENTS.get(level, self._ACCENTS["info"])
        self._icon.setPixmap(render_svg_pixmap(icon_name, accent, 16))
        self._msg.setText(message)
        self.setStyleSheet(f"""
            QFrame#ToastNotification {{
                background-color: {AppTheme.SURFACE_ELEVATED};
                border: 1px solid {AppTheme.BORDER};
                border-left: 3px solid {accent};
                border-radius: {AppTheme.RADIUS_MD}px;
            }}
        """)
        target = self._compute_target_pos()
        AnimationManager.animate_toast_in(self, target, slide_dx=28, duration=240)
        self._timer.start(duration_ms)

    def _dismiss(self) -> None:
        AnimationManager.fade_out(self, duration=220, hide_on_finish=True)

    def _compute_target_pos(self) -> QPoint:
        if self.parent():
            pw = self.parent().width()
            # Place toast in the empty center span of the 48px title bar so it never
            # overlaps PageHeader action buttons (Refresh, Clear History, Save, etc.)
            # or page content / bottom CommandBar.
            avail_w = max(240, pw - 660)
            w = min(max(240, self.sizeHint().width()), 360, avail_w)
            self.setFixedWidth(w)
            self.adjustSize()
            x = max(280, min((pw - w) // 2, pw - w - 360))
            y = max(4, (AppTheme.TITLEBAR_HEIGHT - self.height()) // 2)
            return QPoint(x, y)
        self.adjustSize()
        return self.pos()

    def mousePressEvent(self, event) -> None:
        self._timer.stop()
        self._dismiss()
        super().mousePressEvent(event)

    def _reposition(self) -> None:
        if self.parent() and self.isVisible():
            self.move(self._compute_target_pos())

    def hideEvent(self, event) -> None:
        super().hideEvent(event)
        self._timer.stop()


class ConfirmationDialog(QDialog):
    """Minimal Obsidian Studio confirmation modal."""

    def __init__(
        self,
        title: str,
        message: str,
        confirm_text: str = "Confirm",
        cancel_text: str = "Cancel",
        danger: bool = False,
        parent=None,
    ):
        super().__init__(parent)
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Dialog)
        self.setModal(True)
        self.setFixedWidth(400)
        self.setStyleSheet(f"""
            QDialog {{
                background-color: {AppTheme.SURFACE};
                border: 1px solid {AppTheme.BORDER};
                border-radius: {AppTheme.RADIUS_LG}px;
            }}
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 20)
        layout.setSpacing(12)

        title_lbl = QLabel(title)
        title_lbl.setStyleSheet(
            f"color: {AppTheme.TEXT_PRIMARY}; font-size: 16px; "
            f"font-weight: 600; background: transparent;"
        )

        msg_lbl = QLabel(message)
        msg_lbl.setWordWrap(True)
        msg_lbl.setStyleSheet(
            f"color: {AppTheme.TEXT_SECONDARY}; font-size: 13px; background: transparent;"
        )

        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)
        btn_row.addStretch()

        cancel_btn = SecondaryButton(cancel_text)
        cancel_btn.clicked.connect(self.reject)

        confirm_btn = SecondaryButton(confirm_text, danger=True) if danger else PrimaryButton(confirm_text)
        confirm_btn.clicked.connect(self.accept)

        btn_row.addWidget(cancel_btn)
        btn_row.addWidget(confirm_btn)

        layout.addWidget(title_lbl)
        layout.addWidget(msg_lbl)
        layout.addSpacing(8)
        layout.addLayout(btn_row)

    def showEvent(self, event) -> None:
        super().showEvent(event)
        AnimationManager.fade_in(self, duration=180)
