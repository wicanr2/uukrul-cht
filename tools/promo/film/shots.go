// SPDX-License-Identifier: LicenseRef-RRSAL-1.0

package main

import (
	"fmt"
	"math"
	"os"
)

// clip 是一段錄好的畫面，格數從 1 起算。
type clip struct {
	name  string
	count int
	key   string
	last  *Tex
}

func open(name string) *clip {
	c := &clip{name: name}
	for {
		if _, err := os.Stat(c.path("zh", c.count+1)); err != nil {
			break
		}
		c.count++
	}
	if c.count == 0 {
		panic("沒有片段 " + name + "，先跑 tools/promo/record.sh")
	}
	return c
}

// path 是一格的檔案。lang 是 zh（這一段本來的語言）、en（原版），或另外錄的 cn、ja、ko。
func (c *clip) path(lang string, n int) string {
	if lang == "zh" || lang == "en" {
		return fmt.Sprintf("/promo/%s/film/%s-%05d.png", c.name, lang, n)
	}
	return fmt.Sprintf("/promo/%s-%s/film/zh-%05d.png", c.name, lang, n)
}

// raw 取一格的點。超出範圍就停在頭尾。
func (c *clip) raw(lang string, n float64) []float32 {
	img, err := loadImage(c.path(lang, clampi(int(n), 1, c.count)))
	if err != nil {
		panic(err)
	}
	return pixels(img, TW, TH)
}

func (c *clip) at(lang string, n float64) *Tex {
	path := c.path(lang, clampi(int(n), 1, c.count))
	if c.key != path {
		c.key, c.last = path, newTex(c.raw(lang, n))
	}
	return c.last
}

type drawer func(f Frame, t float64, n int)

type shot struct {
	name    string
	seconds float64
	make    func(seconds float64) drawer
}

// aim 把鏡頭對準遊戲畫面的一點，座標是 640×400。
func aim(z, tx, ty float64) Cam {
	u, v := tx/(TW/2)-1, ty/(TH/2)-1
	x, y := u, v
	for i := 0; i < 8; i++ { // 反解玻璃的弧度
		b := 1 + .055*(x*x+y*y)/1.21
		x, y = u/b, v/b
	}
	return Cam{z: z, cx: x / .825, cy: y / 1.10}
}

func (a Cam) turn(yaw, pitch, roll float64) Cam { a.yaw, a.pitch, a.roll = yaw, pitch, roll; return a }

func pulse(t, at, width float64) float64 { return math.Max(0, 1-math.Abs(t-at)/width) }

// play 是一般的鏡頭：從 a 移到 b。
type play struct {
	clip            string
	start, speed    float64
	a, b            Cam
	lines           []string
	focus           float64 // 開頭失焦的程度
	tearIn, tearOut float64
}

func (p play) make(seconds float64) drawer {
	c := open(p.clip)
	if p.speed == 0 {
		p.speed = 1
	}
	return func(f Frame, t float64, n int) {
		crt(f, c.at("zh", p.start+t*FPS*p.speed), p.a.to(p.b, ease(t/seconds)), t, Opt{power: 1})
		blur(f, int(p.focus*(1-ease(t/.9))))
		Tape{1, math.Max(p.tearIn*(1-t/.35), p.tearOut*(1-(seconds-t)/.25)), 0}.apply(f, n)
		caption(f, p.lines, t-.3, seconds-.3)
	}
}

// 開頭：從 2026 倒帶回 1990。
func rewind(seconds float64) drawer {
	type cut struct {
		c    *clip
		lang string
		n    float64
	}
	cuts := []cut{{open("mausoleum"), "ko", 120}, {open("combat"), "zh", 340}, {open("shop"), "ja", 120}, {open("sage"), "cn", 190}, {open("sanctuary"), "zh", 130},
		{open("profile"), "ko", 110}, {open("walk"), "cn", 235}, {open("menu"), "zh", 40}}
	each := (seconds - .5) / float64(len(cuts))
	return func(f Frame, t float64, n int) {
		if t > seconds-.35 {
			f.fill(rgb{.006, .006, .008})
			Tape{1, 0, 0}.apply(f, n)
			osd(f, 0, "STOP ■", "1990")
			return
		}
		k := min(int(t/each), len(cuts)-1)
		in := t - float64(k)*each
		c := cuts[k]
		crt(f, c.c.at(c.lang, c.n-in*FPS*6), Cam{z: 1.02 + .05*float64(k%2)}, t, Opt{power: 1, still: true})
		Tape{1.2, .10 + .55*pulse(in, 0, .1), 1}.apply(f, n)
		year := 2026 - int(36*ease(t/(seconds-.6))+.5)
		osd(f, 0, "REW ◀◀", fmt.Sprint(year))
	}
}

