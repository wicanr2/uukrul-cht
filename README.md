# The Dark Heart of Uukrul 繁體中文化

《The Dark Heart of Uukrul》是 Digital Studios 製作、Brøderbund 發行的 DOS 地城角色扮演遊戲，
四人隊伍探索地下城市 Eriosthe，尋找消滅 Uukrul 的方法。本專案讓它以繁體中文遊玩，目的是文化資產保存。

原版在 [dosgolem](https://github.com/wicanr2/dosgolem) 上執行，中文覆繪在原版畫面上。
執行檔、資料檔、規則與存檔都不修改，查不到譯文時顯示英文。

**本專案不含原版遊戲，需要自備合法取得的原版檔案。**

## 現況

還不能以中文遊玩。

- dosgolem 可以執行原版的 EGA 模式，走到標題選單、迷宮探索與隊伍資料畫面。
- 已抽出 2,298 條英文，另有 9 筆訊息未解。物品、咒語、怪物名稱尚未抽出。
- 中文覆繪與譯文還沒開始。

待辦在 [docs/worklist.json](docs/worklist.json)，證據在 [docs/re/](docs/re/)。

## 開發

需要 Docker、本機的 dosgolem 儲存庫，以及放在專案根目錄的原版壓縮檔。

```bash
bash tools/probe.sh setup && bash tools/probe.sh build
bash tools/run.sh check
bash tools/tdd.sh verify all
```

`tools/run.sh check` 只檢查譯文，不需要原版檔案。

| 文件 | 內容 |
|---|---|
| [AGENTS.md](AGENTS.md) | 規範、已證實的事實、工作流程 |
| [.claude/skills/uukrul-cht/SKILL.md](.claude/skills/uukrul-cht/SKILL.md) | 翻譯、跑原版、覆繪的步驟 |
| [docs/re/001-runtime-evaluation.md](docs/re/001-runtime-evaluation.md) | 執行環境評估與文字輸出點 |
| [docs/re/002-text-format.md](docs/re/002-text-format.md) | 字典壓縮與訊息表格式 |

## 授權

採 RRSAL-1.0（復古重製 source-available 授權條款），全文見 [LICENSE](LICENSE)。
非商業使用、修改與散布免費，實況與影片可以分潤，請標示出處。商業用途請先洽談，歡迎來談。

授權不涵蓋原版遊戲。`text/en.tsv` 與譯文檔中的英文原文屬於原權利人，只供翻譯對照。
本專案與 Digital Studios、Brøderbund Software 沒有隸屬或合作關係。

方法參考 [Ultima-8-for-ZH](https://github.com/wicanr2/Ultima-8-for-ZH)。
