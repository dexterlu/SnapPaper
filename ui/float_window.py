import sys
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QTextEdit, QPushButton,
    QGraphicsDropShadowEffect, QSizeGrip, QSlider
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
        flags = Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint
        if sys.platform == "win32":
            flags |= Qt.WindowType.Tool
        else:
            # Qt.WindowType.Tool maps to an NSPanel that hides whenever the app
            # loses focus (hidesOnDeactivate); a plain Window keeps its
            # stays-on-top level regardless. WindowDoesNotAcceptFocus is
            # deliberately NOT set here: with the main window hidden while
            # floating, it would leave the app with no window able to ever
            # become key, which macOS treats as a pure background process and
            # fully suspends (clipboard polling stalls until manually clicked).
            flags |= Qt.WindowType.Window
        self.setWindowFlags(flags)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.resize(380, 260)
        self.setMinimumSize(250, 150)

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

        # Footer Bar: Opacity Slider + SizeGrip
        footer_layout = QHBoxLayout()
        footer_layout.setContentsMargins(0, 0, 0, 0)
        footer_layout.setSpacing(6)

        opacity_lbl = QLabel("💧 Opacity:")
        opacity_lbl.setStyleSheet("color: #A6ADC8; font-size: 11px;")

        self.opacity_slider = QSlider(Qt.Orientation.Horizontal)
        self.opacity_slider.setRange(30, 100)
        self.opacity_slider.setValue(95)
        self.opacity_slider.setFixedWidth(80)
        self.opacity_slider.setToolTip("Adjust Window Opacity")
        self.opacity_slider.valueChanged.connect(self._on_opacity_changed)

        size_grip = QSizeGrip(self)
        size_grip.setStyleSheet("width: 14px; height: 14px;")

        footer_layout.addWidget(opacity_lbl)
        footer_layout.addWidget(self.opacity_slider)
        footer_layout.addStretch()
        footer_layout.addWidget(size_grip)

        panel_layout.addLayout(footer_layout)
        outer_layout.addWidget(self.panel)

    def set_translation(self, text: str):
        self.trans_text.setText(text)

    def _on_opacity_changed(self, value: int):
        self.setWindowOpacity(value / 100.0)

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