// 1990：暗房裡打開螢幕，看原版的片頭。
func powerOn(seconds float64) drawer {
	c := open("title")
	black := newTex(make([]float32, TW*TH*3))
	return func(f Frame, t float64, n int) {
		on := 0.0
		if t > .8 {
			on = math.Min(.004+math.Pow((t-.8)/.45, 3), 1)
		}
		tex := black
		switch { // 片頭每張停很久，中間剪掉
		case t < 1.2:
		case t < 3.0:
			tex = c.at("en", 18+(t-1.2)*FPS)
		case t < 4.7:
			tex = c.at("en", 124+(t-3.0)*FPS)
		default:
			tex = c.at("en", 256+(t-4.7)*FPS)
		}
		a, b := Cam{z: .60, cy: .10, yaw: .16, pitch: -.05, roll: .008}, Cam{z: .97}
		crt(f, tex, a.to(b, ease((t-.6)/(seconds-1.4))), t, Opt{power: on})
		Tape{1.1, .7 * pulse(t, 0, .3), 0}.apply(f, n)
		osd(f, t, "PLAY ▶", "1990")
		caption(f, []string{"一九九〇年，DOS 上有一款地城遊戲"}, t-1.7, seconds-1.7)
	}
}

func english(seconds float64) drawer {
	c := open("menu")
	a, b := aim(.98, 320, 200).turn(-.10, .03, 0), aim(1.40, 385, 222)
	return func(f Frame, t float64, n int) {
		crt(f, c.at("en", 120), a.to(b, ease(t/seconds)), t, Opt{power: 1})
		blur(f, int(16*(1-ease(t/.9))))
		Tape{1, 0, 0}.apply(f, n)
		osd(f, t+.3, "PLAY ▶", "1990")
		caption(f, []string{"那時候，它只有英文"}, t-.3, seconds-.3)
	}
}

// 快轉三十六年，同一格畫面換成中文，再往後拉，露出整個標題。
func forward(seconds float64) drawer {
	c := open("menu")
	const from, at = .4, 2.1
	near, mid, wide := aim(1.40, 385, 222), aim(1.60, 390, 232), aim(.98, 320, 200)
	return func(f Frame, t float64, n int) {
		lang, cam := "en", near.to(mid, t/at)
		if t >= at {
			lang, cam = "zh", mid.to(wide, ease((t-at-.35)/1.7))
		}
		crt(f, c.at(lang, 120), cam, t, Opt{power: 1})
		search := 0.0
		if t > from && t < at {
			search = math.Min((t-from)/.15, 1)
		}
		Tape{1, .9 * pulse(t, at, .22), search}.apply(f, n)
		if flash := pulse(t, at, .10); flash > 0 {
			for i := range f {
				f[i] += float32(flash) * .35
			}
		}
		word, year := "PLAY ▶", "1990"
		if t > from {
			word = "FF ▶▶"
			year = fmt.Sprint(1990 + int(36*ease((t-from)/(at-from-.1))+.5))
		}
		if t > at+.3 {
			word = "PLAY ▶"
		}
		if t < at+2 {
			osd(f, 0, word, year)
		}
		if t < at {
			caption(f, []string{"三十六年後"}, t-.4, at-.4)
		} else {
			caption(f, []string{"它會說中文了"}, t-at-.3, seconds-at-.3)
		}
	}
}

