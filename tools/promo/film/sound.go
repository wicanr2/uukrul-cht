// SPDX-License-Identifier: LicenseRef-RRSAL-1.0

package main

import (
	"bufio"
	"encoding/binary"
	"fmt"
	"math"
	"os"
	"strconv"
	"strings"
)

// 原版遊戲沒有聲音（docs/re/006）。這裡的配樂是 CC0 的曲子，來源見 tools/promo/make.sh；
// 音效是影片裡那台電視、錄影機與滑鼠的聲音，由程式產生，不是遊戲音效。旁白由 tools/promo/voice.sh 合成。
const rate = 48000

type stereo [][2]float32

func at(seconds float64) int { return int(seconds * rate) }

// loadSound 讀 48 kHz、雙聲道、32 位元浮點的裸資料。
func loadSound(path string) (stereo, error) {
	b, err := os.ReadFile(path)
	if err != nil {
		return nil, err
	}
	out := make(stereo, len(b)/8)
	for i := range out {
		for c := range 2 {
			out[i][c] = math.Float32frombits(binary.LittleEndian.Uint32(b[i*8+c*4:]))
		}
	}
	return out, nil
}

func saveSound(path string, s stereo) error {
	f, err := os.Create(path)
	if err != nil {
		return err
	}
	defer f.Close()
	w := bufio.NewWriterSize(f, 1<<20)
	if err := binary.Write(w, binary.LittleEndian, [][2]float32(s)); err != nil {
		return err
	}
	return w.Flush()
}

// shotAt 回某個鏡頭在整支影片的開頭與長度。
func shotAt(name string) (start, seconds float64) {
	for _, s := range shots {
		if s.name == name {
			return start, s.seconds
		}
		start += s.seconds
	}
	panic("沒有鏡頭 " + name)
}

// music 把曲子從 from 放到 to，頭尾淡入淡出。
func (m stereo) music(src stereo, from, to, gain, in, out float64) {
	n := at(to - from)
	for i := 0; i < n && at(from)+i < len(m); i++ {
		t := float64(i) / rate
		g := float32(gain * ease(t/max(in, .001)) * ease((to-from-t)/max(out, .001)))
		for c := range 2 {
			m[at(from)+i][c] += src[i%len(src)][c] * g
		}
	}
}

// scrub 是帶子快轉或倒帶時聽得到的聲音：曲子用好幾倍的速度放，倒帶就反著放。
func (m stereo) scrub(src stereo, from, to, skip, speed, gain float64) {
	pos, n := skip*rate, at(to-from)
	for i := 0; i < n; i++ {
		t := float64(i) / rate
		v := speed * (.35 + .65*ease(t/.35)) * (1 + .04*math.Sin(t*31))
		pos += v
		k := (int(pos)%len(src) + len(src)) % len(src)
		g := float32(gain * ease(t/.08) * ease((to-from-t)/.05))
		for c := range 2 {
			m[at(from)+i][c] += src[k][c] * g
		}
	}
}

// noise 是一段雜訊。low、high 是頻率範圍，shape 是音量隨時間的變化，t 從 0 到 1。
func (m stereo) noise(from, seconds, gain, low, high float64, shape func(t float64) float64) {
	r := rng(uint64(from*1000) + 77)
	a, b := 1-math.Exp(-2*math.Pi*high/rate), 1-math.Exp(-2*math.Pi*low/rate)
	var hi, lo [2]float64
	n := at(seconds)
	for i := 0; i < n; i++ {
		k := at(from) + i
		if k < 0 || k >= len(m) {
			continue
		}
		g := gain * shape(float64(i)/float64(n))
		for c := range 2 {
			x := float64(r.unit())*2 - 1
			hi[c] += (x - hi[c]) * a
			lo[c] += (hi[c] - lo[c]) * b
			m[k][c] += float32((hi[c] - lo[c]) * g)
		}
	}
}

// tone 是一個音，頻率從 f0 滑到 f1。
func (m stereo) tone(from, seconds, gain, f0, f1 float64, shape func(t float64) float64) {
	phase, n := 0.0, at(seconds)
	for i := 0; i < n && at(from)+i < len(m); i++ {
		t := float64(i) / float64(n)
		phase += 2 * math.Pi * f0 * math.Pow(f1/f0, t) / rate
		v := float32(math.Sin(phase) * gain * shape(t))
		m[at(from)+i][0] += v
		m[at(from)+i][1] += v
	}
}

func decay(k float64) func(float64) float64 {
	return func(t float64) float64 { return ease(t*200) * math.Exp(-t*k) * ease((1-t)*8) }
}

func flat(t float64) float64 { return ease(t*20) * ease((1-t)*20) }

