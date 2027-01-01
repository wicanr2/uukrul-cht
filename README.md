# The Dark Heart of Uukrul 繁體中文化

[日本語](README.ja.md)｜[한국어](README.ko.md)

《The Dark Heart of Uukrul》是 Digital Studios 製作、Brøderbund 發行的 DOS 地城角色扮演遊戲，標題畫面的版權年份是 1990。
本專案讓它以繁體中文、簡體中文、日文與韓文遊玩，目的是文化資產保存。

**本專案不含原版遊戲，需要自備合法取得的原版檔案。**

## 故事背景

山裡有一座城，叫埃里奧斯（Eriosthe）。它是先民在幾百年前建造的，藏在卡倫山脈（Kalurn）底下，橫跨整座山脈，曾是西方諸國最耀眼的城市。
後來先民逃走，城就荒廢了。

趕走先民的是他們自己人，名叫烏克魯（Uukrul）。人們以為他早就死了，他卻在廢城東端越來越強大，準備對西方諸國下手。
十八個月前，西方議會派出一支由瑪拉（Mara）帶領的高手隊伍，沒有人回來。只有她的日記，被一條地下河帶出了山。

議會由此看出烏克魯的弱點：他太自負。強大的敵人他會防備，一群新手他不會放在眼裡。
於是議會首領挑了四個剛入門的學員，一位戰士、一位聖騎士、一位祭司、一位法師，給他們四枚魂符和那本日記，從城西的祕密入口送進山裡。

玩家帶的就是這四個人。城西還有人做生意，有商店、鍛造場、療養院和訓練公會，死去的隊員也可以在陵墓復活。
越往東走，聖所越少，怪物越凶，機關與謎題也越難。隊伍要一路學會咒語與禱文，找到還活著的盟友，最後面對烏克魯。

以上依原版手冊第 4 至 6 頁改寫。後面的劇情留給玩家自己發現。

## 中文化簡介

我們手上沒有這款遊戲的原始碼。它的畫面只有 320×200，字型裡也沒有中文。所以我們不改執行檔，讓原版照常執行，在旁邊看著它印字：

