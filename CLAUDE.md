# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

SnapPaper (隨手譯) is a cross-platform (Win11/macOS/Linux) desktop utility built with PyQt6. It watches the system clipboard, auto-translates copied text (EN<->ZH), fixes PDF copy-paste line-break artifacts, and shows dictionary/phonetics lookups for single words. There is no build system, package manager config, or test suite — it's a small, dependency-light Python app plus a static HTML/CSS/JS web preview that mirrors the same UI concept without wiring to any backend.

Note: the project was previously named `CopyTrans`/`cptrans`. The source tree has been cleaned of that name; if it reappears in new code or docs, it's a leftover to rename to SnapPaper (`CopyTranslator` in the docs is an unrelated third-party app, not a leftover).

## Commands

```bash
# Install dependencies
pip install -r requirements.txt

# Run the desktop app
python3 app.py

# Run the static web preview (no backend, purely client-side)
python3 -m http.server 8080 --directory web_app

# Package into a standalone executable (PyInstaller, output in dist/SnapPaper/)
python3 build.py
```

There are no linter, formatter, or test commands configured in this repo — none of `requirements.txt`, spec files, or docs define them.

## Architecture

**Entry point**: `app.py` builds the `QApplication`, sets the Windows taskbar identity (see Icons below), constructs `ui.main_window.MainWindow`, and wires up the system tray icon/menu (show main, show floating, toggle auto-translate, quit). All real logic lives under `core/` and `ui/`.

