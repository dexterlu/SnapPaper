import logging
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import List, Tuple

logger = logging.getLogger("SnapPaper.ImageRecognizer")

# EasyOCR caches downloaded model weights under here (see Phase 0 testing:
# scripts/ocr_phase0_check.py measured ~316MB across both Chinese variants).
# Used only to tell "never downloaded anything yet" apart from "models are
# on disk already" for first-run UI messaging - not tied to exact filenames,
# since those are an EasyOCR implementation detail that could change.
_EASYOCR_MODEL_DIR = Path.home() / ".EasyOCR" / "model"

# From Phase 0 testing (scripts/ocr_phase0_check.py) against real screenshots:
# running the wrong Chinese variant reader on an image lands average box
# confidence around 0.3, while the correct variant lands 0.65-0.9 even on
# messy images. 0.5 cleanly separates "wrong script" garbage from usable
# output, but hasn't been tuned against a large sample - revisit if false
# positives/negatives show up in real use.
LOW_CONFIDENCE_THRESHOLD = 0.5


@dataclass
class OcrResult:
    text: str
    confidence: float

    @property
    def low_confidence(self) -> bool:
        return self.confidence < LOW_CONFIDENCE_THRESHOLD


class ImageRecognizer:
    """
    OCR for images copied to clipboard, single-column layouts only.

    EasyOCR raises ValueError if both Chinese variants are requested in one
    Reader (Chinese_tra is only compatible with English) - see
    scripts/ocr_phase0_check.py - so this keeps two separate readers and runs
    both on every image, keeping whichever result has the higher average box
    confidence. Running the "wrong" Chinese variant on a given image reliably
    produces garbled text at near-zero confidence, so this comparison is a
    cheap and reliable way to pick the right one without a separate script
    classifier.

    Readers are lazily instantiated on first use (each takes ~2-30s to load
    depending on whether model weights are already cached), so constructing
    this class is cheap and doesn't add to app startup time.
    """

    def __init__(self):
        self._reader_tra = None
        self._reader_sim = None
        self._load_lock = threading.Lock()

    def loading_state(self) -> str:
        """
        What recognize() is about to do, so the UI can show an accurate
        message before kicking off the (slow) first call:
        - "ready": both readers already loaded in this process - recognize()
          will run at normal speed.
        - "loading": readers not loaded yet in this process, but model
          weights are already on disk (e.g. a previous run downloaded them) -
          recognize() will block for a few seconds while loading into memory.
        - "downloading": no cached weights found at all - recognize() will
          block for as long as it takes to download ~300MB (Phase 0 measured
          this taking 30s+ depending on connection).
        """
        if self._reader_tra is not None and self._reader_sim is not None:
            return "ready"
        if _EASYOCR_MODEL_DIR.is_dir() and any(_EASYOCR_MODEL_DIR.iterdir()):
            return "loading"
        return "downloading"

    def _get_reader(self, lang: str):
        import easyocr

        attr = "_reader_tra" if lang == "ch_tra" else "_reader_sim"
        reader = getattr(self, attr)
        if reader is not None:
            return reader

        # recognize() runs on a background thread per clipboard image, so a
        # second image copied while the first reader is still loading must
        # not race into loading its own duplicate reader.
        with self._load_lock:
            reader = getattr(self, attr)
            if reader is None:
                logger.debug(f"Loading EasyOCR reader for {lang}+en")
                reader = easyocr.Reader([lang, "en"], gpu=False)
                setattr(self, attr, reader)
        return reader

    def recognize(self, image) -> OcrResult:
        """
        :param image: file path, numpy array, or raw image bytes (anything
            easyocr.Reader.readtext accepts).
        """
        tra_text, tra_conf = self._run_and_merge("ch_tra", image)
        sim_text, sim_conf = self._run_and_merge("ch_sim", image)

        if tra_conf >= sim_conf:
            return OcrResult(text=tra_text, confidence=tra_conf)
        return OcrResult(text=sim_text, confidence=sim_conf)

    def _run_and_merge(self, lang: str, image) -> Tuple[str, float]:
        results = self._get_reader(lang).readtext(image)
        return self._merge_single_column(results)

    @staticmethod
    def _merge_single_column(results: List[tuple]) -> Tuple[str, float]:
        """Sort boxes top-to-bottom, left-to-right within a line, join into
        text. Only valid for single-column layouts - no multi-column
        clustering (out of scope, see grilling session notes)."""
        if not results:
            return "", 0.0

        def y_center(box):
            (tl, tr, br, bl) = box
            return (tl[1] + bl[1]) / 2

        def x_left(box):
            return box[0][0]

        ordered = sorted(results, key=lambda r: (round(y_center(r[0]) / 10), x_left(r[0])))
        text = "\n".join(r[1] for r in ordered)
        avg_confidence = sum(r[2] for r in results) / len(results)
        return text, avg_confidence
