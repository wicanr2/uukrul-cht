# 017 三平台實機驗收

狀態：DRAFT，待獨立驗收。日期：2026-12-24。工作項目：`real-devices`，保留 P1／open。

## 範圍與來源

基準 commit `ae6e234e4eeed5f402b839a79db6f723a1c5ab55`。來源索引含每個 blob SHA，見 `docs/real-devices/sources.json`。017 是 015 打包、016 觸控、011 簡體與 012 輸入的驗收補充，不改原版、譯文、引擎、存檔格式或遊戲規則。

| 既有證據 | 能支持的結論 | 不能支持的結論 |
|---|---|---|
| `tools/package/test.sh windows` | Wine 9、Xvfb 的腳本開機／截圖，HOBBIT.IMG checksum 改變 | 真正 Windows 視窗、SmartScreen、原生 IME；checksum 改變也不單獨證明回到相同進度 |
| `tools/package/macos.sh` | 雙架構、最低 11.0、系統 library、arm64 簽章區段靜態檢查 | Finder 啟動、Developer ID、公證、Gatekeeper 放行、原生 IME |
| `tools/package/test_android.sh` | 固定模擬器版面、點選、存檔 hash、背景後程序終止與畫面比較 | 手機效能、不同 density／瀏海、原生系統 IME、一般非 root 手機資料存取 |

## 工具契約

1. Python 3.10+、標準函式庫；Windows PowerShell／macOS shell／Android ADB 主機入口共用 `acceptance.py`。ADB 可選；手機可完全使用離線 HTML。
2. `init` 所有人工項目一律 `not_run`，不先填通過或實機。
3. `preflight` 只讀：串流計算指定包的 SHA-256、檢查桌面 OS，或以明確 ADB serial 查詢裝置及已安裝 package 版本。外部命令單次 timeout 15 秒，無 shell 字串拼接。序號與原始 dumpsys 不留存。
4. 不自動啟動／安裝／更新遊戲，不注入按鍵，不要求 root，不清資料，不讀存檔或原版內容、不取全機 logcat、不擷取畫面、不連網上傳。沒有原版的公開 APK 不因此取得執行能力。
5. `attest` 只記使用者聲明，OS 相符或沒有 qemu 旗標不是物理裝置證明。VM／Wine／模擬器不得滿足實機門檻。
6. `record` 只寫玩家輸入。狀態為 pass／fail／blocked／not_applicable 必須帶觀察與含時區時間；not_run 不得有觀察。證據只存中性編號。
7. 各次 `--out` 必須是新檔；拒絕覆蓋舊檔。同一 run_id 的收據是順序保留的修訂，並非防竄改 audit log。JSON 可被手動修改，仍需獨立審查。
8. 新包、新 OS、新 IME 或新裝置另建 run。既有收據已有包 hash 時，preflight 不允許換包沿用通過紀錄。`validate --package` 可再次比對本機包。
9. `tools/real_devices/receipt.schema.json` 是 Draft 2020-12；CLI 再檢查重複 JSON key、案例完整與唯一、實機聲明、空白觀察、雜湊一致。不能只看 schema 驗證就結案。
10. 表單嵌入相同 cases.json，無外部依賴與網路請求。只有玩家改狀態才記錄時間；時間是填報時間，非自動量測事件時間。沒有自動儲存／回匯，長流程應保留部分下載。

## 人工案例

完整步驟、期望與適用平台以 `tools/real_devices/cases.json` 為準；表單由同一份產生。最低案例：

| 類別 | 驗收要點 |
|---|---|
| 啟動 | 無路徑參數從圖示啟動；缺資料要有可行說明；OS 啟動阻擋獨立記錄 |
| 語言 | 繁→簡→繁經正常退出／重開，共用進度；F12 中英覆繪另測 |
| 遊戲存檔 | 存前、移動後、正常退出再重開三個狀態，比對隊伍／位置／面向；桌面資料目錄寫入 |
| 中文輸入 | Windows／Mac 原生 IME，組字送字 Enter、編輯、5 字上限、名字重開保留；不得拿 Ubuntu ibus 代替 |
| Android 既有限制 | 中文 IME 只能填 `not_applicable` 並附固定理由 `spec016:no-system-ime`；不能標 pass |
| 觸控 | 中文／原版兩種顯示點選、隊員與折行、空白／已清字無效、九格方向／連發停止、英文鍵盤、返回、短觸、48 dp／安全區 |
| 快照 | 手動存檔後移動但不存→背景→強制停止→回到未存檔畫面；與遊戲存檔案例分開 |
| 手機效能 | 10 分鐘操作，記條件、卡頓與 crash；無量測不報 FPS／延遲。10 分鐘是本次建議取樣，非上游既有指標 |

延伸案例 `snapshot_periodic`、`snapshot_update`、`snapshot_corrupt` 不計最低回報完成，但未完成就不得宣稱規格 016 全部通過。只在專用可重建安裝操作，工具不提供破壞私有資料的自動命令。

`missing_data` 只列入公開版最低門檻。`local_with_data` 包內嵌原版，沒有安全移除方式時保留 blocked，不要求修改包檔；這份本機完整版回報不證明公開版的缺資料處理或匯入已驗證。

## 收據結果與審核

`automatic` 和 `manual` 分開。Schema 不存一個可自行改寫的 overall-pass，`verdict()` 每次由內容重新算：

| result | 定義 |
|---|---|
| `failed` | 任一已記人工或自動項目失敗，包括延伸案例失敗 |
| `incomplete` | 缺實機聲明、包識別、必要桌面 IME，或必要人工項目未執行 |
| `blocked` | 必要人工項目或已做自動檢查受阻（完整度條件先檢查） |
| `human_report_complete` | 最低人工回報填齊、該份收據具實機聲明；未經獨立核准 |
| `human_report_complete_with_limitations` | 同上，但保留 Android 中文 IME 不支援等明定限制 |

離線表單可以沒有 automatic，結果必須稱「人工回報」。automatic 全通過不能填補任何人工項目。summary 不合併不同包／不同裝置案例湊成通過，也不更動工作清單。

維護者最低矩陣：Windows x86_64 原生、macOS Apple Silicon 原生、macOS Intel 原生、Android arm64 實機分列。每列保留包 SHA／source commit／OS／IME／硬體。Mac universal 包只有一個架構測過時，另一列仍待測。Android 的 16:9、20:9、4:3 版面覆蓋另列；一台手機不能代表三種比例，模擬器版面結果不能取代手機效能。

最低矩陣收據審核後，維護者才能決定是否關閉 P1；公開版 Android 的「選擇 zip」只在模擬器上驗過，實機匯入若 blocked，不得宣稱三平台公開版實機驗收完成。完整版本機結果須與公開版分列。

## 反例與驗證邊界

工具測試涵蓋：漏項、重複項、非法 N/A、Android IME 假通過、無觀察卻 pass、not_run 假時間、未知欄位、私有路徑、缺 hash、換包沿用、無實機聲明、模擬器、ADB 未授權、明確 serial、無破壞性 ADB 命令、回報不能被自動檢查補齊。

這些是工具自身 guard tests，不是原專案 `tdd.sh` 紅綠收據，也不是原生 OS 測試。整合後依 repo 規範補獨立審查及原有 Docker／TDD 回歸；本次沒有 Docker 和遊戲輸入，未執行原專案驗證。
