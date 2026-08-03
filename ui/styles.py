class QSSStyles:
    """
    Modern dark/light QSS theme stylesheets for SnapPaper application.
    """

    DARK_THEME = """
    QMainWindow, QDialog {
        background-color: #1E1E2E;
        color: #CDD6F4;
        font-family: "Segoe UI", "PingFang SC", "Microsoft JhengHei", sans-serif;
    }

    QWidget {
        color: #CDD6F4;
        font-family: "Segoe UI", "PingFang SC", "Microsoft JhengHei", sans-serif;
    }

    /* Top Action Bar & Toolbars */
    QFrame#top_bar {
        background-color: #181825;
        border-bottom: 1px solid #313244;
        padding: 6px;
    }

    /* Card Panels */
    QFrame#pane_card {
        background-color: #181825;
        border: 1px solid #313244;
        border-radius: 12px;
        padding: 10px;
    }

    QFrame#pane_card:hover {
        border: 1px solid #45475A;
    }

    /* Labels */
    QLabel {
        color: #CDD6F4;
        font-size: 13px;
    }

    QLabel#pane_title {
        font-weight: bold;
        font-size: 14px;
        color: #89B4FA;
    }

    QLabel#badge {
        background-color: #313244;
        color: #F5E0DC;
        border-radius: 6px;
        padding: 2px 8px;
        font-size: 11px;
    }

    /* Text Editors */
    QTextEdit, QPlainTextEdit {
        background-color: #11111B;
        color: #CDD6F4;
        border: 1px solid #313244;
        border-radius: 8px;
        padding: 8px;
        font-size: 14px;
        line-height: 1.5;
        selection-background-color: #45475A;
        selection-color: #89B4FA;
    }

    QTextEdit:focus, QPlainTextEdit:focus {
        border: 1px solid #89B4FA;
    }

    /* Buttons */
    QPushButton {
        background-color: #313244;
        color: #CDD6F4;
        border: 1px solid #45475A;
        border-radius: 8px;
        padding: 6px 14px;
        font-weight: 500;
        font-size: 13px;
    }

    QPushButton:hover {
        background-color: #45475A;
        border-color: #585B70;
        color: #F5E0DC;
    }

    QPushButton:pressed {
        background-color: #585B70;
    }

    QPushButton#accent_btn {
        background-color: #89B4FA;
        color: #11111B;
        border: none;
        font-weight: bold;
    }

    QPushButton#accent_btn:hover {
        background-color: #B4BEFE;
    }

    QPushButton#icon_btn {
        background-color: transparent;
        border: none;
        padding: 4px;
        border-radius: 6px;
    }

    QPushButton#icon_btn:hover {
        background-color: #313244;
    }

    /* Checkboxes & Switches */
    QCheckBox {
        spacing: 6px;
        font-size: 13px;
        color: #BAC2DE;
    }

    QCheckBox::indicator {
        width: 16px;
        height: 16px;
        border-radius: 4px;
        border: 1px solid #585B70;
        background-color: #181825;
    }

    QCheckBox::indicator:checked {
        background-color: #89B4FA;
        border: 1px solid #89B4FA;
        image: none;
    }

    /* Dropdown Combo Box */
    QComboBox {
        background-color: #181825;
        border: 1px solid #313244;
        border-radius: 8px;
        padding: 4px 10px;
        color: #CDD6F4;
        min-width: 110px;
    }

    QComboBox:hover {
        border-color: #45475A;
    }

    QComboBox QAbstractItemView {
        background-color: #181825;
        color: #CDD6F4;
        selection-background-color: #313244;
        border: 1px solid #313244;
        border-radius: 6px;
    }

    /* Scrollbars */
    QScrollBar:vertical {
        background: #181825;
        width: 8px;
        border-radius: 4px;
    }

    QScrollBar::handle:vertical {
        background: #45475A;
        border-radius: 4px;
        min-height: 20px;
    }

    QScrollBar::handle:vertical:hover {
        background: #585B70;
    }

    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
        height: 0px;
    }

    /* Status Bar */
    QStatusBar {
        background-color: #11111B;
        color: #A6ADC8;
        border-top: 1px solid #313244;
        font-size: 12px;
    }

    /* Tab Widget */
    QTabWidget::pane {
        border: 1px solid #313244;
        background-color: #181825;
        border-radius: 8px;
    }

    QTabBar::tab {
        background-color: #11111B;
        color: #A6ADC8;
        padding: 8px 16px;
        border-top-left-radius: 8px;
        border-top-right-radius: 8px;
        margin-right: 2px;
    }

    QTabBar::tab:selected {
        background-color: #181825;
        color: #89B4FA;
        font-weight: bold;
        border-bottom: 2px solid #89B4FA;
    }

    QTabBar::tab:hover:!selected {
        background-color: #181825;
        color: #CDD6F4;
    }
    """

    @classmethod
    def get_style(cls, theme: str = "dark") -> str:
        return cls.DARK_THEME
