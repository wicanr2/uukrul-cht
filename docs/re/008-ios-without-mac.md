# 008 沒有 Mac 時怎麼編 iPhone 版

評估日期：2026-12-25。
結論：沿用 GitHub Actions 的 macOS runner 編執行檔，其餘步驟都在 Linux 上做。不建議在 Linux 上直接編。

## 哪一步需要 Mac

| 步驟 | 需要 Mac | 原因 |
|---|---|---|
| 編執行檔 | 是 | `tools/package/ios.sh` 用到 `xcrun`、`xcodebuild` 與 iOS SDK，只隨 Xcode 提供 |
| 模擬器測試 | 是 | 模擬器是 Xcode 的一部分 |
| 放入譯文、字型、原版，做成 `.ipa` | 否 | `tools/package.sh … ios` 在 Docker 裡做 |
| 簽章、裝到手機 | 否 | SideStore 的 iloader 有 Linux 版 |

只改譯文時不必重編執行檔，重做 `.ipa` 就好。
程式有沒有變由 `source.txt` 判斷，它記錄 dosgolem、`ios/main.m`、`tools/package/ios.sh` 三者的雜湊。

## 三種做法

| 做法 | 費用 | 能不能測 | 主要問題 |
|---|---|---|---|
| GitHub Actions（現用） | 公開 repo 免費 | 模擬器 | 推送程式才能編，每輪要等 |
| 租雲端 Mac | 按時計費，未詢價 | 模擬器，可以互動除錯 | 要自己維護環境 |
| Linux 上用 iOS SDK 交叉編 | 免費 | 不能，只能裝到實機試 | 違反 Apple 的授權條款，工具要自己改 |

### GitHub Actions

- 公開 repo 用標準 runner 免費，不限量（[計費說明](https://docs.github.com/en/billing/concepts/product-billing/github-actions)）。
- repo 若改回私有，macOS 每分鐘 0.062 美元，GitHub Free 每月含 12 美元。
- 以 run 51746898790 計，推送後約 9 分鐘有執行檔，連兩種機型的測試共 22 分鐘，macOS 合計約 42 分鐘。私有時一輪約 2.6 美元。

### Linux 交叉編

技術上可能做得到，沒有實際編過：

- 已證實：本機映像 `kol-osxcross-go:1.26.7-sdk15.5-r3` 的 clang 與 ld64 可以產生 iOS 15 的 arm64 執行檔（C 小程式，配自己寫的假 `libSystem`）。
- 缺 iOS SDK。要用 Apple ID 下載 Xcode 再取出。映像裡的 macOS SDK 沒有 `OpenGLES`，不能代替。
- `ebitenmobile` 會呼叫 `xcrun` 與 `xcodebuild`，找不到就不編 iOS，要另寫替代品。
- [xtool](https://github.com/xtool-org/xtool) 可以在 Linux 上編 iOS App，但只收 SwiftPM 專案，SDK 同樣取自 Xcode。本專案是 Go 加 Objective-C，不能直接用。它的 `xtool install` 可以裝 `.ipa`。

授權不允許。[Xcode and Apple SDKs Agreement](https://www.apple.com/legal/sla/docs/xcode.pdf)（EA2002，2026-06-08）：

- 2.7：不得在非 Apple 品牌的電腦或裝置上安裝、使用或執行 Apple Software。
- 2.5：禁止把 Apple SDK 單獨拿出來用。
- 定義：Apple Software 包含 Apple SDKs，Apple SDKs 包含 macOS SDK。

所以本專案的 macOS 版用 osxcross 在 Linux 上編，也受同一條限制。

## 簽章與安裝

| 方式 | 需要 | 限制 |
|---|---|---|
| SideStore | 免費 Apple ID，第一次用 Linux 或 Windows 電腦裝 | 7 天到期，可在手機上重簽，一台最多 3 個 App |
| TestFlight | 付費的 Apple Developer Program | `.ipa` 要上傳給 Apple，含原版的完整版不能這樣用 |

依上述授權 2.4，要把 iOS App 給別人用，必須加入 Apple Developer Program。自己裝不受影響。
沒有 Mac 就不能用 Xcode 的除錯器接實機，遇到問題要靠畫面與手機上的當機紀錄。
