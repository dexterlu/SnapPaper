from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QComboBox, QCheckBox,
    QSlider, QPushButton, QGroupBox, QFormLayout
)
from PyQt6.QtCore import Qt
from core.settings import SettingsManager
from ui.about_dialog import AboutDialog

class SettingsDialog(QDialog):
    """Settings configuration dialog for CopyTrans."""

    def __init__(self, settings_mgr: SettingsManager, parent=None):
        super().__init__(parent)
        self.settings_mgr = settings_mgr
        self.setWindowTitle("SnapPaper Settings - 偏好設定")
        self.setFixedSize(420, 510)
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)

        # General Settings Group
        gen_group = QGroupBox("General Options / 常規設定")
        gen_layout = QVBoxLayout(gen_group)

        self.cb_auto_trans = QCheckBox("Auto-Translate on Copy / 複製時自動翻譯")
        self.cb_auto_trans.setChecked(self.settings_mgr.get("auto_translate_on_copy", True))

        self.cb_optimize = QCheckBox("Optimize PDF Line Breaks / 優化 PDF 段落斷行")
        self.cb_optimize.setChecked(self.settings_mgr.get("optimize_line_breaks", True))

        self.cb_always_top = QCheckBox("Always on Top / 視窗保持最上層")
        self.cb_always_top.setChecked(self.settings_mgr.get("always_on_top", True))

        self.cb_dict = QCheckBox("Auto Word Lookup / 單字自動查字典")
        self.cb_dict.setChecked(self.settings_mgr.get("auto_dictionary_lookup", True))

        self.cb_auto_ocr = QCheckBox("Auto Image Recognition / 複製圖片時自動辨識文字")
        self.cb_auto_ocr.setToolTip(
            "複製截圖等圖片時自動辨識文字並翻譯（需要下載辨識模型）\n"
            "注意：macOS 預設的 Cmd+Shift+3/4 是存成檔案，不會進剪貼簿\n"
            "要截圖後直接觸發辨識，請用 Cmd+Ctrl+Shift+3/4（複製到剪貼簿）"
        )
        self.cb_auto_ocr.setChecked(self.settings_mgr.get("auto_ocr", False))

        gen_layout.addWidget(self.cb_auto_trans)
        gen_layout.addWidget(self.cb_optimize)
        gen_layout.addWidget(self.cb_always_top)
        gen_layout.addWidget(self.cb_dict)
        gen_layout.addWidget(self.cb_auto_ocr)

        # Translation Engine & Language Group
        engine_group = QGroupBox("Translation & Language / 翻譯引擎與語言")
        form_layout = QFormLayout(engine_group)

        self.combo_engine = QComboBox()
        self.combo_engine.addItem("Google Translate (Free 免費引擎)", "google_free")
        self.combo_engine.addItem("Google Translate 備援端點 (Free 免費引擎)", "google_alt")
        self.combo_engine.addItem("Lingva Translate (Free 免費引擎)", "lingva")
        self.combo_engine.addItem("MyMemory (Free 免費引擎)", "mymemory")
        self.combo_engine.addItem("LibreTranslate (Free 免費引擎)", "libretranslate")
        
        current_engine = self.settings_mgr.get("translation_engine", "google_free")
        index = self.combo_engine.findData(current_engine)
        if index >= 0:
            self.combo_engine.setCurrentIndex(index)

        self.combo_src = QComboBox()
        self.combo_src.addItem("Auto Detect (自動偵測)", "auto")
        self.combo_src.addItem("English (英文)", "en")
        self.combo_src.addItem("Chinese (中文)", "zh-CN")

        self.combo_tgt = QComboBox()
        self.combo_tgt.addItem("Auto Detect (英文<->中文)", "auto")
        self.combo_tgt.addItem("Traditional Chinese (繁體中文)", "zh-TW")
        self.combo_tgt.addItem("Simplified Chinese (簡體中文)", "zh-CN")
        self.combo_tgt.addItem("English (英文)", "en")

        form_layout.addRow("Translation Engine:", self.combo_engine)
        form_layout.addRow("Source Language:", self.combo_src)
        form_layout.addRow("Target Language:", self.combo_tgt)

        # Appearance Settings Group
        app_group = QGroupBox("Appearance / 外觀調整")
        app_layout = QFormLayout(app_group)

        self.combo_theme = QComboBox()
        self.combo_theme.addItem("Light Mode / 亮色模式", "light")
        self.combo_theme.addItem("Dark Mode / 暗色模式", "dark")
        self.combo_theme.addItem("Follow System / 跟隨系統", "system")

        current_theme = self.settings_mgr.get("theme", "dark")
        index = self.combo_theme.findData(current_theme)
        if index >= 0:
            self.combo_theme.setCurrentIndex(index)

        app_layout.addRow("Theme / 主題:", self.combo_theme)

        self.opacity_slider = QSlider(Qt.Orientation.Horizontal)
        self.opacity_slider.setRange(50, 100) # 50% to 100%
        val = int(self.settings_mgr.get("window_opacity", 0.95) * 100)
        self.opacity_slider.setValue(val)

        self.opacity_val_lbl = QLabel(f"{val}%")
        self.opacity_slider.valueChanged.connect(lambda v: self.opacity_val_lbl.setText(f"{v}%"))

        op_box = QHBoxLayout()
        op_box.addWidget(self.opacity_slider)
        op_box.addWidget(self.opacity_val_lbl)

        app_layout.addRow("Window Opacity / 透明度:", op_box)

        self.combo_pane_ratio = QComboBox()
        self.combo_pane_ratio.addItem("原文較大 (3:7)", 0.3)
        self.combo_pane_ratio.addItem("預設 (4:6)", 0.4)
        self.combo_pane_ratio.addItem("各半 (5:5)", 0.5)

        current_ratio = self.settings_mgr.get("orig_pane_ratio", 0.4)
        closest_index = min(
            range(self.combo_pane_ratio.count()),
            key=lambda i: abs(self.combo_pane_ratio.itemData(i) - current_ratio),
        )
        self.combo_pane_ratio.setCurrentIndex(closest_index)

        app_layout.addRow("原文／翻譯區比例:", self.combo_pane_ratio)

        layout.addWidget(gen_group)
        layout.addWidget(engine_group)
        layout.addWidget(app_group)

        # Bottom Action Buttons
        btn_layout = QHBoxLayout()
        about_btn = QPushButton("About / 關於")
        # Qt auto-promotes the first-created autoDefault QPushButton in a
        # dialog to be its Enter-key default when none is set explicitly -
        # since about_btn is now created first, it would otherwise steal
        # that role from save_btn (pressing Enter to confirm a settings
        # change would open About instead of saving).
        about_btn.setAutoDefault(False)
        about_btn.clicked.connect(self._open_about_dialog)

        save_btn = QPushButton("Save / 儲存設定")
        save_btn.setObjectName("accent_btn")
        save_btn.setDefault(True)
        save_btn.clicked.connect(self._on_save)

        cancel_btn = QPushButton("Cancel / 取消")
        cancel_btn.clicked.connect(self.reject)

        btn_layout.addWidget(about_btn)
        btn_layout.addStretch()
        btn_layout.addWidget(cancel_btn)
        btn_layout.addWidget(save_btn)

        layout.addLayout(btn_layout)

    def _open_about_dialog(self):
        AboutDialog(self).exec()

    def _on_save(self):
        self.settings_mgr.set("auto_translate_on_copy", self.cb_auto_trans.isChecked())
        self.settings_mgr.set("optimize_line_breaks", self.cb_optimize.isChecked())
        self.settings_mgr.set("always_on_top", self.cb_always_top.isChecked())
        self.settings_mgr.set("auto_dictionary_lookup", self.cb_dict.isChecked())
        self.settings_mgr.set("auto_ocr", self.cb_auto_ocr.isChecked())
        self.settings_mgr.set("translation_engine", self.combo_engine.currentData())
        self.settings_mgr.set("source_language", self.combo_src.currentData())
        self.settings_mgr.set("target_language", self.combo_tgt.currentData())
        self.settings_mgr.set("window_opacity", self.opacity_slider.value() / 100.0)
        self.settings_mgr.set("theme", self.combo_theme.currentData())
        self.settings_mgr.set("orig_pane_ratio", self.combo_pane_ratio.currentData())
        self.accept()
