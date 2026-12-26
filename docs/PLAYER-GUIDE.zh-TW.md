# 玩家實機測試說明

這次要確認 Windows、Mac 與 Android 手機上能不能正常玩。既有 Wine、靜態檢查、Android 模擬器結果不能替代你這次的實機操作。請用專用測試帳號／可重建的測試進度，原有存檔先自行備份。

## 先準備

1. 自備合法原版遊戲及自己建置的對應平台包；目前查核的 README 說沒有可直接下載的安裝包。本工具沒有遊戲資料，也不會下載遊戲。
2. 記錄包名、版本、來源 commit、SHA-256、裝置型號、OS 版本與架構；不用填真名或裝置序號。同一收據只測一個包、一台裝置、一個 OS／IME 組合。
3. 確認是原生 Windows／macOS／Android。Wine、VM、模擬器請如實填寫，它們不能交代 `real-devices` 完成。
4. 不要用日常存檔做缺檔、更新、損壞快照測試；沒有隔離環境就填 `blocked`。

### 原版資料放哪裡

| 平台 | 原版資料 | 遊戲存檔 |
|---|---|---|
| Windows | `%AppData%\uukrul-cht\original`，放自己的完整原版資料夾內容 | `%AppData%\uukrul-cht\save` |
| macOS | `~/Library/Application Support/uukrul-cht/original`，避免改 `.app` 內容 | 同一目錄下的 `save/` |
| Android | 第一次打開時按「選擇 zip」，挑自己的原版 zip。App 會複製到私有目錄，不需要任何權限 | App 私有目錄，解除安裝會刪除 |

桌面 `original` 裡要有 `UUKRUL.EXE`（不分大小寫）及同一原版的其他檔案；只放 EXE 不足以遊玩。不要把資料寄出。

Android 若使用自己合法建置、只留自己本機的完整版，在收據選 `local_with_data`，只交收據，不交 APK。公開 APK 用「選擇 zip」匯入自己的原版；匯入不了時，`launch` 與受影響項目填 `blocked`，原因寫下畫面上的說明。不要使用 root、`pm clear` 或解除安裝來嘗試修復。

## 最簡單：離線表單

用瀏覽器開 `docs/real-devices/player-form.html`，選平台，依每張卡片操作後填結果，最後匯出 JSON。它不會連網，也不會執行遊戲或測量 FPS。表單沒有自動保存；手機切到遊戲前先匯出部分紀錄，紙筆也可以先記，再一次填入。若手機檔案檢視器不支援 HTML／下載，可在桌面瀏覽器代填，裝置資料仍填實際受測手機；不要把填表電腦當成受測裝置。

`not_run`＝還沒做；`pass`＝做完且符合預期；`fail`＝做了但與預期不同；`blocked`＝缺資料、被 OS 擋住、無安全測法；`not_applicable` 只供 Android 既有中文 IME 限制。不要為了表單全綠猜測結果。

證據填自己保管的編號，例如 `save-before-01`、`save-after-01`、`resume-01`。不用上傳截圖、存檔或快照。發現問題寫清操作、預期、實際與能否重現。備註不要放謎題答案或個資。

## 各平台怎麼操作

### Windows

解開整個公開版資料夾後，從檔案總管按兩下 `uukrul-cht.exe`，不要只搬出 EXE。首次有 SmartScreen／防毒提示就記下，無法放行填 `blocked`，不要關閉防毒。

繁體：預設程式。簡體：先正常離開，再開 `uukrul-zh-CN.bat`。切回繁體時再正常離開，重開預設程式。兩種語言共用進度；每次都核對隊伍及位置。F12 只切中文／英文原版。

也可以在視窗上方的工具列直接切換，不必重開。工具列選過的語言會記住，之後開預設程式就是那一種；要驗「預設程式是繁體」時，先在工具列選回繁體。
作弊選項請保持關閉，存檔與續玩的結果才能和其他人比對。

中文輸入請用原生 IME（例如你實際使用的微軟注音／拼音）填名稱與版本。依表單測送字 Enter、編輯、5 字上限及重開後中文名。Ubuntu ibus 曾測過不代表 Windows IME 已通過。

### macOS

從 Finder 開 `uukrul.app`，記首次安全提示及實際處理。可依該台 macOS 提供的個別 App 核准介面處理；找不到可行操作就填 `blocked`。不要全域停用 Gatekeeper，也不要批次清除 quarantine。

簡體使用 `uukrul-zh-CN.command`，執行前先完全退出 App；如果 command 不可執行或被擋，記錄失敗，不能用另開原生程式掩蓋啟動器缺陷。繁體再由 Finder 開 App。F12 可能要 Fn+F12。

分開記 Intel／Apple Silicon、OS 版本、是否 Rosetta。一台 Apple Silicon 測完不能代表 Intel 通過。中文 IME 用該台原生輸入法實測，記名稱與版本。