// 三個地方接在一起，用電視字幕機的方塊轉場。
func places(seconds float64) drawer {
	type place struct {
		c     *clip
		ch    channel
		start float64
		a, b  Cam
		line  string
	}
	list := []place{
		{open("sanctuary"), channels[1], 60, aim(1.0, 320, 200), aim(1.34, 340, 236), "进圣所休息养伤"},
		{open("shop"), channels[2], 34, aim(1.36, 250, 150), aim(1.18, 290, 190), "店で装備をそろえる"},
		{open("mausoleum"), channels[3], 20, aim(1.42, 300, 220), aim(1.10, 320, 220), "쓰러진 동료는 영묘에서 되살린다"},
	}
	each := seconds / float64(len(list))
	other := newFrame()
	return func(f Frame, t float64, n int) {
		k := min(int(t/each), len(list)-1)
		in := t - float64(k)*each
		draw := func(f Frame, p place, in float64) {
			crt(f, p.c.at(p.ch.lang, p.start+in*FPS), p.a.to(p.b, ease(in/each)), t, Opt{power: 1})
		}
		draw(f, list[k], in)
		const wipe = .4
		if left := each - in; left < wipe && k+1 < len(list) {
			draw(other, list[k+1], 0)
			go4 := float32(1 - left/wipe)
			for y := 0; y < H; y++ {
				for x := 0; x < W; x++ { // 方塊由左上往右下翻過去
					bx, by := x/60, y/60
					r := rng(bx*131 + by*7177)
					if go4*1.35 > (float32(bx)/32+float32(by)/18)/2+r.unit()*.30 {
						i := (y*W + x) * 3
						copy(f[i:i+3], other[i:i+3])
					}
				}
			}
		}
		Tape{1, .5 * pulse(t, 0, .3), 0}.apply(f, n)
		captionIn(f, list[k].ch.lang, []string{list[k].line}, in-.15, each-.15)
		textIn(fontOf(list[k].ch.lang), list[k].ch.no+" "+list[k].ch.name, 3).put(f, 90, H-128, green, 1)
	}
}

// 微距：貼著玻璃讀一行字，看得到三色條。
func macro(seconds float64) drawer {
	c := open("mausoleum")
	a, b, out := aim(5.6, 96, 312), aim(5.0, 372, 312), aim(1.12, 320, 222)
	return func(f Frame, t float64, n int) {
		cam := a.to(b, ease(t/(seconds-1.3)*.98))
		if pull := t - (seconds - 1.3); pull > 0 {
			cam = b.to(out, ease(pull/1.0))
		}
		crt(f, c.at("zh", 120), cam, t, Opt{power: 1})
		blur(f, int(14*(1-ease(t/.8))))
		Tape{.7, 0, 0}.apply(f, n)
		caption(f, []string{"沒有原始碼，譯文是一行一行疊上去的"}, t-.4, seconds-.4)
	}
}

// 戰鬥：播到一半按暫停，那一行打亮，停著輪流換四種語言，再快轉打完。
func combat(seconds float64) drawer {
	c := open("combat")
	const stop, each = 1.7, 1.25
	resume := stop + each*float64(len(channels))
	a, b, d := aim(1.02, 320, 200).turn(.12, 0, -.008), aim(1.95, 455, 150), aim(1.06, 320, 200)
	return func(f Frame, t float64, n int) {
		frame, cam := 12+t*FPS*.6, a.to(b, ease((t-.6)/1.3))
		o := Opt{power: 1}
		tape := Tape{1, .8 * pulse(t, 0, .35), 0}
		word, name, lang, in := "", "", "zh", -1.0
		switch {
		case t < stop:
		case t < resume:
			frame = 12 + stop*FPS*.6
			k := min(int((t-stop)/each), len(channels)-1)
			lang, name, in = channels[k].lang, channels[k].name, t-stop-each*float64(k)
			if k == 0 {
				in = -1
			}
			o.spot = &Spot{322, 104, 616, 146, float32(ease((t-stop)/.35) * ease((resume-t)/.25))}
			tape = Tape{1, .35*pulse(t, stop, .15) + .02, .10}
			word = "PAUSE ‖"
		default:
			frame, cam = 64+(t-resume)*FPS*2.6, b.to(d, ease((t-resume)/1.5))
			lang = "ko"
			tape.search = .30
			word = "FF ▶▶"
		}
		if in >= 0 && in < burst { // 只有打亮的那一塊閃
			o.spot = nil
		}
		tex := c.at(lang, frame)
		if in >= 0 && in < .45 {
			tex = newTex(tuned(c.raw(lang, frame), in, n))
		}
		crt(f, tex, cam, t, o)
		tape.apply(f, n)
		osd(f, 0, word, "")
		if name != "" {
			m := textIn(fontOf(lang), name, 4)
			m.put(f, W-110-m.w, 72, rgb{.94, .96, .94}, 1)
		}
		caption(f, []string{"同一行戰況，語序各自重排"}, t-1.3, seconds-1.3)
	}
}

