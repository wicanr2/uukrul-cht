// SPDX-License-Identifier: LicenseRef-RRSAL-1.0

package main

import "math"

// 轉台：每種語言是一個頻道。同一段遊戲錄了四種語言，格數相同，換台時畫面接得起來。
type channel struct{ lang, no, name string }

var channels = []channel{{"zh", "CH 1", "繁體中文"}, {"cn", "CH 2", "简体中文"}, {"ja", "CH 3", "日本語"}, {"ko", "CH 4", "한국어"}}

func fontOf(lang string) map[rune]string {
	if lang == "ja" {
		return glyphsJA
	}
	return glyphs
}

const burst = .17 // 轉台時雪花閃多久

// snow 是沒有訊號的畫面，寫進 y0 到 y1 之間。
func snow(p []float32, seed, y0, y1 int) {
	r := rng(uint64(seed)*104729 + 5)
	for y := y0; y < y1; y++ {
		dark := .55 + .45*r.unit()
		for x := 0; x < TW; {
			v, n := r.unit()*r.unit()*dark, 1+int(r.unit()*4)
			for ; n > 0 && x < TW; n-- {
				i := (y*TW + x) * 3
				p[i], p[i+1], p[i+2] = v, v, v*1.08
				x++
			}
		}
	}
}

// tuned 是剛轉到這一台的畫面：先是雪花，再來畫面往上滾一下才站穩。in 是轉過來多久了，負的是一直在這一台。
func tuned(p []float32, in float64, n int) []float32 {
	if in < 0 || in > .45 {
		return p
	}
	out := make([]float32, len(p))
	if in < burst {
		snow(out, n, 0, TH)
		return out
	}
	roll := int(150 * math.Pow(1-(in-burst)/(.45-burst), 2.2))
	for y := 0; y < TH; y++ {
		copy(out[y*TW*3:(y+1)*TW*3], p[(y+roll)%TH*TW*3:])
	}
	return out
}

var green = rgb{.25, 1, .35}

// label 在映像管裡打上頻道的綠字，像老電視，一段一行。回新的一份。
func label(p []float32, ch channel, x, y, k int, lines ...string) []float32 {
	out := append([]float32(nil), p...)
	for i, s := range lines {
		m := textIn(fontOf(ch.lang), s, k)
		for _, d := range [][2]int{{-k, 0}, {k, 0}, {0, -k}, {0, k}} { // 黑邊
			m.draw(out, TW, TH, x+d[0], y+i*18*k+d[1], rgb{0, 0, 0}, 1)
		}
		m.draw(out, TW, TH, x, y+i*18*k, green, 1)
	}
	return out
}

// onAir 回現在是第幾台，以及轉過來多久。cuts 是各台開始的時間；第一台不算轉過來的。
func onAir(cuts []float64, t float64) (k int, in float64) {
	for k+1 < len(cuts) && t >= cuts[k+1] {
		k++
	}
	if k == 0 {
		return 0, -1
	}
	return k, t - cuts[k]
}

// zap 標題畫面停著，一台一台轉過去。
func zap(seconds float64) drawer {
	c := open("menu")
	cuts := []float64{0, 1.7, 3.3, 4.9}
	lines := []string{"這一次，不只有繁體中文", "也有简体中文", "日本語でも遊べます", "한국어로도 즐길 수 있습니다"}
	a, b := aim(.98, 320, 200), aim(1.10, 330, 205).turn(-.05, 0, 0)
	return func(f Frame, t float64, n int) {
		k, in := onAir(cuts, t)
		p := c.raw(channels[k].lang, 120)
		if in < 0 || in > burst {
			p = label(p, channels[k], 446, 226, 2, channels[k].no, channels[k].name)
		}
		crt(f, newTex(tuned(p, in, n)), a.to(b, ease(t/seconds)), t, Opt{power: 1})
		Tape{1, .25 * pulse(t-cuts[k], 0, .12), 0}.apply(f, n)
		end := seconds
		if k+1 < len(cuts) {
			end = cuts[k+1]
		}
		captionIn(f, channels[k].lang, []string{lines[k]}, t-cuts[k]-.1, end-cuts[k]-.1)
	}
}

// quad 四台並排，同一位賢者，四種語言，同步播。
func quad(seconds float64) drawer {
	c := open("sage")
	near, wide, end := Cam{z: 1.0}, Cam{z: .45, cx: .5 * cellW, cy: .5*cellH + .22}, Cam{z: .475, cx: .5 * cellW, cy: .5*cellH + .30}
	return func(f Frame, t float64, n int) {
		cam := near.to(wide, ease((t-.7)/1.5))
		if t > 2.2 {
			cam = wide.to(end, ease((t-2.2)/(seconds-2.2)))
		}
		var texs [4]*Tex
		for i, ch := range channels {
			if i > 0 && t < .6 { // 還在畫面外
				continue
			}
			texs[i] = newTex(label(c.raw(ch.lang, 175+t*FPS), ch, 372, 240, 2, ch.no+" "+ch.name))
		}
		crt(f, texs[0], cam, t, Opt{power: 1, wall: func(col, row int) *Tex {
			if col < 0 || col > 1 || row < 0 || row > 1 {
				return nil
			}
			return texs[row*2+col]
		}})
		Tape{.9, .4 * pulse(t, 0, .3), 0}.apply(f, n)
		caption(f, []string{"同一位賢者，四種語言"}, t-1.6, seconds-1.6)
	}
}
