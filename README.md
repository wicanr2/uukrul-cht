# The Dark Heart of Uukrul 繁體中文化

《The Dark Heart of Uukrul》是 Digital Studios 製作、Brøderbund 發行的 DOS 地城角色扮演遊戲，
四人隊伍探索地下城市 Eriosthe，尋找消滅 Uukrul 的方法。本專案讓它以繁體中文遊玩，目的是文化資產保存。

原版在 [dosgolem](https://github.com/wicanr2/dosgolem) 上執行，中文覆繪在原版畫面上。
執行檔、資料檔、規則與存檔都不修改，查不到譯文時顯示英文。

**本專案不含原版遊戲，需要自備合法取得的原版檔案。**

## 畫面

| ![標題選單](docs/images/title.png) | ![戰鬥：戰況、敵人清單、狀態](docs/images/combat.png) |
|:---:|:---:|
| 標題選單 | 戰鬥：戰況、敵人清單、狀態 |
| ![陵墓：大祭司與復活](docs/images/mausoleum.png) | ![賢者鑑定物品](docs/images/sage.png) |
| 陵墓：大祭司與復活 | 賢者鑑定物品 |
| ![商店購買清單](docs/images/shop.png) | ![建立隊伍的性格問答](docs/images/quiz.png) |
| 商店購買清單 | 建立隊伍的性格問答 |
| ![解讀後的牆上銘文，英文旁附中文](docs/images/inscription.png) | ![傳送站](docs/images/station.png) |
| 解讀後的牆上銘文，英文旁附中文 | 傳送站 |
| ![用輸入法取的中文隊員名](docs/images/chinese-name.png) | ![簡體中文](docs/images/shop-zh-CN.png) |
| 用輸入法取的中文隊員名 | 簡體中文 |

## 現況

可以開視窗遊玩。抽出的 3,071 條文字都已翻譯，或標明不必翻譯，譯文仍是初稿。

- 標題、建立隊伍、工具程式、迷宮、聖所、個人資料、物品、商店、鍛造場、賢者、公會與戰鬥，都在原版上走過，畫面是中文。
- 用工具把隊伍放到各關 1,333 種事件旁走進去，沒有反應就轉身看過四面牆，出現的訊息都是中文。其中 390 種始終沒有反應，要符合條件才會觸發。
- 會給選項的 34 處，五種選法各往下走了兩層，也都是中文。五尊雕像的謎語，答對與答錯都看過。
- 需要長期遊玩才走得到的後段劇情與結局，還沒有在現場看過。
- 要輸入英文的地方，譯文旁會保留英文，例如藏字謎題、密語與傳送站名。
- 從冷開機進迷宮、移動、存檔、離開、重開後接續，已用真正的鍵盤事件驗證。原版沒有聲音。
- 五個畫面與存檔檔案和 DOSBox 跑原版的結果逐點、逐位元組相同。
- 牆上的銘文英文留著，旁邊顯示中文。用咒語只解出一部分時，中文也只露出相當的部分，其餘是「？」。
- 隊員狀態、食物與戰鬥階段的標籤原本是圖，也蓋上中文。
- 有 9 筆訊息解不出內容，走訪時沒有遇到。
- 療養院付費治療、陵墓復活與火葬、公會挑選繼任者、魔法圈頒發戒指，都從頭走過一次。

待辦在 [docs/worklist.json](docs/worklist.json)，證據在 [docs/re/](docs/re/)。

## 遊玩

```bash
bash tools/probe.sh setup && bash tools/run.sh font && bash tools/probe.sh build
bash tools/play.sh -party hobbit
```

簡體中文先跑一次 `bash tools/run.sh simplify`，再用 `bash tools/play.sh -lang zh-CN -party hobbit`。
簡體由繁體譯文轉換產生，繁簡共用存檔。

隊員可以取中文名：在「建立隊伍」或「工具程式」的名字欄直接用輸入法打，最多 5 個漢字。Backspace 刪一個字，Esc 清空。
第一次要先備妥語系資料，之後 `play.sh` 會自己接上主機的 ibus：

```bash
docker build -t uukrul-ime:r1 -f tools/docker/ime.Dockerfile tools/docker && bash tools/play.sh locale
```

遊戲存檔裡存的是拼音代號，中文對照放在存檔目錄的 `uukrul-names.tsv`。
咒語、聖所、密語與謎語仍要輸入英文，只有 `text/input.tsv` 收錄的詞可以打中文。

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