### Android

橫向使用，記手機型號、Android build、CPU ABI、解析度、density、畫面比例及手勢／三鍵導航。手機不用裝 Python，ADB 只是給有電腦的測試者補充資料。

繁簡由系統主要語言決定。先在遊戲存檔並正常離開，再改系統語言，重新開 App；先避免用舊快照混淆語言結果。確認繁→簡→繁都保留進度，完成後恢復自己的語言設定。
在 App 的「設定」裡選過語言之後，就不再跟著系統語言；要驗系統語言時，用還沒選過的安裝。

左邊九格方向盤；右邊確定、選單、鍵盤、中英切換及設定（語言與作弊）。按卡片測點字、折行、空白與已清字、短觸、長按放開、系統返回、內建英文鍵盤及瀏海／手勢列遮擋。看不到某種選項就 `blocked`，不要當通過。

手機目前沒有接系統中文輸入法。`ime_unsupported` 選不適用並保留 `spec016:no-system-ime`；英文鍵盤則仍要實測。

## 存檔與快照是兩件事

**遊戲存檔**：記下位置／面向→安全移動→Esc（手機選單）→S 儲存遊戲→等確認→用遊戲離開選項正常退出→重開核對。正常離開會移除 Android 快照，所以這一輪才是在驗遊戲存檔。

**Android 背景快照**：先保留一份手動存檔→再移動到不同位置，不再手動存檔→回手機首頁→到系統 App 設定強制停止→重新開啟，應回到剛才未存檔畫面。不要點清除儲存空間，也不要解除安裝。這只驗背景後程序死亡；不能宣稱已驗所有 OEM 回收或前景 20 秒週期快照。

週期快照、更新後舊快照、損壞快照是延伸項，沒有專用測試環境就不做。快照不能取代手動存檔。

## CLI 用法（維護者或有 Python 的玩家）

在交接包根目錄執行。Windows 把以下 `python3` 換成 `py -3`；也可用 `tools/real_devices/windows.ps1`。Mac 可用 `sh tools/real_devices/macos.command`；Android 主機可用 `sh tools/real_devices/android.sh`。包路徑有空白要加引號。

```bash
python3 tools/real_devices/acceptance.py init --platform windows --label "自己的包名與版本" --out workplace/real-devices/run-00.json
python3 tools/real_devices/acceptance.py preflight workplace/real-devices/run-00.json --package "/自己的路徑/package.zip" --out workplace/real-devices/run-01.json
python3 tools/real_devices/acceptance.py attest workplace/real-devices/run-01.json --kind physical --model "自己的裝置型號" --os-version "實際 OS build" --arch x86_64 --tester "測試者代稱" --ime "實際 IME 名稱與版本" --physical-attested --out workplace/real-devices/run-02.json
python3 tools/real_devices/acceptance.py cases --platform windows
```

`attest` 是你自己的實機聲明，不是工具偵測。請把範例字串改成真實資料；沒有親手確認就別加 `--physical-attested`。

以下示範「缺資料受阻」記錄，不是已執行結果。每一步用新的檔名，保留前一版：

```bash
python3 tools/real_devices/acceptance.py record workplace/real-devices/run-02.json --case launch --status blocked --observation "缺少自己的合法原版，尚未啟動" --out workplace/real-devices/run-03.json
python3 tools/real_devices/acceptance.py validate workplace/real-devices/run-03.json --package "/自己的路徑/package.zip"
python3 tools/real_devices/acceptance.py summary workplace/real-devices/run-03.json
```

Android 補充檢查：手機自願開 USB 偵錯並授權該電腦後，先用 `adb devices` 自己確認序號，再明確指定。工具不選第一台、不安裝、不碰存檔。

```bash
python3 tools/real_devices/acceptance.py init --platform android --label "自己的 APK 版本" --out workplace/real-devices/phone-00.json
python3 tools/real_devices/acceptance.py preflight workplace/real-devices/phone-00.json --package "/自己的路徑/package.apk" --serial "自己的ADB序號" --out workplace/real-devices/phone-01.json
```

序號不進收據。ADB 只查連線狀態、模擬器旗標、型號／OS／ABI 與已安裝版本；它沒有比對手機內 APK 和主機包檔雜湊，請在備註記錄安裝來源。手機沒有接 ADB 仍可交人工表單，維護者要將其當作人工回報。

CLI 結束碼 0 代表命令／結構驗證成功，不代表遊戲測試通過；2 代表輸入或工具錯誤。請讀 JSON 的 `result`。`human_report_complete` 只是最低人工回報填齊，不是專案驗收通過；Android 會另外標示既有限制。提交只交 JSON，先檢查備註有沒有個資。這套工具不會代你發 Issue 或傳訊息。
