# -*- coding: utf-8 -*-
"""Surface, header, status, voice waveform, and empty-state components."""

import math

from PyQt5.QtCore import (
    QAbstractAnimation,
    QEasingCurve,
    QPropertyAnimation,
    QTimer,
    Qt,
    pyqtProperty,
)
from PyQt5.QtGui import QBrush, QColor, QPainter, QPen
from PyQt5.QtWidgets import (
    QFrame,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from gui.components.animation_manager import AnimationManager
from gui.components.theme import AppTheme, render_svg_pixmap


class CardFrame(QFrame):
    """Minimal bordered surface container with subtle 150ms hover border/lift transition."""

    def __init__(self, title: str = "", parent=None):
        super().__init__(parent)
        self._hover_t = 0.0
        self._hover_anim = QPropertyAnimation(self, b"hoverProgress", self)
        self._hover_anim.setDuration(150)
        self._hover_anim.setEasingCurve(QEasingCurve.OutCubic)

        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(18, 14, 18, 14)
        self._layout.setSpacing(10)

        if title:
            lbl = QLabel(title)
            lbl.setStyleSheet(
                f"color: {AppTheme.TEXT_PRIMARY}; font-size: 14px; "
                f"font-weight: 600; background: transparent; border: none;"
            )
            self._layout.addWidget(lbl)

    def get_hover_progress(self) -> float:
        return self._hover_t

    def set_hover_progress(self, val: float) -> None:
        self._hover_t = float(val)
        self.update()

    hoverProgress = pyqtProperty(float, get_hover_progress, set_hover_progress)

    def enterEvent(self, event) -> None:
        super().enterEvent(event)
        if AnimationManager.is_enabled():
            self._hover_anim.stop()
            self._hover_anim.setDuration(150 if not AnimationManager.is_reduced_motion() else 60)
            self._hover_anim.setStartValue(self._hover_t)
            self._hover_anim.setEndValue(1.0)
            self._hover_anim.start()
        else:
            self.set_hover_progress(1.0)

    def leaveEvent(self, event) -> None:
        super().leaveEvent(event)
        if AnimationManager.is_enabled():
            self._hover_anim.stop()
            self._hover_anim.setDuration(150 if not AnimationManager.is_reduced_motion() else 60)
            self._hover_anim.setStartValue(self._hover_t)
            self._hover_anim.setEndValue(0.0)
            self._hover_anim.start()
        else:
            self.set_hover_progress(0.0)

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = self.rect().adjusted(1, 1, -1, -1)

        base_bg = QColor(AppTheme.SURFACE)
        lift_bg = QColor("#171F20")
        t = self._hover_t
        bg = QColor(
            int(base_bg.red() + (lift_bg.red() - base_bg.red()) * t),
            int(base_bg.green() + (lift_bg.green() - base_bg.green()) * t),
            int(base_bg.blue() + (lift_bg.blue() - base_bg.blue()) * t),
        )

        base_bd = QColor(AppTheme.BORDER)
        hover_bd = QColor("#3A4D4A")
        bd = QColor(
            int(base_bd.red() + (hover_bd.red() - base_bd.red()) * t),
            int(base_bd.green() + (hover_bd.green() - base_bd.green()) * t),
            int(base_bd.blue() + (hover_bd.blue() - base_bd.blue()) * t),
        )

        p.setBrush(QBrush(bg))
        p.setPen(QPen(bd, 1))
        p.drawRoundedRect(r, AppTheme.RADIUS_MD, AppTheme.RADIUS_MD)
        p.end()

    def body_layout(self) -> QVBoxLayout:
        return self._layout


class PageHeader(QWidget):
    """Consistent page title, subtitle, and optional right-aligned action area."""

    def __init__(self, title: str, subtitle: str = "", parent=None):
        super().__init__(parent)
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 6)
        root.setSpacing(8)

        top_row = QHBoxLayout()
        top_row.setContentsMargins(0, 0, 0, 0)
        top_row.setSpacing(12)

        text_col = QVBoxLayout()
        text_col.setContentsMargins(0, 0, 0, 0)
        text_col.setSpacing(4)

        self._title_lbl = QLabel(title)
        self._title_lbl.setStyleSheet(
            f"color: {AppTheme.TEXT_PRIMARY}; font-size: 20px; "
            f"font-weight: 600; background: transparent;"
        )
        text_col.addWidget(self._title_lbl)

        if subtitle:
            self._sub_lbl = QLabel(subtitle)
            self._sub_lbl.setWordWrap(True)
            self._sub_lbl.setStyleSheet(
                f"color: {AppTheme.TEXT_SECONDARY}; font-size: 13px; background: transparent;"
            )
            text_col.addWidget(self._sub_lbl)

        top_row.addLayout(text_col, 1)

        self._actions_layout = QHBoxLayout()
        self._actions_layout.setContentsMargins(0, 0, 0, 0)
        self._actions_layout.setSpacing(8)
        top_row.addLayout(self._actions_layout)

        root.addLayout(top_row)

        divider = QFrame()
        divider.setFrameShape(QFrame.HLine)
        divider.setFixedHeight(1)
        divider.setStyleSheet(f"background-color: {AppTheme.BORDER_SUBTLE}; border: none;")
        root.addWidget(divider)

    def add_action(self, widget: QWidget) -> None:
        self._actions_layout.addWidget(widget)