1. 原版在 [dosgolem](https://github.com/wicanr2/dosgolem) 上執行。這是一套自製的 DOS 執行環境，可以在任何一道指令停下來看記憶體。
2. 原版每印一行英文，程式就讀出那一行，查出對應的中文，畫在 640×400 的畫面上。
3. 查不到譯文時，英文原樣留著。原版的執行檔、資料、規則與記憶體都不改，存檔也和原版相容。
   只有玩家自己打開的作弊選項會改遊戲裡的數值。

做了這些事：

- **解出文字**：遊戲訊息以自訂的字典壓縮。我們查清格式，抽出 3,094 條文字。
- **翻譯**：全部譯成繁體中文，人名、地名、咒語與物品依同一份譯名表。藏字謎題、密語等要靠英文拼字的地方，中英並列。
- **斷行與代入**：隊員名、他或她、物品與數字，由程式照中文語序重新組句，再依原版給的寬度斷行。
- **畫成圖的字**：標題畫面、羅盤、健康、食物、戰鬥階段在原版是圖片，靠圖形辨識後換成中文。
  標題的中文字由我們重畫，旗幟的底紋在執行時取自原版畫面。按 `F12` 隨時看原版。牆上的銘文保留英文，旁邊附中文。
- **VGA 畫面**：沿用原版在 VGA 機器上自己選的 256 色畫面。想看 16 色的 EGA 版，啟動時加 `-ega`。
- **輸入法**：隊員可以用輸入法取中文、日文或韓文名，新酷音、倉頡、拼音、Mozc 與 Hangul 都測過。
- **簡體中文**：由繁體譯文轉換產生，兩岸不同的用詞另有對照表。
- **日文與韓文**：從英文重新翻譯，標題圖、戰況語序、韓文助詞與日文漢字字形都各自處理。
  譯文由 AI 翻譯，再由沒參與翻譯的 AI 代理校對，沒有母語人士看過。歡迎指正。
- **工具列**：在畫面上直接切換四種語言與英文原版，不必重開。手機版在「設定」裡。
- **作弊選項**：不會受傷、食物全滿、德行與靈力用不完、加錢。預設關閉，不給謎題答案。
- **五個平台**：Windows、Linux、macOS、Android、iPhone 與 iPad 的打包腳本。手機版點畫面上的字就能選。
- **驗證**：讓原版把訊息逐則印過一遍，走訪每一關的事件，一路看到結局，並與 DOSBox 跑原版的畫面和存檔逐點比對。

## 畫面

| ![標題選單](docs/images/title.png) | ![迷宮：門前的選單與隊員狀態](docs/images/maze.png) |
|:---:|:---:|
| 標題選單 | 迷宮：門前的選單與隊員狀態 |
| ![戰鬥：戰況、敵人清單、狀態](docs/images/combat.png) | ![聖所：休息、儲物箱](docs/images/sanctuary.png) |
| 戰鬥：戰況、敵人清單、狀態 | 聖所：休息、儲物箱 |
| ![個人資料](docs/images/profile.png) | ![物品清單](docs/images/backpack.png) |
| 個人資料 | 物品清單 |
| ![商店購買清單](docs/images/shop.png) | ![賢者鑑定物品](docs/images/sage.png) |
| 商店購買清單 | 賢者鑑定物品 |
| ![陵墓：大祭司與復活](docs/images/mausoleum.png) | ![傳送站](docs/images/station.png) |
| 陵墓：大祭司與復活 | 傳送站 |
| ![解讀後的牆上銘文，英文旁附中文](docs/images/inscription.png) | ![牆上的路標，左下角附中文](docs/images/drawing.png) |
| 解讀後的牆上銘文，英文旁附中文 | 牆上的路標，左下角附中文 |
| ![建立隊伍的性格問答](docs/images/quiz.png) | ![用輸入法取的中文隊員名](docs/images/chinese-name.png) |
| 建立隊伍的性格問答 | 用輸入法取的中文隊員名 |
| ![簡體中文](docs/images/shop-zh-CN.png) | ![上方的工具列與作弊視窗](docs/images/cheats.png) |
| 簡體中文 | 上方的工具列與作弊視窗 |
| ![手機版的設定視窗](docs/images/android-settings.png) | ![手機公開版第一次打開：選自己的原版 zip](docs/images/android-import.png) |
| 手機版的設定視窗 | 手機公開版第一次打開：選自己的原版 zip |
| ![日文版：戰鬥](docs/images/combat-ja.png) | ![韓文版：戰鬥](docs/images/combat-ko.png) |
| 日文版的戰鬥 | 韓文版的戰鬥 |

![手機版：左邊方向盤，右邊按鈕，點畫面上的字就能選](docs/images/android.png)

手機版：左邊是方向盤，右邊是按鈕，點畫面上的字就能選。畫面取自 Android 模擬器。

## 現況

可以開視窗遊玩。抽出的 3,094 條文字都已翻譯，或標明不必翻譯，譯文仍是初稿。

- 標題、建立隊伍、工具程式、迷宮、聖所、個人資料、物品、商店、鍛造場、賢者、公會與戰鬥，都在原版上走過，畫面是中文。
- 1,371 則訊息都由原版實際印過一遍，畫面是中文。這包括主線劇情、賢者的鑑定、建立隊伍的問答與結局。
- 用工具把隊伍放到 20 關共 1,420 種事件旁走進去，沒有反應就轉身看過四面牆，出現的訊息都是中文。其中 340 種沒有反應，要符合條件才會觸發。
- 有選擇的 239 處事件，每個選擇都試過，逐句看過回應接不接得上。
- 訊息譯文由沒參與翻譯的 AI 代理通篇校對過一次，逐條對過原文才採用。1,257 則主訊息與鑑定裡，有 1,064 則在觸發它的場合看過，其餘逐則印過。
- 128 種物品逐件拿給賢者鑑定，80 位公會人選逐一見過，96 則銘文與 22 張有字的圖畫逐張讀過，都是中文。
- 改存檔跳到最後的烽火臺，走完點火儀式與結局，直到程式結束，全程是中文。沒有從頭玩到結局過。
- 會給選項的 34 處，五種選法各往下走了兩層。五尊雕像的謎語，答對與答錯都看過。
- 要輸入英文的地方，譯文旁會保留英文，例如藏字謎題、密語與傳送站名。
- 從冷開機進迷宮、移動、存檔、離開、重開後接續，已用真正的鍵盤事件驗證。原版沒有聲音。
- 五個畫面與存檔檔案和 DOSBox 跑原版的結果逐點、逐位元組相同。
- 牆上的銘文英文留著，旁邊顯示中文。用咒語只解出一部分時，中文也只露出相當的部分，其餘是「？」。
- 牆上的地圖與圖畫照原樣，左下角用中文說明圖裡的字。
- 日文與韓文的 1,371 則訊息也由原版逐則印過，包括結局，沒有一則留英文。各關與劇本場合同樣走訪過。
- 簡體的 1,371 則訊息也逐則印過，沒有一則留英文。
- 帶英文字的圖都已換成中文：標題畫面、片頭、羅盤、搜尋、隊員狀態、食物與戰鬥階段。
  原版圖庫的圖逐張看過，只留下 Brøderbund Software 的商標。
- 有 8 筆訊息解不出內容，走訪時沒有遇到。
- 療養院付費治療、陵墓復活與火葬、公會挑選繼任者、魔法圈頒發戒指，都從頭走過一次。

待辦在 [docs/worklist.json](docs/worklist.json)，證據在 [docs/re/](docs/re/)。

## 遊玩

到 [Releases](https://github.com/wicanr2/uukrul-cht/releases/latest) 下載公開版。它不含原版遊戲，要放入自己的原版檔案，也就是有 `UUKRUL.EXE` 的那一整個目錄：

| 平台 | 放入原版的方法 |
|---|---|
| Windows | 目錄改名為 `original`，放在 `uukrul-cht.exe` 旁邊 |
| Linux | 目錄改名為 `original`，放在 AppImage 旁邊 |
| macOS | 目錄改名為 `original`，放在 `~/Library/Application Support/uukrul-cht/` |
| Android | 第一次打開時按「選擇 zip」，挑原版的 zip 檔 |
| iPhone、iPad | 同上。安裝前要先用自己的 Apple ID 簽章，見 [步驟](docs/IPHONE.zh-TW.md) |

各平台測到什麼程度，見「[打包](#打包)」。

### 從原始碼執行

需要 Linux、Docker，以及：

1. 把原版壓縮檔 `The Dark Heart of Uukrul (1989).zip` 放在專案根目錄。
2. 取得 [dosgolem](https://github.com/wicanr2/dosgolem)，放在 `~/cht/dosgolem`，或用環境變數 `UUKRUL_DOSGOLEM` 指定位置。
   在那裡跑 `tools/build_image.sh` 建好映像，再跑一次它的測試，讓 Go 模組下載到位。
3. 從 [GNU Unifont](https://unifoundry.com/unifont/) 17.0.05 的官方套件取出 `font/precompiled/` 的 `unifont_t-17.0.05.hex` 與 `unifont_jp-17.0.05.hex`，放在 `workplace/font/`。後者是日文的漢字字形。

```bash
bash tools/probe.sh setup && bash tools/run.sh font && bash tools/probe.sh build
bash tools/play.sh -party hobbit
```

先跑一次 `bash tools/run.sh simplify`，工具列上就會出現簡體中文。簡體由繁體譯文轉換產生，繁簡共用存檔。

### 操作

視窗上方的工具列：

| 按鈕 | 作用 |
|---|---|
| `繁體中文`、`简体中文`、`日本語`、`한국어`、`英文原版` | 立刻切換，不影響進度。下次開啟沿用上次選的語言 |
| `作弊` | 打開選項，見下表。有任何一項打開時會反白 |
| `截圖`、`全螢幕` | 與 `F10`、`F11` 相同 |

視窗剛好放滿時，工具列會收起來，把滑鼠移到最上緣就會出現。

| 作弊選項 | 作用 |
|---|---|
| 不會受傷 | 受傷改成補滿，不會中毒、染疫、昏迷。已經有的傷病走一步就好，死亡的要去陵墓復活 |
| 食物全滿 | 食物保持 480 份，不會飢餓 |
| 德行與靈力用不完 | 祭司與法師的點數保持在 99 以上 |
| 金錢 +1000 | 按一次加一次，最多到 99,999 |

作弊改掉的數值會跟著遊戲存檔，關掉選項不會還原。

隊員可以取中文、日文或韓文名：在「建立隊伍」或「工具程式」的名字欄直接用輸入法打，最多 5 個字。Backspace 刪一個字，Esc 清空。
新酷音、倉頡、拼音、Mozc 與 Hangul 都以 Ubuntu 24.04 的 ibus 測過。
從原始碼執行時，第一次要先備妥語系資料，之後 `play.sh` 會自己接上主機的 ibus：

```bash
docker build -t uukrul-ime:r3 -f tools/docker/ime.Dockerfile tools/docker && bash tools/play.sh locale
```

遊戲存檔裡存的是羅馬字代號，名字的對照放在存檔目錄的 `uukrul-names.tsv`。
咒語、聖所、密語與謎語仍要輸入英文，只有 `text/input.tsv`、`text/ja/input.tsv` 與 `text/ko/input.tsv` 收錄的詞可以直接打。

原版檔案不會被改寫。從原始碼執行時，存檔在 `workplace/play/save/`；下載版的位置寫在包裡的 `README-CHT.txt`。

| 按鍵 | 作用 |
|---|---|
| `W`、`A`、`D` | 前進、左轉、右轉 |
| `Q W E A S D Z X C` 或數字鍵盤 | 戰鬥移動 |
| 畫面上的黃色字母 | 選該項目 |
| `Esc` | 存檔與離開選單 |
| `F12`、`F11`、`F10` | 譯文與原版切換、全螢幕、截圖 |

原版附的預設隊伍是玩到一半的進度，四人中三人已死。下載版第一次改用 `HOBBIT` 隊伍，從原始碼執行時要自己加 `-party hobbit`。

## 打包

```bash
bash tools/package.sh 1.1.1                # 公開版：Windows、Linux AppImage、macOS、Android，不含原版遊戲
bash tools/package.sh 1.1.1 --with-data    # 完整版：內含自己的原版檔案，只供自己使用
```

產物在 `dist-all/`，不進版控。公開版要自己放入原版檔案，位置寫在包裡的 `README-CHT.txt`；手機版第一次打開時按「選擇 zip」。
打包後的程式不需要 Docker，也不用打參數，會接續上次存檔的隊伍。

macOS 與 Android 要用到 osxcross 與 Android SDK 的映像，名稱在 `tools/package.sh` 開頭，要自己準備。

iPhone 版發行用的執行檔要在 Mac 上編，由 [GitHub Actions](.github/workflows/ios.yml) 處理，原版檔案不上傳。編好的執行檔取回本機，再和譯文、原版一起做成 `.ipa`：

```bash
rm -rf workplace/package/ios-bin    # gh 不覆蓋舊檔
gh run download -n iphone-binary -D workplace/package/ios-bin
bash tools/package.sh 1.1.1 ios            # 加 --with-data 就是完整版
```

改 iPhone 版的程式時，推送前先用 `bash tools/ios_local.sh` 在本機試編，它只抓編譯與連結的錯。

`.ipa` 沒有簽章，要用自己的 Apple ID 簽了才能裝，步驟見 [裝到自己的 iPhone 或 iPad](docs/IPHONE.zh-TW.md)。

Linux 版與 Windows 版用做好的包冷開機測過，Windows 是在 Wine 上。Android 版在模擬器上測過。macOS 版只做過靜態檢查。
iPhone 版的匯入原版、開機、觸控與續玩，在 iPhone 與 iPad 模擬器上測過。那裡不能放原版，所以用自己寫的小程式代替。Windows、macOS、Android 與 iPhone 都沒有在實機上測過。

## 協助實機驗收

Windows、macOS、Android 與 iPhone 的實機驗收仍為 P1／open。目前 Windows 證據來自 Wine、macOS 只有靜態檢查、Android 只有模擬器，不代表實機已通過。

依 [玩家操作說明](docs/PLAYER-GUIDE.zh-TW.md) 測試啟動、繁簡切換、存檔續玩、桌面中文輸入與手機觸控。可下載 [離線填報表單](docs/real-devices/player-form.html) 在本機開啟，或使用 [驗收 CLI](tools/real_devices/README.md)，產生 JSON 收據；[規格 017](docs/spec/017-real-devices.md) 列出驗收條件。

驗收表單與 CLI 還沒有 iPhone 的項目，請直接記下機型、iOS 版本與當時的畫面。

Android 與 iPhone 目前不支援系統中文輸入法。公開 APK 第一次打開時按「選擇 zip」匯入自己的原版；匯入不了就記錄受阻，不要分享原版檔案或完整版。實機收據、截圖及測試輸出放在不進版控的 `workplace/real-devices/`；工具不會自動上傳。

## 開發

準備工作和「遊玩」相同。

```bash
bash tools/probe.sh setup && bash tools/probe.sh build
bash tools/run.sh check             # 繁體；日文與韓文是 check ja、check ko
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
| [docs/re/005-levels-and-saves.md](docs/re/005-levels-and-saves.md) | 關卡、特殊地點、存檔與劇情旗標 |
| [docs/translation-ja-ko.md](docs/translation-ja-ko.md) | 日文與韓文的翻譯指引 |
| [docs/spec/](docs/spec/) | 各項功能的規格與驗收 |

## 授權

採 RRSAL-1.0（復古重製 source-available 授權條款），全文見 [LICENSE](LICENSE)。
非商業使用、修改與散布免費，實況與影片可以分潤，請標示出處。商業用途請先洽談，歡迎來談。

標題字的字形取自 [Noto Serif CJK](https://github.com/notofonts/noto-cjk)（SIL Open Font License 1.1）。

授權不涵蓋原版遊戲。`text/en.tsv` 與譯文檔中的英文原文屬於原權利人，只供翻譯對照。
本專案與 Digital Studios、Brøderbund Software 沒有隸屬或合作關係。

方法參考 [Ultima-8-for-ZH](https://github.com/wicanr2/Ultima-8-for-ZH)。
