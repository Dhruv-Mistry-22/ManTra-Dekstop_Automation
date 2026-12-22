"""ManTra — Neural Core animated status visualizer (Obsidian Studio)."""

from __future__ import annotations

import math
from typing import Optional

from PyQt5.QtCore import Qt, QTimer, QRectF, QPointF
from PyQt5.QtGui import (
    QColor,
    QFont,
    QPainter,
    QPen,
    QBrush,
    QRadialGradient,
)
from PyQt5.QtWidgets import QWidget, QSizePolicy

from gui.components.theme import AppTheme
from gui.components.animation_manager import AnimationManager


class NeuralCore(QWidget):
    """JARVIS-inspired offline AI Neural Core rendered with native QPainter.

    Visualizes real VoiceThread and TTS states without blocking the GUI thread
    or running timers while hidden/disabled.
    """

    VALID_STATES = (
        "IDLE",
        "LISTENING",
        "PROCESSING",
        "SPEAKING",
        "STOPPING",
        "OFFLINE",
        "ERROR",
    )

    _STATE_PALETTES = {
        "IDLE": (AppTheme.ACCENT_PRIMARY, AppTheme.ACCENT_SECONDARY, 0.45),
        "LISTENING": (AppTheme.ACCENT_PRIMARY, "#A8DEC0", 0.95),
        "PROCESSING": (AppTheme.ACCENT_SECONDARY, AppTheme.ACCENT_PRIMARY, 0.90),
        "SPEAKING": ("#A8DEC0", AppTheme.ACCENT_SECONDARY, 1.00),
        "STOPPING": (AppTheme.WARNING, AppTheme.TEXT_MUTED, 0.55),
        "OFFLINE": (AppTheme.TEXT_MUTED, AppTheme.BORDER, 0.25),
        "ERROR": (AppTheme.DANGER, "#8E4444", 0.45),
    }

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setMinimumSize(200, 168)
        self.setMaximumHeight(204)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        self.setAttribute(Qt.WA_TranslucentBackground, True)

        self._state: str = "IDLE"
        self._detail_text: str = "Microphone inactive"
        self._phase: float = 0.0
        self._orbit_angle: float = 0.0
        self._inner_angle: float = 0.0
        self._speed_scale: float = 0.35
        self._target_speed: float = 0.35
        self._audio_level: float = 0.0

        # Precomputed normalized neural node angles & radii (no per-frame alloc)
        self._node_specs = [
            (0.0, 0.0),
            (0.0, 0.56),
            (1.05, 0.52),
            (2.10, 0.58),
            (3.14, 0.50),
            (4.19, 0.56),
            (5.24, 0.52),
        ]
        self._node_links = [
            (0, 1), (0, 2), (0, 3), (0, 4), (0, 5), (0, 6),
            (1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (6, 1),
        ]
        self._particle_specs = [
            (0.4, 0.78, 0.8),
            (1.5, 0.86, -0.6),
            (2.6, 0.74, 1.0),
            (3.7, 0.88, -0.7),
            (4.8, 0.80, 0.9),
            (5.7, 0.84, -0.5),
        ]

        self._timer = QTimer(self)
        self._timer.setInterval(40)  # ~25 FPS max, stopped when hidden/disabled
        self._timer.timeout.connect(self._on_tick)

    # ── Public API ───────────────────────────────────────────────────────────

    def state(self) -> str:
        return self._state

    def set_state(self, state: str, detail: str = "") -> None:
        normalized = (state or "IDLE").strip().upper()
        if normalized not in self.VALID_STATES:
            normalized = "IDLE"
        self._state = normalized
        if detail:
            self._detail_text = detail
        else:
            defaults = {
                "IDLE": "Microphone inactive",
                "LISTENING": "Awaiting voice input",
                "PROCESSING": "Transcribing / analyzing",
                "SPEAKING": "Synthesizing speech",
                "STOPPING": "Stopping voice engine",
                "OFFLINE": "Voice engine offline",
                "ERROR": "Voice subsystem error",
            }
            self._detail_text = defaults.get(normalized, "")

        speed_map = {
            "IDLE": 0.35,
            "LISTENING": 1.05,
            "PROCESSING": 1.55,
            "SPEAKING": 1.35,
            "STOPPING": 0.12,
            "OFFLINE": 0.0,
            "ERROR": 0.0,
        }
        self._target_speed = speed_map[normalized]
        if normalized in ("LISTENING", "PROCESSING", "SPEAKING"):
            self._speed_scale = max(self._speed_scale, self._target_speed * 0.7)

        self._sync_timer()
        self.update()

    def set_level(self, level: float) -> None:
        self._audio_level = max(0.0, min(1.0, float(level)))
        self.update()

    def refresh_motion_settings(self) -> None:
        self._sync_timer()
        self.update()

    def cleanup(self) -> None:
        if self._timer.isActive():
            self._timer.stop()

    # ── Qt Events ────────────────────────────────────────────────────────────

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self._sync_timer()

    def hideEvent(self, event) -> None:
        super().hideEvent(event)
        if self._timer.isActive():
            self._timer.stop()

    # ── Animation Tick ───────────────────────────────────────────────────────

    def _should_animate(self) -> bool:
        if not self.isVisible():
            return False
        if not AnimationManager.is_enabled():
            return False
        if self._state in ("OFFLINE", "ERROR"):
            return False
        if AnimationManager.is_reduced_motion() and self._state == "IDLE":
            return False
        return True

    def _sync_timer(self) -> None:
        if self._should_animate():
            interval = 90 if AnimationManager.is_reduced_motion() else 40
            if self._timer.interval() != interval:
                self._timer.setInterval(interval)
            if not self._timer.isActive():
                self._timer.start()
        else:
            if self._timer.isActive():
                self._timer.stop()

    def _on_tick(self) -> None:
        if not self._should_animate():
            self._timer.stop()
            return

        # Smoothly ease speed toward target (notably for STOPPING deceleration)
        self._speed_scale += (self._target_speed - self._speed_scale) * 0.12
        motion_factor = 0.35 if AnimationManager.is_reduced_motion() else 1.0
        dt_scale = self._speed_scale * motion_factor

        self._phase = (self._phase + 0.08 * max(0.18, dt_scale)) % (math.tau * 100.0)
        self._orbit_angle = (self._orbit_angle + 1.45 * dt_scale) % 360.0
        self._inner_angle = (self._inner_angle - 2.10 * dt_scale) % 360.0

        if self._audio_level > 0.0:
            self._audio_level = max(0.0, self._audio_level - 0.06)

        self.update()

    # ── Painting ─────────────────────────────────────────────────────────────

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)

        w = self.width()
        h = self.height()

        # Reserve bottom 34px for state label + detail subtitle
        label_zone = 34
        avail_h = max(80, h - label_zone)
        cx = w / 2.0
        cy = avail_h / 2.0 + 2.0
        max_r = min(w * 0.42, avail_h * 0.46)

        primary_hex, secondary_hex, intensity = self._STATE_PALETTES[self._state]
        c_primary = QColor(primary_hex)
        c_secondary = QColor(secondary_hex)

        breath = 0.5 + 0.5 * math.sin(self._phase)
        if not AnimationManager.is_enabled() or self._state in ("OFFLINE", "ERROR"):
            breath = 0.45

        # 1. Outer ambient radial glow
        glow_r = max_r * (1.02 + 0.05 * breath * intensity)
        glow = QRadialGradient(cx, cy, glow_r)
        c_glow_center = QColor(c_primary)
        c_glow_center.setAlpha(int(48 * intensity + 22 * breath * intensity))
        c_glow_mid = QColor(c_secondary)
        c_glow_mid.setAlpha(int(18 * intensity))
        c_glow_edge = QColor(AppTheme.BACKGROUND)
        c_glow_edge.setAlpha(0)
        glow.setColorAt(0.0, c_glow_center)
        glow.setColorAt(0.55, c_glow_mid)
        glow.setColorAt(1.0, c_glow_edge)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(glow))
        painter.drawEllipse(QPointF(cx, cy), glow_r, glow_r)

        # 2. Outer circular waveform ticks
        tick_count = 36
        tick_base_r = max_r * 0.88
        for i in range(tick_count):
            ang = (i / tick_count) * math.tau
            if self._state == "SPEAKING":
                amp = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(self._phase * 2.4 + i * 0.7))
            elif self._state == "LISTENING":
                amp = 0.22 + 0.42 * (0.5 + 0.5 * math.sin(self._phase * 1.4 + i * 0.5))
                amp = max(amp, self._audio_level * 0.85)
            elif self._state == "PROCESSING":
                amp = 0.25 + 0.45 * (0.5 + 0.5 * math.sin(self._phase * 2.0 + i * 0.9))
            elif self._state == "STOPPING":
                amp = 0.14 * max(0.2, self._speed_scale)
            else:
                amp = 0.10 + 0.06 * math.sin(self._phase + i * 0.4)

            tick_len = max_r * (0.04 + 0.11 * amp)
            tick_color = QColor(c_secondary if i % 2 else c_primary)
            tick_color.setAlpha(int((55 + 145 * amp) * max(0.35, intensity)))
            painter.setPen(QPen(tick_color, 1.5, Qt.SolidLine, Qt.RoundCap))
            x1 = cx + math.cos(ang) * tick_base_r
            y1 = cy + math.sin(ang) * tick_base_r
            x2 = cx + math.cos(ang) * (tick_base_r + tick_len)
            y2 = cy + math.sin(ang) * (tick_base_r + tick_len)
            painter.drawLine(QPointF(x1, y1), QPointF(x2, y2))

        # 3. Concentric thin rings
        for ring_scale, alpha_base in ((0.82, 70), (0.64, 95), (0.42, 110)):
            r = max_r * ring_scale
            rc = QColor(AppTheme.BORDER if self._state == "OFFLINE" else c_primary)
            rc.setAlpha(int(alpha_base * max(0.4, intensity)))
            painter.setPen(QPen(rc, 1.0))
            painter.setBrush(Qt.NoBrush)
            painter.drawEllipse(QPointF(cx, cy), r, r)

        # 4. Rotating orbital arcs (two counter-rotating layers)
        if self._state != "OFFLINE":
            outer_rect = QRectF(
                cx - max_r * 0.78, cy - max_r * 0.78,
                max_r * 1.56, max_r * 1.56,
            )
            arc_pen = QPen(c_primary, 2.0, Qt.SolidLine, Qt.RoundCap)
            c_arc = QColor(c_primary)
            c_arc.setAlpha(int(170 * intensity))
            arc_pen.setColor(c_arc)
            painter.setPen(arc_pen)
            for offset in (0, 120, 240):
                painter.drawArc(
                    outer_rect,
                    int((self._orbit_angle + offset) * 16),
                    int(58 * 16),
                )

            inner_rect = QRectF(
                cx - max_r * 0.56, cy - max_r * 0.56,
                max_r * 1.12, max_r * 1.12,
            )
            c_arc2 = QColor(c_secondary)
            c_arc2.setAlpha(int(150 * intensity))
            painter.setPen(QPen(c_arc2, 1.6, Qt.SolidLine, Qt.RoundCap))
            for offset in (45, 225):
                painter.drawArc(
                    inner_rect,
                    int((self._inner_angle + offset) * 16),
                    int(80 * 16),
                )

        # 5. Subtle orbiting particles
        if not AnimationManager.is_reduced_motion() and self._state not in ("OFFLINE", "ERROR"):
            for base_ang, rad_ratio, dir_mul in self._particle_specs:
                ang = base_ang + math.radians(self._orbit_angle * 0.7 * dir_mul)
                px = cx + math.cos(ang) * (max_r * rad_ratio)
                py = cy + math.sin(ang) * (max_r * rad_ratio)
                pc = QColor(c_primary)
                pc.setAlpha(int((70 + 80 * breath) * intensity))
                painter.setPen(Qt.NoPen)
                painter.setBrush(QBrush(pc))
                painter.drawEllipse(QPointF(px, py), 1.8, 1.8)

        # 6. Interconnected neural nodes + lines inside the core
        core_r = max_r * 0.44
        rot_rad = math.radians(self._inner_angle * 0.4)
        nodes: list[QPointF] = []
        for idx, (ang, dist_ratio) in enumerate(self._node_specs):
            if idx == 0:
                nodes.append(QPointF(cx, cy))
            else:
                a = ang + rot_rad
                r_n = core_r * dist_ratio * (0.94 + 0.08 * math.sin(self._phase + idx))
                nodes.append(QPointF(cx + math.cos(a) * r_n, cy + math.sin(a) * r_n))

        for i_a, i_b in self._node_links:
            pulse = 0.5 + 0.5 * math.sin(self._phase * 1.6 + i_a + i_b)
            lc = QColor(c_secondary if (i_a + i_b) % 2 else c_primary)
            lc.setAlpha(int((45 + 110 * pulse) * intensity))
            painter.setPen(QPen(lc, 1.0))
            painter.drawLine(nodes[i_a], nodes[i_b])

        for idx, pt in enumerate(nodes):
            node_r = 2.8 if idx == 0 else 2.0
            nc = QColor(AppTheme.TEXT_PRIMARY if idx == 0 else c_primary)
            nc.setAlpha(int((140 + 100 * breath) * max(0.45, intensity)))
            painter.setPen(Qt.NoPen)
            painter.setBrush(QBrush(nc))
            painter.drawEllipse(pt, node_r, node_r)

        # 7. Central glowing neural sphere overlay
        sphere_r = max_r * (0.20 + 0.025 * breath * intensity)
        sphere_grad = QRadialGradient(cx, cy, sphere_r)
        c_core_hi = QColor(AppTheme.TEXT_PRIMARY)
        c_core_hi.setAlpha(int(120 * max(0.3, intensity)))
        c_core_lo = QColor(c_primary)
        c_core_lo.setAlpha(int(30 * intensity))
        sphere_grad.setColorAt(0.0, c_core_hi)
        sphere_grad.setColorAt(0.65, c_core_lo)
        sphere_grad.setColorAt(1.0, QColor(0, 0, 0, 0))
        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(sphere_grad))
        painter.drawEllipse(QPointF(cx, cy), sphere_r, sphere_r)

        # 8. State label & detail text beneath the core
        label_top = avail_h + 2
        state_font = QFont(AppTheme.FONT_UI, 9, QFont.Bold)
        state_font.setLetterSpacing(QFont.AbsoluteSpacing, 1.6)
        painter.setFont(state_font)
        painter.setPen(QColor(primary_hex if self._state != "IDLE" else AppTheme.TEXT_PRIMARY))
        painter.drawText(
            QRectF(0, label_top, w, 16),
            Qt.AlignHCenter | Qt.AlignVCenter,
            self._state,
        )

        if self._detail_text:
            detail_font = QFont(AppTheme.FONT_UI, 8)
            painter.setFont(detail_font)
            painter.setPen(QColor(AppTheme.TEXT_SECONDARY))
            painter.drawText(
                QRectF(8, label_top + 16, w - 16, 15),
                Qt.AlignHCenter | Qt.AlignVCenter,
                self._detail_text,
            )

        painter.end()
