# 驗收工具的驗證範圍

2026-12-24，整合基準 `ae6e234e4eeed5f402b839a79db6f723a1c5ab55`。規格 017 為 DRAFT，待獨立驗收。

| 檢查 | 結果 | 證據涵蓋範圍 |
|---|---|---|
| Python unittest | 34 項通過 | 收據完整性、平台限制、檔案不可覆蓋、包識別、合成 ADB 回應與 JSON schema |
| Node 表單邏輯 | 12 項通過 | 合成 DOM 下的填報檢查、序列化與 CLI 讀取 |
| 突變反例 | 3／3 被攔下 | 移除案例完整性檢查、允許 Android IME 假 pass、忽略自動 blocked，各有實際 AssertionError |
| shell／JS 語法 | 通過 | Mac／Android 入口及瀏覽器測試檔 |
| 瀏覽器 UI | 未完成 | 本次環境沒有可啟動的 Chromium；未宣稱實際渲染或下載 UI 通過 |
| 原生 Windows／Mac／Android 遊戲 | 未執行 | 沒有目標裝置與遊戲輸入 |
| 原有 Docker／TDD／打包回歸 | 未執行 | 本環境沒有 Docker、dosgolem 研究副本或原版資料 |

以上是獨立驗收工具的 guard checks，不是原專案的 `workplace/tdd.jsonl` 收據。工具結果不得用來關閉 `real-devices`，也不得將規格 017 標成 CONFORMED。

完整 log 與工具來源 SHA-256 由 `tests/real_devices/run_checks.py` 產生在 `workplace/real-devices/validation/`，不進版控。突變 log 的 FAILED 是預期證據，不代表正式來源測試失敗。範本維持全數 `not_run`。

整合前檢視 main 可達的 14 個提交、425 個不同 blob 的路徑，讀取其中 410 個文字 blob 掃描常見私鑰／憑證模式；未發現命中或原版二進位檔案路徑。15 個既有圖片 blob 僅查路徑，未重新辨識圖片內容。新增檔案只有工具、文件、合成測試與空白範本，沒有原版資料、存檔、快照、圖片或安裝包。這是有限模式掃描，不是所有秘密或個資都不存在的保證。
