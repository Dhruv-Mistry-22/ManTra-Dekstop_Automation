# -*- coding: utf-8 -*-
"""Reusable button components with smooth 130ms Obsidian Studio transitions."""

from PyQt5.QtCore import QEasingCurve, QPropertyAnimation, QSize, Qt, pyqtProperty
from PyQt5.QtGui import QBrush, QColor, QPainter, QPen
from PyQt5.QtWidgets import QPushButton

from gui.components.animation_manager import AnimationManager
from gui.components.theme import AppTheme, render_svg_icon


class _AnimatedButton(QPushButton):
    """Base button with smooth hover/press interpolation (130ms OutCubic)."""

    def __init__(self, text: str, parent=None):
        super().__init__(text, parent)
        self._hover_t = 0.0
        self._press_t = 0.0
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumHeight(36)
        self.setStyleSheet("QPushButton { background: transparent; border: none; }")

        self._h_anim = QPropertyAnimation(self, b"hoverProgress", self)
        self._h_anim.setDuration(140)
        self._h_anim.setEasingCurve(QEasingCurve.OutCubic)

        self._p_anim = QPropertyAnimation(self, b"pressProgress", self)
        self._p_anim.setDuration(100)
        self._p_anim.setEasingCurve(QEasingCurve.OutCubic)

    def get_hover(self) -> float:
        return self._hover_t

    def set_hover(self, v: float) -> None:
        self._hover_t = float(v)
        self.update()

    hoverProgress = pyqtProperty(float, get_hover, set_hover)

    def get_press(self) -> float:
        return self._press_t

    def set_press(self, v: float) -> None:
        self._press_t = float(v)
        self.update()

    pressProgress = pyqtProperty(float, get_press, set_press)

    def enterEvent(self, event) -> None:
        super().enterEvent(event)
        if self.isEnabled() and AnimationManager.is_enabled():
            self._h_anim.stop()
            self._h_anim.setDuration(140 if not AnimationManager.is_reduced_motion() else 60)
            self._h_anim.setStartValue(self._hover_t)
            self._h_anim.setEndValue(1.0)
            self._h_anim.start()
        elif self.isEnabled():
            self.set_hover(1.0)

    def leaveEvent(self, event) -> None:
        super().leaveEvent(event)
        if AnimationManager.is_enabled():
            self._h_anim.stop()
            self._h_anim.setDuration(140 if not AnimationManager.is_reduced_motion() else 60)
            self._h_anim.setStartValue(self._hover_t)
            self._h_anim.setEndValue(0.0)
            self._h_anim.start()
        else:
            self.set_hover(0.0)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton and self.isEnabled() and AnimationManager.is_enabled():
            self._p_anim.stop()
            self._p_anim.setDuration(90 if not AnimationManager.is_reduced_motion() else 40)
            self._p_anim.setStartValue(self._press_t)
            self._p_anim.setEndValue(1.0)
            self._p_anim.start()
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        if AnimationManager.is_enabled():
            self._p_anim.stop()
            self._p_anim.setDuration(120 if not AnimationManager.is_reduced_motion() else 50)
            self._p_anim.setStartValue(self._press_t)
            self._p_anim.setEndValue(0.0)
            self._p_anim.start()
        else:
            self.set_press(0.0)
        super().mouseReleaseEvent(event)

    def sizeHint(self) -> QSize:
        hint = super().sizeHint()
        return QSize(hint.width() + 28, max(36, hint.height()))

    @staticmethod
    def _lerp_color(c1: QColor, c2: QColor, t: float) -> QColor:
        return QColor(
            int(c1.red() + (c2.red() - c1.red()) * t),
            int(c1.green() + (c2.green() - c1.green()) * t),
            int(c1.blue() + (c2.blue() - c1.blue()) * t),
        )


