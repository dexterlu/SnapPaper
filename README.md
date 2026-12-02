# ⚡ SnapPaper - 隨手譯 (Cross-Platform SnapPaper)

> 專為 Win11 / macOS / Linux 設計的常駐系統剪貼簿翻譯、PDF 段落優化與英漢字典工具。

📖 [使用手冊](docs/user-guide.html)（給終端使用者：安裝、功能、設定、FAQ）・[開發者指南](docs/developer-guide.html)（給要跑原始碼或改功能的開發者：核心流程與模組說明）

---

## 🌟 核心特色 (Key Features)

1. **複製即翻譯 (Copy to Translate)**：
   - 無需繁瑣的 `Ctrl+C` ➔ 切換視窗 ➔ `Ctrl+V` ➔ 點擊翻譯。
   - 只需在任何地方 (PDF 閱讀器、瀏覽器、Word、IDE) 複製文字，小程式自動捕捉剪貼簿並在 0.5 秒內呈現翻譯結果。

2. **PDF 段落斷行優化 (PDF Line-Break Optimizer)**：
   - 解決 PDF 複製文字時常見的**非預期換行、斷句碎片、連字號 (`hyphen-\nated`)** 造成的翻譯亂碼問題。
   - 自動將句中斷行合併為完整段落，還原自然閱讀語感。

3. **免費雙翻譯引擎 (Free Translation Engines)**：
   - 預設整合 **Google Translate Free GTX 引擎** 與 **MyMemory Free API**。
   - **完全免費、無需註冊或填寫付費 API Key**。
   - 具備自動故障轉移 (Failover) 機制，確保翻譯絕不中斷。

4. **自動雙向語言偵測 (Auto EN <--> ZH)**：
   - 複製英文自動翻譯為繁體/簡體中文。
   - 複製中文自動翻譯為英文。

5. **英漢字典與音標學習 (Dictionary & Phonetics)**：
   - 當複製單個英文單字時，自動觸發英漢字典，顯示 **IPA 音標、詞性分類 (名詞/動詞/形容詞)、詳細釋義與例句**。
   - 支援語音朗讀 (Text-to-Speech)。

6. **跨平台常駐與懸浮窗模式 (Cross-Platform & Mini Floating Mode)**：
   - **主視窗模式**：提供雙欄對照、歷史記錄、字數統計與詳細設定。
   - **懸浮窗模式 (Mini Window)**：輕量化半透明懸浮視窗，邊看 PDF 邊閱讀翻譯，省空間不遮擋畫面。
   - **系統托盤常駐 (System Tray Icon)**：可一鍵暫停/啟用監聽或切換視窗。

---

## 📁 專案架構 (Project Architecture)

```
SnapPaper/
├── app.py                      # 桌面應用程式主入口 (PyQt6 System Tray & App)
├── build.py                    # PyInstaller 打包指令檔 (.exe / .app / binary)
├── requirements.txt            # Python 依賴清單
├── core/                       # 核心功能模組
│   ├── clipboard_listener.py   # 系統剪貼簿監聽器
│   ├── text_optimizer.py       # PDF 段落斷行優化與連字號修復演算法
│   ├── translator.py           # 多免費引擎調度與自動切換
│   ├── dictionary.py           # 開放英漢字典與音標 API
│   └── settings.py             # 設定檔持久化 (~/.config/snappaper/config.json)
├── ui/                         # 桌面 UI 介面模組
│   ├── main_window.py          # 主介面雙欄對照視窗
│   ├── float_window.py         # 輕量懸浮窗 (Floating Mini Window)
│   ├── dict_card.py            # 字典結果卡片元件
│   ├── settings_dialog.py      # 設定對話框
│   └── styles.py               # Modern Dark QSS 視覺主題
├── docs/                       # 專案文件資料夾
│   ├── user-guide.html         # 終端使用者手冊
│   └── developer-guide.html    # 開發者指南（核心流程／模組說明／設計決策）
└── web_app/                    # 網頁版應用程式 (HTML/CSS/JS)
    ├── index.html
    ├── style.css
    └── script.js
```

---

## 🚀 快速開始 (Quick Start)

### 1. 執行桌面原生應用程式 (Python 3 + PyQt6)