**Data flow for the core "copy to translate" feature**:
1. `core/clipboard_listener.ClipboardListener` polls `QApplication.clipboard()` with a plain `QTimer` every 300ms — it deliberately does *not* rely solely on Qt's `dataChanged` signal, since that stalls on macOS while the app isn't frontmost. On Windows each poll first checks `GetClipboardSequenceNumber()` and returns early if it hasn't changed — never drop that gate, because reading a clipboard image every 300ms decodes the full bitmap and forces delayed-rendering source apps (Outlook) to re-render it, stalling the whole desktop. It exposes `copy_internal_text()` so the app can write to the clipboard (e.g. "copy translation result") without re-triggering itself — check `ignore_next` before assuming a clipboard write path is safe from feedback loops.
2. `ui.main_window.MainWindow.handle_copied_text()` receives that text, runs it through `core/text_optimizer.TextOptimizer.optimize()` (merges PDF line breaks, fixes hyphenated word wraps like `com-\nmunication`, joins CJK text without inserting spaces — controlled by the `optimize_line_breaks` setting, toggled only from the Settings dialog) and displays it in the original-text pane.
3. Translation runs on a background `threading.Thread` (not Qt's thread objects) that calls `core/translator.MultiEngineTranslator.translate()`, then emits a `pyqtSignal` (`translation_finished`) back to the main thread to update the UI — this pattern (worker thread + signal marshalling) is used for both translation and dictionary lookups, since PyQt widgets must only be touched from the main thread.
4. `MultiEngineTranslator` auto-detects source language by CJK/lexical-unit ratio (`detect_language`) and tries five free engines in order (`GOOGLE_FREE` → `GOOGLE_ALT` → `LINGVA` → `MYMEMORY` → `LIBRETRANSLATE`) on failure. An engine that 429s or errors is put in a per-engine cooldown (`_cooldown_until`: a flat 300s for 429s; for other failures 60s doubling per consecutive failure up to 1800s via `_fail_streak`, reset on success) so a dead/rate-limited endpoint isn't retried on every single `translate()` call. Cooled-down engines are still tried as a last resort (fewest consecutive failures first) when every non-cooled engine fails, and the error string lists every engine's failure, not just the last. `GOOGLE_FREE` itself tries both `GOOGLE_GTX_HOSTS` before counting as failed; the community backups (Lingva/MyMemory/LibreTranslate) use the shorter `BACKUP_TIMEOUT_SECONDS`.
5. If the copied text is a single word (`TextOptimizer.is_single_word`) and auto-dictionary is enabled, `core/dictionary.FreeDictionary.lookup()` fetches definitions/phonetics/audio from `api.dictionaryapi.dev` on another background thread.

**Data flow for image copy (OCR)**: `ClipboardListener` also emits `image_changed` when a new image lands on the clipboard (e.g. a PDF/document screenshot). If `auto_ocr` is enabled (off by default), `MainWindow.handle_copied_image()` runs `core/image_recognizer.ImageRecognizer.recognize()` on a background thread — it lazily loads two EasyOCR readers (Traditional/Simplified Chinese, each paired with English) since EasyOCR can't mix both Chinese variants in one `Reader`, runs both against the image, and keeps whichever result has the higher average box confidence (the "wrong" variant reliably scores near zero). Text merging assumes a single-column layout (top-to-bottom, left-to-right). The recognized text is then fed straight into the normal `handle_copied_text()` translation flow above.

**UI structure** (`ui/`):
- `main_window.py` — primary window: toolbar (auto-translate/pin-top toggles, floating-mode and settings buttons), a splitter with the original-text pane on top and a tab widget below (Translation Result / Dictionary / History).
- `float_window.py` — frameless, translucent, always-on-top mini window for viewing translations while reading a PDF; drag-to-move is implemented manually via mouse event overrides; communicates back to `MainWindow` via `restore_main_requested` and `copy_requested` signals.
- `dict_card.py` — renders dictionary lookup results (phonetics, parts of speech, definitions, examples).
- `settings_dialog.py` — modal dialog for editing `SettingsManager` values, including the theme picker (Light/Dark/Follow System) and translation engine/language/opacity options.
- `styles.py` — see Theming below.
- `icons.py` — see Icons below.

**Theming**: `ui/styles.py`'s `QSSStyles` generates both the light and dark QSS from one `string.Template`, filled in from a `PALETTES` dict of named color roles (`base/mantle/crust/surface0-2/text/subtext0-1/overlay/blue/lavender/rosewater/red/green`). `resolve_theme()` maps the `"system"` setting to an actual light/dark mode via `QGuiApplication.styleHints().colorScheme()` (falling back to dark). Any widget that can't use QSS selectors (`dict_card.py`, `float_window.py`) pulls the same colors via `QSSStyles.get_palette(theme)` and exposes its own `set_theme()` to re-skin on the fly — `MainWindow.apply_theme()` is what calls all of these together. Because every consumer goes through named roles instead of hardcoded hex, swapping the whole app's look is a pure data change to `PALETTES` — no other file needs touching.

**Icons**: `ui/icons.py::load_app_icon()` bakes an explicit multi-resolution `QIcon` (16–256px) from `assets/logo.png` instead of handing Qt one large pixmap to auto-scale, so the Windows taskbar/title-bar icon stays crisp; it falls back to a generated placeholder icon if the asset is missing. `app.py` also calls `set_windows_taskbar_identity()` before creating the `QApplication` — without an explicit `AppUserModelID`, Windows groups python.exe-launched GUI apps under the generic Python icon instead of this app's icon.

**Settings persistence**: `core/settings.py`'s `SettingsManager` merges `DEFAULT_SETTINGS` with JSON loaded from `~/.config/snappaper/config.json`, and writes through on every `set()` call. When adding a new configurable behavior, add its default here and read it via `self.settings_mgr.get(key, default)` rather than hardcoding.

**Web preview** (`web_app/`): a standalone `index.html`/`style.css`/`script.js` that reimplements the same look/feel in the browser. It is not connected to `core/`'s Python logic — any behavior change made in `core/` (e.g. line-break optimization rules, engine failover order) needs to be ported separately into `script.js` if the web preview should stay in sync.

**Packaging**: `build.py` shells out to `PyInstaller` (`--onedir --windowed --name SnapPaper`) using `app.py` as the entry script, bundles `assets/` via `--add-data`, and on Windows passes `--icon assets/logo.ico`; output lands in `dist/SnapPaper/`. PyInstaller writes a `SnapPaper.spec` with machine-specific absolute paths on every run; it's gitignored (`*.spec`) and never read back — `build.py`'s CLI flags are the source of truth, so change those rather than editing a spec file.
