# The Dark Heart of Uukrul 繁體中文化

《The Dark Heart of Uukrul》是 Digital Studios 製作、Brøderbund 發行的 DOS 地城角色扮演遊戲，
四人隊伍探索地下城市 Eriosthe，尋找消滅 Uukrul 的方法。本專案讓它以繁體中文遊玩，目的是文化資產保存。

原版在 [dosgolem](https://github.com/wicanr2/dosgolem) 上執行，中文覆繪在原版畫面上。
執行檔、資料檔、規則與存檔都不修改，查不到譯文時顯示英文。

**本專案不含原版遊戲，需要自備合法取得的原版檔案。**

## 現況

可以開視窗遊玩。標題、迷宮、聖所、個人資料、物品與相關提示是中文，劇情訊息譯了約 140 則，其他文字仍是英文。

- 從冷開機進迷宮、移動、存檔、離開、重開後接續，已用真正的鍵盤事件驗證。目前沒有聲音。
- 五個畫面與存檔檔案和 DOSBox 跑原版的結果逐點、逐位元組相同。
- 已抽出 2,868 條英文，已譯 891 條。另有 9 筆訊息未解，銘文還沒抽出。
- 中文畫面之間來回切換沒有殘字，原版記憶體與畫面不受影響。
- 門、樓梯、柵欄等地點的迷宮選單已翻譯，還沒走到現場驗證。
- 戰鬥、商店與其他顯示模式還沒驗證。

待辦在 [docs/worklist.json](docs/worklist.json)，證據在 [docs/re/](docs/re/)。

## 遊玩

```bash
bash tools/probe.sh setup && bash tools/run.sh font && bash tools/probe.sh build
bash tools/play.sh -party hobbit
```

`tools/run.sh font` 需要 GNU Unifont 17.0.05 官方套件裡的 `font/precompiled/unifont_t-17.0.05.hex`，放在 `workplace/font/`。
存檔在 `workplace/play/save/`，原版檔案不會被改寫。

| 按鍵 | 作用 |
|---|---|
| `W`、`A`、`D` | 前進、左轉、右轉 |
| `Q W E A S D Z X C` 或數字鍵盤 | 戰鬥移動 |
| 畫面上的黃色字母 | 選該項目 |
| `Esc` | 存檔與離開選單 |
| `F12`、`F11`、`F10` | 中文與原版切換、全螢幕、截圖 |

壓縮檔附的預設隊伍是玩到一半的進度，四人中三人已死，所以上面用 `-party hobbit`。

## 開發

需要 Docker、本機的 dosgolem 儲存庫，以及放在專案根目錄的原版壓縮檔。

```bash
bash tools/probe.sh setup && bash tools/probe.sh build
bash tools/run.sh check
bash tools/tdd.sh verify all
```

`tools/run.sh check` 沒有原版檔案也能跑，只是略過寬度檢查。

| 文件 | 內容 |
|---|---|
| [AGENTS.md](AGENTS.md) | 規範、已證實的事實、工作流程 |
| [.claude/skills/uukrul-cht/SKILL.md](.claude/skills/uukrul-cht/SKILL.md) | 翻譯、跑原版、覆繪的步驟 |
| [docs/re/001-runtime-evaluation.md](docs/re/001-runtime-evaluation.md) | 執行環境評估與文字輸出點 |
| [docs/re/002-text-format.md](docs/re/002-text-format.md) | 字典壓縮與訊息表格式 |
| [docs/re/003-save-and-keys.md](docs/re/003-save-and-keys.md) | 存檔欄位與讀鍵方式 |
| [docs/re/004-dosbox-parity.md](docs/re/004-dosbox-parity.md) | 與 DOSBox 對拍的結果與重跑方法 |

## 授權

採 RRSAL-1.0（復古重製 source-available 授權條款），全文見 [LICENSE](LICENSE)。
非商業使用、修改與散布免費，實況與影片可以分潤，請標示出處。商業用途請先洽談，歡迎來談。

授權不涵蓋原版遊戲。`text/en.tsv` 與譯文檔中的英文原文屬於原權利人，只供翻譯對照。
本專案與 Digital Studios、Brøderbund Software 沒有隸屬或合作關係。

方法參考 [Ultima-8-for-ZH](https://github.com/wicanr2/Ultima-8-for-ZH)。