// 同一格畫面，一邊原文，一邊中文，分界線來回掃過。
func split(seconds float64) drawer {
	c := open("sage")
	en, zh := c.raw("en", 300), c.raw("zh", 300)
	a, b := aim(.90, 320, 236), aim(1.08, 320, 268)
	return func(f Frame, t float64, n int) {
		x := int(320 + 306*math.Cos((t-.2)/(seconds-.2)*2*math.Pi))
		p := make([]float32, len(zh))
		for y := 0; y < TH; y++ {
			r := y * TW * 3
			copy(p[r:r+x*3], zh[r:r+x*3])
			copy(p[r+x*3:r+TW*3], en[r+x*3:r+TW*3])
			for k := max(x-1, 0); k < min(x+2, TW); k++ {
				p[r+k*3], p[r+k*3+1], p[r+k*3+2] = 1, 1, .4
			}
		}
		crt(f, newTex(p), a.to(b, ease(t/seconds)), t, Opt{power: 1})
		Tape{1, .5 * pulse(t, 0, .3), 0}.apply(f, n)
		caption(f, []string{"原版的執行檔一個位元組也沒改", "按 F12 隨時對照原文"}, t-.3, seconds-.3)
	}
}

// 牆上的路標：先看圖，再往下搖到譯文。
func drawing(seconds float64) drawer {
	c := open("drawing")
	a, b := aim(2.1, 292, 168), aim(2.0, 215, 340)
	return func(f Frame, t float64, n int) {
		crt(f, c.at("cn", 60), a.to(b, ease((t-1.3)/1.3)), t, Opt{power: 1})
		blur(f, int(12*(1-ease(t/.7))))
		Tape{1, 0, 0}.apply(f, n)
		caption(f, []string{"连墙上的路标，也读得懂"}, t-.3, seconds-.3)
	}
}

// 電視牆：從一台往後退，退到整面牆。每台播的都是錄好的片段。
func wall(seconds float64) drawer {
	names := [3][5]string{
		{"station", "sanctuary", "title", "walk", "rune"},
		{"profile", "combat", "sage", "shop", "menu"},
		{"name-ja", "choice", "drawing", "mausoleum", "market"},
	}
	langs := [3][5]string{
		{"ja", "cn", "zh", "cn", "zh"},
		{"ko", "ja", "zh", "ja", "ko"},
		{"zh", "ko", "cn", "ko", "ja"}, // name-ja 本來就是日文的片段
	}
	start := map[string]float64{"station": 5, "sanctuary": 40, "title": 200, "walk": 40, "rune": 60, "profile": 60, "combat": 60, "sage": 190,
		"shop": 30, "menu": 60, "name-ja": 55, "choice": 100, "drawing": 30, "mausoleum": 40, "market": 60}
	var clips [3][5]*clip
	for r := range names {
		for c, name := range names[r] {
			clips[r][c] = open(name)
		}
	}
	return func(f Frame, t float64, n int) {
		k := ease((t - .5) / (seconds - 2.2))
		cam := Cam{z: 1.05}.to(Cam{z: .285, cy: .35, yaw: -.05, roll: .006}, k)
		var texs [3][5]*Tex
		reach := 1 / cam.z // 看不到的那幾台不必讀檔
		for r := range clips {
			for c := range clips[r] {
				if math.Abs(float64(c-2))*cellW-1.6 < reach*2.05 && math.Abs(float64(r-1))*cellH-1.3 < reach*1.15 {
					texs[r][c] = clips[r][c].at(langs[r][c], start[clips[r][c].name]+t*FPS*.8)
				}
			}
		}
		crt(f, texs[1][2], cam, t, Opt{power: 1, wall: func(col, row int) *Tex {
			if col < -2 || col > 2 || row < -1 || row > 1 {
				return nil
			}
			return texs[row+1][col+2]
		}})
		Tape{.9, .4 * pulse(t, 0, .3), 0}.apply(f, n)
		caption(f, []string{"一千三百七十一則訊息", "四種語言，都逐則在原版裡印過"}, t-1.6, seconds-1.6)
	}
}

