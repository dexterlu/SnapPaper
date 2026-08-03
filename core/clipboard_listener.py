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

        # QClipboard.dataChanged is unreliable on macOS while the app isn't
        # frontmost — Qt's own pasteboard-change polling stalls in that case.
        # A plain QTimer keeps firing regardless of app activation state, so
        # poll the clipboard directly instead of relying on that signal.
        self.poll_timer = QTimer(self)
        self.poll_timer.setInterval(300)
        self.poll_timer.timeout.connect(self._check_clipboard)
        self.poll_timer.start()

    def set_enabled(self, enabled: bool):
        self.enabled = enabled

    def copy_internal_text(self, text: str):
        """Used when CopyTrans puts text onto clipboard, so it doesn't trigger self-translation."""
        self.ignore_next = True
        self.clipboard.setText(text)

    def _check_clipboard(self):
        if not self.enabled:
            return

        text = self.clipboard.text().strip()

        if self.ignore_next:
            self.ignore_next = False
            self.last_text = text
            return

        if text and text != self.last_text:
            self.last_text = text
            logger.debug(f"New clipboard text detected ({len(text)} chars)")
            self.text_changed.emit(text)
