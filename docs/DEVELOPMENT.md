# 安裝與開發指南

這份文件給要從原始碼啟動 SnapPaper、自行打包執行檔，或修改程式的開發者使用。
核心資料流與模組設計細節另見 [開發者指南](developer-guide.html)；CI 自動化發布流程見 [Release Automation Playbook](release-automation-playbook.md)。

---

## 從原始碼啟動（桌面版）

需求：Python 3（建議 3.10+）與 PyQt6。

```bash
# 安裝依賴
pip install -r requirements.txt

# 啟動應用程式
python3 app.py
```

設定檔儲存在 `~/.config/snappaper/config.json`。

---

## 網頁版預覽（Web Preview）

`web_app/` 為純靜態前端（HTML / CSS / JS），用來預覽 UI 概念，未串接 Python 後端：

```bash
python3 -m http.server 8080 --directory web_app
```

瀏覽器開啟 `http://localhost:8080`。

---

## 打包為獨立執行檔

使用 PyInstaller 打包為不需 Python 環境的執行檔：

```bash
python3 build.py
```

打包產物輸出在 `dist/SnapPaper/`：
- **Windows**：`SnapPaper.exe`
- **macOS**：`SnapPaper.app`
- **Linux**：`SnapPaper`

`build.py` 每次執行會產生帶本機絕對路徑的 `SnapPaper.spec`（已列入 `.gitignore`），調整打包參數請直接改 `build.py`。

### macOS Gatekeeper 說明

目前打包出來的 `.app` 只有 ad-hoc 簽章，沒有 Apple Developer ID 簽章與 notarization。透過瀏覽器下載的 zip 會被 macOS 加上 `com.apple.quarantine` 標記，首次開啟會顯示「SnapPaper 已損毀，無法打開」。移除隔離標記即可啟動：

```bash
xattr -cr /path/to/SnapPaper.app
```

---

## 專案架構

```text
SnapPaper/
├── app.py                      # 桌面應用程式入口（PyQt6 System Tray & App）
├── build.py                    # PyInstaller 打包腳本（.exe / .app / binary）
├── requirements.txt            # Python 依賴清單
├── core/                       # 核心邏輯
│   ├── clipboard_listener.py   # 系統剪貼簿監聽（文字與圖片）
│   ├── text_optimizer.py       # PDF 段落斷行與連字號修復
│   ├── translator.py           # 5 組免費翻譯引擎調度與故障轉移
│   ├── image_recognizer.py     # 本機 EasyOCR 繁簡中英文辨識
│   ├── dictionary.py           # 英漢字典與音標查詢
│   ├── http.py                 # 共用 HTTP 請求與憑證處理
│   ├── settings.py             # 設定檔讀寫（~/.config/snappaper/config.json）
│   └── version.py              # 版本號定義
├── ui/                         # PyQt6 介面模組
│   ├── main_window.py          # 主視窗（雙欄對照、歷史、字典分頁）
│   ├── float_window.py         # 半透明置頂懸浮窗
│   ├── dict_card.py            # 字典結果卡片
│   ├── settings_dialog.py      # 設定對話框
│   ├── about_dialog.py         # 關於對話框
│   ├── icons.py                # 多解析度圖示載入
│   └── styles.py               # 淺色／深色／跟隨系統 QSS 主題
├── web_app/                    # 靜態網頁版預覽（HTML/CSS/JS）
└── docs/                       # 使用手冊、開發者指南與發布文件
```

---

## 快捷鍵與操作細節

- **避免循環複製**：在 SnapPaper 內點擊「複製翻譯結果」時，會透過 `ClipboardListener.copy_internal_text()` 暫時忽略下一次剪貼簿事件，不觸發自我翻譯。
- **手動重新翻譯**：主視窗按下 `Ctrl + Enter`（macOS 為 `Cmd + Enter`）。
- **OCR 首次下載**：開啟「複製圖片時自動辨識文字」後，首次辨識會自動下載 EasyOCR 模型權重（約 300 MB）。
