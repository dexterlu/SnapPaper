from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QTextEdit, QPushButton, QGraphicsDropShadowEffect
)
from PyQt6.QtCore import Qt, QPoint, pyqtSignal
from PyQt6.QtGui import QColor, QIcon, QMouseEvent

class FloatingWindow(QWidget):
    """
    Compact frameless floating window (懸浮窗) for minimal screen footprint
    and instant translation preview over PDFs/documents.
    """
    restore_main_requested = pyqtSignal()
    copy_requested = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.old_pos = None
        self.init_ui()

    def init_ui(self):
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.resize(360, 240)

        # Outer Layout with Margin for Drop Shadow
        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(10, 10, 10, 10)

        # Main Container Panel
        self.panel = QWidget(self)
        self.panel.setStyleSheet("""
            QWidget#float_panel {
                background-color: rgba(24, 24, 37, 0.95);
                border: 1px solid #45475A;
                border-radius: 12px;
            }
        """)
        self.panel.setObjectName("float_panel")

        # Shadow Effect
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(20)
        shadow.setColor(QColor(0, 0, 0, 160))
        shadow.setOffset(0, 4)
        self.panel.setGraphicsEffect(shadow)

        panel_layout = QVBoxLayout(self.panel)
        panel_layout.setContentsMargins(10, 8, 10, 8)
        panel_layout.setSpacing(6)

        # Header Bar (Title + Drag Area + Controls)
        header_layout = QHBoxLayout()
        header_layout.setContentsMargins(0, 0, 0, 0)

        self.title_lbl = QLabel("⚡ SnapPaper Mini")
        self.title_lbl.setStyleSheet("font-weight: bold; color: #89B4FA; font-size: 12px;")

        self.expand_btn = QPushButton("🗖 Full")
        self.expand_btn.setToolTip("Expand to Main Window")
        self.expand_btn.setStyleSheet("padding: 2px 6px; font-size: 11px;")
        self.expand_btn.clicked.connect(self.restore_main_requested.emit)

        self.copy_btn = QPushButton("📋 Copy")
        self.copy_btn.setToolTip("Copy Translation")
        self.copy_btn.setStyleSheet("padding: 2px 6px; font-size: 11px;")
        self.copy_btn.clicked.connect(self._on_copy_clicked)

        self.close_btn = QPushButton("✕")
        self.close_btn.setStyleSheet("padding: 2px 6px; font-size: 11px; color: #F38BA8;")
        self.close_btn.clicked.connect(self.hide)

        header_layout.addWidget(self.title_lbl)
        header_layout.addStretch()
        header_layout.addWidget(self.copy_btn)
        header_layout.addWidget(self.expand_btn)
        header_layout.addWidget(self.close_btn)

        panel_layout.addLayout(header_layout)

        # Translation Text Display
        self.trans_text = QTextEdit()
        self.trans_text.setReadOnly(True)
        self.trans_text.setPlaceholderText("Copied text translation will appear here...")
        self.trans_text.setStyleSheet("""
            QTextEdit {
                background-color: rgba(17, 17, 27, 0.8);
                color: #CDD6F4;
                border: 1px solid #313244;
                border-radius: 8px;
                font-size: 13px;
                padding: 6px;
            }
        """)

        panel_layout.addWidget(self.trans_text)
        outer_layout.addWidget(self.panel)

    def set_translation(self, text: str):
        self.trans_text.setText(text)

    def mousePressEvent(self, event: QMouseEvent):
        if event.button() == Qt.MouseButton.LeftButton:
            self.old_pos = event.globalPosition().toPoint()

    def mouseMoveEvent(self, event: QMouseEvent):
        if self.old_pos:
            delta = event.globalPosition().toPoint() - self.old_pos
            self.move(self.x() + delta.x(), self.y() + delta.y())
            self.old_pos = event.globalPosition().toPoint()

    def mouseReleaseEvent(self, event: QMouseEvent):
        self.old_pos = None

    def _on_copy_clicked(self):
        text = self.trans_text.toPlainText()
        if text:
            self.copy_requested.emit(text)
