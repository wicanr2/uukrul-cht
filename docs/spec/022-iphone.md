# 022 iPhone 與 iPad

狀態：CONFORMED（2026-12-25），限模擬器與本機檢查。作者自審，待獨立驗收，實機未測。
位置：`apps/uukrul/play/phone.go`（位置、匯入、說明）、`apps/uukrul/mobile`（入口）、`ios/`（外殼）、`tools/package/ios.sh`、`.github/workflows/ios.yml`。

## 原則

遊戲核心、觸控版面、設定視窗都與 Android 相同（規格 016、019、020）。本規格只寫 iOS 不同的地方。

iOS 的 SDK 只隨 Xcode 提供，也只准在 Mac 上用。所以分兩段：

1. 執行檔在 GitHub 的 macOS runner 上編，並在 iPhone 模擬器上測。這一段不需要原版檔案，也不會接觸到它。
2. 譯文、字型、圖示與原版在本機放進 App，做成 `.ipa`。與其他平台用同一套打包與檢查。

取回執行檔並打包：

```bash
rm -rf workplace/package/ios-bin    # gh 不覆蓋舊檔
gh run download -n iphone-binary -D workplace/package/ios-bin    # 從 iPhone 這個工作流程的最近一次成功執行
bash tools/package.sh 1.0.0 --with-data ios
```

執行檔帶著來源的雜湊（`source.txt`），和目前的程式不同就不打包。
為什麼不在 Linux 上直接編，見 `docs/re/008-ios-without-mac.md`。

## 本機試編

使用者決定（2026-12-25）：平常先在本機用 osxcross 試編，發行用的執行檔由 GitHub 編。

```bash
bash tools/ios_local.sh    # 第一次約 5 分鐘，之後約 1 到 2 分鐘
```

它原封不動地跑 `tools/package/ios.sh device`，把 iOS SDK 換成 macOS SDK 附的 Mac Catalyst。兩者有同一套 UIKit。

| 抓得到 | 抓不到 |
|---|---|
| Go 的 iOS 部分編不過 | 只有 iOS SDK 才有的差異，例如 `OpenGLES`、`GLKit` 的宣告（本機是自己寫的） |
| Go 匯出的函式和外殼對不上 | 模擬器與實機上的行為 |
| `ios/main.m` 的錯誤與警告 | `ios/test/` 的測試程式 |
| 少連系統框架 | |

編的是 dosgolem 副本的最後一個提交。做出來的 `uukrul-catalyst` 不能裝到手機，打包時的檢查也不收。

在 GitHub 上編的時候，要上網的步驟都排在開模擬器之前：模擬器開機時整台機器都慢，連線會逾時。
Go 模組由 `tools/package/ios_modules.sh` 先抓齊並核對雜湊，之後用 `GOPROXY=off GOSUMDB=off` 編。換 Ebitengine 版本後若缺模組，會直接報錯。

`.ipa` 沒有簽章。使用者用自己的 Apple ID 簽了才能裝，做法見 `docs/IPHONE.zh-TW.md`。

## 位置

| 內容 | 位置 |
|---|---|
| 譯文、字型、原版（完整版） | App 裡面，唯讀，直接讀，不另外解開 |
| 玩家放進來的原版 | App 的 `Documents/original/` |
| 存檔、截圖 | `Documents/save/`、`Documents/screenshots/` |
| 設定、續玩的快照 | `Library/Application Support/` |

`Documents` 在「檔案」App 裡看得到，名稱是「我的 iPhone › Uukrul」。玩家可以自己備份存檔。

## 找原版

依序找，找到就停：

1. App 裡面的 `original/`。
2. `Documents/original/`。
3. `Documents` 底下含有 `UUKRUL.EXE` 的目錄，名稱不限，最多往下兩層。`save/` 是遊戲自己複製出來的，不算。
4. `Documents` 底下的 `.zip`，裡面有 `UUKRUL.EXE` 的那一個。把和它同一層的檔案解到 `Documents/original/`。

- 檔名不分大小寫。zip 本身留著不動。
- 解開前先比對 `UUKRUL.EXE` 的雜湊，不是支援的版本就不解，並說明原因。
- 解到一半中斷，不會留下看似完整的 `original/`。
- 只取檔名，不採用 zip 裡的路徑。單檔超過 8 MB 或超過 500 個檔案的不解。

## 找不到的時候

外殼蓋上一段說明與兩個按鈕，用系統的字型，語言跟著系統：

- 「選擇 zip」：開系統的檔案選擇器，選到的 zip 複製到 `Documents`，再找一次。
- 「再試一次」：玩家自己用「檔案」App 放好之後按。回到 App 時也會自動再找一次。

開機失敗的其他原因也顯示在同一個地方。

## 生命週期

1. 進背景時先存快照，再停止畫面。回到前景時接著跑。
2. 快照綁定 App 的版本戳。更新 App 之後不沿用，舊的刪掉。快照是成對的兩個檔，這一版的兩個都要留著。
3. 選「離開遊戲」會回到開頭，不結束 App。
4. 玩的時候螢幕不會自動變暗。

## 版面

橫向，左右都可以。遊戲放在安全區域裡面，避開瀏海、動態島與底部的橫條，外面留黑。
按鈕至少 48 pt。iPad 用同一個 App。最低 iOS 15。

隊員只能取英文名，與 Android 相同（規格 016 第 7 點）。

## 驗收

- 找原版的四種來源與反例（`save/`、沒有 `UUKRUL.EXE` 的 zip、版本不符、解到一半）以單元測試驗證。
- 本機試編通過，而且抓得到三種故意弄壞的版本：外殼呼叫不存在的方法、少連一個框架、Go 的函式改名。
- 模擬器，iPhone 與 iPad 各一次：第一次開啟沒有原版時看得到說明；在系統的選檔器裡選 zip、自己放入檔案，都開得起來；
  點按鈕、方向盤有反應；回主畫面、收掉程式之後續玩。再反覆收掉重開 12 次，有用過選檔器與沒用過的都要看得到畫面。
  公開的 runner 上不能有原版，所以用自己寫的小程式代替，只驗 iOS 這一層。遊戲內容由既有測試涵蓋。
- 完整版 `.ipa` 在本機檢查：架構、最低版本、沒有多餘的程式庫、原版檔案齊全。公開版檢查沒有混進原版。
- 沒有在實機上測之前，說明裡照實寫。

結果：[CI 第十一輪](https://github.com/wicanr2/uukrul-cht/actions/runs/51743519920) 在 iPhone 17 與 iPad (A16) 模擬器（iOS 26.5）上走完上面的路徑。
第七輪 iPad 有一次重開後全黑，之後沒有再出現，原因未確認，經過見 `WORKLOG.md`。
`.ipa` 完整版有 80 個原版檔案，公開版 0 個。原版遊戲還沒有在 iOS 上跑過，遊戲內容由桌面與 Android 的測試涵蓋。