#### 安裝依賴庫
```bash
pip install -r requirements.txt
```

#### 啟動應用程式
```bash
python3 app.py
```

---

### 2. 執行網頁版應用程式 (Web Preview)

若希望在瀏覽器中直接測試使用：

```bash
# 使用 Python 內建 HTTP 伺服器啟動網頁版
python3 -m http.server 8080 --directory web_app
```
開啓瀏覽器造訪： `http://localhost:8080`

---

## 📦 打包為獨立執行檔 (Packaging for Win11 / macOS / Linux)

利用 PyInstaller 可以將程式打包成無須安裝 Python 環境的單一執行檔：

```bash
python3 build.py
```
打包完成後執行檔將儲存於 `dist/SnapPaper/` 目錄中。
- **Windows**: `SnapPaper.exe`
- **macOS**: `SnapPaper.app`
- **Linux**: `SnapPaper`

---

## 🍎 macOS 下載後無法開啟？(macOS Gatekeeper)

從 [Releases](https://github.com/dexterlu/SnapPaper/releases) 頁面用瀏覽器下載的 `SnapPaper-*-macos.zip`，macOS 會自動加上下載隔離標記 (`com.apple.quarantine`)。由於這個 app 目前只有 ad-hoc 簽章、沒有 Apple Developer ID 簽署與 notarization，Gatekeeper 會擋下並顯示「SnapPaper 已損毀，無法打開」（實際上檔案沒有損毀）。

解壓縮後，在終端機執行以下指令移除隔離標記即可正常開啟：

```bash
xattr -cr /path/to/SnapPaper.app
```

---

## 💡 實用小技巧 (Tips & Best Practices)

- **避免循環複製**：SnapPaper 內建剪貼簿保護，當您在 SnapPaper 內點擊「複製翻譯結果」時，不會再次觸發自我翻譯。
- **懸浮窗置頂**：可以在主介面右上方勾選「Pin Top / 視窗置頂」，讓 SnapPaper 永遠浮在 PDF 閱讀器 (如 Adobe Acrobat, Sumatrapdf, Edge) 上方。
- **快捷鍵**：在主視窗按下 `Ctrl + Enter` 可手動重新觸發翻譯。

---

## ❓ 常見問題 (FAQ)

### 為什麼沒有「選取文字即自動複製翻譯」的功能？

評估過，決定不做，原因：

- 要做到「選取任意 App 的文字就自動觸發」，技術上只有兩條路：(1) 讀取 Accessibility API 的選取範圍——但在 PDF 閱讀器、Word 這類自訂文字渲染引擎的 App 上很不可靠；(2) 全域監聽滑鼠拖曳、偵測到放開就自動模擬按下 `Ctrl+C`——這條路在 Excel 等以拖曳選取儲存格範圍為主的軟體上會誤觸發。
- 兩者都需要向作業系統要求 Accessibness/Input Monitoring 這類敏感權限，且此 App 目前僅 ad-hoc 簽章、未 notarize，權限授予可能無法在每次更新後穩定保留。
- 連 [有道詞典](https://cidian.youdao.com/mac/)、[CopyTranslator](https://github.com/ldsxp/CopyTranslator) 這類專門做此功能、持續維護多年的工具，在 PDF 場景下都不保證可靠（有道官方甚至建議 PDF 情境改用截圖 OCR 或手動複製）。

如果仍然想要類似體驗，可以搭配 [PopClip](https://www.popclip.app/)（macOS，付費）之類的通用選字工具——選取文字後點選 PopClip 的「複製」動作，SnapPaper 現有的剪貼簿監聽會自動接手翻譯。這也一樣受限於 Accessibility 機制，在 PDF/Word 上不保證完全好用。

---

## ⚠️ 免責聲明 (Disclaimer)

- 本專案為個人維護工具，不提供 SLA 或長期可用性保證。
- 內建的免費翻譯引擎（包含 Google Translate 非官方 GTX 端點，以及 MyMemory、Lingva、LibreTranslate 等社群公開節點）僅供個人學習與日常閱讀使用，可能受限於第三方服務條款、流量限制（HTTP 429）或節點離線而隨時失效。

---

## 📄 授權條款 (License)

本專案採用 [GNU General Public License v3.0 (GPLv3)](LICENSE) 授權。
