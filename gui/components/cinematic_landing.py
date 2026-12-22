# -*- coding: utf-8 -*-
"""ManTra — Cinematic AI Awakening Landing Page (PyQt5 QPainter + Procedural Particles + Energy Vortex)."""

from __future__ import annotations

import math
import os
import random
from typing import Optional

from PyQt5.QtCore import (
    QEasingCurve,
    QPointF,
    QPropertyAnimation,
    QRectF,
    Qt,
    QTimer,
    pyqtProperty,
    pyqtSignal,
)
from PyQt5.QtGui import (
    QBrush,
    QColor,
    QConicalGradient,
    QFont,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QPolygonF,
    QRadialGradient,
)
from PyQt5.QtWidgets import (
    QGraphicsDropShadowEffect,
    QMainWindow,
    QPushButton,
    QWidget,
)

from gui.components.animation_manager import AnimationManager
from gui.components.theme import AppTheme


def _clamp01(x: float) -> float:
    return max(0.0, min(1.0, x))


def _smoothstep(edge0: float, edge1: float, x: float) -> float:
    if edge1 <= edge0:
        return 1.0 if x >= edge1 else 0.0
    t = _clamp01((x - edge0) / (edge1 - edge0))
    return t * t * (3.0 - 2.0 * t)


class CinematicEnterButton(QPushButton):
    """Large custom chamfered geometric ENTER button with travelling perimeter light and hover particles."""

    hoverChanged = pyqtSignal(bool)

    def __init__(self, text: str = "ENTER", parent: Optional[QWidget] = None) -> None:
        super().__init__(text, parent)
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedSize(260, 56)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setStyleSheet("QPushButton { background: transparent; border: none; }")

        self._border_angle: float = 0.0
        self._hover_t: float = 0.0
        self._press_t: float = 0.0
        self._hovered: bool = False

        # Hover reaction sparks around the button perimeter
        rng = random.Random(99)
        self._hover_sparks = [
            (rng.uniform(0.0, math.tau), rng.uniform(0.6, 1.4), rng.uniform(1.4, 2.8))
            for _ in range(16)
        ]

        self._shadow = QGraphicsDropShadowEffect(self)
        self._shadow.setOffset(0, 0)
        self._shadow.setBlurRadius(24)
        c_glow = QColor("#10B981")
        c_glow.setAlpha(120)
        self._shadow.setColor(c_glow)
        self.setGraphicsEffect(self._shadow)

        self._hover_anim = QPropertyAnimation(self, b"hoverProgress", self)
        self._hover_anim.setDuration(200)
        self._hover_anim.setEasingCurve(QEasingCurve.OutCubic)

        self._border_timer = QTimer(self)
        self._border_timer.setInterval(24)
        self._border_timer.timeout.connect(self._tick_border)

    def get_hover_progress(self) -> float:
        return self._hover_t

    def set_hover_progress(self, val: float) -> None:
        self._hover_t = float(val)
        if self._shadow is not None:
            self._shadow.setBlurRadius(24 + 18 * self._hover_t)
        self.update()

    hoverProgress = pyqtProperty(float, get_hover_progress, set_hover_progress)

    def showEvent(self, event) -> None:
        super().showEvent(event)
        if AnimationManager.is_enabled() and not AnimationManager.is_reduced_motion():
            if not self._border_timer.isActive():
                self._border_timer.start()

    def hideEvent(self, event) -> None:
        super().hideEvent(event)
        if self._border_timer.isActive():
            self._border_timer.stop()

    def cleanup(self) -> None:
        if self._border_timer.isActive():
            self._border_timer.stop()
        self._hover_anim.stop()

    def _tick_border(self) -> None:
        if not self.isVisible() or not AnimationManager.is_enabled():
            self._border_timer.stop()
            return
        speed = 4.6 if self._hovered else 2.8
        self._border_angle = (self._border_angle + speed) % 360.0
        self.update()

    def enterEvent(self, event) -> None:
        super().enterEvent(event)
        self._hovered = True
        self.hoverChanged.emit(True)
        self._hover_anim.stop()
        self._hover_anim.setStartValue(self._hover_t)
        self._hover_anim.setEndValue(1.0)
        self._hover_anim.start()

    def leaveEvent(self, event) -> None:
        super().leaveEvent(event)
        self._hovered = False
        self.hoverChanged.emit(False)
        self._hover_anim.stop()
        self._hover_anim.setStartValue(self._hover_t)
        self._hover_anim.setEndValue(0.0)
        self._hover_anim.start()

    def mousePressEvent(self, event) -> None:
        self._press_t = 1.0
        self.update()
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        self._press_t = 0.0
        self.update()
        super().mouseReleaseEvent(event)

    @staticmethod
    def _chamfer_polygon(rect: QRectF, cut: float = 13.0) -> QPolygonF:
        x1, y1, x2, y2 = rect.left(), rect.top(), rect.right(), rect.bottom()
        return QPolygonF([
            QPointF(x1 + cut, y1),
            QPointF(x2 - cut, y1),
            QPointF(x2, y1 + cut),
            QPointF(x2, y2 - cut),
            QPointF(x2 - cut, y2),
            QPointF(x1 + cut, y2),
            QPointF(x1, y2 - cut),
            QPointF(x1, y1 + cut),
        ])

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)

        rect = QRectF(self.rect()).adjusted(3.0, 3.0, -3.0, -3.0)
        if self._press_t > 0.0:
            rect = rect.adjusted(2.0, 2.0, -2.0, -2.0)

        poly = self._chamfer_polygon(rect, cut=13.0)

        # Dark translucent fill with subtle inner radial illumination
        inner_grad = QRadialGradient(rect.center(), rect.width() * 0.6)
        inner_grad.setColorAt(0.0, QColor(16, 185, 129, int(38 + 48 * self._hover_t)))
        inner_grad.setColorAt(0.65, QColor(10, 26, 22, int(210 + 25 * self._hover_t)))
        inner_grad.setColorAt(1.0, QColor(6, 12, 12, 230))
        p.setPen(Qt.NoPen)
        p.setBrush(QBrush(inner_grad))
        p.drawPolygon(poly)

        # Base emerald border
        base_pen = QPen(QColor(16, 185, 129, int(135 + 85 * self._hover_t)), 1.5)
        p.setPen(base_pen)
        p.setBrush(Qt.NoBrush)
        p.drawPolygon(poly)

        # Travelling perimeter light
        if AnimationManager.is_enabled() and not AnimationManager.is_reduced_motion():
            grad = QConicalGradient(rect.center(), -self._border_angle)
            grad.setColorAt(0.00, QColor(168, 240, 210, 255))
            grad.setColorAt(0.08, QColor(56, 189, 248, 225))
            grad.setColorAt(0.22, QColor(16, 185, 129, 35))
            grad.setColorAt(0.84, QColor(16, 185, 129, 0))
            grad.setColorAt(1.00, QColor(168, 240, 210, 255))
            p.setPen(QPen(QBrush(grad), 2.2))
            p.drawPolygon(poly)

        # Hover particle reaction along perimeter
        if self._hover_t > 0.05 and AnimationManager.is_enabled():
            p.setPen(Qt.NoPen)
            ang_rad = math.radians(self._border_angle)
            for base_a, spd, sz in self._hover_sparks:
                a = base_a + ang_rad * spd
                px = rect.center().x() + math.cos(a) * (rect.width() * 0.48)
                py = rect.center().y() + math.sin(a) * (rect.height() * 0.46)
                p.setBrush(QBrush(QColor(143, 205, 178, int(150 * self._hover_t))))
                p.drawEllipse(QPointF(px, py), sz, sz)

        # Center side accent ticks
        cy = rect.center().y()
        p.setPen(QPen(QColor(143, 205, 178, int(120 + 110 * self._hover_t)), 1.4))
        p.drawLine(QPointF(rect.left() + 14, cy), QPointF(rect.left() + 26, cy))
        p.drawLine(QPointF(rect.right() - 26, cy), QPointF(rect.right() - 14, cy))

        # Wordmark inside button
        font = QFont(AppTheme.FONT_UI, 12, QFont.Bold)
        font.setLetterSpacing(QFont.AbsoluteSpacing, 5.5)
        p.setFont(font)
        p.setPen(QColor("#F2FFF9" if self._hover_t > 0.2 else "#9CE0C2"))
        p.drawText(rect, Qt.AlignCenter, self.text())
        p.end()