// 各種小聲音。
func (m stereo) static(t float64) { m.noise(t, burst, .34, 300, 9000, flat) } // 轉台的雪花
func (m stereo) clunk(t float64) { // 錄影機的機械聲
	m.tone(t, .14, .42, 130, 55, decay(7))
	m.noise(t, .05, .40, 900, 6000, decay(6))
	m.noise(t+.07, .04, .20, 1500, 7000, decay(6))
}
func (m stereo) click(t float64) { // 滑鼠
	m.noise(t, .012, .75, 1800, 9000, decay(5))
	m.noise(t+.075, .010, .45, 2200, 9000, decay(5))
}
func (m stereo) tap(t float64) { // 手指點螢幕
	m.tone(t, .08, .55, 900, 300, decay(5))
	m.noise(t, .020, .80, 1500, 8000, decay(5))
}
func (m stereo) key(t float64, k int) { // 打字
	r := rng(uint64(k)*31 + 9)
	m.noise(t, .016+.006*float64(r.unit()), .22+.10*float64(r.unit()), 1200, 6500, decay(5))
}
func (m stereo) powerOn(t float64) { // 開關、消磁的嗡聲，再來是高壓的嘶聲
	m.clunk(t)
	m.tone(t+.03, .9, .30, 62, 58, decay(4))
	m.tone(t+.03, .8, .12, 121, 118, decay(4))
	m.noise(t+.05, 1.0, .10, 3000, 12000, decay(3))
}
func (m stereo) powerOff(t float64) {
	m.clunk(t)
	m.tone(t+.02, .34, .20, 2600, 70, decay(3))
	m.noise(t+.05, .5, .10, 2500, 11000, decay(5))
}

// muffle 把一段的音樂悶住，像隔著牆，頭尾平順接回去。
func (m stereo) muffle(from, to float64) {
	a := float32(1 - math.Exp(-2*math.Pi*420.0/rate))
	var x, y [2]float32
	for i := at(from); i < at(to) && i < len(m); i++ {
		t := float64(i)/rate - from
		k := float32(ease(t/.10) * ease((to-from-t)/.10))
		for c := range 2 {
			x[c] += (m[i][c] - x[c]) * a
			y[c] += (x[c] - y[c]) * a
			m[i][c] += (y[c]*.55 - m[i][c]) * k
		}
	}
}

// duck 把一段壓低，讓蓋在上面的聲音聽得清楚。ramp 是前後各用多久退下與回來。
func (m stereo) duck(from, to, level, ramp float64) {
	for i := max(at(from-ramp), 0); i < at(to+ramp) && i < len(m); i++ {
		t := float64(i) / rate
		k := ease((t-from+ramp)/ramp) * ease((to+ramp-t)/ramp)
		g := float32(1 - (1-level)*k)
		m[i][0] *= g
		m[i][1] *= g
	}
}