class PrimaryButton(_AnimatedButton):
    """Primary call-to-action button using the Obsidian Studio sage accent."""

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = self.rect().adjusted(1, 1, -1, -1)

        if not self.isEnabled():
            bg = QColor(AppTheme.SURFACE_ELEVATED)
            bd = QColor(AppTheme.BORDER)
            fg = QColor(AppTheme.TEXT_MUTED)
        else:
            bg = self._lerp_color(QColor(AppTheme.ACCENT_PRIMARY), QColor("#A2D6B8"), self._hover_t)
            bg = self._lerp_color(bg, QColor("#7AB694"), self._press_t)
            bd = QColor(AppTheme.TEXT_PRIMARY) if self.hasFocus() else bg
            fg = QColor(AppTheme.BACKGROUND)

        p.setBrush(QBrush(bg))
        p.setPen(QPen(bd, 1))
        p.drawRoundedRect(r, AppTheme.RADIUS_SM, AppTheme.RADIUS_SM)

        font = self.font()
        font.setPointSize(10)
        font.setWeight(63)
        p.setFont(font)
        p.setPen(fg)
        p.drawText(self.rect(), Qt.AlignCenter, self.text())
        p.end()


class SecondaryButton(_AnimatedButton):
    """Subtle surface button for secondary or danger actions."""

    def __init__(self, text: str, danger: bool = False, parent=None):
        super().__init__(text, parent)
        self._danger = danger

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = self.rect().adjusted(1, 1, -1, -1)

        if not self.isEnabled():
            bg = QColor(AppTheme.SURFACE)
            bd = QColor(AppTheme.BORDER_SUBTLE)
            fg = QColor(AppTheme.TEXT_MUTED)
        else:
            bg = self._lerp_color(QColor(AppTheme.SURFACE_ELEVATED), QColor("#232E2E"), self._hover_t)
            bg = self._lerp_color(bg, QColor(AppTheme.SURFACE), self._press_t)
            hover_bd = QColor(AppTheme.DANGER if self._danger else AppTheme.ACCENT_SECONDARY)
            bd = self._lerp_color(QColor(AppTheme.BORDER), hover_bd, self._hover_t)
            if self.hasFocus():
                bd = QColor(AppTheme.ACCENT_PRIMARY)
            fg = QColor(AppTheme.DANGER if self._danger else AppTheme.TEXT_PRIMARY)

        p.setBrush(QBrush(bg))
        p.setPen(QPen(bd, 1))
        p.drawRoundedRect(r, AppTheme.RADIUS_SM, AppTheme.RADIUS_SM)

        font = self.font()
        font.setPointSize(10)
        font.setWeight(50)
        p.setFont(font)
        p.setPen(fg)
        p.drawText(self.rect(), Qt.AlignCenter, self.text())
        p.end()


class IconButton(QPushButton):
    """Compact thin-line icon button for titlebar controls and inline toolbars."""

    def __init__(
        self,
        icon_name: str,
        tooltip: str = "",
        size: int = 32,
        icon_size: int = 16,
        danger: bool = False,
        parent=None,
    ):
        super().__init__(parent)
        self._icon_name = icon_name
        self._icon_size = icon_size
        self._danger = danger
        self.setFixedSize(size, size)
        self.setCursor(Qt.PointingHandCursor)
        if tooltip:
            self.setToolTip(tooltip)
        self.setIcon(render_svg_icon(icon_name, AppTheme.TEXT_SECONDARY, icon_size))
        self.setIconSize(QSize(icon_size, icon_size))

        hover_bg = "rgba(217, 107, 107, 0.16)" if danger else AppTheme.SURFACE_ELEVATED
        hover_border = AppTheme.DANGER if danger else AppTheme.BORDER
        self.setStyleSheet(f"""
            QPushButton {{
                background-color: transparent;
                border: 1px solid transparent;
                border-radius: {AppTheme.RADIUS_SM}px;
            }}
            QPushButton:hover {{
                background-color: {hover_bg};
                border-color: {hover_border};
            }}
            QPushButton:pressed {{
                background-color: {AppTheme.SURFACE};
            }}
            QPushButton:focus {{
                border-color: {AppTheme.ACCENT_PRIMARY};
            }}
        """)

    def set_icon_name(self, icon_name: str, color: str = AppTheme.TEXT_SECONDARY) -> None:
        self._icon_name = icon_name
        self.setIcon(render_svg_icon(icon_name, color, self._icon_size))
