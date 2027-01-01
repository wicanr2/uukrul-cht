# 《The Dark Heart of Uukrul》DOS 版繁體中文化：專案規範

## 1. 定位與邊界

以 dosgolem 執行原版，在執行期攔截文字輸出，於覆繪層畫上中文。這個專案不做 remake，也不改 EXE。

- 原版 EXE、overlay、資料檔、存檔、規則、比較、檔名保持原樣，原版記憶體與畫面緩衝不寫入。
  唯一的例外是玩家自己打開的作弊選項（使用者要求，2026-12-24，`docs/spec/020`）。全部關著時一個位元組都不寫。
- 英文原文是穩定比對鍵。譯文只影響顯示，不得進入比較、查找、存檔、檔名。
- 找不到譯文、原文不符、缺字、譯文檔損壞時，一律顯示英文。
- 送進遊戲的一律是英文，例如隊伍名、咒語名與 Sanctuary 的五字母英文名（`DHU.TXT` 第 185 至 189 行）。
  隊員的中文、日文或韓文名由前端換成羅馬字代號再送，原來的字只存在存檔目錄的對照檔（`docs/spec/012`、`024`，使用者要求，2026-12-23）。
  謎題譯文要保留可解性，解法依賴英文拼字時同時顯示英文。不替玩家作答。
- 原版壓縮檔、解出的檔案與 `DHU.TXT` 手冊屬使用者本機輸入，不進 Git、Issue、發行包。
  README 的說明用截圖放 `docs/images/`（使用者決定，2026-12-23）。
- 抽出的英文原文放 `text/en.tsv`，供譯者對照（使用者決定，2026-12-22）。只收玩家可見文字，不收手冊。

## 2. 參考來源與取用範圍

