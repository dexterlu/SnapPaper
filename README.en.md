<p align="center">
  <img src="docs/SnapPaperLogo.png" alt="SnapPaper Logo" width="120" />
</p>

<h1 align="center">SnapPaper</h1>

<p align="center">
  A cross-platform desktop utility for Windows, macOS, and Linux that translates copied text and screenshots automatically.<br />
  No sign-up, no API key required — repairs PDF line-break artifacts into clean paragraphs before translating.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux-blue" alt="Platform" />
  <img src="https://img.shields.io/badge/license-GPLv3-green" alt="License" />
  <a href="https://github.com/dexterlu/SnapPaper/releases"><img src="https://img.shields.io/github/v/release/dexterlu/SnapPaper" alt="Release" /></a>
</p>

<p align="center">
  <a href="README.md">繁體中文</a> ·
  <strong>English</strong>
</p>

<p align="center">
  <a href="#download--usage">Download & Usage</a> ·
  <a href="#key-features">Key Features</a> ·
  <a href="https://dexterlu.github.io/SnapPaper/user-guide.html">User Guide</a> ·
  <a href="docs/DEVELOPMENT.md">Development</a>
</p>

<p align="center">
  <img src="docs/preview-showcase.png" alt="SnapPaper Dark/Light Main Window and Floating Mini Window" width="860" />
</p>

---

Reading English PDFs, technical specs, or web pages often means repeating "copy → switch to browser → paste → fix broken lines".
SnapPaper stays in the system tray: press `Ctrl+C` (`Cmd+C` on macOS) as usual and the translation appears beside your document.

## Key Features

- **Copy to Translate (EN ↔ ZH Auto-Detect)**
  Copy text from PDF viewers, browsers, Word, or IDEs without switching windows. Automatically detects language and translates between English and Chinese.
- **PDF Line-Break & Hyphenation Repair**
  Joins mid-sentence line breaks and fixes hyphenated wraps (`hyphen-\nated`) from PDF copy-paste before sending text to the translator.
- **Local Screenshot OCR Translation** (optional in Settings)
  Copy a screenshot of a scanned PDF or image to the clipboard; runs EasyOCR locally (Traditional/Simplified Chinese + English) and feeds the recognized text directly into translation.
- **5-Engine Failover Chain (No API Key)**
  Uses Google, Google Alt, Lingva, MyMemory, and LibreTranslate with automatic failover when an endpoint is rate-limited or offline.
- **Single-Word Dictionary & Floating Mini Window**
  Copying a single English word triggers a dictionary lookup (IPA phonetics, part of speech, definitions, examples, audio). Includes a translucent always-on-top floating window and Light / Dark / Follow System themes.

## Download & Usage

1. Download the prebuilt archive for Windows or macOS from [Releases](https://github.com/dexterlu/SnapPaper/releases) (for Linux, see [Development & Source Install](docs/DEVELOPMENT.md)).
2. Extract and run `SnapPaper`.
3. The app stays in the system tray and translates whenever you copy text. Toggle "Always on Top" or "Floating Window" from the top toolbar.

> **macOS First-Launch Note**: Prebuilt binaries are not signed with an Apple Developer ID or notarized. If macOS reports that the app is damaged, remove the quarantine attribute after extraction:
> ```bash
> xattr -cr /path/to/SnapPaper.app
> ```

See the [User Guide](https://dexterlu.github.io/SnapPaper/user-guide.html) for full instructions.

## Engineering Highlights

- **Cross-Platform Clipboard Reliability**: Uses a 300ms `QTimer` poll to avoid macOS stalling Qt's `dataChanged` signal while in the background. On Windows, gates every poll with `GetClipboardSequenceNumber()` so unchanged clipboard images aren't repeatedly decoded (preventing delayed-rendering apps like Outlook from stalling). Internal copies go through `copy_internal_text()` to prevent self-translation loops.
- **Failover & Per-Engine Cooldown**: Runs translation on a worker thread and marshals results back via `pyqtSignal`. Rate-limited (HTTP 429) engines cool down for 300s; other failures apply exponential backoff (60s up to 1800s) so dead nodes aren't retried on every copy.
- **Dual-Variant Local OCR Selection**: Because EasyOCR cannot mix Traditional and Simplified Chinese in one `Reader`, lazily loads both readers paired with English and picks the higher average box-confidence result.
- **Token-Driven Theming**: Generates Light and Dark QSS from a single `string.Template` and semantic color palettes (`PALETTES`), with live theme switching via Qt's system color scheme.

## FAQ

### Why no "highlight text to auto-copy and translate"?

Intentionally omitted for three reasons:
1. OS Accessibility APIs are unreliable across custom rendering engines (PDF viewers, Word).
2. Sending global `Ctrl+C` on mouse drag causes false triggers in apps like Excel.
3. Requires sensitive Accessibility permissions that do not persist cleanly across unsigned app updates.

If you prefer select-to-translate on macOS, pair SnapPaper with [PopClip](https://www.popclip.app/)'s Copy action.

## Development & Documentation

- [Development & Build Guide](docs/DEVELOPMENT.md) (Python setup, static web preview, PyInstaller packaging, project layout)
- [Developer Guide](https://dexterlu.github.io/SnapPaper/developer-guide.html) (Core pipeline and module breakdown)
- [Changelog](CHANGELOG.md)

## Disclaimer

- This is a personally maintained utility with no SLA or long-term availability guarantee.
- Built-in free translation endpoints (including unofficial Google Translate GTX endpoints and public MyMemory, Lingva, and LibreTranslate instances) are intended for personal learning and everyday reading only, and may stop working due to third-party ToS, rate limits (HTTP 429), or instance downtime.

## License

Licensed under the [GNU General Public License v3.0 (GPLv3)](LICENSE).
