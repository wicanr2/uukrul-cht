# 三平台實機驗收工具

依 [玩家說明](../../docs/PLAYER-GUIDE.zh-TW.md) 實際操作後，使用 CLI 或 [離線表單](../../docs/real-devices/player-form.html) 記錄結果。規格見 [017](../../docs/spec/017-real-devices.md)。`real-devices` 保留 P1／open。

CLI 需要 Python 3.10+，只用標準函式庫。Windows 可用 `py -3` 或 `windows.ps1`，Mac 可用 `sh macos.command`，Android 由電腦使用 `sh android.sh`；手機不必裝 Python，也不需要 root。shell／PowerShell 包裝程式使用同一套參數。

從 repo 根目錄執行：

```bash
python3 tools/real_devices/acceptance.py init --platform windows --out workplace/real-devices/run-00.json
python3 tools/real_devices/acceptance.py cases --platform windows
python3 tools/real_devices/acceptance.py preflight workplace/real-devices/run-00.json --package "/自己的路徑/package.zip" --out workplace/real-devices/run-01.json
python3 tools/real_devices/acceptance.py validate workplace/real-devices/run-01.json
```

`attest` 記錄測試者對裝置的聲明；`record` 填入人工觀察；`summary` 列各份收據結果。完整範例在玩家說明。各次輸出使用新檔名，避免蓋掉前次紀錄。

自動檢查只讀取指定包 SHA-256、桌面 OS 或明確選定的 ADB 裝置資料，不會啟動、安裝、更新、清資料、注入觸控或上傳。ADB 不取回已安裝 APK 比 hash，請自行核對安裝來源。

`examples/` 三份範本全部未執行。玩家收據及測試輸出只放 `workplace/real-devices/`，不要提交。表單無自動儲存，切換到遊戲之前先匯出部分結果。表單產生的 JSON 最後仍要用 CLI 驗證。

`validate` 結束碼 0 表示結構／語意檢查成功，並不代表遊戲通過。`human_report_complete` 也只是最低人工回報填齊，仍須維護者核對證據；沒有實機聲明、包識別或必要觀察就不能得到這個結果。

## 開發與重跑

案例唯一來源是 `cases.json`；修改後執行以下指令重產 schema 與 HTML：

```bash
python3 tools/real_devices/build_assets.py
python3 tests/real_devices/run_checks.py
```

工具測試環境需要 Python `jsonschema`（版本列於 `requirements-test.txt`）及 Node.js；CLI 使用者不需要這些測試依賴。專案既有測試依 AGENTS.md 的 Docker 環境規則執行；實機人工步驟自然在目標裝置操作。

測試 runner 的 log、合成表單收據與來源 hash 放在 `workplace/real-devices/validation/`。突變測試只複製本工具與它的測試，不複製 repo 的遊戲輸入、存檔或整個研究目錄。

瀏覽器 UI 測試另需要 Playwright 及可啟動的 Chromium：

```bash
node tests/real_devices/test_form.cjs
```

可用 `CHROMIUM_PATH` 指定已安裝的執行檔。Node 的合成 DOM 測試不等於這項瀏覽器測試，更不等於 Android 實機驗收。已執行範圍與尚未執行項目見 [驗證紀錄](../../docs/real-devices/VALIDATION.md)。
