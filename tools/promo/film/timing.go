// SPDX-License-Identifier: LicenseRef-RRSAL-1.0

package main

// 畫面與聲音共用的時間點，都從該鏡頭的開頭算起，單位是秒。
const (
	stopBefore = .35     // 倒帶：結束前多久停下來
	onAt       = .8      // 開機：按下電源
	ffAt, zhAt = .4, 2.1 // 快轉：開始，與換成中文
	pauseAt    = 1.7     // 戰鬥：暫停
	pauseEach  = 1.25    // 每種語言停多久
	pauseEnd   = pauseAt + pauseEach*4
	offBefore  = 1.1 // 結尾：結束前多久關機
	typeSpeed  = 26  // 結尾：每秒打幾個字
)

var (
	zapCuts   = []float64{0, 1.7, 3.3, 4.9}        // 轉台
	barClicks = []float64{1.1, 2.2, 3.3, 4.4, 5.6} // 工具列
	phoneTaps = []float64{1.5, 2.4, 3.3, 4.2}      // 手機
	endCuts   = []float64{0, 1.6, 3.0, 4.4, 5.8}   // 結尾的標題
)

type piece struct{ s, lang string }

// endRows 是結尾打出來的字。
var endRows = []struct {
	parts []piece
	k, y  int
	at    float64
	c     rgb
}{
	{[]piece{{"繁體中文　", ""}, {"简体中文", ""}}, 2, 186, .5, rgb{1, .90, .42}},
	{[]piece{{"日本語　", "ja"}, {"한국어　", ""}, {"免費下載", ""}}, 2, 220, 1.3, rgb{1, .90, .42}},
	{[]piece{{"github.com/wicanr2/uukrul-cht", ""}}, 2, 256, 2.3, rgb{.60, .92, 1}},
	{[]piece{{"不含原版遊戲，請自備合法取得的檔案。譯文、旁白由 AI 產生", ""}}, 1, 292, 3.6, rgb{.92, .92, .92}},
	{[]piece{{"原版沒有聲音。配樂 Aureolus_Omicron、yd（CC0）", ""}}, 1, 311, 4.8, rgb{.62, .62, .66}},
}
