# 001 顯示模式不受 BIOS 資料區改寫影響

狀態：CONFORMED（2026-12-22）。作者自審，待獨立驗收。位置：dosgolem 通用層 `internal/machine`。

## 問題

主遊戲在 `0110:459A` 把 `0040:0049` 由 0Dh 寫成 03h，之後沒有呼叫 `int 10h`，畫面仍是 0Dh（已證實，`docs/re/001`）。
`Machine.VideoMode()` 讀該 byte，截圖、色盤與畫面尺寸因此都當成文字模式。
真機上寫這個 byte 不會改變顯示卡狀態。

## 行為

1. 新增 `Machine.DisplayMode()`，回最近一次 `SetVideoMode` 設定的模式。從未設定過時回 `VideoMode()`。
2. 決定畫面內容的地方改用 `DisplayMode()`：平面判定、畫面尺寸、色盤、CGA 判定、13h 的回掃相位。
3. 維持讀 BDA 的地方：`int 10h AH=0Fh`、BIOS 文字輸出、滑鼠座標倍率。
4. 快照與狀態檔保存顯示模式。舊狀態檔沒有這個欄位，還原後照舊讀 BDA。

## 驗收

- 設 0Dh、畫一點、把 BDA 寫成 03h：`Planar()` 仍回 320×200 與該點，`AH=0Fh` 回 03h。
- 反例：之後用 `SetVideoMode(03h)`，`Planar()` 回空。
- 快照與狀態檔還原後結果相同。
- 不用 `-poke` 就能截出探索畫面，與先前用 `-poke` 截的逐位元組相同。
- dosgolem 既有測試全過。
