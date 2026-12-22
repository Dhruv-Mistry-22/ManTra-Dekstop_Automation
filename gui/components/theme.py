# -*- coding: utf-8 -*-
"""Obsidian Studio design tokens, QSS helpers, and thin-line SVG icon renderer."""

from PyQt5.QtCore import Qt, QByteArray, QSize
from PyQt5.QtGui import QIcon, QPixmap, QPainter
from PyQt5.QtSvg import QSvgRenderer


class AppTheme:
    """Central design tokens and stylesheet definitions for ManTra Obsidian Studio."""

    # Core Color Tokens
    BACKGROUND       = "#0B0F10"
    SURFACE          = "#141A1B"
    SURFACE_ELEVATED = "#1B2424"
    BORDER           = "#2B3836"
    ACCENT_PRIMARY   = "#8FCAA8"
    ACCENT_SECONDARY = "#4FAEAA"
    TEXT_PRIMARY     = "#F2F5F2"
    TEXT_SECONDARY   = "#A7B3AE"

    # Restrained Supporting Tokens
    TEXT_MUTED       = "#6E7B76"
    BORDER_SUBTLE    = "#1F2928"
    DANGER           = "#D96B6B"
    WARNING          = "#D9A45B"
    SUCCESS          = "#8FCAA8"

    # Typography (quoted for valid Qt QSS parsing)
    FONT_UI   = '"Segoe UI", "Segoe UI Variable", sans-serif'
    FONT_MONO = '"Cascadia Code", "Consolas", monospace'

    # Layout Metrics
    RADIUS_SM = 6
    RADIUS_MD = 8
    RADIUS_LG = 10
    SIDEBAR_WIDTH = 224
    TITLEBAR_HEIGHT = 48

    @classmethod
    def global_stylesheet(cls) -> str:
        return f"""
        QMainWindow, QDialog {{
            background-color: {cls.BACKGROUND};
            color: {cls.TEXT_PRIMARY};
            font-family: {cls.FONT_UI};
            font-size: 13px;
        }}
        QWidget {{
            color: {cls.TEXT_PRIMARY};
            font-family: {cls.FONT_UI};
        }}
        QScrollArea {{
            background: transparent;
            border: none;
        }}
        QScrollBar:vertical {{
            background: transparent;
            width: 8px;
            margin: 4px 2px 4px 2px;
        }}
        QScrollBar::handle:vertical {{
            background: {cls.BORDER};
            border-radius: 4px;
            min-height: 28px;
        }}
        QScrollBar::handle:vertical:hover {{
            background: {cls.TEXT_MUTED};
        }}
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical,
        QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
            background: none;
            height: 0px;
        }}
        QToolTip {{
            background-color: {cls.SURFACE_ELEVATED};
            color: {cls.TEXT_PRIMARY};
            border: 1px solid {cls.BORDER};
            border-radius: 6px;
            padding: 6px 10px;
            font-size: 12px;
        }}
        """


_SVG_PATHS = {
    "brand": (
        '<polygon points="12,2 20,7 20,17 12,22 4,17 4,7"/>'
        '<circle cx="12" cy="12" r="2.5"/>'
    ),
    "overview": (
        '<rect x="3" y="3" width="7" height="7" rx="1.5"/>'
        '<rect x="14" y="3" width="7" height="7" rx="1.5"/>'
        '<rect x="3" y="14" width="7" height="7" rx="1.5"/>'
        '<rect x="14" y="14" width="7" height="7" rx="1.5"/>'
    ),
    "files": (
        '<path d="M3 6a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6z"/>'
    ),
    "file": (
        '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>'
        '<polyline points="14,2 14,8 20,8"/>'
    ),
    "apps": (
        '<rect x="4" y="4" width="16" height="16" rx="2"/>'
        '<path d="M4 9h16"/><path d="M9 9v11"/>'
    ),
    "system": (
        '<rect x="2" y="4" width="20" height="14" rx="2"/>'
        '<path d="M8 21h8"/><path d="M12 18v3"/>'
    ),
    "automation": (
        '<polygon points="6,4 20,12 6,20 6,4"/>'
    ),
    "intelligence": (
        '<circle cx="12" cy="12" r="3"/>'
        '<path d="M12 3v3"/><path d="M12 18v3"/>'
        '<path d="M4.2 7.5l2.6 1.5"/><path d="M17.2 15l2.6 1.5"/>'
        '<path d="M19.8 7.5l-2.6 1.5"/><path d="M6.8 15l-2.6 1.5"/>'
    ),
    "voice": (
        '<rect x="9" y="3" width="6" height="11" rx="3"/>'
        '<path d="M5 11a7 7 0 0 0 14 0"/>'
        '<path d="M12 18v3"/><path d="M8 21h8"/>'
    ),
    "history": (
        '<circle cx="12" cy="12" r="9"/>'
        '<polyline points="12,7 12,12 15.5,14"/>'
    ),
    "settings": (
        '<circle cx="12" cy="12" r="3"/>'
        '<path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09a1.65 1.65 0 0 0-1-1.51 1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 1 1 0-4h.09a1.65 1.65 0 0 0 1.51-1 1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33h.09a1.65 1.65 0 0 0 1-1.51V3a2 2 0 1 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82v.09a1.65 1.65 0 0 0 1.51 1H21a2 2 0 1 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/>'
    ),
    "command": (
        '<polyline points="5,8 10,12 5,16"/>'
        '<line x1="12" y1="16" x2="19" y2="16"/>'
    ),
    "send": (
        '<line x1="5" y1="12" x2="19" y2="12"/>'
        '<polyline points="13,6 19,12 13,18"/>'
    ),
    "minimize": '<line x1="6" y1="12" x2="18" y2="12"/>',
    "maximize": '<rect x="6" y="6" width="12" height="12" rx="1.5"/>',
    "restore": (
        '<rect x="5" y="8" width="10" height="10" rx="1.5"/>'
        '<path d="M8 8V6a1.5 1.5 0 0 1 1.5-1.5H18A1.5 1.5 0 0 1 19.5 6v8.5A1.5 1.5 0 0 1 18 16h-2"/>'
    ),
    "close": (
        '<line x1="6" y1="6" x2="18" y2="18"/>'
        '<line x1="18" y1="6" x2="6" y2="18"/>'
    ),
    "check": '<polyline points="5,13 10,18 19,7"/>',
    "alert": (
        '<circle cx="12" cy="12" r="9"/>'
        '<line x1="12" y1="8" x2="12" y2="13"/>'
        '<circle cx="12" cy="16.5" r="0.6"/>'
    ),
}


def render_svg_pixmap(name: str, color: str = AppTheme.TEXT_SECONDARY, size: int = 18) -> QPixmap:
    """Render a crisp thin-line SVG icon to a QPixmap at the requested size."""
    body = _SVG_PATHS.get(name, _SVG_PATHS["overview"])
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
        f'viewBox="0 0 24 24" fill="none" stroke="{color}" '
        f'stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">'
        f'{body}</svg>'
    )
    renderer = QSvgRenderer(QByteArray(svg.encode("utf-8")))
    pixmap = QPixmap(QSize(size, size))
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    renderer.render(painter)
    painter.end()
    return pixmap


def render_svg_icon(name: str, color: str = AppTheme.TEXT_SECONDARY, size: int = 18) -> QIcon:
    """Return a QIcon wrapping a thin-line SVG icon."""
    return QIcon(render_svg_pixmap(name, color, size))
