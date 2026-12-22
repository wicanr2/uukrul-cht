# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

@AGENTS.md

中文化的操作步驟在 skill `uukrul-cht`（`.claude/skills/uukrul-cht/SKILL.md`）。

## 指令

```bash
bash tools/probe.sh setup                    # 解壓原版、建立 dosgolem 副本並套修補
bash tools/probe.sh build                    # 建 workplace/bin/probe
bash tools/probe.sh run <名稱> <參數…>       # 跑原版，輸出在 workplace/probe/<名稱>/
bash tools/run.sh extract                    # 從原版抽英文到 text/en.tsv
bash tools/run.sh check                      # 檢查譯文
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
text/*.zh-TW.tsv ← tools/uukcheck.py 檢查
  │ 執行時以「英文原文＋呼叫位置」查表
  ▼
dosgolem 執行原版 → 1F96:006A 印字入口 → xlate.Layer 覆繪中文（尚未實作）
```

- 抽取端與執行端靠同一組 key 對上：執行期的字串遠指標加單元起點，等於 `code:` key 的檔案位移。
  訊息表的文字在執行期已展開，所以用英文原文比對。
- dosgolem 是獨立的 Go 專案。本專案只保存修補檔 `patches/dosgolem/` 與基準 commit（`BASE`），
  工作副本在 `workplace/dosgolem`。
