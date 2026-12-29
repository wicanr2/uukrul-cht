// SPDX-License-Identifier: LicenseRef-RRSAL-1.0

package main

import (
	"bufio"
	"fmt"
	"math"
	"os"
	"strconv"
	"strings"
)

// 固定的亂數，重算時每一格都相同。
type rng uint64

func (r *rng) next() uint64 {
	*r += 0x9e3779b97f4a7c15
	z := uint64(*r)
	z = (z ^ z>>30) * 0xbf58476d1ce4e5b9
	z = (z ^ z>>27) * 0x94d049bb133111eb
	return z ^ z>>31
}
func (r *rng) unit() float32 { return float32(r.next()>>40) / (1 << 24) }

const grainLen = 1 << 18

// 錄影帶的雜訊是橫向拖長的，所以相鄰幾點取平均。
var grain = func() []float32 {
	r := rng(1990)
	raw, out := make([]float32, grainLen), make([]float32, grainLen)
	for i := range raw {
		raw[i] = r.unit() + r.unit() + r.unit() + r.unit() - 2
	}
	for i := range out {
		out[i] = (raw[i] + raw[(i+1)%grainLen] + raw[(i+2)%grainLen]) * .75
	}
	return out
}()

// Tape 是錄影帶的狀況：level 是平常的質感，tear 是畫面撕裂，search 是快轉或倒帶時的雜訊帶。
type Tape struct{ level, tear, search float64 }

func (tp Tape) apply(f Frame, n int) {
	level, tear, search := float32(tp.level), float32(tp.tear), float32(tp.search)
	var yy, ii, qq [W]float32
	r := rng(uint64(n)*7919 + 17)
	bandAt := float64(n * 79 % H)
	line := n * 7 % (H * 4) // 慢慢往下走的跟蹤線
	drop := map[int][2]int{}
	for k := 0; k < int(level*1.5+tear*14+search*10); k++ { // 掉磁粉的白點
		if r.unit() < .45 {
			drop[int(r.unit()*H)] = [2]int{int(r.unit() * W), 20 + int(r.unit()*130)}
		}
	}
	for y := 0; y < H; y++ {
		row := f[y*W*3 : (y+1)*W*3]
		shift, noise := 0, float32(0)
		if tear > 0 {
			wave := math.Sin(float64(y)*.014+float64(n)*.9)*90 + math.Sin(float64(y)*.113+float64(n)*2.3)*30
			band := math.Exp(-sq64((float64(y)-bandAt)/90)) * 240
			shift += int((wave + band) * float64(tear))
			noise += tear * .10
		}
		if search > 0 { // 四條雜訊帶往上爬，帶子附近的畫面歪掉
			p := math.Mod(float64(y)+float64(n)*23, H/3.4)
			b := float32(math.Exp(-sq64((p - 80) / 30)))
			shift += int(b*70*search) + int(math.Sin(float64(y)*.05+float64(n))*5*float64(search))
			noise += b * .85 * search
		}
		if tail := y - (H - 12); tail > 0 { // 磁頭切換處，最底下幾條線是歪的
			shift += tail*9 + int(r.unit()*30)
			noise += .12 * level
		}
		off := int(r.next() % grainLen)
		for x := 0; x < W; x++ {
			s := x - shift
			for s < 0 {
				s += W
			}
			for s >= W {
				s -= W
			}
			a, b, c := row[s*3], row[s*3+1], row[s*3+2]
			yy[x] = .299*a + .587*b + .114*c
			ii[x] = .596*a - .274*b - .322*c
			qq[x] = .211*a - .523*b + .312*c
		}
		// 彩度的頻寬比亮度窄，顏色會往右滲
		smear(&ii, 5+int(4*level), 3)
		smear(&qq, 5+int(4*level), 3)
		amp := .020*level + .06*tear
		dx, has := drop[y]
		for x := 0; x < W; x++ {
			g := grain[(off+x)&(grainLen-1)]
			l := yy[x]
			if x > 2 && x < W-3 {
				l += .22 * level * (yy[x] - (yy[x-3]+yy[x+3])/2) // 銳化過頭的白邊
			}
			l += g * amp
			i, q := ii[x], qq[x]
			if noise > 0 {
				k := min(noise, .92)
				l = l*(1-k) + (.42+g*.55)*k
				i, q = i*(1-k), q*(1-k)
			}
			if y >= line && y < line+4 {
				l = l*.75 + .13*level
			}
			if has && x >= dx[0] && x < dx[0]+dx[1] {
				l = max(l, .85*(1-float32(x-dx[0])/float32(dx[1])))
			}
			row[x*3] = l + .956*i + .621*q
			row[x*3+1] = l - .272*i - .647*q
			row[x*3+2] = l - 1.106*i + 1.703*q
		}
	}
}

func sq64(x float64) float64 { return x * x }

