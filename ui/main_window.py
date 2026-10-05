import sys
import threading
import logging
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QTextEdit,
    QPushButton, QCheckBox, QComboBox, QSplitter, QTabWidget, QListWidget,
    QListWidgetItem, QStatusBar, QFrame, QApplication, QMessageBox, QDialog
)
from PyQt6.QtCore import Qt, pyqtSignal, QTimer, QBuffer, QIODevice
from PyQt6.QtGui import QFont, QKeySequence, QShortcut, QImage

from core.settings import SettingsManager
from core.clipboard_listener import ClipboardListener
from core.text_optimizer import TextOptimizer
from core.translator import MultiEngineTranslator, TranslationEngine
from core.dictionary import FreeDictionary
from core.image_recognizer import ImageRecognizer, LOW_CONFIDENCE_THRESHOLD
from ui.styles import QSSStyles
from ui.dict_card import DictCardWidget
from ui.float_window import FloatingWindow
from ui.settings_dialog import SettingsDialog
from ui.icons import load_app_icon

logger = logging.getLogger("SnapPaper.MainWindow")

class MainWindow(QMainWindow):
    """
    Main desktop GUI window for SnapPaper.
    Provides dual-pane text editing, line break optimization, multi-engine translation,
    dictionary lookups, and mode switching.
    """

    # Threading signals
    translation_finished = pyqtSignal(str, str, str, str) # (orig_text, trans_text, src_lang, engine)
    dict_finished = pyqtSignal(dict, str) # (dict_data, word)
    ocr_finished = pyqtSignal(int, str, float) # (request_id, recognized_text, confidence)
    ocr_error = pyqtSignal(int, str) # (request_id, error_message)

    def __init__(self):
        super().__init__()
        self.settings_mgr = SettingsManager()
        self.clipboard_listener = ClipboardListener(self)
        self.float_window = FloatingWindow()
        self.image_recognizer = ImageRecognizer()

        self.history = []
        # Background results can land out of order (e.g. a slow lookup for an
        # earlier word finishing after a later one), so each handler drops
        # anything that isn't the most recent request of its kind.
        self._pending_translation_text = ""
        self._pending_dict_word = ""
        self._ocr_request_id = 0

        # Connect signals
        self.translation_finished.connect(self._on_translation_finished)
        self.dict_finished.connect(self._on_dict_finished)
        self.ocr_finished.connect(self._on_ocr_finished)
        self.ocr_error.connect(self._on_ocr_error)
        self.clipboard_listener.text_changed.connect(self.handle_copied_text)
        self.clipboard_listener.image_changed.connect(self.handle_copied_image)
        self.float_window.restore_main_requested.connect(self.show_main_window)
        self.float_window.copy_requested.connect(self._copy_to_clipboard)

        self.init_ui()
        self.apply_settings()

    def init_ui(self):
        self.setWindowTitle("SnapPaper - 複製即翻")
        self.setWindowIcon(load_app_icon())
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

        self.status_badge = QLabel("監聽中")
        self.status_badge.setObjectName("badge")

        self.cb_auto_translate = QCheckBox("自動翻譯")
        self.cb_auto_translate.setToolTip("複製文字時自動翻譯")
        self.cb_auto_translate.setChecked(self.settings_mgr.get("auto_translate_on_copy", True))
        self.cb_auto_translate.toggled.connect(self._on_auto_translate_toggled)

        self.cb_always_top = QCheckBox("視窗置頂")
        self.cb_always_top.setChecked(self.settings_mgr.get("always_on_top", True))
        self.cb_always_top.toggled.connect(self._on_always_top_toggled)

        self.mini_mode_btn = QPushButton("懸浮視窗")
        self.mini_mode_btn.clicked.connect(self.switch_to_floating_mode)

        self.settings_btn = QPushButton("設定")
        self.settings_btn.clicked.connect(self.open_settings_dialog)

        top_bar_layout.addWidget(self.status_badge)
        top_bar_layout.addWidget(self.cb_auto_translate)
        top_bar_layout.addWidget(self.cb_always_top)
        top_bar_layout.addStretch()
        top_bar_layout.addWidget(self.mini_mode_btn)
        top_bar_layout.addWidget(self.settings_btn)

        main_layout.addWidget(top_bar)

        # ----------------------------------------------------
        # 2. Main Content Splitter (Original Text vs Target/Dict/History Tabs)
        # ----------------------------------------------------
        self.splitter = QSplitter(Qt.Orientation.Vertical)

        # --- Top Pane: Original Text Box ---
        orig_card = QFrame()
        orig_card.setObjectName("pane_card")
        orig_layout = QVBoxLayout(orig_card)
        orig_layout.setContentsMargins(8, 8, 8, 8)

        orig_header = QHBoxLayout()
        orig_header.setSpacing(6)
        orig_title_zh = QLabel("原文")
        orig_title_zh.setObjectName("pane_title_zh")
        orig_title_en = QLabel("Original")
        orig_title_en.setObjectName("pane_title_en")

        self.char_count_lbl = QLabel("0 字")
        self.char_count_lbl.setStyleSheet("color: #6C7086; font-size: 11px;")

        self.manual_translate_btn = QPushButton("翻譯")
        self.manual_translate_btn.setObjectName("accent_btn")
        self.manual_translate_btn.clicked.connect(self.translate_current_text)

        self.clear_btn = QPushButton("清空")
        self.clear_btn.clicked.connect(self.clear_text)

        orig_header.addWidget(orig_title_zh)
        orig_header.addWidget(orig_title_en)
        orig_header.addWidget(self.char_count_lbl)
        orig_header.addStretch()
        orig_header.addWidget(self.clear_btn)
        orig_header.addWidget(self.manual_translate_btn)

        orig_layout.addLayout(orig_header)

        self.orig_text_edit = QTextEdit()
        self.orig_text_edit.setPlaceholderText("複製文字（PDF、網頁、文件…）就會自動翻譯")
        self.orig_text_edit.textChanged.connect(self._on_orig_text_changed)
        orig_layout.addWidget(self.orig_text_edit)

        self.splitter.addWidget(orig_card)

        # --- Bottom Pane: Result Tabs (Translation, Dictionary, History) ---
        self.tabs = QTabWidget()

        # Tab 1: Translation Output
        trans_card = QFrame()
        trans_card.setObjectName("pane_card")
        trans_layout = QVBoxLayout(trans_card)
        trans_layout.setContentsMargins(8, 8, 8, 8)

        trans_header = QHBoxLayout()
        trans_header.setSpacing(6)
        trans_title_zh = QLabel("翻譯")
        trans_title_zh.setObjectName("pane_title_zh")
        trans_title_en = QLabel("Result")
        trans_title_en.setObjectName("pane_title_en")

        self.engine_lbl = QLabel("Google 翻譯")
        self.engine_lbl.setObjectName("badge")

        self.copy_trans_btn = QPushButton("複製翻譯")
        self.copy_trans_btn.clicked.connect(self._copy_translation)

        trans_header.addWidget(trans_title_zh)
        trans_header.addWidget(trans_title_en)
        trans_header.addWidget(self.engine_lbl)
        trans_header.addStretch()
        trans_header.addWidget(self.copy_trans_btn)

        trans_layout.addLayout(trans_header)

        self.trans_text_edit = QTextEdit()
        self.trans_text_edit.setReadOnly(True)
        self.trans_text_edit.setPlaceholderText("翻譯結果馬上就會出現在這裡")
        trans_layout.addWidget(self.trans_text_edit)

        self.tabs.addTab(trans_card, "翻譯")

        # Tab 2: Dictionary Lookup
        self.dict_widget = DictCardWidget()
        self.tabs.addTab(self.dict_widget, "字典")

        # Tab 3: History Log
        history_card = QFrame()
        history_card.setObjectName("pane_card")
        hist_layout = QVBoxLayout(history_card)
        hist_layout.setContentsMargins(8, 8, 8, 8)

        hist_header = QHBoxLayout()
        hist_header.setSpacing(6)
        hist_title_zh = QLabel("紀錄")
        hist_title_zh.setObjectName("pane_title_zh")
        hist_title_en = QLabel("History")
        hist_title_en.setObjectName("pane_title_en")
        hist_header.addWidget(hist_title_zh)
        hist_header.addWidget(hist_title_en)
        hist_header.addStretch()
        hist_layout.addLayout(hist_header)

        self.history_list = QListWidget()
        self.history_list.itemDoubleClicked.connect(self._on_history_double_clicked)
        hist_layout.addWidget(self.history_list)

        self.tabs.addTab(history_card, "紀錄")

        self.splitter.addWidget(self.tabs)

        # The splitter has no real height yet during construction, so the
        # configured ratio can only be translated into pixel sizes once the
        # event loop has laid the window out.
        QTimer.singleShot(0, self._restore_splitter_ratio)

        main_layout.addWidget(self.splitter)

        # ----------------------------------------------------
        # 3. Status Bar
        # ----------------------------------------------------
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("準備好了，複製文字就會自動翻譯 🙂")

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
        self._restore_splitter_ratio()

    def _restore_splitter_ratio(self):
        """Applies the configured original/translation pane split (Settings
        dialog). No-op until the window has a real height (e.g. during
        __init__, before the event loop has laid it out)."""
        total = self.splitter.height()
        if total <= 0:
            return
        ratio = self.settings_mgr.get("orig_pane_ratio", 0.4)
        top = int(total * ratio)
        self.splitter.setSizes([top, total - top])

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

        # Newer clipboard text supersedes any OCR still running on an older
        # image, and any dictionary lookup for a previously copied word.
        self._ocr_request_id += 1
        self._pending_dict_word = ""

        # Optimize line breaks if enabled
        should_optimize = self.settings_mgr.get("optimize_line_breaks", True)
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

        self.status_bar.showMessage("翻譯中…")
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
        self._pending_dict_word = word

        def worker():
            dict_data = FreeDictionary.lookup(word)
            self.dict_finished.emit(dict_data or {}, word)

        threading.Thread(target=worker, daemon=True).start()

    def handle_copied_image(self, image: QImage):
        """Called when a new image is detected on clipboard (e.g. a PDF/document screenshot)."""
        if not self.settings_mgr.get("auto_ocr", False):
            return

        buffer = QBuffer()
        buffer.open(QIODevice.OpenModeFlag.ReadWrite)
        image.save(buffer, "PNG")
        image_bytes = bytes(buffer.data())
        buffer.close()

        # Checked before starting the worker thread so the message on screen
        # matches what recognize() is actually about to do - without this,
        # a first-ever OCR silently blocks for 30s+ downloading ~300MB of
        # model weights and looks indistinguishable from the app hanging.
        loading_state = self.image_recognizer.loading_state()
        if loading_state == "downloading":
            status_message = "下載辨識模型中（約 300MB，視網路速度可能需要數十秒到數分鐘）…"
            pane_message = "首次使用圖片辨識，需下載辨識模型，請耐心等候…"
        elif loading_state == "loading":
            status_message = "載入辨識模型中…"
            pane_message = "載入辨識模型中，請稍候…"
        else:
            status_message = "辨識圖片中…"
            pane_message = "辨識翻譯中…"

        self.status_bar.showMessage(status_message)
        # OCR + translation together can take several seconds even once
        # models are warm - a status bar message alone is easy to miss, and
        # a silent gap invites the user to copy again thinking nothing
        # happened. Dimmed so it doesn't read like an actual translation
        # result. Gets reset once translation finishes, or if OCR comes back
        # empty/fails (see _on_ocr_finished/_on_ocr_error).
        theme = self.settings_mgr.get("theme", "dark")
        muted_color = QSSStyles.get_palette(theme)["subtext0"]
        self.trans_text_edit.setStyleSheet(f"color: {muted_color};")
        self.trans_text_edit.setPlainText(pane_message)
        self.start_ocr(image_bytes)

    def start_ocr(self, image_bytes: bytes):
        """Runs OCR (EasyOCR, lazy-loaded on first call) in a background thread."""
        self._ocr_request_id += 1
        request_id = self._ocr_request_id

        def worker():
            try:
                result = self.image_recognizer.recognize(image_bytes)
            except Exception as e:
                # e.g. easyocr not installed, or its model download got blocked -
                # without this, the exception dies silently in this thread and
                # the status bar is left stuck on "辨識圖片中…" forever.
                logger.exception("OCR failed")
                self.ocr_error.emit(request_id, str(e))
                return
            self.ocr_finished.emit(request_id, result.text, result.confidence)

        threading.Thread(target=worker, daemon=True).start()

    def _on_ocr_error(self, request_id: int, message: str):
        if request_id != self._ocr_request_id:
            return
        self.status_bar.showMessage(f"圖片辨識失敗：{message}", 8000)
        self.trans_text_edit.setStyleSheet("")
        self.trans_text_edit.clear()

    def _on_ocr_finished(self, request_id: int, text: str, confidence: float):
        if request_id != self._ocr_request_id:
            return
        logger.debug(f"OCR result: confidence={confidence:.2f}, text={text[:80]!r}")
        if not text.strip():
            self.status_bar.showMessage("圖片中沒有辨識到文字", 5000)
            self.trans_text_edit.setStyleSheet("")
            self.trans_text_edit.clear()
            return

        if confidence < LOW_CONFIDENCE_THRESHOLD:
            self.status_bar.showMessage(f"辨識完成，但信心不足（{confidence:.0%}），請核對辨識結果", 6000)
        else:
            self.status_bar.showMessage(f"辨識完成（信心 {confidence:.0%}）", 3000)

        self.handle_copied_text(text)

    def _on_translation_finished(self, orig: str, trans: str, src: str, engine: str):
        if orig != self._pending_translation_text:
            return
        engine_labels = {
            TranslationEngine.GOOGLE_FREE: "Google 翻譯",
            TranslationEngine.GOOGLE_ALT: "Google 翻譯（備援端點）",
            TranslationEngine.LINGVA: "Lingva Translate",
            TranslationEngine.MYMEMORY: "MyMemory",
            TranslationEngine.LIBRETRANSLATE: "LibreTranslate",
            TranslationEngine.BING_FREE: "Bing 翻譯",
        }
        self.trans_text_edit.setStyleSheet("")
        self.trans_text_edit.setPlainText(trans)
        self.engine_lbl.setText(engine_labels.get(engine, engine))
        self.status_bar.showMessage(f"翻譯完成（{engine_labels.get(engine, engine)}）", 5000)

        # Update float window if visible
        if self.float_window.isVisible():
            self.float_window.set_translation(trans)

        # Add to history
        hist_item = f"[{src.upper()}] {orig[:30]}... ➔ {trans[:30]}..."
        self.history.insert(0, (orig, trans))
        self.history_list.insertItem(0, hist_item)
        max_count = self.settings_mgr.get("max_history_count", 50)
        while len(self.history) > max_count:
            self.history.pop()
            self.history_list.takeItem(self.history_list.count() - 1)

    def _on_dict_finished(self, data: dict, word: str):
        if word != self._pending_dict_word:
            return
        if data:
            self.dict_widget.set_dict_data(data, word)
            # Switch to Dict tab if lookup was successful and text is single word
            self.tabs.setCurrentIndex(1)
        else:
            self.dict_widget.set_dict_data(None, word)

    def translate_current_text(self):
        text = self.orig_text_edit.toPlainText().strip()
        if text:
            self._pending_dict_word = ""
            self.start_translation(text)
            if TextOptimizer.is_single_word(text):
                self.start_dict_lookup(text)

    def clear_text(self):
        self.orig_text_edit.clear()
        self.trans_text_edit.clear()
        self.status_bar.showMessage("已清空")

    def _copy_translation(self):
        text = self.trans_text_edit.toPlainText()
        if text:
            self._copy_to_clipboard(text)
            self.status_bar.showMessage("已複製翻譯結果！", 3000)

    def _copy_to_clipboard(self, text: str):
        self.clipboard_listener.copy_internal_text(text)

    def _on_orig_text_changed(self):
        count = len(self.orig_text_edit.toPlainText())
        self.char_count_lbl.setText(f"{count} 字")

    def _on_auto_translate_toggled(self, checked: bool):
        self.settings_mgr.set("auto_translate_on_copy", checked)
        self.status_badge.setText("監聽中" if checked else "已暫停")
        self._refresh_status_badge()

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
            self.status_bar.showMessage("設定已儲存", 3000)

    def _on_history_double_clicked(self, item: QListWidgetItem):
        row = self.history_list.row(item)
        if 0 <= row < len(self.history):
            orig, trans = self.history[row]
            self.orig_text_edit.setPlainText(orig)
            self.trans_text_edit.setPlainText(trans)
            self.tabs.setCurrentIndex(0)