// 後面放一台失焦的螢幕當背景，只算一次。
func backdrop(name string, n float64, cam Cam) Frame {
	f := newFrame()
	crt(f, open(name).at("zh", n), cam, 0, Opt{power: 1, still: true})
	blur(f, 20)
	f.scale(.42)
	return f
}

func paste(f Frame, p []float32, w, h, x0, y0 int) {
	for y := 0; y < h; y++ {
		if y+y0 >= 0 && y+y0 < H {
			copy(f[((y+y0)*W+x0)*3:((y+y0)*W+x0+w)*3], p[y*w*3:(y+1)*w*3])
		}
	}
}

func panel(f Frame, x0, y0, x1, y1, r int, c rgb) {
	for y := max(y0, 0); y < min(y1, H); y++ {
		for x := max(x0, 0); x < min(x1, W); x++ {
			dx, dy := max(x0+r-x, x-(x1-1-r), 0), max(y0+r-y, y-(y1-1-r), 0)
			if dx*dx+dy*dy <= r*r {
				i := (y*W + x) * 3
				f[i], f[i+1], f[i+2] = c[0], c[1], c[2]
			}
		}
	}
}

var arrow = []string{
	"X..........", "XX.........", "XoX........", "XooX.......", "XoooX......", "XooooX.....", "XoooooX....", "XooooooX...",
	"XoooooooX..", "XooooooooX.", "XoooooXXXXX", "XooXooX....", "XoX.XooX...", "XX..XooX...", "X....XooX..", ".....XooX..", "......XX...",
}

func pointer(f Frame, x, y float64) {
	const k = 3
	for r, line := range arrow {
		for c, ch := range line {
			if ch == '.' {
				continue
			}
			v := rgb{1, 1, 1}
			if ch == 'X' {
				v = rgb{0, 0, 0}
			}
			px, py := int(x)+c*k, int(y)+r*k
			panel(f, px, py, px+k, py+k, 0, v)
		}
	}
}

// 桌面版的視窗截圖（tools/keytest.sh ui 拍的），游標依序點過每一種語言。
func toolbar(seconds float64) drawer {
	const w, h, x0, y0 = 1280, 832, 320, 44
	load := func(name string) []float32 {
		img, err := loadImage("/promo/bar-" + name + ".png")
		if err != nil {
			panic(err)
		}
		return pixels(img, w, h)
	}
	steps := []struct {
		at   float64
		img  []float32
		x, y float64 // 換成這張之前，游標點的位置
	}{{0, load("tw"), 560, 420}, {1.1, load("cn"), 126, 18}, {2.2, load("ja"), 198, 18}, {3.3, load("ko"), 262, 18}, {4.4, load("en"), 334, 18}, {5.6, load("cheat"), 406, 18}}
	last := len(steps) - 1
	back := backdrop("menu", 100, Cam{z: .74, cx: .45, yaw: .3})
	return func(f Frame, t float64, n int) {
		copy(f, back)
		k := 0
		for k+1 < len(steps) && t >= steps[k+1].at {
			k++
		}
		panel(f, x0-4, y0-4, x0+w+4, y0+h+4, 2, rgb{.34, .34, .40})
		paste(f, steps[k].img, w, h, x0, y0)
		px, py := steps[k].x, steps[k].y
		if k+1 < len(steps) {
			next := steps[k+1]
			g := ease((t - next.at + .6) / .48)
			px, py = px+(next.x-px)*g, py+(next.y-py)*g
		} else { // 最後停在作弊視窗的按鈕上
			g := ease((t - steps[k].at - .4) / .6)
			px, py = px+(560-px)*g, py+(392-py)*g
		}
		if t > steps[last].at+1.2 { // 切到近景，放大兩倍，看得清楚每個選項
			for y := 0; y < h; y++ {
				for x := 0; x < w; x++ {
					a, b := ((y+y0)*W+x0+x)*3, ((y/2+h/4+16)*w+x/2+w/4)*3
					copy(f[a:a+3], steps[last].img[b:b+3])
				}
			}
			px, py = (px-w/4)*2, (py-h/4-16)*2
		}
		pointer(f, x0+px, y0+py)
		Tape{.55, .45 * pulse(t, 0, .3), 0}.apply(f, n)
		at := steps[last].at
		if t < at {
			caption(f, []string{"工具列一按就換，不必重開"}, t-.2, at-.2)
		} else {
			caption(f, []string{"想輕鬆一點，還有作弊選項"}, t-at-.1, seconds-at-.1)
		}
	}
}

