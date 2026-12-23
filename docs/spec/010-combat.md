# 010 戰鬥

狀態：CONFORMED（2026-12-23）。作者自審，待獨立驗收。位置：`apps/uukrul/catalog.go`、`live.go`、`tools/extract.py`、`tools/uukcheck.py`。

## 證據

以附贈的 `TORNADO`、`MALDOS` 兩份存檔開場即戰鬥取得。

| 執行期看到的 | 位置 |
|---|---|
| `^ lunges at the Hooded Spy, but misses` | 整段訊息，168、54，寬 134 |
| `the Figure In Gray attacks^, inflicting 3 hit points` | 同上 |
| `a Bat rips at^, but misses` | 同上 |
| `Hooded Spy`、`Bat` | 右下敵人清單，x=206，y 從 137 起、間隔 10。輪到攻擊的對象反白 |
| `Move `、`~Strike opponent` 等 | 右上選單，一般印字 |

整句由程式拼成，走訊息單元時 `^` 等符號還在。片段是 `UUKRUL.OVR` 單元 `2F40`、`5BD0`、`8240` 的字串。
動詞每四個打包成一條，每格 7 個字元：前 6 個是動詞，最後 1 個是音效碼（`attackHstrikeyscald Hswoop b`）。
`Movement`、`Fighting` 標籤是圖，不經過印字程序。

## 行為

1. 譯文檔的 `status` 增加 `part`：這一條只是句子的片段。譯文可以是空的（例如 `the `），不能單獨顯示。
2. 整段訊息查不到譯文時，試著把整句從頭到尾拆成片段、怪物名、物品名、數字與隊員符號。
   拆得完才用，依原文順序接起來，句尾補「。」。有任何一個字拆不掉就留英文。
   有好幾種拆法時取片段最少的，一樣少就取前面片段較長的。
3. 一般印字不做這種拆解。
4. 敵人清單那一欄可以查怪物名。隊員名仍然不翻。中文寬度不超過英文，反白才對得上。
5. 動詞片段在 `en.tsv` 的 key 是 `slice:UUKRUL.OVR:<位移>:<起點>`，去掉補空白與音效碼。

## 驗收

- 移動、攻擊選單是中文，敵人清單是中文，反白時也是。
- 攻擊結果是中文，傷害數字與原版相同。
- 反例：怪物沒有譯名、多一個不認得的字、一般印字，都留英文。
- 有沒有譯文，原版記憶體與畫面雜湊相同。
