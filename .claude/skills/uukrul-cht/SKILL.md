---
name: uukrul-cht
description: 《The Dark Heart of Uukrul》（1989 DOS）繁體中文化的操作技能。抽取與解碼英文、翻譯 text/*.zh-TW.tsv、用 dosgolem 跑原版、在印字入口攔截並覆繪中文、以先紅後綠推進工作清單。使用者說「繼續中文化」「翻譯 Uukrul」「抽文字」「這句在哪裡印的」「畫面沒變中文」「跑原版看看」時使用。
---

# Uukrul 繁體中文化

規則、邊界與已證實的事實在專案根的 `AGENTS.md`，先讀。本檔只寫怎麼做。

## 選路

| 要做的事 | 段落 |
|---|---|
| 接續工作、不知道做哪一項 | 一輪工作 |
| 翻譯、改譯名 | 翻譯 |
| 看原版行為、找某句在哪印 | 跑原版 |
| 讓中文出現在畫面上 | 覆繪 |

## 一輪工作

1. 讀 `docs/worklist.json`，跑 `bash tools/tdd.sh status`。有未轉綠的紅燈先處理。
   已裝 `~/my_skill` 時，可用 `bash ~/my_skill/skills/retro-remake-tdd-workflow/scripts/brief.sh next --json` 排序，它只讀檔。
2. 選一個玩家看得到的行為。寫下輸入、可觀察結果、反例、停止條件。
3. 會改變行為的未知還在，就先補 `docs/re/` 的證據與 `docs/spec/` 的規格，標 READY 才寫程式。
4. 先紅後綠：

```bash
bash tools/tdd.sh red    py:test_uuktext.Expand text-decoder
bash tools/tdd.sh green  py:test_uuktext.Expand
bash tools/tdd.sh verify all                        # 全部已綠案例重跑一次
bash tools/tdd.sh red    go:./internal/dos:TestLoadOverlayAcceptsRawImage raw-overlay
```

   - 新函式先放回傳空值的空殼，讓測試因斷言失敗。例外、匯入錯誤、略過都會被判無效。
   - 期望值自己從位元組手推，不從程式輸出複製。手推錯了就訂正測試，重跑 red。
   - 只動到同檔其他案例時，`green <case> "理由"` 會把理由寫進收據。
5. 更新 `docs/worklist.json`，把經過寫進 `WORKLOG.md`。

## 翻譯

```bash
bash tools/run.sh check     # 欄數、重複、孤兒 key、原文、控制碼、寬度、行數、同句兩種譯文
bash tools/run.sh simplify  # 由繁體產生簡體並做同樣的檢查
bash tools/run.sh extract   # 抽取程式改過才要重跑，重跑後看 text/en.tsv 的差異
```

1. 譯名先進 `text/authority.tsv`。來源順序是手冊 `DHU.TXT`、訊息表、音譯。
2. 依畫面分檔，例如 `text/combat.zh-TW.tsv`。`key` 與 `source` 照 `text/en.tsv`，頭尾空白也要保留。
3. `status`：`skip` 不是給玩家看的，`blank` 中文不顯示，`part` 是拼句子的片段（譯文可以是空的）。
4. 改完跑 `check`、`simplify`，再到現場看。
5. 日文與韓文在 `text/ja/`、`text/ko/`，規則見 `docs/translation-ja-ko.md`。改了繁體的 `source`、`skip` 或增刪列，兩份都要跟著改。

到現場看：`apps/uukrul/play/places_test.go` 的 `place` 可以把隊伍放到任何一格，地點與存檔格式在 `docs/re/005`。
走進去之後看 `trace` 列出的「英」列，就是還沒有中文的字。

文字裡的符號：

| 符號 | 意思 | 處理 |
|---|---|---|
| `~` | 下一個字元用強調色，通常是要按的鍵 | 保留英文鍵再接中文：`~Cast` 譯成 `~C 施法` |
| `$` | 畫成 Enter 圖示 | 原樣保留 |
| `%` | 畫成英鎊符號 | 原樣保留，後面直接接數字，譯文用空白把它推到右邊 |
| `^` `{` `|` `}` `\x7f`，以及訊息裡的 `~` | 隊員的名字 | 一個都不能漏，順序可調。前後不必自己加空白 |
| `[` `\\` `]` | 他、他、他的（依性別） | 可以省略 |
| `/` | 換行 | 中文自己決定要不要換行 |
| `` ` `` | 不斷行的空白 | 中文用不到 |

一行可能分好幾段印，例如 `Food: `、數字、` unit`、`s`。先用 `trace` 看分段再譯，數字前後的字距由各段自己決定。
原文常以空白開頭、小寫起句，因為前面會接上別的片段。譯文不要帶英文的字間空白。
銘文、謎題、咒語名與需要輸入的英文名，解法依賴拼字，譯文旁保留英文。

## 跑原版

```bash
bash tools/probe.sh setup && bash tools/probe.sh build     # 只需一次
bash tools/probe.sh run hobbit -exe /orig/UUKRUL.EXE -args " -p -e hobbit" \
    -steps 24000000 -bios-keys "     " -bios-key-every 3000000 -save-state "23900000:/out/st"
bash tools/probe.sh run hobbit -load-state /out/st -steps 24400000 -bios-keys "e" \
    -dump-screen-png /out/exam.png
```

第一段停在探索畫面並存檢查點，約 9 秒。第二段按 `e` 看隊伍資料，不到一秒。

- 步數是絕對值，要大於檢查點的步數。
- 按鍵用 `-bios-keys`。`-press` 走 IRQ1，這個遊戲收不到。
- 報告裡的「視訊模式 03h」是遊戲改寫 BIOS 資料區的結果，實際顯示看下一行的「顯示模式」。
- 現成隊伍：`hobbit`、`tornado`、`warrior`、`zorros`、`maldos`，不給名稱就是 `GAME`。

看某個畫面印了哪些字、哪些還沒有譯文，用 `trace`。它從冷開機照腳本玩，60 格是 1 秒：

```bash
bash tools/probe.sh trace look -party hobbit -frames 760 -shots 755:options \
    -script "60:Space,150:Space,270:Space,560:p,690:Escape"
```

輸出在 `workplace/probe/look/trace.txt`，每行是畫格、中或英、x 範圍與 y、原文。
同一個名稱會沿用 `save/` 裡的存檔，要從頭來就換名稱。

`trace` 另有 `-callers`（列出呼叫鏈）與 `-dump-on <文字>`（印到該文字時存 `mem.bin`），再用 `tools/disasm.sh <名稱> <段> <起> <迄>` 反組譯。

改過譯文或比對方式之後，用 `survey` 走過各關的事件格。它把隊伍放到每一格旁邊走進去，還有英文訊息時結束碼是 1：

```bash
bash tools/probe.sh survey -levels 1,3           # 只走兩關
bash tools/probe.sh survey -only 11:9:9          # 只走一格：關卡:x:y
bash tools/probe.sh survey -tree 25 -only 0:12:4 # 把每個選擇都試過，印出英文與畫面上的中文
```

輸出在 `workplace/survey/part-*.txt`。沒有 `-tree` 時只走到事件的第一層。`-tree` 的數字是每個事件最多試幾次，
從等鍵的程序讀出這時收哪些鍵，逐一分支，回到探索或進入戰鬥就停。校對譯文看這一份，選項和回應接不接得上一眼就看得出來。
逐段印的字也會列出（`印英`），整段訊息的檢查看不到它們。

要特定條件才出現的場合，用 `cases` 照劇本走，再用 `coverage` 看還差哪些：

```bash
bash tools/probe.sh cases sage    # 種類見 tools/cases.py，紀錄留在 workplace/survey/cases-sage-*.txt
bash tools/probe.sh coverage      # 沒在現場出現過的訊息，以及依座標列出的英文
```

`coverage` 最後依座標列出留在畫面上的英文。整欄都是英文的位置多半是漏接的欄位，先看這一段。

找某句在哪裡印：`-regs-at "1F96:039D,1F96:0445,1F96:03FB" -regs-from <步數>`。
堆疊上有字串遠指標與返回位址。字串指標的位移加上所在單元的檔案起點，就是 `code:` key。
單元起點表在 `UUKRUL.OVR` 檔頭。段值先以當次執行確認。

## 覆繪

標題選單已接通，程式在 `workplace/dosgolem/apps/uukrul/`，規格是 `docs/spec/002`、`003`。
加譯文就會顯示，不必改程式，前提是原文在執行時是完整的一句，而且譯文放得進原文的框。

1. 沒顯示中文時，先看 `Live.Prints` 有沒有那一筆、文字是否與 `en.tsv` 逐字相同，再看 `Live.Skipped`。
2. 每個新畫面都要驗收離開後沒有殘字。補底的空白段壓在純空白上時不會自己失效，由 `Live.Frame` 跟著譯文收掉。
3. 驗收用同一檢查點、同一按鍵跑兩次，一次開覆繪、一次關。原版記憶體與畫面雜湊要相同，
   差異只能落在預期的格子。離開畫面再回來，確認沒有殘字。

要親手試，跑 `bash tools/play.sh -party hobbit`。
改到前端或按鍵時，另跑 `bash tools/keytest.sh`；改到 dosgolem 時，照 `docs/re/004-dosbox-parity.md` 重新對拍。
改完在 `workplace/dosgolem` 提交，再跑 `bash tools/probe.sh export`，因為 `workplace/` 不進版控。
要看圖時，測試設 `UUKRUL_SHOT_DIR` 會存出 640×400 的 RGBA。