// 手機版：模擬器的截圖，放進一支手機的外框，從右邊滑進來，在設定裡點過四種語言。
func phone(seconds float64) drawer {
	const w, h = 1440, 648
	load := func(name string) []float32 {
		img, err := loadImage("/promo/phone-" + name + ".png")
		if err != nil {
			panic(err)
		}
		return pixels(img, w, h)
	}
	steps := []struct {
		at   float64
		img  []float32
		x, y float64 // 換成這張之前，手指點的位置，截圖的座標是 2400×1080
	}{{0, load("game"), 0, 0}, {1.5, load("tw"), 2200, 311}, {2.4, load("cn"), 1263, 272}, {3.3, load("ja"), 1567, 272}, {4.2, load("ko"), 1034, 409}}
	back := backdrop("market", 120, Cam{z: .74, cx: -.45, yaw: -.3})
	return func(f Frame, t float64, n int) {
		copy(f, back)
		k := 0
		for k+1 < len(steps) && t >= steps[k+1].at {
			k++
		}
		x, y := 240+int(W*(1-easeOut(t/.7))), 96+int(6*math.Sin(t*1.1))
		if x < W-w-60 {
			panel(f, x-64, y-26, x+w+64, y+h+26, 60, rgb{.30, .30, .34})
			panel(f, x-60, y-22, x+w+60, y+h+22, 56, rgb{.075, .075, .09})
			paste(f, steps[k].img, w, h, x, y)
		} else {
			slide(f, steps[k].img, w, h, x, y)
		}
		for _, s := range steps[1:] { // 手指點下去的圓點
			if d := t - s.at + .18; d > 0 && d < .42 {
				dot(f, float64(x)+s.x*w/2400, float64(y)+s.y*h/1080, 20+46*d, float32(1-d/.42)*.75)
			}
		}
		Tape{.55, 0, 0}.apply(f, n)
		caption(f, []string{"Windows、Linux、macOS、Android、iPhone", "手機也一樣，點一下就換"}, t-.5, seconds-.5)
	}
}

// dot 是一個半透明的圓。
func dot(f Frame, cx, cy, r float64, a float32) {
	for y := max(int(cy-r), 0); y < min(int(cy+r)+1, H); y++ {
		for x := max(int(cx-r), 0); x < min(int(cx+r)+1, W); x++ {
			if d := math.Hypot(float64(x)-cx, float64(y)-cy); d < r {
				i := (y*W + x) * 3
				for k := range 3 {
					f[i+k] += (1 - f[i+k]) * a
				}
			}
		}
	}
}

// slide 畫還有一部分在畫面外的手機。
func slide(f Frame, p []float32, w, h, x0, y0 int) {
	panel(f, x0-64, y0-26, x0+w+64, y0+h+26, 60, rgb{.30, .30, .34})
	panel(f, x0-60, y0-22, x0+w+60, y0+h+22, 56, rgb{.075, .075, .09})
	for y := 0; y < h; y++ {
		if n := min(w, W-x0); n > 0 {
			copy(f[((y+y0)*W+x0)*3:((y+y0)*W+x0+n)*3], p[y*w*3:(y*w+n)*3])
		}
	}
}

