# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

@AGENTS.md

中文化的操作步驟在 skill `uukrul-cht`（`.claude/skills/uukrul-cht/SKILL.md`）。

## 指令

```bash
bash tools/probe.sh setup                    # 解壓原版、建立 dosgolem 副本並套修補
bash tools/probe.sh build                    # 建 workplace/bin/ 的 probe、uukrul-trace、uukrul-play
bash tools/probe.sh run <名稱> <參數…>       # 跑原版，輸出在 workplace/probe/<名稱>/
bash tools/probe.sh trace <名稱> <參數…>     # 照腳本玩，列出每次印字與是否已有譯文
bash tools/probe.sh survey [-levels 1,3]     # 走過各關的事件格，列出還是英文的訊息
bash tools/probe.sh survey -tree 25 -only 0:12:4   # 把一個事件的每個選擇都試過，印出英中對照
bash tools/probe.sh cases rooms|sage|use|guild  # 照劇本走要特定條件的場合，種類見 tools/cases.py
bash tools/probe.sh coverage                 # 哪些訊息沒在現場出現過、畫面上哪裡還有英文
bash tools/probe.sh survey -messages story   # 讓原版把訊息表逐則印一遍，另有 sage、quiz
bash tools/play.sh [-party hobbit]           # 開視窗玩，存檔在 workplace/play/save/
bash tools/play.sh smoke                     # 在虛擬顯示器驗視窗
bash tools/keytest.sh                        # 用真正的鍵盤事件玩一遍
bash tools/keytest.sh ime [輸入法]           # 用真正的 ibus 打隊員名，預設是新酷音，日文 mozc-jp，韓文 hangul
bash tools/package.sh 1.0.0 [--with-data]    # 打包四個平台，產物在 dist-all/，--with-data 是完整版，不上傳
bash tools/package/test.sh linux <包>        # 用做好的包冷開機
bash tools/ios_local.sh                      # 在本機試編 iPhone 版，只抓編譯與連結的錯，推送前先跑
bash tools/package.sh 1.0.0 ios              # iPhone 的 .ipa，執行檔要先從 CI 取回，見 docs/spec/022
bash tools/promo/record.sh && bash tools/promo/make.sh   # 錄片段、合成推廣影片；只錄一段一種語言寫成 record.sh menu:ja，只重做聲音寫成 make.sh 1.1.0 sound
bash tools/promo/voice.sh say|check [句號…]   # 合成旁白、用語音辨識核對；稿子在 tools/promo/narration.tsv
bash tools/dosbox_oracle.sh [v|e]            # DOSBox 跑原版，供 tools/compare.py 對拍
bash tools/shots.sh [名稱…]                  # 重拍 README 的遊戲畫面
bash tools/probe.sh export                   # dosgolem 副本的提交匯出成修補檔
bash tools/run.sh extract                    # 從原版抽英文到 text/en.tsv
bash tools/run.sh check [ja|ko]              # 檢查譯文，有原版字型時一併檢查寬度；不給語言是繁體
bash tools/run.sh lang split|try|merge ja    # 日文、韓文分批翻譯時用，見 tools/langs.py
UUKRUL_LANG=ja bash tools/probe.sh survey    # 走訪與 cases 換成日文或韓文
bash tools/run.sh simplify                   # 由繁體譯文產生並檢查簡體，改譯文後要重跑
bash tools/run.sh font                       # 產生兩份字型：日文一份，其他語言共用一份
bash tools/art.sh                            # 重畫標題畫面的字（四種語言，EGA 與 VGA），改「烏克魯」「黑暗之心」等時用
bash tools/tdd.sh red|green <case>           # 單一測試與收據
bash tools/tdd.sh verify all                 # 重跑全部已綠案例
bash tools/tdd.sh status
```

單一測試的 case 寫法：`py:test_messages.Tables.test_known_messages`，或 `go:./internal/dos:<測試函式>`。
沒有 lint 設定。全部指令都在 Docker 內執行，需要映像 `python:3.12-slim` 與 `dosgolem-go-ebiten:1.24-r1`。

## 架構

```text
原版檔案（唯讀）
  │ tools/uuktext.py 解字典壓縮與 Pascal 字串
  ▼
tools/extract.py → text/en.tsv（key、英文，由工具產生）
  │ 以逐字相同的 source 欄綁定
  ▼
text/*.zh-TW.tsv、text/ja/、text/ko/ ← tools/uukcheck.py 檢查
  │ 執行時以英文原文查表，整段訊息先還原成帶符號的原文
  ▼
dosgolem 執行原版 → apps/uukrul：watch.go 辨識印字程序 → live.go 查譯文、排版
  │                                                      → xlate.Layer 覆繪中文
  ▼
apps/uukrul/play：開機、存檔目錄、送鍵、合成 640×400 畫面
  ├ apps/uukrul/app     視窗與觸控的畫面，桌面與手機共用
  │   ├ cmd/uukrul-play     桌面程式；不給 -original 就自己找檔案（打包版）
  │   └ apps/uukrul/mobile  手機入口，外殼在 android/ 與 ios/
  └ cmd/uukrul-trace  無視窗，列出印字事件、逐格輸出
```

- 抽取端與執行端靠同一組 key 對上：執行期的字串遠指標加單元起點，等於 `code:` key 的檔案位移。
  訊息表的文字在執行期已展開，所以用英文原文比對。
- dosgolem 是獨立的 Go 專案。本專案只保存修補檔 `patches/dosgolem/` 與基準 commit（`BASE`），
  工作副本在 `workplace/dosgolem`。