| 來源 | 取用 | 不取用 |
|---|---|---|
| [Ultima-8-for-ZH](https://github.com/wicanr2/Ultima-8-for-ZH) 的 ADR-001、ADR-002、`localization/README.md` | 以「位置＋英文原文」識別、只在顯示時替換、一律退回英文、句型佔位、譯名權威檔、分階段報告 | ScummVM 引擎修改。本作沒有可用的引擎原始碼 |
| `~/cht/AGENTS_DOSGOLEM_CHT.md` | 三層架構、證據閘門、驗收方法、打包 | 其中的遊戲位址與座標 |
| `~/cht/golden_box/拯救地球/` | `apps/buckrogers`、`xlate` 的實際用法 | 其遊戲專屬程式碼 |
| `~/my_skill/skills/retro-remake-tdd-workflow/SKILL.md` | 先紅後綠、角色分工、收據 | EOB、MM45 專用命令 |

Ultima VIII 專案用 PO。本專案依 `~/my_skill/rules/66-localization-tsv-source-of-truth.md` 用 UTF-8 TSV。

## 3. 執行環境的選擇

採用 dosgolem，DOSBox-X 只作交叉比對。評估與證據見 `docs/re/001-runtime-evaluation.md`。

- dosgolem 的改動只在 `workplace/dosgolem`（本機副本，分支 `uukrul`）進行，一個主題一個提交，
  再用 `tools/probe.sh export` 匯出到 `patches/dosgolem/`。
  通用能力放通用層，遊戲專屬位址與攔截點只放 `apps/uukrul/`。
- 走訪、錄影與驗收可以改存檔副本，把隊伍放到指定的地方或打開劇情旗標（使用者同意，2026-12-23）。
  研究工具可以改執行中的記憶體，產品程式只有作弊選項可以，而且要經過 `session.Config.Edits`。
- 不改 `~/cht/dosgolem` 主工作樹，不 push。要併回上游先問使用者。
- dosgolem 沒涵蓋的 DOS 行為，依 `~/cht/DOSBox-X-MCP-Debugger/dosbox-src/` 補進去。

## 4. 已證實的事實

原始壓縮檔內 `drkhrtuu/`，80 個檔。

| 項目 | 內容 |
|---|---|
| `UUKRUL.EXE` | MZ，43,584 bytes，SHA-256 `b90a2b71…14a6de` |
| `UUKRUL.OVR` | 137,056 bytes，SHA-256 `d85db288…32e307`。開頭不是 `TPOV`。檔頭是 u32 單元起點表，共 16 筆 |
| 啟動參數 | `-p` 略過標題選單；`-v/-m/-e/-c/-t/-h` 指定 VGA、MCGA、EGA、CGA、Tandy、Hercules；最後可接隊伍名 |
| 顯示模式 | `-e` 為 0Dh，`-v` 為 13h，`-c` 為 04h，皆 320×200。不指定時在 VGA 機器上自己選 VGA，前端照用，見 `docs/spec/021` |
| 按鍵 | `int 16h`，讀完一個就清空緩衝區。`cmd/probe` 要用 `-bios-keys`，`-press` 走 IRQ1，送不到。前端要開 `BlockingBIOSKeys`，否則會漏鍵 |
| 字串常數 | EXE 與 OVR 的 code 段內，長度位元組加內容（Pascal 字串） |
| 訊息表 | `MSG.TBL`、`CGMSG.TBL`、`ENDMSG.TBL` 以 `DICTION.TBL` 壓縮，格式見 `docs/re/002-text-format.md` |
| 印字入口 | `1F96:006A`，收 Pascal 字串遠指標，游標在 `DS:8807`、`DS:8809`。`UUKRUL.EXE` 另有一份，位移相同、資料位址不同，辨識方法見 `docs/spec/002`。`~` 使下一個字元用強調色，`$` 是 Enter 圖示，`%` 是英鎊符號 |
| 畫成圖的字 | 隊員狀態、`Movement`、`Fighting`、`Auto`、`FOOD` 不經過印字入口，以圖形雜湊辨識，見 `docs/spec/014`。標題畫面、片頭、羅盤與 `SEARCH` 見 `docs/spec/018`。牆上地圖與圖畫裡的字見 `docs/spec/023` |
| 隊伍狀態 | 生命、點數、狀態、食物、金錢的位址，與原版改它們的程序，見 `docs/re/007` |
| 聲音 | 原版沒有聲音（強推論），見 `docs/re/006` |
| 模組載入 | 主遊戲以 `INT 21h AX=4B03h` 載入 `PLANE.LIB`。它沒有 MZ 檔頭，開頭是 `E9` 跳躍表 |
| 訊息單元 | 印整段訊息都經過同一支程序，展開字典、代入隊員名與代名詞後才斷行，見 `docs/spec/007` |

`~` 在直接印的字串裡是強調記號，在訊息裡是第 4 位隊員的名字。其他符號見 `docs/re/002`。

## 5. 工作流程

每條文字路徑走同一個狀態機，不跳關：

```text
原版證據 → DRAFT 規格 → 獨立審查 → READY → 紅燈 → 綠燈 → 同狀態驗證 → CONFORMED
```

一輪只做一個玩家看得到的行為：

1. 從 `docs/worklist.json` 挑一項。順序是玩家無法繼續的、一般缺口、外觀。
2. 寫出可重播的輸入、可觀察的結果、反例。期望值來自獨立來源，不拿待測程式的輸出回填。
3. `bash tools/tdd.sh red <case> <work-id>`。只有斷言失敗才算紅燈。略過、零測試、語法錯誤、缺檔都不算。
4. 做最小修正，`bash tools/tdd.sh green <case>`。紅綠之間測試檔有變動，紅燈就失效，要重跑。
   只動到同檔其他案例時，可附理由轉綠，理由會留在收據。
   為既有行為補測試時用 `guard`。突變要真的跑過、看到失敗，再把那次的結果寫進說明。
   流程測試要包含快速連按，不能只用間隔很長的按鍵。
5. `bash tools/tdd.sh verify all` 重跑全部已綠案例。看它自己的結束碼，不要接 `| tail`。跑的時候不要改譯文與程式。
   同套件新增測試檔、舊案例斷言沒變時，在後面附上理由，會一次重跑並記錄。
6. 更新 worklist 與規格。教訓寫成規則，經過追加到 `WORKLOG.md`。

收據在 `workplace/tdd.jsonl`，只追加不改寫，並記下測試檔與程式的雜湊。程式改過之後 `status` 會標示過期。同一處失敗兩次就停止調整，先查輸入、環境與假設。

作者不核准自己的變更。審查分兩個角度：規格與原版證據，以及依賴方向、可重現性、素材權利。
沒有審查者時標「待獨立驗收」。

結論標示等級：已證實、強推論、假說、未知。只有同狀態收據涵蓋的路徑才能稱為「已中文化」。

## 6. 譯文

- 簡體由 `tools/run.sh simplify` 從繁體產生，不手改。用詞差異寫在 `text/zh-CN.tsv`（`docs/spec/011`）。
- 日文與韓文（使用者要求，2026-12-28）是另外兩份正式譯文，放 `text/ja/`、`text/ko/`，從英文翻，不從中文轉。
  `key`、`source` 與 `skip` 的列要和繁體相同。繁體增刪列時，兩份都要跟著改，用 `tools/run.sh check ja`、`check ko` 檢查。
  語序記號、助詞與口氣見 `docs/spec/024` 與 `docs/translation-ja-ko.md`。譯文沒有母語人士校對，對外文字要寫明。
- 正式來源是 `text/*.zh-TW.tsv`，欄位 `key`、`source`、`translation`、`status`、`note`。
  `source` 要與 `text/en.tsv` 逐字相同，包含頭尾空白。`en.tsv` 由工具產生，不手改。
- key：資料表用 `msg:<檔名>:<索引>`，程式常數用 `code:<檔名>:<檔案位移十六進位>`。
- `text/authority.tsv` 是唯一譯名表。人名、地名、神祇、咒語、物品先入表再翻譯。
- 控制碼與佔位符號的種類和數量要與原文一致。
- 中文不需要的片段（例如複數的 `s`）標 `blank`，不是給玩家看的字串標 `skip`，兩者譯文都留空（`docs/spec/006`）。
  拼句子用的片段標 `part`，譯文可以是空的；要移到句首的以 `←` 開頭（`docs/spec/010`）。
- 藏字謎題（每個字的第幾個字母）與填字提示要中英並列，`note` 寫明原因。
- 字型用 GNU Unifont 17.0.05 的 `unifont_t`，以 `tools/run.sh font` 產生，收錄全部漢字，不因缺字改譯。
  日文的漢字字形取自同版的 `unifont_jp`，另做一份字型。hex 檔與產物放 `workplace/font/`，不進版控。發行時附 Unifont 的授權檔。

## 7. 執行環境規則

- 解壓、分析、建置、測試、執行遊戲一律在 Docker：`--rm --network none`，帶 UID/GID、記憶體、CPU、pids 與 log 上限，加外層 timeout。
  原版唯讀掛載。容器名稱用 `uukrul-` 前綴。
- 要改 `workplace/dosgolem` 並在背景跑測試時，先匯出一份快照再跑，執行中不要更動該份來源。
- 單次探測控制在一分鐘內。先存檢查點（`-save-state`），後續實驗從檢查點展開。
- 互不相依的探測與測試並行跑，先看 `uptime`。這台機器與其他專案共用，同時最多三個單核容器。
- 禁止 docker prune、rmi，禁止動別人的容器。
- `workplace/` 是唯一的研究輸出區，不進版控。

## 8. 目錄

| 路徑 | 內容 |
|---|---|
| `.claude/skills/uukrul-cht/` | 本專案中文化 skill |
| `tools/` | 抽取、檢查、跑原版、開視窗、TDD 包裝 |
| `tools/title_art.py`、`tools/art.sh` | 重畫標題的中文字，圖檔在 dosgolem 副本的 `apps/uukrul/art/` |
| `patches/dosgolem/` | dosgolem 修補與基準 commit |
| `text/` | 英文原文、譯文、譯名表、圖形標籤、簡體用詞、可用中文輸入的詞。`ja/`、`ko/` 是日文與韓文 |
| `third_party/opencc/` | 繁轉簡字表（Apache-2.0） |
| `android/` | Android 外殼（Java 與 manifest） |
| `ios/`、`.github/workflows/ios.yml` | iPhone 外殼（Objective-C）與模擬器測試；發行用的執行檔在 GitHub 的 macOS runner 上編，原版檔案不進那裡。平常先用 `tools/ios_local.sh` 在本機試編（`docs/spec/022`） |
| `tools/package/`、`tools/promo/` | 打包、推廣影片 |
| `third_party/unifont/` | 打包版附的字型授權 |
| `docs/spec/`、`docs/re/` | 規格、證據 |
| `docs/worklist.json` | 唯一工作清單 |
| `workplace/` | 原版檔、dosgolem 副本、探針輸出、收據 |

## 9. 版控與授權

- 授權 RRSAL-1.0，全文在 `LICENSE`（使用者決定，2026-12-22）。程式檔開頭標 `SPDX-License-Identifier: LicenseRef-RRSAL-1.0`。
- git 作者信箱用 `wicanr2@gmail.com`，只設 repo-local。
- repo 在 2026-12-24 轉為公開，推送就等於公開發表。先前「可直接推送」的同意是針對私有 repo，不沿用，推送前先問使用者。
  推送前全部測試要通過，並掃過整個 Git 歷史，不能有原版檔案、金鑰與個資。
- 公開這個 repo 是使用者決定（2026-12-23），`text/en.tsv` 與譯文檔裡的英文原文一併公開，依據是 `LICENSE` 第 2 條 (c)。
- 含原版的完整版只留本機 `dist-all/`，不進 Git，不上傳。公開版 1.0.0（2026-12-26）、1.1.0（2026-12-29）與 1.1.1（2027-01-01）經使用者同意發布，之後的版本另外問。
- 推廣影片不進 Git。1.0.0 的影片已於 2026-12-27 經使用者同意，上傳到 Release v1.0.0 當附件；
  1.1.0 的影片（四種語言、有聲音）於 2026-12-30 經使用者同意，上傳到 Release v1.1.0；
  加上實際遊玩與中文女聲旁白的影片於 2027-01-01 經使用者同意，附在 Release v1.1.1。換片或上傳到別處另外問。
- 原版遊戲沒有聲音。影片的配樂經使用者同意用 CC0 的曲子，出處寫在片尾、發行說明與 `tools/promo/make.sh`。換曲子要先確認授權，曲子不進 Git。
- 影片的中文旁白（使用者要求，2026-12-31）用女聲（使用者要求，2027-01-01），在本機用 Qwen3-TTS 的內建聲音 Vivian 合成，不模仿真人，片尾註明由 AI 產生。稿子不劇透，音檔與模型不進 Git。
- 建立 Release、其他 repo 或 Issue、推送到別的 repo，仍要使用者明確要求。
