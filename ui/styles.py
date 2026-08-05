from string import Template


class QSSStyles:
    """
    Light/Dark QSS theme stylesheets for SnapPaper application.
    Both themes share one template and are generated from a token palette,
    so any structural change only needs to be made in one place.
    """

    # Warm paper (light) / warm charcoal (dark) — same role names on both
    # sides so inline-styled widgets (float window, dict card, etc.) can
    # pull the exact same colors used by the QSS template via get_palette().
    PALETTES = {
        "dark": {
            "base": "#241F1B",
            "mantle": "#2B2621",
            "crust": "#1F1B18",
            "surface0": "#382F28",
            "surface1": "#453B32",
            "surface2": "#574C44",
            "text": "#E8DFD3",
            "subtext1": "#C4B8A8",
            "subtext0": "#96897A",
            "overlay": "#6B5F55",
            "blue": "#E0A458",
            "lavender": "#D99AA0",
            "rosewater": "#C4A576",
            "red": "#E08277",
            "green": "#A3BB8E",
        },
        "light": {
            "base": "#FBF6EE",
            "mantle": "#F4EADA",
            "crust": "#FFFFFF",
            "surface0": "#EBDCC2",
            "surface1": "#E0D0B2",
            "surface2": "#D9C5A2",
            "text": "#3A2E22",
            "subtext1": "#7A6A55",
            "subtext0": "#A88F6E",
            "overlay": "#B5A489",
            "blue": "#C1793A",
            "lavender": "#B97C86",
            "rosewater": "#B5946A",
            "red": "#C1554B",
            "green": "#7C9473",
        },
    }

    _TEMPLATE = Template("""
    QMainWindow, QDialog {
        background-color: $base;
        color: $text;
        font-family: "Segoe UI", "PingFang SC", "Microsoft JhengHei", sans-serif;
    }

    QWidget {
        color: $text;
        font-family: "Segoe UI", "PingFang SC", "Microsoft JhengHei", sans-serif;
    }

    /* Top Action Bar & Toolbars */
    QFrame#top_bar {
        background-color: $mantle;
        border-bottom: 1px solid $surface0;
        padding: 6px;
    }

    /* Card Panels */
    QFrame#pane_card {
        background-color: $mantle;
        border: 1px solid $surface0;
        border-radius: 12px;
        padding: 10px;
    }

    QFrame#pane_card:hover {
        border: 1px solid $surface1;
    }

    /* Labels */
    QLabel {
        color: $text;
        font-size: 13px;
    }

    QLabel#pane_title_zh {
        font-weight: 600;
        font-size: 13.5px;
        color: $text;
    }

    QLabel#pane_title_en {
        font-size: 11px;
        color: $subtext0;
    }

    QLabel#badge {
        background-color: transparent;
        color: $rosewater;
        border: 1px solid $surface0;
        border-radius: 6px;
        padding: 2px 8px;
        font-size: 10.5px;
    }

    /* Text Editors */
    QTextEdit, QPlainTextEdit {
        background-color: $crust;
        color: $text;
        border: 1px solid $surface0;
        border-radius: 8px;
        padding: 12px;
        font-size: 14.5px;
        line-height: 1.7;
        selection-background-color: $surface1;
        selection-color: $blue;
    }

    QTextEdit:focus, QPlainTextEdit:focus {
        border: 1px solid $blue;
    }

    /* Buttons */
    QPushButton {
        background-color: transparent;
        color: $subtext1;
        border: 1px solid $surface1;
        border-radius: 8px;
        padding: 6px 14px;
        font-weight: 500;
        font-size: 13px;
    }

    QPushButton:hover {
        background-color: $surface0;
        border-color: $surface2;
        color: $text;
    }

    QPushButton:pressed {
        background-color: $surface2;
    }

    QPushButton#accent_btn {
        background-color: $blue;
        color: $crust;
        border: none;
        font-weight: bold;
    }

    QPushButton#accent_btn:hover {
        background-color: $lavender;
    }

    QPushButton#icon_btn {
        background-color: transparent;
        border: none;
        padding: 4px;
        border-radius: 6px;
    }

    QPushButton#icon_btn:hover {
        background-color: $surface0;
    }

    /* Checkboxes & Switches */
    QCheckBox {
        spacing: 6px;
        font-size: 13px;
        color: $subtext1;
    }

    QCheckBox::indicator {
        width: 16px;
        height: 16px;
        border-radius: 4px;
        border: 1px solid $surface2;
        background-color: $mantle;
    }

    QCheckBox::indicator:checked {
        background-color: $blue;
        border: 1px solid $blue;
        image: none;
    }

    /* Dropdown Combo Box */
    QComboBox {
        background-color: $mantle;
        border: 1px solid $surface0;
        border-radius: 8px;
        padding: 4px 10px;
        color: $text;
        min-width: 110px;
    }

    QComboBox:hover {
        border-color: $surface1;
    }

    QComboBox QAbstractItemView {
        background-color: $mantle;
        color: $text;
        selection-background-color: $surface0;
        border: 1px solid $surface0;
        border-radius: 6px;
    }

    /* History List */
    QListWidget {
        background-color: $crust;
        color: $text;
        border: 1px solid $surface0;
        border-radius: 8px;
        padding: 4px;
        font-size: 13px;
        outline: none;
    }

    QListWidget::item {
        padding: 8px 6px;
        border-radius: 6px;
    }

    QListWidget::item:hover {
        background-color: $surface0;
    }

    QListWidget::item:selected {
        background-color: $surface1;
        color: $blue;
    }

    /* Scrollbars */
    QScrollBar:vertical {
        background: $mantle;
        width: 8px;
        border-radius: 4px;
    }

    QScrollBar::handle:vertical {
        background: $surface1;
        border-radius: 4px;
        min-height: 20px;
    }

    QScrollBar::handle:vertical:hover {
        background: $surface2;
    }

    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
        height: 0px;
    }

    /* Status Bar */
    QStatusBar {
        background-color: $crust;
        color: $subtext0;
        border-top: 1px solid $surface0;
        font-size: 12px;
    }

    /* Tab Widget */
    QTabWidget::pane {
        border: 1px solid $surface0;
        background-color: $mantle;
        border-radius: 8px;
    }

    QTabBar::tab {
        background-color: $crust;
        color: $subtext0;
        padding: 8px 16px;
        border-top-left-radius: 8px;
        border-top-right-radius: 8px;
        margin-right: 2px;
    }

    QTabBar::tab:selected {
        background-color: $mantle;
        color: $blue;
        font-weight: bold;
        border-bottom: 2px solid $blue;
    }

    QTabBar::tab:hover:!selected {
        background-color: $mantle;
        color: $text;
    }
    """)

    @staticmethod
    def detect_system_theme() -> str:
        """Detects the OS light/dark preference. Falls back to 'dark' if unknown."""
        try:
            from PyQt6.QtGui import QGuiApplication
            from PyQt6.QtCore import Qt

            scheme = QGuiApplication.styleHints().colorScheme()
            if scheme == Qt.ColorScheme.Light:
                return "light"
            if scheme == Qt.ColorScheme.Dark:
                return "dark"
        except Exception:
            pass
        return "dark"

    @classmethod
    def resolve_theme(cls, theme: str = "dark") -> str:
        """Resolves 'system' to an actual 'light'/'dark' theme name."""
        if theme in cls.PALETTES:
            return theme
        return cls.detect_system_theme()

    @classmethod
    def get_palette(cls, theme: str = "dark") -> dict:
        """Returns the color-token dict for the resolved theme, for widgets
        that need raw colors instead of QSS (e.g. inline setStyleSheet)."""
        return cls.PALETTES[cls.resolve_theme(theme)]

    @classmethod
    def get_style(cls, theme: str = "dark") -> str:
        return cls._TEMPLATE.substitute(cls.get_palette(theme))

    @staticmethod
    def hex_to_rgba(hex_color: str, alpha: float) -> str:
        """Converts a '#RRGGBB' string into a CSS 'rgba(r, g, b, a)' string."""
        hex_color = hex_color.lstrip("#")
        r, g, b = (int(hex_color[i:i + 2], 16) for i in (0, 2, 4))
        return f"rgba({r}, {g}, {b}, {alpha})"
