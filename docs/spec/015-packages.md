# 015 打包版

狀態：CONFORMED（2026-12-24）。作者自審，待獨立驗收。位置：`apps/uukrul/play/home.go`、`tools/package.sh`。

## 目的

解開就能玩，不必打參數，也不必有 Docker。

## 行為

1. 沒有給 `-original` 時，程式自己找檔案。資源在執行檔旁邊；macOS 的 `.app` 在 `Contents/Resources`。

   | 名稱 | 內容 |
   |---|---|
   | `text/`、`text-zh-CN/` | 繁體、簡體譯文 |
   | `font/uukrul-zh-TW.golemfnt` | 字型 |
   | `original/` | 原版檔案，只有完整版才有 |

2. 沒有 `original/` 時，依序找玩家資料目錄裡的 `original/`，以及 AppImage 檔案旁邊的 `original/`。
   目錄裡要有 `UUKRUL.EXE`，檔名不分大小寫。都找不到就開視窗說明該放在哪裡，不留下空白視窗。用附的簡體捷徑開也一樣，說明是簡體。
3. 玩家資料目錄：Windows 是 `%AppData%\uukrul-cht`，macOS 是 `~/Library/Application Support/uukrul-cht`，
   Linux 是 `$XDG_DATA_HOME/uukrul-cht`，沒有設定時用 `~/.local/share/uukrul-cht`。
   存檔在裡面的 `save/`，截圖在 `screenshots/`，介面上選的語言與作弊在 `settings.json`（規格 019）。程式所在的目錄一律當成唯讀。
4. 沒有給 `-party` 時接續上次玩的隊伍：存檔目錄裡和原版附的內容不同、最近寫過的 `.IMG`。
   還沒存過就用 `HOBBIT`。壓縮檔附的 `GAME` 是玩到一半的進度，四人中三人已死，不當預設。
5. 完整版內含原版，檔名帶 `-with-data`，只留本機 `dist-all/`，不進 Git，不上傳。
   公開版不含原版，打包後逐檔比對雜湊與檔名，命中就刪掉產物並失敗。
6. 每個包都附授權全文、第三方授權與讀我。手機版只附授權，放在 APK 的 `assets/licenses/` 與 App 的 `licenses/`，App 裡面沒有地方可以看。

## 驗收

- 找檔與隊伍的規則以單元測試驗證，三種系統各一組。
- Linux：從 AppImage 冷開機到標題畫面，存檔寫到 `XDG_DATA_HOME`。
- Windows：在 Wine 解開 zip，不給參數開機，畫面是中文，存檔寫到 `%AppData%`。
- macOS：靜態檢查雙架構、簽章、最低版本與連結的程式庫。沒有實機。
- Android：見規格 016。

用 `tools/package/test.sh` 冷開機。公開版先不放原版，確認兩種語言都看得到說明，再放入原版走同一條路。Windows 只在 Wine 9 上測過，沒有實機。

## 實機驗收補充（待執行）

實機測試工具、人工步驟與 JSON 收據見 [017](017-real-devices.md)。017 仍為 DRAFT；自動檢查不取代實機操作，既有 Wine／靜態／模擬器結果維持原標示。
