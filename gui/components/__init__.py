# -*- coding: utf-8 -*-
"""Reusable PyQt5 Obsidian Studio component exports."""

from gui.components.animation_manager import AnimationManager
from gui.components.theme import AppTheme, render_svg_icon, render_svg_pixmap
from gui.components.buttons import PrimaryButton, SecondaryButton, IconButton
from gui.components.surfaces import (
    CardFrame,
    PageHeader,
    StatusIndicator,
    VoiceWaveform,
    EmptyState,
)
from gui.components.neural_core import NeuralCore
from gui.components.cinematic_landing import (
    CinematicAwakeningWidget,
    CinematicAwakeningWindow,
    CinematicEnterButton,
)
from gui.components.navigation import SidebarNavigation
from gui.components.command_bar import CommandBar
from gui.components.feedback import ToastNotification, ConfirmationDialog

__all__ = [
    "AnimationManager",
    "AppTheme",
    "render_svg_icon",
    "render_svg_pixmap",
    "PrimaryButton",
    "SecondaryButton",
    "IconButton",
    "CardFrame",
    "PageHeader",
    "StatusIndicator",
    "VoiceWaveform",
    "EmptyState",
    "SidebarNavigation",
    "CommandBar",
    "ToastNotification",
    "ConfirmationDialog",
]
