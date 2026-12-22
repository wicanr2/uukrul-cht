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

## 2026-12-22 標題選單中文化

- dosgolem 的顯示模式不再受 `0040:0049` 改寫影響（規格 001）。
- `apps/uukrul` 以位元組特徵辨識印字程序，標題選單四項顯示中文（規格 002、003）。
- `xlate` 增加逐格前景色。熱鍵與內文放在同一個 Stamp，避免壓在空白上的 Stamp 留下殘字。
- 字型用 GNU Unifont `unifont_t`，全形字拆成兩個 8×16 字模。
- dosgolem 副本改以提交管理，匯出成四個修補檔。

勘誤：

| 原本的判斷 | 訂正 | 依據 |
|---|---|---|
| 置中文字的框以 179 為中心 | 偏左約 2 點，因為原版把 `~` 算進字寬 | 截圖上量到的墨跡 |
| 補底段可以自己判斷底色 | 要用整個框的底色，1 點寬的一段可能全是筆劃 | `TestLineFillsBoxWithPaper` |

收據說明：

- `TestTitleMenuOverlay` 的紅燈以空殼 `live.go` 取得，因為先前缺字型會略過。
- `TestLayout` 的期望值隨補底方式改變，沒有另取紅燈。
- `TestPadsGoWithText`、`TestLineFillsBoxWithPaper` 是突變測試找到缺口後補上或改寫的。
- 規格與程式由同一位作者自審，待獨立驗收。

## 2026-12-22 可以操作的前端

- `apps/uukrul/play` 是不依賴視窗的核心，`cmd/uukrul-play` 開視窗，`cmd/uukrul-trace` 列出印字事件（規格 004）。
- 存檔有時沒有反應，追到 dosgolem 的 `int 16h AH=00` 不停住。加了可選的 `BlockingBIOSKeys`（規格 005）。
- 逐指令觀測先比對 IP 再建立狀態視圖，每道指令的成本少約三成。
- 前端依實際時間推進遊戲。沒有 GPU 時一張畫面約 100 毫秒，原本會拖慢遊戲。

勘誤：

| 原本的判斷 | 訂正 | 依據 |
|---|---|---|
| 存檔沒寫出是等待時間不夠 | 按鍵被清掉了 | 同一組操作只改按鍵間隔，結果不同 |
| 視窗慢是因為執行緒太多被節流 | 時間花在軟體繪圖送出畫面 | 剖析與 `cpu.stat`，節流次數是 0 |

收據說明：

- `TestPlaySaveQuitAndResume` 在實作之後才寫，用三個突變證明會失敗。
- 實體鍵盤、聲音、主機 GPU 沒有驗過。
