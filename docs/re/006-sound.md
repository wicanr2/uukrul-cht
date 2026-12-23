# 006 聲音

結論：原版沒有聲音。等級：強推論。

| 證據 | 內容 |
|---|---|
| 程式 | `UUKRUL.EXE`、`UUKRUL.LIB`、`UUKRUL.OVR`、`PLANE.LIB`、`TWO.LIB`、`FOUR.LIB` 都沒有直接位址或經 `DX` 存取喇叭閘門 `61h` 的指令 |
| 計時器 | 只有 `mov al,36h / out 43h`，設定的是通道 0（時鐘），沒有設定通道 2（喇叭） |
| 執行 | `TORNADO` 從標題走到戰鬥的 1,300 格，dosgolem 合成的樣本沒有任何起伏 |
| 手冊 | `DHU.TXT` 沒有提到音效、音樂或開關 |

`uukrul-play` 的 `-audio` 預設關閉。開啟又沒有音訊裝置時，程式會結束。
