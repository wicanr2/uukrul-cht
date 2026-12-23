# 008 名稱表、切片與組合句

狀態：CONFORMED（2026-12-23）。作者自審，待獨立驗收。位置：`tools/uuktext.py`、`tools/extract.py`、`apps/uukrul/catalog.go`。

## 證據

有些文字在執行時才組出來，`en.tsv` 裡沒有一模一樣的句子：

| 種類 | 執行期看到的 | 來源 |
|---|---|---|
| 物品 | `Leather gloves`、`everyday pieces of clothing` | `ITEMNAME.TBL` |
| 怪物 | 還沒在畫面上看到 | `MONSTERS.TBL` 位移 `550h` 起 |
| 切片 | `Priest (`、`Guard)    `、`   Healing` | 打包成一條的程式字串，取固定寬度 |
| 組合 | `Sanctuary URLASAR:`、`Select headgear,  ~Z none,  ~$ no change`、`ointment (used`up)` | 前後是程式字串，中間是名稱 |

`ITEMNAME.TBL`：`0` 至 `2FFh` 是 384 個 u16 指標，減 `B000h` 加 `300h` 是檔案位移。
第 i 件物品（0 至 127）的三個指標在 i、128+i、256+i，依序是未鑑定名、鑑定後名、描述。
每段文字的第一個字元 bit 7 為 1，到下一個 bit 7 為 1 的位元組為止。`01` 至 `09` 是小字：

`the `、`with `、`has `、`of `、`it `、`is `、`it is a`、`there `、`are `

`7F` 是該件的未鑑定名加一個空白。展開後去掉結尾空白。
小字表在主遊戲資料段，由記憶體讀到。展開結果與畫面核對過 `standard robes`、`everyday pieces of clothing`、
`it has a red tinge to it`、`the robes are made of heavy fabric`。

`MONSTERS.TBL` 的名稱寫法相同，`00` 與 `$` 是空位。

## 行為

1. `en.tsv` 增加四種 key：
   - `item:<編號>:<base|name|desc>`，鑑定前後同名時不重複列。
   - `monster:<編號>`。
   - `slice:<檔名>:<字串位移>:<起點>`。
   - `join:<名稱>`，可變的部分寫成 `*`。前後的固定文字必須真的存在於程式字串，否則抽取時報錯。
2. 查譯文的順序：全文相同；物品名；`join`。好幾條 `join` 都符合時，用固定文字最長的那一條。
   物品名首字可以是大寫，而且只在整段訊息與個人資料的裝備欄（x=196）查。別處同名的文字可能是玩家輸入的。
3. `join` 的 `*` 內容再查一次譯文，查不到就保留英文（例如聖所名稱）。
4. 與目前任何一位隊員同名的文字不翻，不論印在哪裡。隊員紀錄每筆 `60h` bytes，開頭是名字的 Pascal 字串，
   主遊戲在 `DS:33A2`，`UUKRUL.EXE` 在 `DS:2A42`。最上方的隊員名欄（x=38，y=6、16、26、36）一律不查。
5. 玩家逐字輸入後，遊戲會在同一位置把整串重印一次，首字可能改成大寫。這一次不翻。

## 驗收

- 改名為 `Piety`、`lance` 時，改名畫面照印英文。
- 物品清單、描述、裝備欄、`Frodo now has the …` 是中文。
