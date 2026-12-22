# -*- coding: utf-8 -*-
"""Compact left sidebar navigation with smooth Obsidian Studio transitions."""

from PyQt5.QtCore import Qt, QPoint, QPropertyAnimation, QEasingCurve, QSize, pyqtProperty, pyqtSignal
from PyQt5.QtGui import QColor, QPainter, QBrush, QPen
from PyQt5.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout

from gui.components.animation_manager import AnimationManager
from gui.components.surfaces import StatusIndicator
from gui.components.theme import AppTheme, render_svg_icon


class _NavButton(QPushButton):
    """Sidebar navigation item with smooth hover background and icon color transition."""

    def __init__(self, icon_name: str, label: str, parent=None):
        super().__init__(label, parent)
        self._icon_name = icon_name
        self._active = False
        self._hover_t = 0.0
        self.setCheckable(True)
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedHeight(38)
        self.setIconSize(QSize(16, 16))
        self.setStyleSheet("QPushButton { background: transparent; border: none; text-align: left; }")

        self._hover_anim = QPropertyAnimation(self, b"hoverProgress", self)
        self._hover_anim.setDuration(150)
        self._hover_anim.setEasingCurve(QEasingCurve.OutCubic)
        self._refresh_icon()

    def get_hover_progress(self) -> float:
        return self._hover_t

    def set_hover_progress(self, val: float) -> None:
        self._hover_t = float(val)
        self._refresh_icon()
        self.update()

    hoverProgress = pyqtProperty(float, get_hover_progress, set_hover_progress)

    def set_active(self, active: bool) -> None:
        self._active = active
        self.setChecked(active)
        self._refresh_icon()
        self.update()

    def _refresh_icon(self) -> None:
        if self._active:
            col = AppTheme.ACCENT_PRIMARY
        elif self._hover_t > 0.5:
            col = AppTheme.TEXT_PRIMARY
        else:
            col = AppTheme.TEXT_SECONDARY
        self.setIcon(render_svg_icon(self._icon_name, col, 16))

    def enterEvent(self, event) -> None:
        super().enterEvent(event)
        if not self._active and AnimationManager.is_enabled():
            self._hover_anim.stop()
            self._hover_anim.setDuration(150 if not AnimationManager.is_reduced_motion() else 60)
            self._hover_anim.setStartValue(self._hover_t)
            self._hover_anim.setEndValue(1.0)
            self._hover_anim.start()
        elif not self._active:
            self.set_hover_progress(1.0)

    def leaveEvent(self, event) -> None:
        super().leaveEvent(event)
        if not self._active and AnimationManager.is_enabled():
            self._hover_anim.stop()
            self._hover_anim.setDuration(150 if not AnimationManager.is_reduced_motion() else 60)
            self._hover_anim.setStartValue(self._hover_t)
            self._hover_anim.setEndValue(0.0)
            self._hover_anim.start()
        elif not self._active:
            self.set_hover_progress(0.0)

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = self.rect()

        if self._active:
            bg = QColor(AppTheme.SURFACE_ELEVATED)
            p.setPen(Qt.NoPen)
            p.setBrush(QBrush(bg))
            p.drawRoundedRect(r, 6, 6)
        elif self._hover_t > 0.01:
            bg = QColor(AppTheme.SURFACE_ELEVATED)
            bg.setAlpha(int(165 * self._hover_t))
            p.setPen(Qt.NoPen)
            p.setBrush(QBrush(bg))
            p.drawRoundedRect(r, 6, 6)

        if self.hasFocus() and not self._active:
            p.setPen(QPen(QColor(AppTheme.BORDER), 1))
            p.setBrush(Qt.NoBrush)
            p.drawRoundedRect(r.adjusted(1, 1, -1, -1), 6, 6)

        # Draw icon
        pix = self.icon().pixmap(self.iconSize())
        iy = (r.height() - pix.height()) // 2
        p.drawPixmap(14, iy, pix)

        # Draw label
        if self._active:
            tc = QColor(AppTheme.TEXT_PRIMARY)
            font = self.font()
            font.setWeight(63)  # SemiBold
            p.setFont(font)
        else:
            c_sec = QColor(AppTheme.TEXT_SECONDARY)
            c_pri = QColor(AppTheme.TEXT_PRIMARY)
            t = self._hover_t
            tc = QColor(
                int(c_sec.red() + (c_pri.red() - c_sec.red()) * t),
                int(c_sec.green() + (c_pri.green() - c_sec.green()) * t),
                int(c_sec.blue() + (c_pri.blue() - c_sec.blue()) * t),
            )
            font = self.font()
            font.setWeight(50)
            p.setFont(font)

        p.setPen(tc)
        p.drawText(r.adjusted(40, 0, -10, 0), Qt.AlignVCenter | Qt.AlignLeft, self.text())
        p.end()


