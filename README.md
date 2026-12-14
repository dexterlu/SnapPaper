<p align="center">
  <img src="docs/SnapPaperLogo.png" alt="SnapPaper Logo" width="120" />
</p>

<h1 align="center">SnapPaper 隨手譯</h1>

<p align="center">
  複製文字或截圖就自動翻譯的桌面小工具，支援 Windows / macOS / Linux。<br />
  免註冊、免 API Key，把 PDF 複製出來的斷行整理成完整段落後直接翻給你看。
</p>

<p align="center">
  <img src="https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux-blue" alt="Platform" />
  <img src="https://img.shields.io/badge/license-GPLv3-green" alt="License" />
  <a href="https://github.com/dexterlu/SnapPaper/releases"><img src="https://img.shields.io/github/v/release/dexterlu/SnapPaper" alt="Release" /></a>
</p>

<p align="center">
  <strong>繁體中文</strong> ·
  <a href="README.en.md">English</a>
</p>

<p align="center">
  <a href="#下載與使用">下載與使用</a> ·
  <a href="#主要功能">主要功能</a> ·
  <a href="https://dexterlu.github.io/SnapPaper/user-guide.html">使用手冊</a> ·
  <a href="docs/DEVELOPMENT.md">開發與從原始碼安裝</a>
</p>

<p align="center">
  <img src="docs/preview-showcase.png" alt="SnapPaper 深淺色主視窗與懸浮視窗預覽" width="860" />
</p>

---

看英文 PDF、規格書或網頁時，反覆「複製 → 切到翻譯網頁 → 貼上 → 手動刪換行」很打斷閱讀節奏。
SnapPaper 常駐在系統托盤，你只要照常按 `Ctrl+C`（macOS 為 `Cmd+C`），翻譯結果就會自動出現在旁邊。

## 主要功能

- **複製即翻譯（EN ↔ ZH 自動偵測）**
  在 PDF 閱讀器、瀏覽器、Word 或 IDE 複製文字，不需切換視窗，英文自動翻中文、中文自動翻英文。
- **PDF 斷行修復**
  自動合併 PDF 複製時多出來的句中換行與連字號（`hyphen-\nated`），不再因為斷句碎片翻出怪句子。
- **截圖 OCR 辨識翻譯**（設定中開啟）
  遇到掃描版 PDF 或無法選字的圖片，直接截圖到剪貼簿，本機執行 EasyOCR 辨識繁簡中文與英文後直接翻譯。
- **免費、免 API Key，5 組引擎自動備援**
  預設串接 Google、Google 備用端點、Lingva、MyMemory、LibreTranslate。遇到限流或節點離線時自動切換下一組，不需申請付費金鑰。
- **單字字典與懸浮視窗**
  複製單一英文單字時自動查英漢字典（含 IPA 音標、詞性、釋義、例句與發音）。提供半透明置頂懸浮窗與淺色／深色／跟隨系統主題，方便邊看文件邊對照。

## 下載與使用

1. 前往 [Releases](https://github.com/dexterlu/SnapPaper/releases) 下載對應作業系統的壓縮檔（Windows / macOS；Linux 請參考[從原始碼安裝](docs/DEVELOPMENT.md)）。
2. 解壓縮後直接執行 `SnapPaper`。
3. 啟動後會常駐在系統托盤，複製任何文字就會自動翻譯；右上方可切換「視窗置頂」或「懸浮窗模式」。

> **macOS 首次開啟提示**：目前版本沒有 Apple Developer ID 簽章與 notarization，瀏覽器下載後若顯示「SnapPaper 已損毀，無法打開」，解壓後在終端機執行以下指令移除隔離標記即可開啟：
> ```bash
> xattr -cr /path/to/SnapPaper.app
> ```

完整操作說明請看 [使用手冊](https://dexterlu.github.io/SnapPaper/user-guide.html)。

## 技術設計重點

- **跨平台剪貼簿監聽與防呆**：以 300ms `QTimer` 輪詢避開 macOS 背景狀態下 Qt `dataChanged` 停擺問題；Windows 端先檢查 `GetClipboardSequenceNumber()`，剪貼簿沒變就直接 return，避免重複解碼圖片觸發 Outlook 等延遲渲染程式卡頓；程式內部寫入剪貼簿透過 `copy_internal_text()` 防止自我翻譯迴圈。
- **多引擎備援與冷卻機制**：背景執行緒依序嘗試 5 組翻譯引擎，遇到 HTTP 429 或連線失敗進入 per-engine cooldown（429 固定 300s，一般錯誤 60s 起指數退避至 1800s），避免每次請求都卡在失效節點。
- **本機 EasyOCR 繁簡雙模型擇優**：因 EasyOCR 單一 `Reader` 無法混用繁體與簡體模型，採延遲載入兩組 Reader（繁中+英／簡中+英），依平均辨識信心度自動選取結果，再直接串接既有翻譯流程。
- **單一模板雙主題系統**：以 `string.Template` 與語意色票表（`PALETTES`）統一生成深／淺色 QSS，支援跟隨系統主題即時切換。

## 常見問題

### 為什麼沒有「選取文字就自動複製翻譯」？

評估過後決定不做，原因有三個：
1. 讀取系統 Accessibility API 在 PDF 閱讀器、Word 這類自訂渲染引擎上不穩定。
2. 全域監聽滑鼠拖曳自動送 `Ctrl+C`，在 Excel 等常用拖曳選取的軟體上容易誤觸。
3. 這類機制需要敏感的系統輔助使用權限，未簽章 App 更新後權限也不易保留。

如果你習慣選字即翻，macOS 可以搭配 [PopClip](https://www.popclip.app/)（付費）的「複製」動作，SnapPaper 會自動接手翻譯。

## 開發與文件

想從原始碼執行、自行打包，或了解程式架構，請參考：
- [安裝與開發指南](docs/DEVELOPMENT.md)（Python 環境、網頁預覽、PyInstaller 打包、專案結構）
- [開發者指南](https://dexterlu.github.io/SnapPaper/developer-guide.html)（核心流程與模組說明）
- [更新紀錄](CHANGELOG.md)

## 免責聲明

- 本專案為個人維護工具，不提供 SLA 或長期可用性保證。
- 內建免費翻譯引擎（包含 Google Translate 非官方 GTX 端點，以及 MyMemory、Lingva、LibreTranslate 等社群公開節點）僅供個人學習與日常閱讀使用，可能受第三方服務條款、流量限制（HTTP 429）或節點離線影響而失效。

## 授權條款

本專案採用 [GNU General Public License v3.0 (GPLv3)](LICENSE) 授權。
