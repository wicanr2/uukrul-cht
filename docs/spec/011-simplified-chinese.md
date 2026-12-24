# 011 簡體中文

狀態：CONFORMED（2026-12-23）。作者自審，待獨立驗收。
位置：`tools/simplify.py`、`tools/run.sh`、`tools/play.sh`、`apps/uukrul/play/play.go`、`apps/uukrul/message.go`。

## 行為

1. 繁體譯文是唯一來源。簡體由工具產生，放 `workplace/text-zh-CN/*.zh-CN.tsv`，不進版控，不手改。
2. 轉換依序使用三張表，都取最長相符：
   `text/zh-CN.tsv`（本專案的用詞與例外）、`third_party/opencc/TSPhrases.txt`、`TSCharacters.txt`（取第一個對應字）。
   三張表都沒有的字照原樣保留。
3. 只轉譯文欄。`key`、`source`、`status`、控制碼與英文不變。
4. 引號改用 “ ” 與 ‘ ’。執行端替賢者的話加的引號也跟著換。
5. 產物要通過與繁體相同的檢查：控制碼、寬度、行數、同句兩種譯文。
6. 在工具列或手機的設定裡切換繁簡（規格 019）。`-lang zh-CN` 指定一開始用簡體，其他語言代碼報錯。
   原版的執行過程、記憶體與存檔和語言無關，切換語言不影響進度。

## 驗收

- `看著`、`著名`、`乾燥`、`瞭解`、`後面`、`儲存遊戲` 轉換正確。
- 商店、訊息、戰鬥的畫面是簡體，原版狀態與繁體相同。
