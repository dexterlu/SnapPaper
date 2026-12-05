# Changelog

All notable changes to SnapPaper will be documented in this file.

## [1.4.1] - 2026-12-05

### Fixed

- On Windows, leaving an image on the clipboard (e.g. after copying text and pictures from an email) no longer makes the whole desktop stutter. SnapPaper used to re-read and decode the image every 300ms for as long as it stayed there, which kept a CPU core busy and made the app it came from (such as Outlook) render the image again on every check. It now only reads the clipboard when Windows reports that it actually changed.
- Line-break optimization now runs in linear time for large copied text, avoiding stalls when copying long documents.
- Copy-to-translate now switches the result pane back to the Translation tab if you were viewing Dictionary or History.

### Changed

- Added GNU GPLv3 `LICENSE` and simplified `README.md` for end users (moved developer and build instructions to `docs/DEVELOPMENT.md`).

## [1.4.0] - 2026-11-12

### Added

- **Three more backup translation engines**: an alternate Google Translate endpoint (separate rate-limit bucket from the default one), Lingva Translate, and LibreTranslate. When the default Google engine is rate-limited (HTTP 429), translation now falls through all of them (Google → Google alternate → Lingva → MyMemory → LibreTranslate) before giving up, instead of only trying MyMemory. All of them can also be picked directly in Settings.

### Changed

- **The Chinese product name is now 隨手譯** (previously 論文快譯通). The window title, About dialog, docs and web preview were updated to match; the app is still called SnapPaper everywhere else.
- A translation engine that fails for any reason (an unreachable mirror, DNS failure, timeout), not just a 429, is now skipped for a while before being retried, so a dead public instance no longer adds its timeout delay to every single translation. The wait starts at a minute and doubles with each consecutive failure (up to 30 minutes), and resets as soon as the engine works again.
- The community backup engines (Lingva, MyMemory, LibreTranslate) now give up after 4 seconds instead of 8, so a backup that is down no longer holds up the next engine.
- When every engine fails, the error message now lists why each one failed instead of only showing the last engine's error, which was usually just a dead backup's "timed out".

### Fixed

- A brief Google Translate rate-limit blip could make every translation fail for the next 5 minutes, because the engine that actually works on your network was parked in cooldown while the backups were unreachable. The default Google engine now tries a second host before counting as failed, and engines sitting in cooldown are still tried as a last resort when everything else fails.
- A slow dictionary lookup or OCR result for something you copied earlier could land after a newer copy and overwrite what was showing. Results that are no longer for the most recent copy are now dropped.
- The History list ignored the "max history count" setting and kept growing. It is now capped at that number.
- Text or an image that was already on the clipboard when the app started was immediately translated (or sent to OCR) on launch. Only content copied after startup is processed now.
- "複製圖片時自動辨識文字" was documented as off by default but was actually on in the code, so copying a screenshot triggered OCR and extra translation requests (and with them, HTTP 429 rate limits) without the user ever turning it on. It is now really off by default for fresh installs. If you already changed any setting in an earlier version, the old "on" value was saved into your config along with it and stays in effect - turn it off in Settings if you don't want it.

## [1.3.1] - 2026-08-31

### Fixed

- Translating a long paragraph (over 500 characters - common when copying from a PDF) while the MyMemory engine was in use (either selected directly, or as the automatic fallback whenever Google Translate is rate-limited) could display MyMemory's raw "QUERY LENGTH LIMIT EXCEEDED. MAX ALLOWED QUERY: 500 CHARS" error message as if it were the actual translation. Long text is now split into chunks before being sent, and that error string is treated as a failure instead of a result if it ever shows up anyway.

## [1.3.0] - 2026-08-26

### Added

- **About dialog**: Settings now has an "About / 關於" button showing the app logo, current version, a short tagline, library credits (PyQt6, EasyOCR), and a link to the GitHub repo.

## [1.2.0] - 2026-08-26

### Added

