# -*- coding: utf-8 -*-
"""Reusable native PyQt5 animation helpers for ManTra Obsidian Studio."""

from typing import Callable, Iterable, Optional

from PyQt5.QtCore import (
    QAbstractAnimation,
    QEasingCurve,
    QParallelAnimationGroup,
    QPoint,
    QPropertyAnimation,
    QSequentialAnimationGroup,
    Qt,
)
from PyQt5.QtGui import QColor
from PyQt5.QtWidgets import QGraphicsOpacityEffect, QProgressBar, QWidget


class AnimationManager:
    """Centralized, leak-free PyQt5 animation orchestrator with reduced-motion support."""

    _enabled: bool = True
    _reduced_motion: bool = False
    _active: dict[tuple[int, str], QAbstractAnimation] = {}

    @classmethod
    def is_enabled(cls) -> bool:
        return cls._enabled

    @classmethod
    def set_enabled(cls, enabled: bool) -> None:
        cls._enabled = bool(enabled)
        if not cls._enabled:
            cls.stop_all()

    @classmethod
    def is_reduced_motion(cls) -> bool:
        return cls._reduced_motion

    @classmethod
    def set_reduced_motion(cls, reduced: bool) -> None:
        cls._reduced_motion = bool(reduced)

    @classmethod
    def _effective_duration(cls, duration: int) -> int:
        if not cls._enabled:
            return 0
        if cls._reduced_motion:
            return max(60, duration // 3)
        return duration

    @classmethod
    def _register(cls, target: object, key: str, anim: QAbstractAnimation) -> None:
        entry = (id(target), key)
        prev = cls._active.get(entry)
        if prev is not None and prev.state() == QAbstractAnimation.Running:
            prev.stop()
        cls._active[entry] = anim

        def _cleanup():
            if cls._active.get(entry) is anim:
                cls._active.pop(entry, None)

        anim.finished.connect(_cleanup)

    @classmethod
    def stop_all(cls, target: Optional[object] = None) -> None:
        if target is None:
            for anim in list(cls._active.values()):
                anim.stop()
            cls._active.clear()
            return
        tid = id(target)
        for key in [k for k in cls._active if k[0] == tid]:
            anim = cls._active.pop(key, None)
            if anim is not None:
                anim.stop()

    @staticmethod
    def ensure_opacity_effect(widget: QWidget) -> QGraphicsOpacityEffect:
        eff = widget.graphicsEffect()
        if isinstance(eff, QGraphicsOpacityEffect):
            return eff
        eff = QGraphicsOpacityEffect(widget)
        eff.setOpacity(1.0)
        widget.setGraphicsEffect(eff)
        return eff

    @classmethod
    def fade_in(
        cls,
        widget: QWidget,
        duration: int = 220,
        start_opacity: float = 0.0,
        end_opacity: float = 1.0,
        on_finished: Optional[Callable[[], None]] = None,
    ) -> Optional[QPropertyAnimation]:
        eff = cls.ensure_opacity_effect(widget)
        eff.setOpacity(end_opacity if not cls._enabled else start_opacity)
        widget.show()

        dur = cls._effective_duration(duration)
        if dur <= 0:
            eff.setOpacity(end_opacity)
            if on_finished:
                on_finished()
            return None

        anim = QPropertyAnimation(eff, b"opacity", widget)
        anim.setDuration(dur)
        anim.setStartValue(start_opacity)
        anim.setEndValue(end_opacity)
        anim.setEasingCurve(QEasingCurve.OutCubic)
        if on_finished:
            anim.finished.connect(on_finished)
        cls._register(widget, "opacity", anim)
        anim.start(QAbstractAnimation.DeleteWhenStopped)
        return anim

    @classmethod
    def fade_out(
        cls,
        widget: QWidget,
        duration: int = 200,
        end_opacity: float = 0.0,
        hide_on_finish: bool = True,
        on_finished: Optional[Callable[[], None]] = None,
    ) -> Optional[QPropertyAnimation]:
        eff = cls.ensure_opacity_effect(widget)
        dur = cls._effective_duration(duration)
        if dur <= 0:
            eff.setOpacity(end_opacity)
            if hide_on_finish:
                widget.hide()
            if on_finished:
                on_finished()
            return None

        anim = QPropertyAnimation(eff, b"opacity", widget)
        anim.setDuration(dur)
        anim.setStartValue(eff.opacity())
        anim.setEndValue(end_opacity)
        anim.setEasingCurve(QEasingCurve.InOutCubic)

        def _done():
            if hide_on_finish:
                widget.hide()
            if on_finished:
                on_finished()

        anim.finished.connect(_done)
        cls._register(widget, "opacity", anim)
        anim.start(QAbstractAnimation.DeleteWhenStopped)
        return anim

    @classmethod
    def slide_in(
        cls,
        widget: QWidget,
        start_offset: QPoint = QPoint(0, 10),
        duration: int = 240,
        fade: bool = True,
    ) -> Optional[QParallelAnimationGroup]:
        dur = cls._effective_duration(duration)
        target_pos = widget.pos()
        if dur <= 0 or cls._reduced_motion:
            if fade:
                return cls.fade_in(widget, duration=duration)  # type: ignore[return-value]
            widget.show()
            return None

        group = QParallelAnimationGroup(widget)
        pos_anim = QPropertyAnimation(widget, b"pos", group)
        pos_anim.setDuration(dur)
        pos_anim.setStartValue(target_pos + start_offset)
        pos_anim.setEndValue(target_pos)
        pos_anim.setEasingCurve(QEasingCurve.OutCubic)
        group.addAnimation(pos_anim)

        if fade:
            eff = cls.ensure_opacity_effect(widget)
            eff.setOpacity(0.0)
            op_anim = QPropertyAnimation(eff, b"opacity", group)
            op_anim.setDuration(dur)
            op_anim.setStartValue(0.0)
            op_anim.setEndValue(1.0)
            op_anim.setEasingCurve(QEasingCurve.OutCubic)
            group.addAnimation(op_anim)

        widget.show()
        cls._register(widget, "slide_in", group)
        group.start(QAbstractAnimation.DeleteWhenStopped)
        return group

    @classmethod
    def stagger_entrance(
        cls,
        widgets: Iterable[QWidget],
        step_delay: int = 40,
        duration: int = 260,
    ) -> Optional[QSequentialAnimationGroup]:
        items = [w for w in widgets if w is not None]
        if not items:
            return None
        dur = cls._effective_duration(duration)
        if dur <= 0:
            for w in items:
                cls.ensure_opacity_effect(w).setOpacity(1.0)
                w.show()
            return None

        seq = QSequentialAnimationGroup(items[0])
        for idx, w in enumerate(items):
            eff = cls.ensure_opacity_effect(w)
            eff.setOpacity(0.0)
            if idx > 0 and step_delay > 0 and not cls._reduced_motion:
                seq.addPause(step_delay)
            anim = QPropertyAnimation(eff, b"opacity", seq)
            anim.setDuration(dur)
            anim.setStartValue(0.0)
            anim.setEndValue(1.0)
            anim.setEasingCurve(QEasingCurve.OutCubic)
            seq.addAnimation(anim)

        cls._register(items[0], "stagger", seq)
        seq.start(QAbstractAnimation.DeleteWhenStopped)
        return seq

    @classmethod
    def animate_progress(
        cls,
        progress_bar: QProgressBar,
        target_value: int,
        duration: int = 450,
    ) -> Optional[QPropertyAnimation]:
        clamped = max(progress_bar.minimum(), min(progress_bar.maximum(), int(target_value)))
        dur = cls._effective_duration(duration)
        if dur <= 0 or progress_bar.value() == clamped:
            progress_bar.setValue(clamped)
            return None

        anim = QPropertyAnimation(progress_bar, b"value", progress_bar)
        anim.setDuration(dur)
        anim.setStartValue(progress_bar.value())
        anim.setEndValue(clamped)
        anim.setEasingCurve(QEasingCurve.InOutCubic)
        cls._register(progress_bar, "progress", anim)
        anim.start(QAbstractAnimation.DeleteWhenStopped)
        return anim

    @classmethod
    def animate_color(
        cls,
        target: object,
        prop_name: bytes,
        start_color: QColor,
        end_color: QColor,
        duration: int = 150,
    ) -> Optional[QPropertyAnimation]:
        dur = cls._effective_duration(duration)
        if dur <= 0:
            target.setProperty(prop_name.decode("ascii"), end_color)
            return None

        anim = QPropertyAnimation(target, prop_name, target)
        anim.setDuration(dur)
        anim.setStartValue(start_color)
        anim.setEndValue(end_color)
        anim.setEasingCurve(QEasingCurve.OutCubic)
        cls._register(target, f"color_{prop_name.decode('ascii')}", anim)
        anim.start(QAbstractAnimation.DeleteWhenStopped)
        return anim

    @classmethod
    def animate_toast_in(
        cls,
        widget: QWidget,
        target_pos: QPoint,
        slide_dx: int = 28,
        duration: int = 240,
    ) -> Optional[QParallelAnimationGroup]:
        dur = cls._effective_duration(duration)
        eff = cls.ensure_opacity_effect(widget)
        if dur <= 0 or cls._reduced_motion:
            eff.setOpacity(1.0)
            widget.move(target_pos)
            widget.show()
            widget.raise_()
            return None

        eff.setOpacity(0.0)
        start_pos = QPoint(target_pos.x() + slide_dx, target_pos.y())
        widget.move(start_pos)
        widget.show()
        widget.raise_()

        group = QParallelAnimationGroup(widget)
        pos_anim = QPropertyAnimation(widget, b"pos", group)
        pos_anim.setDuration(dur)
        pos_anim.setStartValue(start_pos)
        pos_anim.setEndValue(target_pos)
        pos_anim.setEasingCurve(QEasingCurve.OutCubic)

        op_anim = QPropertyAnimation(eff, b"opacity", group)
        op_anim.setDuration(dur)
        op_anim.setStartValue(0.0)
        op_anim.setEndValue(1.0)
        op_anim.setEasingCurve(QEasingCurve.OutCubic)

        group.addAnimation(pos_anim)
        group.addAnimation(op_anim)
        cls._register(widget, "toast", group)
        group.start(QAbstractAnimation.DeleteWhenStopped)
        return group