// soundtrack 照分鏡表排出整支影片的聲音。dir 裡是解碼過的曲子。
func soundtrack(dir string) (stereo, error) {
	total := 0.0
	for _, s := range shots {
		total += s.seconds
	}
	song := map[string]stereo{}
	for _, name := range []string{"dungeon-ambience", "rpgchip01_title_screen", "rpgchip06_dungeon", "rpgchip13_battle_1", "rpgchip07_the_shrine_of_mysteries", "rpgchip11_airship"} {
		s, err := loadSound(dir + "/" + name + ".f32")
		if err != nil {
			return nil, err
		}
		song[name] = s
	}
	start := func(name string) float64 { s, _ := shotAt(name); return s }
	bed, fx := make(stereo, at(total)), make(stereo, at(total))
	title := song["rpgchip01_title_screen"]

	rewound := start("開機") - stopBefore
	on, change := start("開機")+onAt, start("快轉換成中文")+zhAt
	seek := start("快轉換成中文") + ffAt
	walk, fight, sage, name, end := start("走進迷宮"), start("戰鬥停格"), start("四台並排"), start("取名"), start("結尾")
	live := start("實玩：探索")
	during := func(frame float64) float64 { return live + playTime(frame) } // 實際遊玩的某一格在影片的第幾秒
	resume, off := fight+pauseEnd, total-offBefore

	// 配樂。每首照量到的響度調到差不多大
	bed.scrub(title, 0, rewound, 50, -6, .20)
	bed.music(song["dungeon-ambience"][at(1.2):], on+.3, seek, 5.2, 1.2, .1)
	bed.scrub(title, seek, change, 8, 7, .20)
	bed.music(title, change, walk+.3, .42, .02, .5)
	bed.music(song["rpgchip06_dungeon"], walk, fight+.2, .46, .15, .3)
	bed.music(song["rpgchip13_battle_1"], fight, sage+.2, .62, .02, .3)
	bed.music(song["rpgchip07_the_shrine_of_mysteries"], sage, live+.3, .44, .15, .5)
	bed.music(song["rpgchip06_dungeon"], live, during(1084)+.2, .46, .15, .2)
	bed.music(song["rpgchip13_battle_1"], during(1084), during(skipFrom), .54, .02, .1)
	bed.scrub(song["rpgchip13_battle_1"], during(skipFrom), during(skipTo), 40, 7, .20)
	bed.music(song["rpgchip13_battle_1"][at(60):], during(skipTo), during(winAt)+.2, .54, .05, .3)
	bed.music(song["rpgchip06_dungeon"], during(winAt), name+.3, .46, .3, .5)
	bed.music(song["rpgchip11_airship"], name, end+.2, .38, .1, .4)
	bed.music(title, end, off, .42, .02, .08)
	bed.muffle(fight+pauseAt, resume)

	// 音效
	fx.noise(0, rewound, .10, 500, 5000, flat)
	fx.clunk(rewound)
	fx.powerOn(on)
	fx.clunk(seek - .05)
	fx.noise(seek, change-seek, .10, 500, 5000, flat)
	fx.clunk(change)
	burstAt := func(t float64) {
		bed.duck(t, t+burst, .15, .04)
		fx.static(t)
	}
	for _, t := range zapCuts[1:] {
		burstAt(start("轉台") + t)
	}
	fx.clunk(fight + pauseAt)
	for k := 1; k < len(channels); k++ {
		burstAt(fight + pauseAt + pauseEach*float64(k))
	}
	fx.clunk(resume)
	fx.noise(resume, sage-resume, .06, 500, 5000, flat)
	keys, _, _ := scene("play")
	for i, k := range keys {
		if k.frame >= playFrom && (k.frame < skipFrom || k.frame > skipTo) {
			fx.key(during(float64(k.frame)), i)
		}
	}
	fx.clunk(during(skipFrom) - .05)
	fx.noise(during(skipFrom), skipSeconds, .08, 500, 5000, flat)
	fx.clunk(during(skipTo))
	_, naming := shotAt("取名")
	for k := range 3 {
		t := name + naming/3*float64(k)
		if k > 0 {
			burstAt(t)
		}
		for i, d := range []float64{.27, .77, 1.26} { // 三個字在錄影裡出現的時間
			fx.key(t+d, k*3+i)
		}
	}
	for _, t := range barClicks {
		fx.click(start("工具列") + t)
	}
	for _, t := range phoneTaps {
		tap := start("手機") + t - .1
		bed.duck(tap, tap+.08, .45, .04)
		fx.tap(tap)
	}
	for _, t := range endCuts[1:] {
		burstAt(end + t)
	}
	for r, row := range endRows {
		n := 0
		for _, p := range row.parts {
			n += len([]rune(p.s))
		}
		for i := 0; i < n; i += 2 { // 每個字都響太密，隔一個響一下
			fx.key(end+row.at+float64(i+1)/typeSpeed, r*100+i)
		}
	}
	fx.powerOff(off)
	fx.noise(on, off-on, .006, 800, 9000, flat) // 帶子的底噪

	said, err := narrate(dir, bed, fx)
	if err != nil {
		return nil, err
	}
	for i := range bed {
		for c := range 2 {
			bed[i][c] += fx[i][c] + said[i][c]
		}
	}
	return bed, nil
}

// narrate 照 narration.tsv 把旁白放到各鏡頭，說話時把配樂與音效壓低。
// 旁白超出給它的時間就報錯，不讓它拖到下一個鏡頭。
func narrate(dir string, bed, fx stereo) (stereo, error) {
	raw, err := os.ReadFile("/narration.tsv")
	if err != nil {
		return nil, err
	}
	said := make(stereo, len(bed))
	for n, line := range strings.Split(strings.TrimSpace(string(raw)), "\n")[1:] {
		f := strings.Split(line, "\t")
		from, err1 := strconv.ParseFloat(f[1], 64)
		to, err2 := strconv.ParseFloat(f[2], 64)
		if err1 != nil || err2 != nil {
			return nil, fmt.Errorf("narration.tsv 第 %d 句的時間不對", n)
		}
		v, err := loadSound(fmt.Sprintf("%s/voice-%02d.f32", dir, n))
		if err != nil {
			return nil, err
		}
		start, seconds := shotAt(f[0])
		length := float64(len(v)) / rate
		if from+length > to+.05 || to > seconds {
			return nil, fmt.Errorf("第 %d 句 %.2f 秒，放不進 %s 的 %.2f 到 %.2f 秒", n, length, f[0], from, to)
		}
		t := start + from
		fmt.Printf("%02d %6.2f 到 %6.2f %s\n", n, t, t+length, f[3])
		bed.duck(t, t+length, .28, .22)
		fx.duck(t, t+length, .55, .10)
		said.music(v, t, t+length, 1, .005, .02)
	}
	return said, nil
}
