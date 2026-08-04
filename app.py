#!/usr/bin/env python3
"""
SnapPaper - Smart Clipboard Translator & PDF Paragraph Optimizer
Main entry point for Win11, macOS, and Linux desktop application.
"""

import sys
import os
import signal
from PyQt6.QtWidgets import QApplication, QSystemTrayIcon, QMenu
from PyQt6.QtGui import QAction

from ui.main_window import MainWindow
from ui.icons import load_app_icon
from core.version import __version__

def set_windows_taskbar_identity():
    """Gives this process its own Application User Model ID on Windows.

    Without this, Windows groups/identifies python.exe-launched GUI apps
    under the generic Python icon on the taskbar instead of the window's
    own icon (a well-known python.exe launcher quirk) - setting an explicit
    AppUserModelID before any window is created fixes that."""
    if sys.platform != "win32":
        return
    try:
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("SnapPaper.ClipboardTranslator")
    except Exception as e:
        print(f"[App] Could not set Windows taskbar identity: {e}")

def main():
    # Enable High DPI scaling
    os.environ["QT_AUTO_SCREEN_SCALE_FACTOR"] = "1"

    set_windows_taskbar_identity()

    app = QApplication(sys.argv)
    app.setApplicationName("SnapPaper")
    app.setApplicationVersion(__version__)
    app.setOrganizationName("SnapPaper")

    app_icon = load_app_icon()
    app.setWindowIcon(app_icon)

    # Allow graceful Ctrl+C exit in Linux/macOS terminal
    signal.signal(signal.SIGINT, signal.SIG_DFL)

    # Initialize main window (sets its own window icon via ui.icons.load_app_icon)
    window = MainWindow()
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
