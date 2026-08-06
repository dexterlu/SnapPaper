from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QScrollArea, QFrame
)
from PyQt6.QtCore import Qt, QLocale, QUrl, pyqtSignal
from PyQt6.QtMultimedia import QMediaPlayer, QAudioOutput
from PyQt6.QtTextToSpeech import QTextToSpeech
from typing import Dict, Any, Optional
from ui.styles import QSSStyles

class DictCardWidget(QFrame):
    """
    Renders dictionary lookup result cards with phonetics, definitions,
    and example sentences.
    """
    speak_requested = pyqtSignal(str) # Emits word to pronounce

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("pane_card")
        self._theme = "dark"
        self._last_data = None
        self._last_word = ""
        self._audio_url = ""
        self._audio_output = QAudioOutput()
        self._player = QMediaPlayer()
        self._player.setAudioOutput(self._audio_output)
        # Falls back to synthesized speech when the dictionary API has no
        # recording for a word (common for less-common words) - always
        # English, regardless of the app's own display language.
        self._tts = QTextToSpeech()
        self._tts.setLocale(QLocale(QLocale.Language.English, QLocale.Country.UnitedStates))
        self.init_ui()

    def init_ui(self):
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(12, 12, 12, 12)
        self.layout.setSpacing(10)

        # Mini pane title, matching the Original/Translation cards
        title_row = QHBoxLayout()
        title_row.setSpacing(6)
        title_zh = QLabel("字典")
        title_zh.setObjectName("pane_title_zh")
        title_en = QLabel("Dictionary")
        title_en.setObjectName("pane_title_en")
        title_row.addWidget(title_zh)
        title_row.addWidget(title_en)
        title_row.addStretch()
        self.layout.addLayout(title_row)

        # Header Row: Word + Phonetic + Play TTS button
        self.header_layout = QHBoxLayout()

        self.word_label = QLabel("字典")
        self.word_label.setStyleSheet(f"font-size: 18px; font-weight: bold; color: {QSSStyles.get_palette(self._theme)['blue']};")
        self.word_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)

        self.phonetic_label = QLabel("")
        self.phonetic_label.setObjectName("badge")
        self.phonetic_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)

        self.tts_btn = QPushButton("發音")
        self.tts_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.tts_btn.clicked.connect(self._on_tts_clicked)
        self.tts_btn.hide()

        self.header_layout.addWidget(self.word_label)
        self.header_layout.addWidget(self.phonetic_label)
        self.header_layout.addWidget(self.tts_btn)
        self.header_layout.addStretch()

        self.layout.addLayout(self.header_layout)

        # Shown only when the copied text was Chinese - the word above is the
        # translated English headword, not what the user actually copied.
        self.origin_caption_label = QLabel("")
        self.origin_caption_label.setStyleSheet(f"color: {QSSStyles.get_palette(self._theme)['subtext0']}; font-size: 12px;")
        self.origin_caption_label.hide()
        self.layout.addWidget(self.origin_caption_label)

        # Scroll area for definition contents - styled to match the
        # Translation pane's QTextEdit box (same crust/border/radius/padding)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.viewport().setStyleSheet("background: transparent;")
        self._apply_content_box_style()

        self.content_container = QWidget()
        self.content_container.setStyleSheet("background: transparent;")
        self.content_layout = QVBoxLayout(self.content_container)
        self.content_layout.setContentsMargins(0, 0, 0, 0)
        self.content_layout.setSpacing(8)

        self.placeholder_label = QLabel("複製單一英文單字，就會顯示字典解釋與音標")
        self.placeholder_label.setStyleSheet(f"color: {QSSStyles.get_palette(self._theme)['overlay']}; font-style: italic;")
        self.placeholder_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.content_layout.addWidget(self.placeholder_label)

        self.scroll.setWidget(self.content_container)
        self.layout.addWidget(self.scroll)

    def _apply_content_box_style(self):
        """Styles the definitions scroll box exactly like the Translation
        pane's QTextEdit: same crust background, border, radius, padding."""
        palette = QSSStyles.get_palette(self._theme)
        self.scroll.setStyleSheet(
            "QScrollArea { "
            f"background-color: {palette['crust']}; "
            f"border: 1px solid {palette['surface0']}; "
            "border-radius: 8px; "
            "padding: 12px; "
            "}"
        )

    def set_theme(self, theme: str = "dark"):
        """Re-applies the given theme's palette to the widget's inline-styled labels."""
        self._theme = theme
        palette = QSSStyles.get_palette(theme)
        self.word_label.setStyleSheet(f"font-size: 18px; font-weight: bold; color: {palette['blue']};")
        self.placeholder_label.setStyleSheet(f"color: {palette['overlay']}; font-style: italic;")
        self.origin_caption_label.setStyleSheet(f"color: {palette['subtext0']}; font-size: 12px;")
        self._apply_content_box_style()
        if self._last_data is not None or self._last_word:
            self.set_dict_data(self._last_data, self._last_word)

    def set_dict_data(self, data: Optional[Dict[str, Any]], word: str = ""):
        """Populates widget with dictionary data."""
        self._last_data = data
        self._last_word = word
        palette = QSSStyles.get_palette(self._theme)

        # Clear existing definition labels
        for i in reversed(range(self.content_layout.count())):
            widget = self.content_layout.itemAt(i).widget()
            if widget:
                widget.setParent(None)

        if not data:
            self.word_label.setText(word if word else "字典")
            self.phonetic_label.setText("")
            self._audio_url = ""
            self.tts_btn.hide()
            self.origin_caption_label.hide()
            lbl = QLabel(f"找不到「{word}」的字典解釋" if word else "複製單一英文單字查看解釋")
            lbl.setStyleSheet(f"color: {palette['overlay']}; font-style: italic;")
            lbl.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            self.content_layout.addWidget(lbl)
            return

        self.word_label.setText(data.get('word', ''))
        phonetic = data.get('phonetic', '')
        if phonetic:
            self.phonetic_label.setText(phonetic)
            self.phonetic_label.show()
        else:
            self.phonetic_label.hide()

        self._audio_url = data.get('audio_url', '')
        self.tts_btn.show()

        source_word = data.get('source_word', '')
        if source_word:
            self.origin_caption_label.setText(f"原文：{source_word} → 對應英文字")
            self.origin_caption_label.show()
        else:
            self.origin_caption_label.hide()

        zh_meanings = data.get('zh_meanings', [])
        if zh_meanings:
            zh_eyebrow = QLabel("中文意思")
            zh_eyebrow.setStyleSheet(f"color: {palette['rosewater']}; font-size: 11px; font-weight: bold; letter-spacing: 1px;")
            self.content_layout.addWidget(zh_eyebrow)

            for group in zh_meanings:
                pos = group.get('pos', '')
                chips = '、'.join(group.get('words', []))
                zh_row = QLabel(f'<b style="color:{palette["rosewater"]};">● {pos}</b>&nbsp;&nbsp;{chips}')
                zh_row.setWordWrap(True)
                zh_row.setStyleSheet(f"color: {palette['text']}; font-size: 13.5px;")
                zh_row.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
                self.content_layout.addWidget(zh_row)

            divider = QFrame()
            divider.setFrameShape(QFrame.Shape.HLine)
            divider.setStyleSheet(f"background-color: {palette['surface0']}; max-height: 1px; border: none; margin: 4px 0;")
            self.content_layout.addWidget(divider)

            en_eyebrow = QLabel("釋義")
            en_eyebrow.setStyleSheet(f"color: {palette['rosewater']}; font-size: 11px; font-weight: bold; letter-spacing: 1px;")
            self.content_layout.addWidget(en_eyebrow)

        meanings = data.get('meanings', [])
        for m in meanings:
            part = m.get('partOfSpeech', '')
            part_badge = QLabel(f"● {part}")
            part_badge.setStyleSheet(f"font-weight: bold; color: {palette['rosewater']}; font-size: 13px; margin-top: 4px;")
            part_badge.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            self.content_layout.addWidget(part_badge)

            for idx, d in enumerate(m.get('definitions', []), start=1):
                def_text = d.get('definition', '')
                ex_text = d.get('example', '')

                def_lbl = QLabel(f"{idx}. {def_text}")
                def_lbl.setWordWrap(True)
                def_lbl.setStyleSheet(f"color: {palette['text']}; font-size: 13px; margin-left: 10px;")
                def_lbl.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
                self.content_layout.addWidget(def_lbl)

                if ex_text:
                    ex_lbl = QLabel(f"　例句：「{ex_text}」")
                    ex_lbl.setWordWrap(True)
                    ex_lbl.setStyleSheet(f"color: {palette['subtext0']}; font-style: italic; font-size: 12px; margin-left: 16px;")
                    ex_lbl.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
                    self.content_layout.addWidget(ex_lbl)

        self.content_layout.addStretch()

    def _on_tts_clicked(self):
        word = self.word_label.text()
        if self._audio_url:
            self._player.setSource(QUrl(self._audio_url))
            self._player.play()
        elif word:
            self._tts.say(word)
        self.speak_requested.emit(word)
