import sys
import threading
from pathlib import Path
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QTextEdit,
    QPushButton, QCheckBox, QComboBox, QSplitter, QTabWidget, QListWidget,
    QListWidgetItem, QStatusBar, QFrame, QApplication, QMessageBox, QDialog
)
from PyQt6.QtCore import Qt, pyqtSignal, QTimer
from PyQt6.QtGui import QIcon, QPixmap, QFont, QKeySequence, QShortcut

from core.settings import SettingsManager
from core.clipboard_listener import ClipboardListener
from core.text_optimizer import TextOptimizer
from core.translator import MultiEngineTranslator, TranslationEngine
from core.dictionary import FreeDictionary
from ui.styles import QSSStyles
from ui.dict_card import DictCardWidget
from ui.float_window import FloatingWindow
from ui.settings_dialog import SettingsDialog

LOGO_PATH = Path(__file__).resolve().parent.parent / "assets" / "logo.png"

class MainWindow(QMainWindow):
    """
    Main desktop GUI window for SnapPaper.
    Provides dual-pane text editing, line break optimization, multi-engine translation,
    dictionary lookups, and mode switching.
    """

    # Threading signals
    translation_finished = pyqtSignal(str, str, str, str) # (orig_text, trans_text, src_lang, engine)
    dict_finished = pyqtSignal(dict, str) # (dict_data, word)

    def __init__(self):
        super().__init__()
        self.settings_mgr = SettingsManager()
        self.clipboard_listener = ClipboardListener(self)
        self.float_window = FloatingWindow()
        
        self.history = []
        self._pending_translation_text = ""

        # Connect signals
        self.translation_finished.connect(self._on_translation_finished)
        self.dict_finished.connect(self._on_dict_finished)
        self.clipboard_listener.text_changed.connect(self.handle_copied_text)
        self.float_window.restore_main_requested.connect(self.show_main_window)
        self.float_window.copy_requested.connect(self._copy_to_clipboard)

        self.init_ui()
        self.apply_settings()

    def init_ui(self):
        self.setWindowTitle("SnapPaper - 複製即翻 (論文閱讀與段落翻譯神器)")
        if LOGO_PATH.exists():
            self.setWindowIcon(QIcon(str(LOGO_PATH)))
        self.resize(850, 600)
        self.setMinimumSize(600, 450)

        # Central Widget
        central_widget = QWidget(self)
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(10)

        # ----------------------------------------------------
        # 1. Top Action Toolbar
        # ----------------------------------------------------
        top_bar = QFrame()
        top_bar.setObjectName("top_bar")
        top_bar_layout = QHBoxLayout(top_bar)
        top_bar_layout.setContentsMargins(8, 4, 8, 4)
        top_bar_layout.setSpacing(8)

        self.logo_lbl = QLabel()
        if LOGO_PATH.exists():
            logo_pixmap = QPixmap(str(LOGO_PATH)).scaled(
                24, 24, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation
            )
            self.logo_lbl.setPixmap(logo_pixmap)
        self.logo_lbl.setFixedSize(24, 24)

        self.status_badge = QLabel("⚡ Listening")
        self.status_badge.setObjectName("badge")

        self.cb_auto_translate = QCheckBox("Copy-to-Translate / 複製即翻")
        self.cb_auto_translate.setToolTip("Automatically translate text when copied to clipboard")
        self.cb_auto_translate.setChecked(self.settings_mgr.get("auto_translate_on_copy", True))
        self.cb_auto_translate.toggled.connect(self._on_auto_translate_toggled)

        self.cb_optimize_breaks = QCheckBox("PDF Line-Break Optimizer / 段落斷行優化")
        self.cb_optimize_breaks.setToolTip("Fix split words and unwanted line breaks from PDF papers")
        self.cb_optimize_breaks.setChecked(self.settings_mgr.get("optimize_line_breaks", True))
        self.cb_optimize_breaks.toggled.connect(self._on_optimize_toggled)

        self.cb_always_top = QCheckBox("Pin Top / 視窗置頂")
        self.cb_always_top.setChecked(self.settings_mgr.get("always_on_top", True))
        self.cb_always_top.toggled.connect(self._on_always_top_toggled)

        self.mini_mode_btn = QPushButton("🔍 Floating Mode / 懸浮窗")
        self.mini_mode_btn.clicked.connect(self.switch_to_floating_mode)

        self.settings_btn = QPushButton("⚙️ Settings")
        self.settings_btn.clicked.connect(self.open_settings_dialog)

        top_bar_layout.addWidget(self.logo_lbl)
        top_bar_layout.addWidget(self.status_badge)
        top_bar_layout.addWidget(self.cb_auto_translate)
        top_bar_layout.addWidget(self.cb_optimize_breaks)
        top_bar_layout.addWidget(self.cb_always_top)
        top_bar_layout.addStretch()
        top_bar_layout.addWidget(self.mini_mode_btn)
        top_bar_layout.addWidget(self.settings_btn)

        main_layout.addWidget(top_bar)

        # ----------------------------------------------------
        # 2. Main Content Splitter (Original Text vs Target/Dict/History Tabs)
        # ----------------------------------------------------
        splitter = QSplitter(Qt.Orientation.Vertical)

        # --- Top Pane: Original Text Box ---
        orig_card = QFrame()
        orig_card.setObjectName("pane_card")
        orig_layout = QVBoxLayout(orig_card)
        orig_layout.setContentsMargins(8, 8, 8, 8)

        orig_header = QHBoxLayout()
        orig_title = QLabel("Original Text / 複製原文")
        orig_title.setObjectName("pane_title")

        self.char_count_lbl = QLabel("0 chars")
        self.char_count_lbl.setStyleSheet("color: #6C7086; font-size: 11px;")

        self.manual_translate_btn = QPushButton("🚀 Translate / 翻譯")
        self.manual_translate_btn.setObjectName("accent_btn")
        self.manual_translate_btn.clicked.connect(self.translate_current_text)

        self.clear_btn = QPushButton("🧹 Clear")
        self.clear_btn.clicked.connect(self.clear_text)

        orig_header.addWidget(orig_title)
        orig_header.addWidget(self.char_count_lbl)
        orig_header.addStretch()
        orig_header.addWidget(self.clear_btn)
        orig_header.addWidget(self.manual_translate_btn)

        orig_layout.addLayout(orig_header)

        self.orig_text_edit = QTextEdit()
        self.orig_text_edit.setPlaceholderText("Copy any text (PDF paper, web page, document) to auto-translate...")
        self.orig_text_edit.textChanged.connect(self._on_orig_text_changed)
        orig_layout.addWidget(self.orig_text_edit)

        splitter.addWidget(orig_card)

        # --- Bottom Pane: Result Tabs (Translation, Dictionary, History) ---
        self.tabs = QTabWidget()

        # Tab 1: Translation Output
        trans_card = QFrame()
        trans_card.setObjectName("pane_card")
        trans_layout = QVBoxLayout(trans_card)
        trans_layout.setContentsMargins(8, 8, 8, 8)

        trans_header = QHBoxLayout()
        trans_title = QLabel("Translation Output / 翻譯結果")
        trans_title.setObjectName("pane_title")

        self.engine_lbl = QLabel("Engine: Google Free")
        self.engine_lbl.setObjectName("badge")

        self.copy_trans_btn = QPushButton("📋 Copy Result / 複製結果")
        self.copy_trans_btn.clicked.connect(self._copy_translation)

        trans_header.addWidget(trans_title)
        trans_header.addWidget(self.engine_lbl)
        trans_header.addStretch()
        trans_header.addWidget(self.copy_trans_btn)

        trans_layout.addLayout(trans_header)

        self.trans_text_edit = QTextEdit()
        self.trans_text_edit.setReadOnly(True)
        self.trans_text_edit.setPlaceholderText("Translation result will be displayed here immediately...")
        trans_layout.addWidget(self.trans_text_edit)

        self.tabs.addTab(trans_card, "🌐 Translation Result / 翻譯結果")

        # Tab 2: Dictionary Lookup
        self.dict_widget = DictCardWidget()
        self.tabs.addTab(self.dict_widget, "📖 Dictionary & Phonetics / 英漢字典")

        # Tab 3: History Log
        history_widget = QWidget()
        hist_layout = QVBoxLayout(history_widget)
        hist_layout.setContentsMargins(8, 8, 8, 8)

        self.history_list = QListWidget()
        self.history_list.itemDoubleClicked.connect(self._on_history_double_clicked)
        hist_layout.addWidget(self.history_list)

        self.tabs.addTab(history_widget, "📜 History / 歷史紀錄")

        splitter.addWidget(self.tabs)
        splitter.setSizes([260, 340])

        main_layout.addWidget(splitter)

        # ----------------------------------------------------
        # 3. Status Bar
        # ----------------------------------------------------
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Ready. Copy text anywhere to auto-translate!")

        # Global Hotkey Shortcuts inside app
        QShortcut(QKeySequence("Ctrl+Return"), self, self.translate_current_text)

        self.apply_theme()

    def apply_theme(self):
        """Applies the configured light/dark/system theme to this window and
        propagates it to widgets that use inline (non-QSS) styling."""
        theme = self.settings_mgr.get("theme", "dark")
        self.setStyleSheet(QSSStyles.get_style(theme))

        self.char_count_lbl.setStyleSheet(f"color: {QSSStyles.get_palette(theme)['overlay']}; font-size: 11px;")
        self._refresh_status_badge()

        self.dict_widget.set_theme(theme)
        self.float_window.set_theme(theme)

    def _refresh_status_badge(self):
        """Recolors the listening/paused badge using the current theme's palette."""
        theme = self.settings_mgr.get("theme", "dark")
        palette = QSSStyles.get_palette(theme)
        if self.cb_auto_translate.isChecked():
            self.status_badge.setStyleSheet(f"background-color: {palette['surface0']}; color: {palette['green']};")
        else:
            self.status_badge.setStyleSheet(f"background-color: {palette['surface0']}; color: {palette['red']};")

    def apply_settings(self):
        """Applies configured settings to window properties."""
        opacity = self.settings_mgr.get("window_opacity", 0.95)
        self.setWindowOpacity(opacity)

        is_always_top = self.settings_mgr.get("always_on_top", True)
        self.set_always_on_top(is_always_top)

        self.apply_theme()

    def set_always_on_top(self, enabled: bool):
        flags = self.windowFlags()
        if enabled:
            flags |= Qt.WindowType.WindowStaysOnTopHint
        else:
            flags &= ~Qt.WindowType.WindowStaysOnTopHint
        self.setWindowFlags(flags)
        self.show()

    def handle_copied_text(self, text: str):
        """Called when new text is detected on clipboard."""
        if not self.cb_auto_translate.isChecked() or not text:
            return

        # Optimize line breaks if enabled
        should_optimize = self.cb_optimize_breaks.isChecked()
        cleaned_text = TextOptimizer.optimize(text, enable_line_break_optimization=should_optimize)

        self.orig_text_edit.setPlainText(cleaned_text)

        # Trigger async translation
        self.start_translation(cleaned_text)

        # Check if single word for dictionary lookup
        if self.settings_mgr.get("auto_dictionary_lookup", True) and TextOptimizer.is_single_word(text):
            self.start_dict_lookup(text)

    def start_translation(self, text: str):
        """Runs multi-engine translation in a background thread."""
        if not text.strip():
            return

        self.status_bar.showMessage("Translating...")
        self._pending_translation_text = text
        engine = self.settings_mgr.get("translation_engine", "google_free")
        src_lang = self.settings_mgr.get("source_language", "auto")
        tgt_lang = self.settings_mgr.get("target_language", "auto")

        def worker():
            translated, src, used_engine = MultiEngineTranslator.translate(
                text, src_lang=src_lang, tgt_lang=tgt_lang, engine=engine
            )
            self.translation_finished.emit(text, translated, src, used_engine)

        threading.Thread(target=worker, daemon=True).start()

    def start_dict_lookup(self, word: str):
        """Runs dictionary lookup in a background thread."""
        def worker():
            dict_data = FreeDictionary.lookup(word)
            self.dict_finished.emit(dict_data or {}, word)

        threading.Thread(target=worker, daemon=True).start()

    def _on_translation_finished(self, orig: str, trans: str, src: str, engine: str):
        if orig != self._pending_translation_text:
            return
        self.trans_text_edit.setPlainText(trans)
        self.engine_lbl.setText(f"Engine: {engine}")
        self.status_bar.showMessage(f"Translated successfully via {engine} ({src} -> target)", 5000)

        # Update float window if visible
        if self.float_window.isVisible():
            self.float_window.set_translation(trans)

        # Add to history
        hist_item = f"[{src.upper()}] {orig[:30]}... ➔ {trans[:30]}..."
        self.history.insert(0, (orig, trans))
        self.history_list.insertItem(0, hist_item)

    def _on_dict_finished(self, data: dict, word: str):
        if data:
            self.dict_widget.set_dict_data(data, word)
            # Switch to Dict tab if lookup was successful and text is single word
            self.tabs.setCurrentIndex(1)
        else:
            self.dict_widget.set_dict_data(None, word)

    def translate_current_text(self):
        text = self.orig_text_edit.toPlainText().strip()
        if text:
            self.start_translation(text)
            if TextOptimizer.is_single_word(text):
                self.start_dict_lookup(text)

    def clear_text(self):
        self.orig_text_edit.clear()
        self.trans_text_edit.clear()
        self.status_bar.showMessage("Cleared.")

    def _copy_translation(self):
        text = self.trans_text_edit.toPlainText()
        if text:
            self._copy_to_clipboard(text)
            self.status_bar.showMessage("Translation copied to clipboard!", 3000)

    def _copy_to_clipboard(self, text: str):
        self.clipboard_listener.copy_internal_text(text)

    def _on_orig_text_changed(self):
        count = len(self.orig_text_edit.toPlainText())
        self.char_count_lbl.setText(f"{count} chars")

    def _on_auto_translate_toggled(self, checked: bool):
        self.settings_mgr.set("auto_translate_on_copy", checked)
        self.status_badge.setText("⚡ Listening" if checked else "⏸️ Paused")
        self._refresh_status_badge()

    def _on_optimize_toggled(self, checked: bool):
        self.settings_mgr.set("optimize_line_breaks", checked)

    def _on_always_top_toggled(self, checked: bool):
        self.settings_mgr.set("always_on_top", checked)
        self.set_always_on_top(checked)

    def switch_to_floating_mode(self):
        """Hides main window and shows floating mini window."""
        self.hide()
        current_trans = self.trans_text_edit.toPlainText()
        self.float_window.set_translation(current_trans)
        self.float_window.show()

    def show_main_window(self):
        """Restores main window from mini floating window."""
        self.float_window.hide()
        self.show()
        self.activateWindow()

    def open_settings_dialog(self):
        dialog = SettingsDialog(self.settings_mgr, self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.apply_settings()
            self.status_bar.showMessage("Settings saved.", 3000)

    def _on_history_double_clicked(self, item: QListWidgetItem):
        row = self.history_list.row(item)
        if 0 <= row < len(self.history):
            orig, trans = self.history[row]
            self.orig_text_edit.setPlainText(orig)
            self.trans_text_edit.setPlainText(trans)
            self.tabs.setCurrentIndex(0)
