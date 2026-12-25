# 裝到自己的 iPhone 或 iPad

需要 iOS 15 以上。這個 App 不在 App Store，`.ipa` 也沒有簽章，要用你自己的 Apple ID 簽了才能裝。免費的 Apple ID 就可以。

## 免費 Apple ID 的限制

依 Apple 的[會員比較](https://developer.apple.com/support/compare-memberships/)：

- 簽章 7 天到期。到期後 App 打不開，重新簽一次就好，存檔還在。
- 一台裝置最多同時裝 3 個這樣的 App。

不要為了重簽先刪掉 App。刪掉 App，存檔會一起刪掉。

## 安裝工具

| 電腦 | 工具 | 重簽 |
|---|---|---|
| Linux、Windows、macOS | [SideStore](https://docs.sidestore.io/)，第一次用電腦上的 iloader 裝到手機 | 之後在手機上自己重簽，不必接電腦 |
| Windows、macOS | [Sideloadly](https://sideloadly.io/) | 電腦上的背景程式自動重簽 |

這兩個都是別人做的工具，與本專案無關，會要你輸入 Apple ID。介意的話，另外申請一個專用的。

步驟大致相同，細節看各自的說明：

1. 把 `.ipa` 交給工具，登入 Apple ID，裝到手機。
2. iOS 16 以上要到「設定 › 隱私權與安全性」打開「開發者模式」，手機會重開。
3. 第一次開之前，到「設定 › 一般 › VPN 與裝置管理」信任自己的 Apple ID。

## 放入原版

完整版（檔名有 `-with-data`）已經含原版，只供自己使用，不要散布。公開版要自己放，兩種方法選一種：

- 開 App 之後按「選擇 zip」，挑原版的 zip 檔。
- 用「檔案」App，到「我的 iPhone › Uukrul」，把含有 `UUKRUL.EXE` 的整個目錄放進去。

## 玩

橫著拿。直接點畫面上的字就會選，左邊是方向盤，右邊是確定、選單、鍵盤、中英切換與設定。隊員只能取英文名。

存檔在「檔案」App 的「我的 iPhone › Uukrul › save」，可以自己複製出來備份。
離開 App 時會記住當下的畫面，下次接著玩；那不是存檔，要保留進度還是要在遊戲裡存。

## 還沒確認的事

沒有在實機上測過，手機跑不跑得順也還不知道。
在 iPhone 17 與 iPad 的模擬器（iOS 26.5）上，選 zip、開機、觸控、設定與續玩都正常。那裡用的是自己寫的小程式，不是原版遊戲。

遇到問題時，請記下機型、iOS 版本與當時的畫面。