class StatusIndicator(QWidget):
    """Status pill with subtle dot pulse only during active states."""

    _STATE_COLORS = {
        "ready": AppTheme.ACCENT_PRIMARY,
        "listening": AppTheme.ACCENT_SECONDARY,
        "busy": AppTheme.WARNING,
        "error": AppTheme.DANGER,
        "offline": AppTheme.TEXT_MUTED,
    }

    def __init__(self, text: str = "Ready", state: str = "ready", parent=None):
        super().__init__(parent)
        self._state = state.lower()
        row = QHBoxLayout(self)
        row.setContentsMargins(10, 4, 10, 4)
        row.setSpacing(7)

        self._dot = QLabel()
        self._dot.setFixedSize(8, 8)
        self._dot_eff = QGraphicsOpacityEffect(self._dot)
        self._dot_eff.setOpacity(1.0)
        self._dot.setGraphicsEffect(self._dot_eff)

        self._pulse_anim = QPropertyAnimation(self._dot_eff, b"opacity", self)
        self._pulse_anim.setDuration(1300)
        self._pulse_anim.setStartValue(1.0)
        self._pulse_anim.setKeyValueAt(0.5, 0.45)
        self._pulse_anim.setEndValue(1.0)
        self._pulse_anim.setEasingCurve(QEasingCurve.InOutCubic)
        self._pulse_anim.setLoopCount(-1)

        self._lbl = QLabel(text)
        self._lbl.setStyleSheet(
            f"color: {AppTheme.TEXT_SECONDARY}; font-size: 12px; "
            f"font-weight: 500; background: transparent;"
        )

        row.addWidget(self._dot)
        row.addWidget(self._lbl)
        self.setObjectName("StatusIndicator")
        self.setStyleSheet(f"""
            QWidget#StatusIndicator {{
                background-color: {AppTheme.SURFACE_ELEVATED};
                border: 1px solid {AppTheme.BORDER};
                border-radius: 12px;
            }}
        """)
        self.set_status(text, state)

    def set_status(self, text: str, state: str = "ready") -> None:
        self._state = state.lower()
        col = self._STATE_COLORS.get(self._state, AppTheme.TEXT_MUTED)
        self._dot.setStyleSheet(f"background-color: {col}; border-radius: 4px;")
        self._lbl.setText(text)
        self._sync_pulse()

    def _sync_pulse(self) -> None:
        should_pulse = (
            AnimationManager.is_enabled()
            and not AnimationManager.is_reduced_motion()
            and self.isVisible()
            and self._state in ("listening", "busy")
        )
        if should_pulse:
            if self._pulse_anim.state() != QAbstractAnimation.Running:
                self._pulse_anim.start()
        else:
            if self._pulse_anim.state() == QAbstractAnimation.Running:
                self._pulse_anim.stop()
            self._dot_eff.setOpacity(1.0)

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self._sync_pulse()

    def hideEvent(self, event) -> None:
        super().hideEvent(event)
        if self._pulse_anim.state() == QAbstractAnimation.Running:
            self._pulse_anim.stop()