// 結尾：標題的四種寫法輪流轉過，選單的位置換成下載資訊，一行一行打出來，然後關機。
func ending(seconds float64) drawer {
	c := open("menu")
	var bases [][]float32
	for _, ch := range channels {
		base := c.raw(ch.lang, 120)
		for y := 182; y < 328; y++ { // 選單在旗子右邊
			for x := 132; x < TW; x++ {
				i := (y*TW + x) * 3
				base[i], base[i+1], base[i+2] = 0, 0, 0
			}
		}
		bases = append(bases, base)
	}
	order, cuts := []int{0, 1, 2, 3, 0}, []float64{0, 1.6, 3.0, 4.4, 5.8}
	type piece struct {
		s, lang string
	}
	rows := []struct {
		parts []piece
		k, y  int
		at    float64
		c     rgb
	}{
		{[]piece{{"繁體中文　", ""}, {"简体中文", ""}}, 2, 186, .5, rgb{1, .90, .42}},
		{[]piece{{"日本語　", "ja"}, {"한국어　", ""}, {"免費下載", ""}}, 2, 220, 1.3, rgb{1, .90, .42}},
		{[]piece{{"github.com/wicanr2/uukrul-cht", ""}}, 2, 256, 2.3, rgb{.60, .92, 1}},
		{[]piece{{"不含原版遊戲，請自備合法取得的檔案", ""}}, 1, 292, 3.6, rgb{.92, .92, .92}},
		{[]piece{{"譯文由 AI 翻譯，歡迎指正。原版沒有聲音，影片也沒有", ""}}, 1, 311, 4.4, rgb{.62, .62, .66}},
	}
	off := seconds - 1.1
	return func(f Frame, t float64, n int) {
		k, in := onAir(cuts, t)
		p := append([]float32(nil), bases[order[k]]...)
		if in >= 0 && in < burst { // 只有標題那一塊閃，下面的字留著
			snow(p, n, 0, 182)
		}
		for _, r := range rows {
			left, x := int((t-r.at)*26), 0
			for _, q := range r.parts {
				x += textIn(fontOf(q.lang), q.s, r.k).w
			}
			x = 384 - x/2
			for _, q := range r.parts {
				if left <= 0 {
					break
				}
				s := []rune(q.s)
				textIn(fontOf(q.lang), string(s[:min(left, len(s))]), r.k).draw(p, TW, TH, x, r.y, r.c, 1)
				x += textIn(fontOf(q.lang), q.s, r.k).w
				left -= len(s)
			}
		}
		power := 1.0
		if t > off {
			power = math.Max(math.Pow(1-(t-off)/.4, 3), 0)
		}
		crt(f, newTex(p), aim(.99, 320, 200).to(aim(.90, 320, 200), ease(t/seconds)), t, Opt{power: power})
		Tape{1, .6 * pulse(t, 0, .3), 0}.apply(f, n)
		if t > off-.9 {
			osd(f, 0, "STOP ■", "")
		}
	}
}

// 取名：三種輸入法各打一個名字。
func naming(seconds float64) drawer {
	list := []struct {
		c     *clip
		start float64
	}{{open("name"), 40}, {open("name-ja"), 40}, {open("name-ko"), 40}}
	each := seconds / float64(len(list))
	a, b := aim(2.2, 215, 262), aim(1.8, 230, 240)
	return func(f Frame, t float64, n int) {
		k := min(int(t/each), len(list)-1)
		in := t - each*float64(k)
		frame := list[k].start + in*FPS*1.35
		tex := list[k].c.at("zh", frame)
		if k > 0 && in < .45 {
			tex = newTex(tuned(list[k].c.raw("zh", frame), in, n))
		}
		crt(f, tex, a.to(b, ease(t/seconds)), t, Opt{power: 1})
		Tape{1, .5 * pulse(t, 0, .3), 0}.apply(f, n)
		caption(f, []string{"桌面版可以用輸入法替隊員取名", "中文、日文、韓文都行"}, t-.3, seconds-.3)
	}
}

var shots = []shot{
	{"倒帶", 3.8, rewind},
	{"開機", 6.8, powerOn},
	{"英文選單", 3.2, english},
	{"快轉換成中文", 5.2, forward},
	{"轉台", 6.7, zap},
	{"走進迷宮", 6.0, play{clip: "walk", start: 6, speed: 1.15, a: aim(.98, 330, 205).turn(.15, 0, -.010), b: aim(1.62, 262, 205), tearIn: .5,
		lines: []string{"議會派出四個新手，從密道走進廢棄的山城"}}.make},
	{"聖所、商店、陵墓", 7.2, places},
	{"微距", 6.0, macro},
	{"戰鬥停格", 9.4, combat},
	{"四台並排", 6.4, quad},
	{"左右對照", 5.8, split},
	{"符文", 5.6, play{clip: "rune", start: 62, speed: .85, a: aim(1.06, 330, 268).turn(.10, 0, 0), b: aim(1.50, 360, 322), focus: 12,
		lines: []string{"符文解出幾個字母，中文就露出幾分"}}.make},
	{"路標", 4.6, drawing},
	{"取名", 6.6, naming},
	{"電視牆", 6.8, wall},
	{"工具列", 8.6, toolbar},
	{"手機", 6.0, phone},
	{"結尾", 9.6, ending},
}
