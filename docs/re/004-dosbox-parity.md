# 004 與 DOSBox 對拍

DOSBox 0.74-3-4+b1，`machine=svga_s3`、`cycles=fixed 4000`，未修改的原版，參數 `-v hobbit` 與 `-e hobbit` 各一次，結果相同。
dosgolem 用分支 `uukrul`，時脈 15%，關掉中文。兩邊送同樣的按鍵。

| 畫面 | 到達方式 | 不同點數（320×200） |
|---|---|---|
| 標題選單 | 按三次空白 | 0 |
| 迷宮起點 | `P` | 0 |
| 前進一格 | `W` | 0 |
| 遊戲選單 | `Esc` | 0 |
| 隊伍資料 | `S` 存檔後按 Enter、`E` | 0 |

存檔 `HOBBIT.IMG` 2,560 bytes 完全相同。

VGA 的顏色縮回 DAC 的 6 位元再比；EGA 量化成 16 色再比，所以色階的細微差異不在比對範圍內。
負對照：改一個點、改一個 byte，工具各報 1 處不同，離開碼 1。

重跑：

```bash
docker build -t uukrul-dosbox:r1 -f tools/docker/dosbox.Dockerfile tools/docker
bash tools/dosbox_oracle.sh v      # 或 e，輸出在 workplace/dosbox-<模式>/
bash tools/probe.sh trace oracle -party hobbit -frames 1580 \
    -script "60:Space,150:Space,270:Space,700:p,1000:w,1100:Escape,1200:s,1400:Enter,1480:e" \
    -shots "690:title,990:dungeon,1090:moved,1190:options,1570:party"
```

EGA 的 trace 要加 `-ega`。再用 `tools/compare.py <DOSBox 目錄> <trace 目錄> <trace 存檔> [e]` 比對，容器要有 ImageMagick。
trace 要用新的名稱，否則會沿用舊存檔。

沒有比的：戰鬥、商店、施法、時間相關的變化（食物會隨遊戲時間減少）、聲音。
