// SPDX-License-Identifier: LicenseRef-RRSAL-1.0

package main

import (
	"math"
	"os"
	"slices"
	"strconv"
	"strings"
)

// 實際遊玩：一次從頭玩到尾的錄影，原速播放，只有自動戰鬥那一段快轉。
// 時間以錄影時的主機畫格計（60 格是 1 秒），拆成四個相連的鏡頭，是為了並行算圖。
const (
	playFrom, playTo = 828, 4790
	skipFrom, skipTo = 2960, 4320 // 快轉的那一段
	skipSeconds      = 79. / 30
	fightAt, winAt   = 1378, 4437 // 進入戰鬥，與打贏
)

var playCuts = []int{playFrom, fightAt, 2246, 2846, playTo}

// playTime 回某一格在這一段的第幾秒，playFrame 反過來。
func playTime(frame float64) float64 {
	t := (frame - playFrom) / 60
	switch {
	case frame > skipTo:
		t += skipSeconds - (skipTo-skipFrom)/60.
	case frame > skipFrom:
		t = (skipFrom-playFrom)/60. + (frame-skipFrom)/(skipTo-skipFrom)*skipSeconds
	}
	return t
}

func playFrame(t float64) float64 {
	from := (skipFrom - playFrom) / 60.
	switch {
	case t > from+skipSeconds:
		return skipTo + (t-from-skipSeconds)*60
	case t > from:
		return skipFrom + (t-from)/skipSeconds*(skipTo-skipFrom)
	}
	return playFrom + t*60
}

func playLength(part int) float64 {
	return playTime(float64(playCuts[part+1])) - playTime(float64(playCuts[part]))
}

type press struct {
	frame int
	key   string
}

// scene 讀錄影時的參數（record.sh 留下的 scene.txt）：按了哪些鍵，與第一張圖是哪一格、隔幾格一張。
func scene(name string) (keys []press, first, every int) {
	raw, err := os.ReadFile("/promo/" + name + "/scene.txt")
	if err != nil {
		panic(err)
	}
	number := func(s string) int {
		n, err := strconv.Atoi(s)
		if err != nil {
			panic(name + "/scene.txt 的數字不對：" + s)
		}
		return n
	}
	args := strings.Fields(string(raw))
	script, film := args[slices.Index(args, "-script")+1], strings.Split(args[slices.Index(args, "-film")+1], ":")
	for _, item := range strings.Split(script, ",") {
		at, key, _ := strings.Cut(item, ":")
		keys = append(keys, press{number(at), key})
	}
	return keys, number(film[0]), number(film[2])
}

// printing 是原版正在印字的主機畫格（取自錄影時的 trace.txt）。選單一行一行畫，剛好錄到一半會留下半行英文。
func printing(name string) map[int]bool {
	raw, err := os.ReadFile("/promo/" + name + "/trace.txt")
	if err != nil {
		panic(err)
	}
	busy := map[int]bool{}
	for _, line := range strings.Split(string(raw), "\n") {
		at, _, _ := strings.Cut(line, "\t")
		if n, err := strconv.Atoi(at); err == nil {
			busy[n] = true
		}
	}
	return busy
}

var capNames = map[string]string{"Escape": "Esc", "Space": "空白鍵"}

// keycap 在右下角畫一個鍵帽。in 是按下去多久了，剛按下時往下沉一點。
func keycap(f Frame, key string, in float64) {
	if name, ok := capNames[key]; ok {
		key = name
	} else if len(key) == 1 {
		key = strings.ToUpper(key)
	}
	m := text(key, 4)
	w, down := max(m.w+48, 104), int(8*(1-ease((in-.10)/.12)))
	x, y := W-96-w, 716
	panel(f, x-4, y-4, x+w+4, y+112, 16, rgb{.05, .05, .06})
	panel(f, x, y+12, x+w, y+108, 14, rgb{.40, .39, .36})
	panel(f, x, y+down, x+w, y+88+down, 14, rgb{.86, .84, .78})
	m.draw(f, W, H, x+(w-m.w)/2, y+12+down, rgb{.10, .10, .12}, 1)
}

// session 是實際遊玩的第 part 段。四段共用同一條時間軸，接起來看不出斷點。
func session(part int) func(float64) drawer {
	type key struct {
		frame float64
		cam   Cam
	}
	wide, menu := aim(.99, 320, 200), aim(1.42, 452, 172)
	cams := []key{{playFrom, aim(.99, 320, 200).turn(.06, 0, 0)}, {1066, wide}, {1090, wide}, {1220, aim(1.14, 300, 222)}, {fightAt - 10, aim(1.14, 300, 222)}, {fightAt + 40, wide},
		{2290, wide}, {2350, menu}, {2500, menu}, {2570, wide}, {winAt, wide}, {winAt + 70, menu}, {4735, menu}, {playTo, wide}}
	lines := []struct {
		from, to float64
		s        string
	}{{850, 1050, "實際玩一段"}, {1110, 1360, "才走幾步，老鼠就湧了出來"}, {1400, 1840, "先移動，再攻擊"}, {2280, 2760, "施法要自己打出咒語的名字"}, {2852, 4200, "剩下的交給自動戰鬥"}, {4445, 4770, "分經驗值，撿戰利品"}}
	return func(float64) drawer {
		c := open("play")
		keys, first, every := scene("play")
		busy := printing("play")
		start := playTime(float64(playCuts[part]))
		return func(f Frame, t float64, n int) {
			t += start
			frame := playFrame(t)
			k := 0
			for k+2 < len(cams) && frame >= cams[k+1].frame {
				k++
			}
			a, b := cams[k], cams[k+1]
			pic := (int(frame) - first) / every
			for i := 0; i < 3 && (busy[first+pic*every] || busy[first+pic*every+1]); i++ { // 還在畫，取下一張畫完的
				pic++
			}
			crt(f, c.at("zh", float64(pic+1)), a.cam.to(b.cam, ease((frame-a.frame)/(b.frame-a.frame))), t, Opt{power: 1})
			skipping := frame > skipFrom && frame < skipTo
			tape := Tape{level: .8, tear: .5 * pulse(t, 0, .3)}
			if skipping {
				tape.search = .30
			}
			tape.apply(f, n+int(start*FPS+.5))
			switch {
			case skipping:
				osd(f, 0, "FF ▶▶", "")
			case frame < 950:
				osd(f, 0, "PLAY ▶", "")
			}
			for i := len(keys) - 1; i >= 0 && !skipping; i-- {
				if in := t - playTime(float64(keys[i].frame)); in >= 0 && keys[i].frame >= playFrom {
					if in < .55 {
						keycap(f, keys[i].key, in)
					}
					break
				}
			}
			for _, l := range lines {
				if from, to := playTime(l.from), playTime(l.to); t > from && t < to {
					caption(f, []string{l.s}, t-from, to-from)
				}
			}
		}
	}
}

func init() { // 放在路標與取名之間
	var parts []shot
	for i, name := range []string{"實玩：探索", "實玩：戰鬥", "實玩：施法", "實玩：收尾"} {
		parts = append(parts, shot{name, math.Round(playLength(i)*FPS) / FPS, session(i)})
	}
	at := slices.IndexFunc(shots, func(s shot) bool { return s.name == "取名" })
	shots = slices.Insert(shots, at, parts...)
}