class SidebarNavigation(QFrame):
    """Left navigation rail hosting all 9 ManTra workspace sections."""

    sectionChanged = pyqtSignal(int)

    NAV_ITEMS = [
        ("overview",     "Overview"),
        ("files",        "Files"),
        ("apps",         "Applications"),
        ("system",       "System"),
        ("automation",   "Automation"),
        ("intelligence", "Intelligence"),
        ("voice",        "Voice"),
        ("history",      "History"),
        ("settings",     "Settings"),
    ]

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedWidth(AppTheme.SIDEBAR_WIDTH)
        self.setObjectName("SidebarNavigation")
        self.setStyleSheet(f"""
            QFrame#SidebarNavigation {{
                background-color: {AppTheme.SURFACE};
                border-right: 1px solid {AppTheme.BORDER};
            }}
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 16, 12, 14)
        layout.setSpacing(4)

        section_lbl = QLabel("Workspace")
        section_lbl.setStyleSheet(
            f"color: {AppTheme.TEXT_MUTED}; font-size: 11px; "
            f"font-weight: 600; padding: 0px 10px 6px 10px; background: transparent;"
        )
        layout.addWidget(section_lbl)

        self._buttons: list[_NavButton] = []
        for idx, (icon_name, label) in enumerate(self.NAV_ITEMS):
            btn = _NavButton(icon_name, label)
            btn.clicked.connect(lambda _=False, i=idx: self.set_current_index(i))
            self._buttons.append(btn)
            layout.addWidget(btn)

        layout.addStretch()

        footer = QHBoxLayout()
        footer.setContentsMargins(4, 8, 4, 0)
        self._engine_status = StatusIndicator("Offline Engine", "ready")
        footer.addWidget(self._engine_status)
        layout.addLayout(footer)

        # Sliding sage active indicator bar
        self._indicator = QFrame(self)
        self._indicator.setFixedSize(3, 24)
        self._indicator.setStyleSheet(
            f"background-color: {AppTheme.ACCENT_PRIMARY}; border-radius: 1px;"
        )
        self._ind_anim = QPropertyAnimation(self._indicator, b"pos", self)
        self._ind_anim.setDuration(200)
        self._ind_anim.setEasingCurve(QEasingCurve.OutCubic)
        self._current_idx = 0

        self.set_current_index(0, emit=False)

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self._position_indicator(self._current_idx, animate=False)

    def _position_indicator(self, index: int, animate: bool = True) -> None:
        if not (0 <= index < len(self._buttons)):
            return
        btn = self._buttons[index]
        target = QPoint(12, btn.y() + (btn.height() - self._indicator.height()) // 2)
        self._indicator.raise_()
        if animate and AnimationManager.is_enabled() and self.isVisible():
            self._ind_anim.stop()
            self._ind_anim.setDuration(200 if not AnimationManager.is_reduced_motion() else 70)
            self._ind_anim.setStartValue(self._indicator.pos())
            self._ind_anim.setEndValue(target)
            self._ind_anim.start()
        else:
            self._indicator.move(target)

    def set_current_index(self, index: int, emit: bool = True) -> None:
        if not (0 <= index < len(self._buttons)):
            return
        self._current_idx = index
        for i, btn in enumerate(self._buttons):
            btn.set_active(i == index)
        self._position_indicator(index, animate=emit)
        if emit:
            self.sectionChanged.emit(index)

    def set_engine_status(self, text: str, state: str = "ready") -> None:
        self._engine_status.set_status(text, state)
