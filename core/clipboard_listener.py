from PyQt6.QtCore import QObject, pyqtSignal, QTimer
from PyQt6.QtWidgets import QApplication
import logging

logger = logging.getLogger("SnapPaper.ClipboardListener")

class ClipboardListener(QObject):
    """
    Monitors system clipboard for changes and emits signal when new text is copied.
    """
    text_changed = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.clipboard = QApplication.clipboard()
        self.last_text = ""
        self.ignore_next = False
        self.enabled = True

        # Connect QClipboard dataChanged signal
        self.clipboard.dataChanged.connect(self._on_data_changed)

        # Debounce timer to prevent multi-triggering
        self.debounce_timer = QTimer(self)
        self.debounce_timer.setSingleShot(True)
        self.debounce_timer.setInterval(200) # 200ms debounce
        self.debounce_timer.timeout.connect(self._check_clipboard)

    def set_enabled(self, enabled: bool):
        self.enabled = enabled

    def copy_internal_text(self, text: str):
        """Used when CopyTrans puts text onto clipboard, so it doesn't trigger self-translation."""
        self.ignore_next = True
        self.last_text = text
        self.clipboard.setText(text)

    def _on_data_changed(self):
        if not self.enabled:
            return
        # Restart debounce timer
        self.debounce_timer.start()

    def _check_clipboard(self):
        if self.ignore_next:
            self.ignore_next = False
            return

        text = self.clipboard.text().strip()
        if text and text != self.last_text:
            self.last_text = text
            logger.debug(f"New clipboard text detected ({len(text)} chars)")
            self.text_changed.emit(text)
