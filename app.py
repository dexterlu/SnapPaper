#!/usr/bin/env python3
"""
SnapPaper - Smart Clipboard Translator & PDF Paragraph Optimizer
Main entry point for Win11, macOS, and Linux desktop application.
"""

import sys
import os
import signal
from pathlib import Path
from PyQt6.QtWidgets import QApplication, QSystemTrayIcon, QMenu
from PyQt6.QtGui import QIcon, QAction, QPixmap, QColor, QPainter
from PyQt6.QtCore import Qt

from ui.main_window import MainWindow

ASSETS_DIR = Path(__file__).parent / "assets"

def create_fallback_icon():
    """Generates a dynamic 32x32 QIcon, used only if the logo asset is absent."""
    pixmap = QPixmap(32, 32)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)

    # Circle background
    painter.setBrush(QColor("#89B4FA"))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawEllipse(2, 2, 28, 28)

    # Letter 'S' text
    painter.setPen(QColor("#11111B"))
    font = painter.font()
    font.setPixelSize(18)
    font.setBold(True)
    painter.setFont(font)
    painter.drawText(pixmap.rect(), Qt.AlignmentFlag.AlignCenter, "S")
    painter.end()

    return QIcon(pixmap)

def load_app_icon():
    """Loads the SnapPaper logo as the app/tray icon, falling back to a
    generated placeholder if the asset is missing."""
    logo_path = ASSETS_DIR / "logo.png"
    if logo_path.exists():
        return QIcon(str(logo_path))
    return create_fallback_icon()

def main():
    # Enable High DPI scaling
    os.environ["QT_AUTO_SCREEN_SCALE_FACTOR"] = "1"

    app = QApplication(sys.argv)
    app.setApplicationName("SnapPaper")
    app.setOrganizationName("SnapPaper")

    app_icon = load_app_icon()
    app.setWindowIcon(app_icon)

    # Allow graceful Ctrl+C exit in Linux/macOS terminal
    signal.signal(signal.SIGINT, signal.SIG_DFL)

    # Initialize main window
    window = MainWindow()
    window.setWindowIcon(app_icon)
    window.show()

    # System Tray Icon Setup
    tray_icon = QSystemTrayIcon(app_icon, app)
    tray_icon.setToolTip("SnapPaper - 論文快譯通 (雙擊顯示主視窗)")

    # Tray Menu
    tray_menu = QMenu()

    action_show_main = QAction("🗔 Show Main Window / 顯示主視窗", app)
    action_show_main.triggered.connect(window.show_main_window)

    action_show_float = QAction("🔍 Show Floating Mini Window / 顯示懸浮窗", app)
    action_show_float.triggered.connect(window.switch_to_floating_mode)

    action_toggle_listen = QAction("⚡ Toggle Auto-Translate / 切換自動翻譯", app)
    action_toggle_listen.setCheckable(True)
    action_toggle_listen.setChecked(window.cb_auto_translate.isChecked())
    action_toggle_listen.triggered.connect(lambda chk: window.cb_auto_translate.setChecked(chk))

    action_quit = QAction("✕ Quit / 離開", app)
    action_quit.triggered.connect(app.quit)

    tray_menu.addAction(action_show_main)
    tray_menu.addAction(action_show_float)
    tray_menu.addSeparator()
    tray_menu.addAction(action_toggle_listen)
    tray_menu.addSeparator()
    tray_menu.addAction(action_quit)

    tray_icon.setContextMenu(tray_menu)
    tray_icon.activated.connect(lambda reason: window.show_main_window() if reason == QSystemTrayIcon.ActivationReason.DoubleClick else None)
    tray_icon.show()

    sys.exit(app.exec())

if __name__ == "__main__":
    main()
