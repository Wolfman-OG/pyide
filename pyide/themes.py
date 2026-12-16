"""Light and dark colour themes for the whole application."""
from PySide6.QtCore import QSettings, Qt
from PySide6.QtGui import QColor, QGuiApplication, QPalette

THEMES = {
    "light": {
        "window": "#f0f2f5", "window_text": "#1f2328", "base": "#ffffff", "alt_base": "#f6f8fa",
        "text": "#1f2328", "button": "#e6e9ed", "button_text": "#1f2328", "disabled": "#8c959f",
        "highlight": "#0969da", "highlighted_text": "#ffffff", "link": "#0969da",
        "tooltip_base": "#fff8c5", "tooltip_text": "#1f2328",
        "editor_bg": "#ffffff", "editor_fg": "#1f2328", "selection": "#b6d6fd",
        "current_line": "#eef2f7", "debug_line": "#ffe58f",
        "gutter_bg": "#f1f3f5", "gutter_fg": "#6e7781", "gutter_problem": "#bc4c00",
        "breakpoint": "#d1242f", "squiggle": "#bc4c00",
        "syntax": {"keyword": "#cf222e", "string": "#0a7a2f", "comment": "#6e7781",
                   "number": "#0550ae", "decorator": "#8250df", "defname": "#6639ba",
                   "builtin": "#0550ae", "self": "#953800"},
    },
    "dark": {
        "window": "#2b2d30", "window_text": "#dfe1e5", "base": "#1e1f22", "alt_base": "#26282b",
        "text": "#dfe1e5", "button": "#393b40", "button_text": "#dfe1e5", "disabled": "#7d8590",
        "highlight": "#2f65ca", "highlighted_text": "#ffffff", "link": "#6cb6ff",
        "tooltip_base": "#3c3f41", "tooltip_text": "#dfe1e5",
        "editor_bg": "#1e1f22", "editor_fg": "#dfe1e5", "selection": "#2f4f7f",
        "current_line": "#2a2d33", "debug_line": "#4a3d00",
        "gutter_bg": "#26282b", "gutter_fg": "#8b949e", "gutter_problem": "#ffa657",
        "breakpoint": "#f85149", "squiggle": "#ffa657",
        "syntax": {"keyword": "#ff7b72", "string": "#7ee787", "comment": "#8b949e",
                   "number": "#79c0ff", "decorator": "#d2a8ff", "defname": "#d2a8ff",
                   "builtin": "#79c0ff", "self": "#ffa657"},
    },
}


def make_palette(theme):
    palette = QPalette()
    roles = {
        QPalette.Window: "window", QPalette.WindowText: "window_text", QPalette.Base: "base",
        QPalette.AlternateBase: "alt_base", QPalette.Text: "text", QPalette.Button: "button",
        QPalette.ButtonText: "button_text", QPalette.Highlight: "highlight",
        QPalette.HighlightedText: "highlighted_text", QPalette.Link: "link",
        QPalette.ToolTipBase: "tooltip_base", QPalette.ToolTipText: "tooltip_text",
        QPalette.PlaceholderText: "disabled",
    }
    for role, key in roles.items():
        palette.setColor(role, QColor(theme[key]))
    for role in (QPalette.Text, QPalette.WindowText, QPalette.ButtonText):
        palette.setColor(QPalette.Disabled, role, QColor(theme["disabled"]))
    return palette


def apply(app, name):
    app.setStyle("Fusion")
    app.setPalette(make_palette(THEMES[name]))


def save_name(name):
    QSettings("PyIDE", "PyIDE").setValue("theme", name)


def load_name():
    """The saved choice, else follow the system setting, else light."""
    saved = QSettings("PyIDE", "PyIDE").value("theme", "")
    if saved in THEMES:
        return saved
    try:
        if QGuiApplication.styleHints().colorScheme() == Qt.ColorScheme.Dark:
            return "dark"
    except AttributeError:
        pass
    return "light"