class VoiceWaveform(QWidget):
    """Minimal 12-bar waveform tied strictly to real voice/processing states."""

    def __init__(self, bar_count: int = 12, parent=None):
        super().__init__(parent)
        self._bar_count = bar_count
        self._state = "idle"  # idle | listening | processing | speaking
        self._phase = 0.0
        self._level = 0.55
        self.setFixedHeight(26)
        self.setMinimumWidth(96)

        self._timer = QTimer(self)
        self._timer.setInterval(60)
        self._timer.timeout.connect(self._tick)

    def set_level(self, level: float) -> None:
        self._level = max(0.2, min(1.0, float(level)))
        if self.isVisible() and self._state != "idle":
            self.update()

    def set_state(self, state: str) -> None:
        norm = state.lower()
        if norm not in ("idle", "listening", "processing", "speaking"):
            norm = "idle"
        self._state = norm
        if self._state == "listening":
            self._level = max(self._level, 0.5)
        elif self._state in ("processing", "speaking"):
            self._level = 0.9
        if (
            self._state == "idle"
            or not AnimationManager.is_enabled()
            or AnimationManager.is_reduced_motion()
            or not self.isVisible()
        ):
            self._timer.stop()
            self.update()
        else:
            if not self._timer.isActive():
                self._timer.start()

    def _tick(self) -> None:
        step = 0.34 if self._state == "speaking" else (0.28 if self._state == "processing" else 0.18)
        self._phase = (self._phase + step) % (math.pi * 2)
        if self._state == "listening" and self._level > 0.55:
            self._level = max(0.55, self._level - 0.03)
        self.update()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self.set_state(self._state)

    def hideEvent(self, event) -> None:
        super().hideEvent(event)
        self._timer.stop()

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        bar_w = 3
        gap = 4
        total_w = self._bar_count * bar_w + (self._bar_count - 1) * gap
        start_x = max(0, (w - total_w) // 2)

        if self._state == "idle":
            col = QColor(AppTheme.TEXT_MUTED)
        elif self._state == "listening":
            col = QColor(AppTheme.ACCENT_SECONDARY)
        else:
            col = QColor(AppTheme.ACCENT_PRIMARY)

        p.setPen(Qt.NoPen)
        p.setBrush(QBrush(col))

        for i in range(self._bar_count):
            if self._state == "idle":
                bh = 4
            elif self._state == "listening":
                amp = 0.5 + 0.5 * math.sin(self._phase + i * 0.55)
                bh = int(5 + amp * self._level * (h - 10))
            elif self._state == "processing":
                amp = 0.5 + 0.5 * math.cos(self._phase * 1.3 - i * 0.65)
                bh = int(6 + amp * self._level * (h - 8))
            else:  # speaking
                amp = 0.5 + 0.5 * math.sin(self._phase * 1.6 + i * 0.85)
                bh = int(6 + amp * self._level * (h - 6))

            x = start_x + i * (bar_w + gap)
            y = (h - bh) // 2
            p.drawRoundedRect(x, y, bar_w, bh, 1.5, 1.5)
        p.end()


class EmptyState(QWidget):
    """Minimal placeholder state for upcoming section containers and empty lists."""

    def __init__(self, icon_name: str, title: str, description: str, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignCenter)
        layout.setContentsMargins(32, 48, 32, 48)
        layout.setSpacing(10)

        icon_wrap = QLabel()
        icon_wrap.setFixedSize(44, 44)
        icon_wrap.setAlignment(Qt.AlignCenter)
        icon_wrap.setPixmap(render_svg_pixmap(icon_name, AppTheme.ACCENT_PRIMARY, 22))
        icon_wrap.setStyleSheet(f"""
            background-color: {AppTheme.SURFACE_ELEVATED};
            border: 1px solid {AppTheme.BORDER};
            border-radius: {AppTheme.RADIUS_MD}px;
        """)

        title_lbl = QLabel(title)
        title_lbl.setAlignment(Qt.AlignCenter)
        title_lbl.setStyleSheet(
            f"color: {AppTheme.TEXT_PRIMARY}; font-size: 15px; "
            f"font-weight: 600; background: transparent;"
        )

        desc_lbl = QLabel(description)
        desc_lbl.setAlignment(Qt.AlignCenter)
        desc_lbl.setWordWrap(True)
        desc_lbl.setMaximumWidth(440)
        desc_lbl.setStyleSheet(
            f"color: {AppTheme.TEXT_SECONDARY}; font-size: 13px; "
            f"line-height: 1.4; background: transparent;"
        )

        layout.addWidget(icon_wrap, 0, Qt.AlignCenter)
        layout.addSpacing(4)
        layout.addWidget(title_lbl)
        layout.addWidget(desc_lbl)
