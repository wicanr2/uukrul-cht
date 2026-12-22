# 工作紀錄

## 2026-12-22 建立專案

- 評估執行環境，採用 dosgolem。證據在 `docs/re/001-runtime-evaluation.md`。
- dosgolem 原版停在載入 `PLANE.LIB`。補上裸映像 overlay 後進到探索畫面。
- 解出字典壓縮、訊息表與程式內字串，抽出 2,298 條英文，9 筆指標未解。
- 建立 `AGENTS.md`、`CLAUDE.md`、skill `uukrul-cht`、TDD 收據工具與工作清單。

使用者決定：

- 建立 git repo，授權 RRSAL-1.0。
- 英文原文入庫。譯文檔的 `source_sha256` 欄改成 `source`，英文目錄移到 `text/en.tsv`。
  手冊 `DHU.TXT` 不在範圍內。

勘誤：

| 原本的判斷 | 訂正 | 依據 |
|---|---|---|
| `$` 代表 Esc | 畫成 Enter 圖示 | 隊伍資料畫面的 `~$ to exit` |
| 雙字母表從 `0x180` 的第一組對應碼 1 | 碼 `b` 對應 `0x180 + 2b` | 原版第一則訊息 |
| 跳脫字元可以依序取代還原 | 原文若有反斜線接 `x7f` 會解錯，改用一次掃描 | `test_escapes_keep_literal_backslash` |
| 訊息首位元組只有 1、2、3 | 低 2 位元是情境，高 6 位元是標題長度 | 索引 21 的 `the market place` |

收據說明：

- `raw-overlay` 的紅燈是暫時移走修補、在原始程式上重現的。首次紅燈在收據工具建立之前。
- `test_messages` 改過介面，紅燈以回傳空值的空殼取得。
- `Expand`、`PascalStrings`、`Records`、`Tables` 有附理由的轉綠，原因是測試夾具訂正。
- 本輪沒有獨立審查者，各項標「待獨立驗收」。