class CinematicAwakeningWidget(QWidget):
    """Cinematic AI awakening: Black screen -> Neural Globe -> Activation -> Energy Vortex -> ENTER + MANTRA."""

    enterClicked = pyqtSignal()

    # Preserved Opening (0 -> 11s) + Redesigned Final Reveal (11 -> 20.5s+)
    T_BLACK_END = 2.0       # Scene 01: 0 -> 2s (preserved)
    T_GLOBE_END = 7.0       # Scene 02: 2 -> 7s (preserved)
    T_ACTIVATE_END = 11.0   # Scene 03: 7 -> 11s (preserved)
    T_VORTEX_END = 15.5     # Phase A: Energy Convergence & Vortex
    T_IDENTITY_END = 19.2   # Phase B: Particle-to-Typography MANTRA Reveal
    T_ENDING_DONE = 20.5    # Steady final state (Vortex -> ENTER -> MANTRA)

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setMinimumSize(960, 600)
        self.setStyleSheet("background-color: #030506;")

        self._elapsed: float = 0.0
        self._enter_revealed: bool = False
        self._enter_hover_boost: float = 0.0
        self._press_pulse_t: float = -1.0

        self._load_opening_pixmaps()
        self._init_procedural_geometry()

        self._enter_btn = CinematicEnterButton("ENTER", self)
        self._enter_btn.setVisible(False)
        self._enter_btn.clicked.connect(self._on_enter)
        self._enter_btn.hoverChanged.connect(self._on_enter_hover_changed)

        self._skip_btn = QPushButton("Skip Intro", self)
        self._skip_btn.setCursor(Qt.PointingHandCursor)
        self._skip_btn.setFixedSize(88, 28)
        self._skip_btn.setStyleSheet("""
            QPushButton {
                background-color: rgba(15, 23, 24, 150);
                color: #94A3B8;
                border: 1px solid #233030;
                border-radius: 6px;
                font-size: 11px;
            }
            QPushButton:hover {
                color: #8FCDB2;
                border-color: #8FCDB2;
            }
        """)
        self._skip_btn.clicked.connect(self.jump_to_ending)

        self._timer = QTimer(self)
        self._timer.setInterval(16)  # ~60 FPS target
        self._timer.timeout.connect(self._on_frame)

    def _load_opening_pixmaps(self) -> None:
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        logo_dir = os.path.join(base_dir, "logo")
        # Opening globe references only (brain reveal removed)
        self._pix_globe1 = self._safe_pix(os.path.join(logo_dir, "1.jpeg"))
        self._pix_globe2 = self._safe_pix(os.path.join(logo_dir, "3.jpeg"))

    @staticmethod
    def _safe_pix(path: str) -> Optional[QPixmap]:
        if os.path.exists(path):
            pm = QPixmap(path)
            if not pm.isNull():
                return pm
        return None

    def _init_procedural_geometry(self) -> None:
        rng = random.Random(42)

        # Opening ambient / awakening particles (preserved)
        self._particles = []
        for _ in range(95):
            ang = rng.uniform(0.0, math.tau)
            r0 = rng.uniform(0.55, 1.15)
            r1 = rng.uniform(0.10, 0.72)
            size = rng.uniform(1.2, 4.4)
            speed = rng.uniform(0.35, 1.35)
            depth = rng.uniform(0.3, 1.0)
            is_cyan = rng.random() < 0.25
            self._particles.append((ang, r0, r1, size, speed, depth, is_cyan))

        # Fibonacci sphere nodes for 3D rotating neural globe (preserved)
        self._globe_nodes: list[tuple[float, float, float, float]] = []
        n_nodes = 56
        golden_angle = math.pi * (3.0 - math.sqrt(5.0))
        for i in range(n_nodes):
            y = 1.0 - (i / float(n_nodes - 1)) * 2.0
            radius_at_y = math.sqrt(max(0.0, 1.0 - y * y))
            theta = golden_angle * i
            x = math.cos(theta) * radius_at_y
            z = math.sin(theta) * radius_at_y
            node_size = rng.uniform(2.0, 4.8)
            self._globe_nodes.append((x, y, z, node_size))

        self._globe_edges: list[tuple[int, int]] = []
        for i in range(n_nodes):
            xi, yi, zi, _ = self._globe_nodes[i]
            for j in range(i + 1, n_nodes):
                xj, yj, zj, _ = self._globe_nodes[j]
                d2 = (xi - xj) ** 2 + (yi - yj) ** 2 + (zi - zj) ** 2
                if d2 < 0.42:
                    self._globe_edges.append((i, j))

        # Vortex spiral particles (arm_idx, radius_frac, speed, size, is_cyan)
        self._vortex_particles = [
            (rng.randrange(0, 5), rng.uniform(0.12, 1.05), rng.uniform(0.7, 1.6), rng.uniform(1.3, 3.2), rng.random() < 0.28)
            for _ in range(80)
        ]

        # Particle-to-typography seeds per letter of "MANTRA" (6 letters × 14 particles)
        self._letter_sparks: list[list[tuple[float, float, float]]] = []
        for _ in range(6):
            sparks = [
                (rng.uniform(-45.0, 45.0), rng.uniform(-75.0, 45.0), rng.uniform(1.2, 2.6))
                for _ in range(14)
            ]
            self._letter_sparks.append(sparks)

    # ── Lifecycle & Controls ─────────────────────────────────────────────────

    def start(self) -> None:
        self._elapsed = 0.0
        self._enter_revealed = False
        self._press_pulse_t = -1.0
        self._enter_btn.setVisible(False)
        self._skip_btn.setVisible(True)
        if not AnimationManager.is_enabled() or AnimationManager.is_reduced_motion():
            self.jump_to_ending()
            return
        if not self._timer.isActive():
            self._timer.start()

    def seek_time(self, seconds: float) -> None:
        """Deterministic timeline seek for stage verification & screenshots."""
        self._elapsed = max(0.0, float(seconds))
        show_enter = self._elapsed >= 17.2
        self._enter_revealed = show_enter
        self._enter_btn.setVisible(show_enter)
        self._skip_btn.setVisible(not show_enter)
        self._position_controls()
        self.update()

    def jump_to_ending(self) -> None:
        self.seek_time(self.T_ENDING_DONE)

    def cleanup(self) -> None:
        if self._timer.isActive():
            self._timer.stop()
        self._enter_btn.cleanup()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self._position_controls()
        if not self._timer.isActive() and AnimationManager.is_enabled() and not AnimationManager.is_reduced_motion():
            self._timer.start()

    def hideEvent(self, event) -> None:
        super().hideEvent(event)
        if self._timer.isActive():
            self._timer.stop()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._position_controls()

    def _position_controls(self) -> None:
        w, h = self.width(), self.height()
        bw, bh = self._enter_btn.width(), self._enter_btn.height()
        # Hierarchy: 1) Energy Vortex (top/center ~30%), 2) ENTER (~49%), 3) MANTRA (~63%+)
        enter_y = int(h * 0.49 - bh * 0.5)
        self._enter_btn.move((w - bw) // 2, enter_y)
        self._skip_btn.move(w - self._skip_btn.width() - 22, 18)

    def _on_enter_hover_changed(self, hovered: bool) -> None:
        self._enter_hover_boost = 1.0 if hovered else 0.0

    def _on_enter(self) -> None:
        if self._press_pulse_t >= 0.0:
            return
        if not AnimationManager.is_enabled() or AnimationManager.is_reduced_motion():
            self.cleanup()
            self.enterClicked.emit()
            return
        self._press_pulse_t = 0.0
        QTimer.singleShot(260, self._finish_enter_transition)

    def _finish_enter_transition(self) -> None:
        self.cleanup()
        self.enterClicked.emit()

    def _on_frame(self) -> None:
        if not self.isVisible() or not AnimationManager.is_enabled():
            self._timer.stop()
            return
        self._elapsed += 0.016
        if self._press_pulse_t >= 0.0:
            self._press_pulse_t = min(1.0, self._press_pulse_t + 0.065)
        if self._elapsed >= 17.2 and not self._enter_revealed:
            self._enter_revealed = True
            self._enter_btn.setVisible(True)
            self._skip_btn.setVisible(False)
            self._position_controls()
        self.update()

    # ── Rendering Pipeline ───────────────────────────────────────────────────

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setRenderHint(QPainter.SmoothPixmapTransform, True)

        w, h = float(self.width()), float(self.height())
        cx, cy = w * 0.5, h * 0.48
        t = self._elapsed

        # 1. Deep black void background
        p.fillRect(self.rect(), QColor("#030506"))

        # Subtle ambient radial backdrop
        bg_alpha = _smoothstep(0.4, 3.0, t)
        if bg_alpha > 0.0:
            vortex_shift = _smoothstep(11.0, 14.5, t)
            by = cy * (1.0 - vortex_shift) + (h * 0.30) * vortex_shift
            bg_grad = QRadialGradient(cx, by, min(w, h) * 0.58)
            bg_grad.setColorAt(0.0, QColor(8, 46, 36, int(95 * bg_alpha)))
            bg_grad.setColorAt(0.55, QColor(5, 22, 24, int(45 * bg_alpha)))
            bg_grad.setColorAt(1.0, QColor(3, 5, 6, 0))
            p.setPen(Qt.NoPen)
            p.setBrush(QBrush(bg_grad))
            p.drawRect(self.rect())

        # 2. Opening particles (0 -> 13s, preserved)
        opening_p_fade = 1.0 - _smoothstep(11.2, 13.6, t)
        if opening_p_fade > 0.01:
            self._draw_particles(p, w, h, cx, cy, t, opening_p_fade)

        # 3. Opening Neural Globe & Activation (2 -> 12.6s, preserved)
        globe_fade_in = _smoothstep(1.8, 3.2, t)
        globe_fade_out = 1.0 - _smoothstep(10.8, 12.6, t)
        globe_alpha = globe_fade_in * globe_fade_out
        if globe_alpha > 0.01:
            activation = _smoothstep(7.0, 10.2, t)
            self._draw_neural_globe(p, cx, cy, min(w, h) * 0.28, t, globe_alpha, activation)

        # 4. Opening Scene 03 Central Energy Pulse (preserved)
        if 7.2 <= t <= 12.0:
            pulse_t = (t - 7.2) / 4.8
            self._draw_energy_pulse(p, cx, cy, min(w, h) * 0.45, pulse_t)

        # 5. Phase A: Energy Convergence & Rotating Vortex Portal (11.0s+)
        vortex_alpha = _smoothstep(11.0, 13.4, t)
        if vortex_alpha > 0.01:
            vortex_y = cy * (1.0 - _smoothstep(11.0, 14.5, t)) + (h * 0.28) * _smoothstep(11.0, 14.5, t)
            self._draw_energy_vortex(p, cx, vortex_y, min(w, h) * 0.16, t, vortex_alpha)

        # Phase A outward expansion pulse at convergence peak (13.8 -> 16.6s)
        if 13.8 <= t <= 16.6:
            exp_t = (t - 13.8) / 2.8
            self._draw_energy_pulse(p, cx, h * 0.28, min(w, h) * 0.56, exp_t)

        # 6. Phase B & D: Particle-to-Typography MANTRA Identity Reveal (below ENTER)
        if t >= 14.8:
            self._draw_mantra_typography_reveal(p, w, h, t)

        # 7. Press shockwave animation when ENTER is clicked
        if self._press_pulse_t >= 0.0:
            btn_cy = h * 0.49
            self._draw_energy_pulse(p, cx, btn_cy, min(w, h) * 0.55, self._press_pulse_t)

        p.end()

    # ── Preserved Opening Helpers ────────────────────────────────────────────

    def _draw_particles(self, p: QPainter, w: float, h: float, cx: float, cy: float, t: float, fade: float) -> None:
        base_r = min(w, h) * 0.46
        gather = _smoothstep(0.2, 2.2, t)
        activate_boost = 1.0 + 1.4 * _smoothstep(7.0, 10.5, t)

        p.setPen(Qt.NoPen)
        for ang, r0, r1, size, speed, depth, is_cyan in self._particles:
            cur_ang = ang + t * 0.22 * speed * activate_boost
            r_norm = r0 + (r1 - r0) * gather
            px = cx + math.cos(cur_ang) * base_r * r_norm
            py = cy + math.sin(cur_ang) * base_r * r_norm * 0.88

            alpha = int(_smoothstep(0.1, 1.4, t) * 190 * depth * fade)
            if alpha <= 2:
                continue
            col = QColor(56, 189, 248, alpha) if is_cyan else QColor(16, 185, 129, alpha)
            p.setBrush(QBrush(col))
            p.drawEllipse(QPointF(px, py), size * depth, size * depth)

    def _draw_neural_globe(
        self,
        p: QPainter,
        cx: float,
        cy: float,
        radius: float,
        t: float,
        alpha: float,
        activation: float,
    ) -> None:
        ref_pm = self._pix_globe2 if activation > 0.45 else self._pix_globe1
        if ref_pm is not None:
            p.save()
            p.setCompositionMode(QPainter.CompositionMode_Screen)
            p.setOpacity(alpha * (0.35 + 0.35 * activation))
            side = radius * 2.25
            p.drawPixmap(QRectF(cx - side / 2, cy - side / 2, side, side), ref_pm, QRectF(ref_pm.rect()))
            p.restore()

        yaw = t * (0.32 + 0.35 * activation)
        pitch = 0.25 + 0.12 * math.sin(t * 0.4)
        cam_dx = math.sin(t * 0.6) * 4.0
        cam_dy = math.cos(t * 0.5) * 3.0
        gx, gy = cx + cam_dx, cy + cam_dy

        cos_y, sin_y = math.cos(yaw), math.sin(yaw)
        cos_p, sin_p = math.cos(pitch), math.sin(pitch)

        projected: list[tuple[float, float, float, float]] = []
        for x, y, z, n_size in self._globe_nodes:
            rx = x * cos_y + z * sin_y
            rz = -x * sin_y + z * cos_y
            ry = y * cos_p - rz * sin_p
            rz2 = y * sin_p + rz * cos_p

            persp = 1.0 / (1.0 - rz2 * 0.28)
            sx = gx + rx * radius * persp
            sy = gy + ry * radius * persp
            depth_norm = _clamp01((rz2 + 1.0) * 0.5)
            projected.append((sx, sy, depth_norm, n_size))

        for idx, (i, j) in enumerate(self._globe_edges):
            x1, y1, d1, _ = projected[i]
            x2, y2, d2, _ = projected[j]
            avg_d = (d1 + d2) * 0.5
            pulse = 0.5 + 0.5 * math.sin(t * 5.0 + idx * 0.45) if activation > 0.1 else 0.0
            line_a = int(alpha * (35 + 115 * avg_d + 70 * activation * pulse))
            if line_a <= 3:
                continue
            col = QColor(143, 205, 178, line_a) if (activation > 0.4 and idx % 3 == 0) else QColor(16, 185, 129, line_a)
            p.setPen(QPen(col, 0.9 + 0.6 * avg_d + 0.5 * activation * pulse))
            p.drawLine(QPointF(x1, y1), QPointF(x2, y2))

        p.setPen(Qt.NoPen)
        for sx, sy, depth_norm, n_size in projected:
            na = int(alpha * (70 + 185 * depth_norm))
            col = QColor(168, 240, 210, na) if depth_norm > 0.65 else QColor(16, 185, 129, na)
            p.setBrush(QBrush(col))
            r_pt = n_size * (0.55 + 0.55 * depth_norm) * (1.0 + 0.2 * activation)
            p.drawEllipse(QPointF(sx, sy), r_pt, r_pt)

    def _draw_energy_pulse(self, p: QPainter, cx: float, cy: float, max_r: float, pulse_t: float) -> None:
        r = max_r * (0.15 + 0.85 * pulse_t)
        a = int(200 * (1.0 - pulse_t) * _smoothstep(0.0, 0.15, pulse_t))
        if a <= 2:
            return
        grad = QRadialGradient(cx, cy, r)
        grad.setColorAt(0.0, QColor(143, 205, 178, 0))
        grad.setColorAt(0.75, QColor(16, 185, 129, a))
        grad.setColorAt(0.92, QColor(56, 189, 248, int(a * 0.75)))
        grad.setColorAt(1.0, QColor(3, 5, 6, 0))
        p.setPen(Qt.NoPen)
        p.setBrush(QBrush(grad))
        p.drawEllipse(QPointF(cx, cy), r, r)

    # ── Redesigned Final Reveal: Phase A (Energy Vortex) ─────────────────────

    def _draw_energy_vortex(self, p: QPainter, cx: float, cy: float, base_r: float, t: float, alpha: float) -> None:
        boost = 1.0 + 0.35 * self._enter_hover_boost
        # 1. Volumetric core glow
        core_r = base_r * (1.45 + 0.12 * math.sin(t * 2.1))
        vol = QRadialGradient(cx, cy, core_r)
        vol.setColorAt(0.0, QColor(185, 250, 225, int(115 * alpha * boost)))
        vol.setColorAt(0.28, QColor(16, 185, 129, int(85 * alpha)))
        vol.setColorAt(0.62, QColor(56, 189, 248, int(35 * alpha)))
        vol.setColorAt(1.0, QColor(3, 5, 6, 0))
        p.setPen(Qt.NoPen)
        p.setBrush(QBrush(vol))
        p.drawEllipse(QPointF(cx, cy), core_r, core_r)

        # 2. Multi-layer tilted luminous energy rings (subtle perspective)
        ring_specs = [
            (1.12, 0.70, 18.0, 1.0, 150, "#10B981", 1.8),
            (0.90, 0.76, -24.0, -1.4, 180, "#8FCDB2", 1.5),
            (0.68, 0.82, 12.0, 2.0, 195, "#38BDF8", 1.3),
            (0.45, 0.88, -10.0, -2.5, 215, "#A8F0D2", 1.4),
        ]
        for r_mul, y_squash, tilt_deg, spin, base_a, hex_col, pen_w in ring_specs:
            p.save()
            p.translate(cx, cy)
            p.rotate(tilt_deg + math.sin(t * 0.7) * 4.0)
            p.scale(1.0, y_squash)
            r = base_r * r_mul
            rect = QRectF(-r, -r, r * 2.0, r * 2.0)

            c_ring = QColor(hex_col)
            c_ring.setAlpha(int(base_a * 0.32 * alpha))
            p.setPen(QPen(c_ring, 1.0))
            p.setBrush(Qt.NoBrush)
            p.drawEllipse(rect)

            c_arc = QColor(hex_col)
            c_arc.setAlpha(int(base_a * alpha))
            p.setPen(QPen(c_arc, pen_w, Qt.SolidLine, Qt.RoundCap))
            ang_deg = (t * 42.0 * spin * boost) % 360.0
            for offset in (0.0, 180.0):
                p.drawArc(rect, int((ang_deg + offset) * 16), int(88 * 16))
            p.restore()

        # 3. Spiral vortex particles converging inward
        p.setPen(Qt.NoPen)
        for arm_idx, r_frac, spd, sz, is_cyan in self._vortex_particles:
            phase = (r_frac - t * 0.16 * spd * boost) % 1.0
            ang = (arm_idx * (math.tau / 5.0)) + (1.0 - phase) * 3.4 + t * 0.85 * boost
            rx = base_r * 1.45 * phase
            ry = rx * 0.74
            px = cx + math.cos(ang) * rx
            py = cy + math.sin(ang) * ry
            pa = int(alpha * (1.0 - abs(phase - 0.5) * 1.6) * 210)
            if pa <= 3:
                continue
            col = QColor(56, 189, 248, pa) if is_cyan else QColor(143, 205, 178, pa)
            p.setBrush(QBrush(col))
            p.drawEllipse(QPointF(px, py), sz, sz)

        # 4. Crisp central singularity core
        p.setBrush(QBrush(QColor(235, 255, 248, int(210 * alpha))))
        p.drawEllipse(QPointF(cx, cy), 4.0, 4.0)

    # ── Redesigned Final Reveal: Phase B & D (Particle-to-Typography) ────────

    def _draw_mantra_typography_reveal(self, p: QPainter, w: float, h: float, t: float) -> None:
        word = "MANTRA"
        # Typography positioned cleanly BELOW ENTER (ENTER center is 0.49*h)
        word_y = h * 0.63
        sub_y = h * 0.72
        tag_y = h * 0.775

        font = QFont(AppTheme.FONT_UI, 36, QFont.Bold)
        font.setStyleStrategy(QFont.PreferAntialias)
        p.setFont(font)

        # Custom wide tracking for futuristic wordmark
        step_x = min(56.0, w * 0.046)
        start_x = w * 0.5 - (len(word) - 1) * step_x * 0.5

        # Travelling emerald light sweep across the completed wordmark
        sweep_x = (start_x - 80.0) + ((t * 140.0) % (len(word) * step_x + 200.0))
        text_grad = QLinearGradient(sweep_x - 70.0, word_y, sweep_x + 70.0, word_y)
        text_grad.setColorAt(0.0, QColor("#E2E8F0"))
        text_grad.setColorAt(0.5, QColor("#A8F0D2"))
        text_grad.setColorAt(1.0, QColor("#E2E8F0"))

        for idx, ch in enumerate(word):
            ch_start = 14.9 + idx * 0.34
            prog = _smoothstep(ch_start, ch_start + 0.85, t)
            if prog <= 0.01:
                continue

            lx = start_x + idx * step_x
            # Converging sparks that coalesce into the letter
            spark_alpha = (1.0 - prog) * _smoothstep(ch_start, ch_start + 0.2, t)
            if spark_alpha > 0.02:
                p.setPen(Qt.NoPen)
                for ox, oy, sz in self._letter_sparks[idx]:
                    sx = lx + ox * (1.0 - prog)
                    sy = word_y + oy * (1.0 - prog)
                    p.setBrush(QBrush(QColor(16, 185, 129, int(210 * spark_alpha))))
                    p.drawEllipse(QPointF(sx, sy), sz, sz)

            # Progressive glyph materialization with subtle emerald glow
            p.save()
            p.setOpacity(prog)
            glow_pen = QPen(QColor(16, 185, 129, int(110 * prog)))
            p.setPen(glow_pen)
            box = QRectF(lx - 32, word_y - 30, 64, 60)
            p.drawText(box.adjusted(0, 1, 0, 1), Qt.AlignCenter, ch)

            p.setPen(QPen(QBrush(text_grad), 1.0))
            p.drawText(box, Qt.AlignCenter, ch)
            p.restore()

        # Subtitle: OFFLINE DESKTOP INTELLIGENCE
        sub_alpha = _smoothstep(17.2, 18.6, t)
        if sub_alpha > 0.01:
            sub_font = QFont(AppTheme.FONT_UI, 10, QFont.DemiBold)
            sub_font.setLetterSpacing(QFont.AbsoluteSpacing, 5.6)
            p.setFont(sub_font)
            p.setPen(QColor(143, 205, 178, int(225 * sub_alpha)))
            p.drawText(QRectF(0, sub_y - 14, w, 28), Qt.AlignCenter, "OFFLINE DESKTOP INTELLIGENCE")

        # Short tagline below subtitle
        tag_alpha = _smoothstep(18.0, 19.4, t)
        if tag_alpha > 0.01:
            tag_font = QFont(AppTheme.FONT_UI, 10)
            p.setFont(tag_font)
            p.setPen(QColor(148, 163, 184, int(185 * tag_alpha)))
            p.drawText(
                QRectF(0, tag_y - 12, w, 24),
                Qt.AlignCenter,
                "An intelligent presence. Entirely offline.",
            )


class CinematicAwakeningWindow(QMainWindow):
    """Frameless cinematic launcher window that transitions into MantraGUI on ENTER."""

    entered = pyqtSignal()

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("ManTra — Awakening")
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Window)
        self.resize(1366, 768)
        self.setStyleSheet("background-color: #030506;")

        self._canvas = CinematicAwakeningWidget(self)
        self._canvas.enterClicked.connect(self._handle_enter)
        self.setCentralWidget(self._canvas)
        self._canvas.start()

    def _handle_enter(self) -> None:
        self.entered.emit()
        self.close()

    def closeEvent(self, event) -> None:
        self._canvas.cleanup()
        super().closeEvent(event)