func smear(v *[W]float32, radius, delay int) {
	var out [W]float32
	var s float32
	for i := -radius; i <= radius; i++ {
		s += v[clampi(i-delay, 0, W-1)]
	}
	n := float32(2*radius + 1)
	for x := 0; x < W; x++ {
		out[x] = s / n
		s += v[clampi(x+radius+1-delay, 0, W-1)] - v[clampi(x-radius-delay, 0, W-1)]
	}
	*v = out
}

// Mask 是一行字的點陣。
type Mask struct {
	w, h int
	on   []bool
}

var (
	glyphs   = map[rune]string{}
	glyphsJA = map[rune]string{} // 日文的漢字字形
)

func loadFont(path string, glyphs map[rune]string) error {
	f, err := os.Open(path)
	if err != nil {
		return err
	}
	defer f.Close()
	s := bufio.NewScanner(f)
	for s.Scan() {
		code, bits, ok := strings.Cut(strings.TrimSpace(s.Text()), ":")
		if !ok {
			continue
		}
		n, err := strconv.ParseUint(code, 16, 32)
		if err != nil {
			return err
		}
		glyphs[rune(n)] = bits
	}
	return s.Err()
}

// text 是 GNU Unifont 的點陣字，放大 k 倍。
func text(s string, k int) Mask { return textIn(glyphs, s, k) }

func textIn(glyphs map[rune]string, s string, k int) Mask {
	type cell struct {
		w    int
		rows [16]uint64
	}
	var cells []cell
	w := 0
	for _, ch := range s {
		bits, ok := glyphs[ch]
		if !ok {
			panic(fmt.Sprintf("字型沒有 %q", ch))
		}
		c := cell{w: len(bits) / 4}
		for i := range c.rows {
			c.rows[i], _ = strconv.ParseUint(bits[i*c.w/4:(i+1)*c.w/4], 16, 32)
		}
		cells = append(cells, c)
		w += c.w
	}
	m := Mask{w * k, 16 * k, make([]bool, w*k*16*k)}
	x0 := 0
	for _, c := range cells {
		for y := 0; y < 16*k; y++ {
			for x := 0; x < c.w*k; x++ {
				m.on[y*m.w+x0+x] = c.rows[y/k]>>(c.w-1-x/k)&1 == 1
			}
		}
		x0 += c.w * k
	}
	return m
}

// draw 把字畫到寬 w、高 h 的圖上。
func (m Mask) draw(p []float32, w, h, x, y int, c rgb, a float32) {
	for j := max(0, -y); j < m.h && y+j < h; j++ {
		for i := max(0, -x); i < m.w && x+i < w; i++ {
			if m.on[j*m.w+i] {
				o := ((y+j)*w + x + i) * 3
				for k := range c {
					p[o+k] += (c[k] - p[o+k]) * a
				}
			}
		}
	}
}

// put 畫到成品上，外圍描黑邊。
func (m Mask) put(f Frame, x, y int, c rgb, a float32) {
	edge := Mask{m.w + 8, m.h + 8, make([]bool, (m.w+8)*(m.h+8))}
	for j := 0; j < m.h; j++ {
		for i := 0; i < m.w; i++ {
			if m.on[j*m.w+i] {
				for dy := 0; dy <= 8; dy += 4 {
					for dx := 0; dx <= 8; dx += 4 {
						edge.on[(j+dy)*edge.w+i+dx] = true
					}
				}
			}
		}
	}
	edge.draw(f, W, H, x-4, y-4, rgb{0, 0, 0}, a*.85)
	m.draw(f, W, H, x, y, c, a)
}

// osd 是錄影機疊在畫面上的字：左上角的動作、右上角的年份。
func osd(f Frame, t float64, word, year string) {
	white := rgb{.94, .96, .94}
	if word != "" && int(t*1.7)%5 != 4 {
		text(word, 4).put(f, 110, 72, white, 1)
	}
	if year != "" {
		m := text(year, 5)
		m.put(f, W-110-m.w, 66, white, 1)
	}
}

// caption 是下方的字幕，底下壓暗，畫面再花也讀得到。
func caption(f Frame, lines []string, t, total float64) { captionIn(f, "", lines, t, total) }

// captionIn 指定字幕的語言，只影響日文的字形。
func captionIn(f Frame, lang string, lines []string, t, total float64) {
	a := float32(ease(t/.35) * ease((total-t)/.35))
	if a <= 0 || len(lines) == 0 {
		return
	}
	const step = 84
	y := H - 52 - step*len(lines)
	top := y - 44
	for r := top; r < H; r++ {
		k := 1 - clamp(float32(r-top)/70)*.86*a
		for i := r * W * 3; i < (r+1)*W*3; i++ {
			f[i] *= k
		}
	}
	for _, s := range lines {
		m := textIn(fontOf(lang), s, 4)
		m.put(f, (W-m.w)/2, y, rgb{1, .955, .72}, a)
		y += step
	}
}