- **Image OCR + auto-translate**: copying an image to the clipboard (e.g. a screenshot of a scanned PDF or a document you can't select text from) now runs on-device text recognition before translating it, using EasyOCR with both Traditional and Simplified Chinese models. Both models run on every image and whichever result has higher confidence is kept, since running the wrong Chinese variant reliably produces garbled text - a low-confidence result is flagged in the status bar instead of being shown as if it were reliable. A "複製圖片時自動辨識文字" setting (off by default) lets this be toggled on. The translation pane shows a dimmed "辨識翻譯中…" status while OCR and translation are running, and a first-run notice while the OCR model weights (~300MB) download the first time the feature is used.

### Fixed

- Translation requests no longer keep retrying a translation engine that just returned an HTTP 429 (rate-limited) - it's skipped for 5 minutes and the next engine is tried immediately, instead of failing the same doomed request on every single translation while the rate limit is in effect.
- Packaged builds (PyInstaller) crashed the first time OCR actually ran, due to a scipy submodule (`scipy._external.array_api_compat`'s numpy backend) that PyInstaller's static import scanner couldn't detect. Verified fixed on macOS, Windows 11, and Linux builds.

## [1.1.0] - 2026-08-08

### Added

- **Japanese/Korean → Chinese auto-translation**: copying Japanese or Korean text now auto-translates to Chinese. Detected by checking for Hiragana/Katakana and Hangul characters before the existing Chinese/English ratio check, since kanji-heavy Japanese text was otherwise being miscounted as Chinese. One-way only (no Chinese → Japanese/Korean), matching the app's read-foreign-papers use case; the existing English↔Chinese bidirectional behavior is unchanged. The same detection logic was ported to the web preview.
- **Illustrated HTML manuals**: an end-user guide (`docs/user-guide.html`, install/features/settings/FAQ) and a developer guide (`docs/developer-guide.html`, core pipeline diagram, module notes, and design decisions/known risks), both linked from the README.
- **Configurable original/translation pane split**: Settings → 外觀調整 now has a 3:7 / 4:6 / 5:5 preset picker for the split between the original-text pane and the translation/dictionary/history tabs (previously a fixed ~43:57 layout), for more reading room on the translated text.

### Changed

- Toned down overly grandiose "神器" wording in the desktop window title and the web preview's title/subtitle.
- Refreshed `assets/logo.png` and `assets/logo.ico` with proper alpha-channel transparency (previously an opaque background square).

## [1.0.4] - 2026-08-06

### Added

- **English↔Chinese meanings in the Dictionary tab**: English lookups now show a "中文意思" block (Google's free bilingual-dictionary data, grouped by part of speech) alongside the existing English definitions. Copying a single Chinese word now works too - it's translated to an English headword first, then looked up the same way, with a small caption noting the original Chinese text.

### Fixed

- **Dictionary pronunciation button did nothing**: the "發音" button's signal was never connected to anything, and the API's recorded pronunciation URL was discarded. It now plays that recording, falling back to synthesized speech (English) for words the API has no recording for.
- **Dictionary tab was visually inconsistent with the Translation tab**: the definitions area had no background box (unlike the Translation output's boxed textarea), and the History tab was an unstyled, chrome-less list. Both now match the same card/box treatment, and dictionary text is mouse-selectable like the Translation output.

### Docs

- Documented why "select text to auto-copy" isn't implemented (see README FAQ) - the two ways to do it cross-platform either misfire in spreadsheet-style apps or need Accessibility/Input Monitoring permissions that don't sit well with an unsigned build, and even mature tools built specifically for this hit the same wall in PDFs.

## [1.0.3] - 2026-08-05

### Changed

- **Warmer visual design**: swapped the One Dark/One Light palette for a warmer paper/charcoal look, quieted down pane titles and secondary buttons so the original/translation text carries more visual weight, and rewrote UI copy to be Chinese-first and conversational instead of slash-joined bilingual labels (e.g. "Copy-to-Translate / 複製即翻" → "自動翻譯"). No layout or feature changes.

## [1.0.2] - 2026-08-04

### Fixed

- **Translation and dictionary lookups failed on the packaged app with `CERTIFICATE_VERIFY_FAILED`**: the frozen build's `urllib` couldn't locate a local issuer certificate outside a full CPython install. Requests now pin the SSL context to `certifi`'s bundled CA file instead of relying on the platform default.

## [1.0.1] - 2026-08-04

### Fixed

- **macOS release build segfaulted on launch**: the release workflow packaged the `.app` bundle with plain `zip`, which dereferences symlinks (e.g. the Python framework's `Versions/Current` symlink) and corrupts the bundle. Packaging now uses `ditto`, Apple's own archiving tool, which preserves them.

### Known Issues

- **macOS: "SnapPaper is damaged and can't be opened"**: the app is only ad-hoc signed (no Apple Developer ID, not notarized), so macOS's quarantine flag on browser-downloaded files causes Gatekeeper to reject it. After unzipping, run `xattr -cr SnapPaper.app` in Terminal before launching. See the README for details.

## [1.0.0] - 2026-08-04

First public release.

### Features

- **Copy-to-translate**: the system clipboard is watched in the background; text copied from any app (PDF reader, browser, Word, …) is automatically translated (EN↔ZH) via free Google Translate / MyMemory engines, with automatic failover between them.
- **PDF line-break optimizer**: repairs the copy-paste artifacts PDFs are notorious for — merges hard-wrapped lines back into flowing paragraphs, fixes hyphenated word breaks (`com-\nmunication`), and joins CJK text without inserting spurious spaces.
- **Dictionary & phonetics lookup**: copying a single English word shows its definitions, part of speech, IPA phonetics, and example sentences.
- **Floating mini window**: a translucent, resizable, always-on-top window for reading translations while working in another app, with its own opacity slider.
- **Light / Dark / Follow System themes**: One Dark (dark) and One Light (light) palettes applied consistently across the main window, settings dialog, floating window, and dictionary card; "Follow System" resolves from the OS's own light/dark preference.
- **Translation history**: past translations are kept for quick recall within the session.
- **System tray**: pause/resume clipboard listening, jump to the floating window, or quit, without keeping the main window open.
