"""
Phase 0 validation for the image-OCR feature (see grilling session notes).

Answers three questions before any feature code gets written:
  1. Can a single easyocr.Reader load ch_sim + ch_tra + en together, or do
     ch_sim/ch_tra require two separate Reader instances (2x model size,
     2x load time, 2x memory)?
  2. On a real single-column screenshot, is OCR accuracy/latency on CPU
     actually usable, or is the idea dead on arrival?
  3. How big is the ~/.EasyOCR model cache after loading, so we know what
     "first run needs to download models" actually costs the user?

Usage:
    pip install easyocr
    python3 scripts/ocr_phase0_check.py path/to/screenshot1.png [more.png ...]

Run with no image args to only test reader compatibility + report cache size.
"""
import sys
import time
from pathlib import Path

EASYOCR_CACHE_DIR = Path.home() / ".EasyOCR"


def dir_size_mb(path: Path) -> float:
    if not path.exists():
        return 0.0
    return sum(f.stat().st_size for f in path.rglob("*") if f.is_file()) / (1024 * 1024)


def try_combined_reader():
    import easyocr

    print("--- Test A: single Reader(['ch_sim', 'ch_tra', 'en']) ---")
    start = time.monotonic()
    try:
        reader = easyocr.Reader(["ch_sim", "ch_tra", "en"], gpu=False)
        elapsed = time.monotonic() - start
        print(f"OK — combined reader loaded in {elapsed:.1f}s. No dual-reader split needed.")
        return reader
    except Exception as e:
        elapsed = time.monotonic() - start
        print(f"FAILED after {elapsed:.1f}s: {e!r}")
        print("Combined reader is not viable — plan on two separate Reader instances.")
        return None


def try_separate_readers():
    import easyocr

    print("\n--- Test B: separate readers ['ch_tra','en'] and ['ch_sim','en'] ---")
    readers = {}
    for langs in (["ch_tra", "en"], ["ch_sim", "en"]):
        start = time.monotonic()
        reader = easyocr.Reader(langs, gpu=False)
        elapsed = time.monotonic() - start
        print(f"{langs} loaded in {elapsed:.1f}s")
        readers[langs[0]] = reader
    return readers


def merge_single_column(results):
    """Sort boxes top-to-bottom, left-to-right within a line, join into text.
    Only valid for single-column layouts — no multi-column clustering here."""
    def y_center(box):
        (tl, tr, br, bl) = box[0]
        return (tl[1] + bl[1]) / 2

    def x_left(box):
        return box[0][0][0]

    ordered = sorted(results, key=lambda r: (round(y_center(r) / 10), x_left(r)))
    return "\n".join(r[1] for r in ordered)


def run_ocr_on_image(reader, image_path, label):
    print(f"\n--- OCR ({label}) on {image_path} ---")
    start = time.monotonic()
    results = reader.readtext(str(image_path))
    elapsed = time.monotonic() - start
    print(f"{len(results)} text boxes, {elapsed:.2f}s")
    for box, text, conf in results:
        print(f"  conf={conf:.2f}  {text!r}")
    print("Merged (single-column, top-to-bottom order):")
    print(merge_single_column(results))


def main():
    image_paths = [Path(p) for p in sys.argv[1:]]

    cache_before_mb = dir_size_mb(EASYOCR_CACHE_DIR)

    combined_reader = try_combined_reader()
    separate_readers = None if combined_reader else try_separate_readers()

    for image_path in image_paths:
        if not image_path.exists():
            print(f"skip (not found): {image_path}")
            continue
        if combined_reader:
            run_ocr_on_image(combined_reader, image_path, "combined")
        else:
            run_ocr_on_image(separate_readers["ch_tra"], image_path, "ch_tra+en")
            run_ocr_on_image(separate_readers["ch_sim"], image_path, "ch_sim+en")

    cache_after_mb = dir_size_mb(EASYOCR_CACHE_DIR)
    print(f"\n--- ~/.EasyOCR model cache: {cache_before_mb:.0f} MB -> {cache_after_mb:.0f} MB ---")
    print(f"Downloaded this run: {cache_after_mb - cache_before_mb:.0f} MB")


if __name__ == "__main__":
    main()
