from PyQt6.QtCore import QObject, pyqtSignal, QTimer
from PyQt6.QtGui import QImage
from PyQt6.QtWidgets import QApplication
import ctypes
import logging
import sys

logger = logging.getLogger("SnapPaper.ClipboardListener")

def _make_change_counter():
    """
    Return a cheap "has the clipboard changed?" counter, or None if the
    platform has none (then every poll reads the clipboard in full).

    On Windows, reading the clipboard means OpenClipboard + fetching the data,
    and for an image Qt decodes the whole bitmap. Doing that every 300ms while
    an image sits on the clipboard burns a CPU core on the GUI thread and makes
    the source app (e.g. Outlook, which uses delayed rendering) re-render the
    image each time - enough to make the whole desktop stutter.
    GetClipboardSequenceNumber() doesn't open the clipboard at all.
    """
    if sys.platform == "win32":
        try:
            return ctypes.windll.user32.GetClipboardSequenceNumber
        except Exception:
            logger.warning("GetClipboardSequenceNumber unavailable, falling back to full polling")
    return None


class ClipboardListener(QObject):
    """
    Monitors system clipboard for changes and emits a signal when new text
    or a new image is copied.
    """
    text_changed = pyqtSignal(str)
    image_changed = pyqtSignal(QImage)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.clipboard = QApplication.clipboard()
        # Initialize with whatever is already on the clipboard when the app starts,
        # so launching the app doesn't immediately fire an unwanted translation/OCR
        # request for pre-existing clipboard content.
        if self.clipboard.mimeData().hasImage():
            image = self.clipboard.image()
            self.last_image = image if not image.isNull() else QImage()
            self.last_text = ""
        else:
            self.last_text = self.clipboard.text().strip()
            self.last_image = QImage()
        self.ignore_next = False
        self.enabled = True
        self._change_counter = _make_change_counter()
        self._last_seq = self._change_counter() if self._change_counter else None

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
        """Used when SnapPaper puts text onto clipboard, so it doesn't trigger self-translation."""
        self.ignore_next = True
        self.clipboard.setText(text)

    def _check_clipboard(self):
        if not self.enabled:
            return

        if self._change_counter is not None:
            seq = self._change_counter()
            if seq == self._last_seq:
                return
            self._last_seq = seq

        if self.clipboard.mimeData().hasImage():
            image = self.clipboard.image()
            # QClipboard.image() re-decodes from the system pasteboard on
            # every call on some platforms (macOS), so two fetches of the
            # same unchanged clipboard content come back as distinct QImage
            # objects with different cacheKey()s - compare by content (a
            # native, buffer-level comparison) instead of by cacheKey to
            # actually detect "did the clipboard image change".
            if not image.isNull() and image != self.last_image:
                self.last_image = image
                logger.debug("New clipboard image detected")
                self.image_changed.emit(image)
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
