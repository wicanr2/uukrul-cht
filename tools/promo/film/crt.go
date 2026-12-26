// SPDX-License-Identifier: LicenseRef-RRSAL-1.0

package main

import (
	"image"
	_ "image/png"
	"math"
	"os"
)

// 成品的大小與速度。
const (
	W, H, FPS = 1920, 1080, 30
	TW, TH    = 640, 400 // 遊戲畫面
	GW, GH    = 40, 25   // 輝光
)

type rgb [3]float32

// Frame 是一格成品，每點三個 0 到 1 的值。
type Frame []float32

func newFrame() Frame { return make(Frame, W*H*3) }

func (f Frame) fill(c rgb) {
	for i := 0; i < len(f); i += 3 {
		f[i], f[i+1], f[i+2] = c[0], c[1], c[2]
	}
}

func (f Frame) scale(k float32) {
	for i := range f {
		f[i] *= k
	}
}

// Tex 是一格遊戲畫面，附兩層縮小圖與模糊過的輝光。
type Tex struct {
	mip  [3][]float32
	glow []float32
}

func newTex(p []float32) *Tex {
	t := &Tex{}
	t.mip[0] = p
	w, h := TW, TH
	for l := 1; l < 3; l++ {
		src, dst := t.mip[l-1], make([]float32, w/2*(h/2)*3)
		for y := 0; y < h/2; y++ {
			for x := 0; x < w/2; x++ {
				a, b := (y*2*w+x*2)*3, ((y*2+1)*w+x*2)*3
				for c := 0; c < 3; c++ {
					dst[(y*(w/2)+x)*3+c] = (src[a+c] + src[a+3+c] + src[b+c] + src[b+3+c]) / 4
				}
			}
		}
		t.mip[l] = dst
		w, h = w/2, h/2
	}
	g := make([]float32, GW*GH*3)
	for y := 0; y < 100; y++ {
		for x := 0; x < 160; x++ {
			for c := 0; c < 3; c++ {
				g[(y/4*GW+x/4)*3+c] += t.mip[2][(y*160+x)*3+c] / 16
			}
		}
	}
	for i := 0; i < 3; i++ {
		g = blurSmall(g)
	}
	// 先放大成 320×200，畫的時候直接取最近的一點
	t.glow = make([]float32, 320*200*3)
	for y := 0; y < 200; y++ {
		for x := 0; x < 320; x++ {
			c := bilinear(g, GW, GH, (float32(x)+.5)/320*GW, (float32(y)+.5)/200*GH, 1)
			copy(t.glow[(y*320+x)*3:], c[:])
		}
	}
	return t
}

func blurSmall(g []float32) []float32 {
	out := make([]float32, len(g))
	for y := 0; y < GH; y++ {
		for x := 0; x < GW; x++ {
			for c := 0; c < 3; c++ {
				var s float32
				for dy := -1; dy <= 1; dy++ {
					for dx := -1; dx <= 1; dx++ {
						s += g[(clampi(y+dy, 0, GH-1)*GW+clampi(x+dx, 0, GW-1))*3+c]
					}
				}
				out[(y*GW+x)*3+c] = s / 9
			}
		}
	}
	return out
}

// bilinear 取一點。sharp 大於 1 時，點與點之間的過渡變窄，邊緣較利。
func bilinear(p []float32, w, h int, x, y, sharp float32) rgb {
	x -= .5
	y -= .5
	fx, fy := floor(x), floor(y)
	ax, ay := x-fx, y-fy
	if sharp > 1 {
		ax, ay = clamp((ax-.5)*sharp+.5), clamp((ay-.5)*sharp+.5)
	}
	x0, y0 := clampi(int(fx), 0, w-1), clampi(int(fy), 0, h-1)
	x1, y1 := min(x0+1, w-1), min(y0+1, h-1)
	if fx < 0 {
		x1 = 0
	}
	if fy < 0 {
		y1 = 0
	}
	a, b, c, d := (y0*w+x0)*3, (y0*w+x1)*3, (y1*w+x0)*3, (y1*w+x1)*3
	var out rgb
	for i := 0; i < 3; i++ {
		top := p[a+i] + (p[b+i]-p[a+i])*ax
		bot := p[c+i] + (p[d+i]-p[c+i])*ax
		out[i] = top + (bot-top)*ay
	}
	return out
}

func loadImage(path string) (image.Image, error) {
	f, err := os.Open(path)
	if err != nil {
		return nil, err
	}
	defer f.Close()
	img, _, err := image.Decode(f)
	return img, err
}

// pixels 把圖縮放成 w×h。縮小時取平均。
func pixels(img image.Image, w, h int) []float32 {
	b := img.Bounds()
	src := make([]float32, b.Dx()*b.Dy()*3)
	at := func(x, y int) (r, g, b, a uint32) { return img.At(x, y).RGBA() }
	if p, ok := img.(*image.Paletted); ok {
		var pal [256][4]uint32
		for i, c := range p.Palette {
			pal[i][0], pal[i][1], pal[i][2], pal[i][3] = c.RGBA()
		}
		at = func(x, y int) (r, g, b, a uint32) {
			c := &pal[p.Pix[p.PixOffset(x, y)]]
			return c[0], c[1], c[2], c[3]
		}
	} else if p, ok := img.(*image.RGBA); ok {
		at = func(x, y int) (r, g, b, a uint32) {
			c := p.Pix[p.PixOffset(x, y):]
			return uint32(c[0]) * 257, uint32(c[1]) * 257, uint32(c[2]) * 257, 65535
		}
	}
	i := 0
	for y := b.Min.Y; y < b.Max.Y; y++ {
		for x := b.Min.X; x < b.Max.X; x++ {
			r, g, bl, _ := at(x, y)
			src[i], src[i+1], src[i+2] = float32(r)/65535, float32(g)/65535, float32(bl)/65535
			i += 3
		}
	}
	if b.Dx() == w && b.Dy() == h {
		return src
	}
	out := make([]float32, w*h*3)
	const n = 3 // 每點取 3×3 個樣本
	for y := 0; y < h; y++ {
		for x := 0; x < w; x++ {
			var s rgb
			for j := 0; j < n; j++ {
				for k := 0; k < n; k++ {
					c := bilinear(src, b.Dx(), b.Dy(), (float32(x)+(float32(k)+.5)/n)*float32(b.Dx())/float32(w), (float32(y)+(float32(j)+.5)/n)*float32(b.Dy())/float32(h), 1)
					s[0], s[1], s[2] = s[0]+c[0], s[1]+c[1], s[2]+c[2]
				}
			}
			for c := 0; c < 3; c++ {
				out[(y*w+x)*3+c] = s[c] / (n * n)
			}
		}
	}
	return out
}

// Cam 是攝影機。z 為 1 時螢幕約佔畫面高的八成八，cx、cy 是瞄準的位置。
type Cam struct{ z, cx, cy, yaw, pitch, roll float64 }

func (a Cam) to(b Cam, t float64) Cam {
	m := func(p, q float64) float64 { return p + (q-p)*t }
	// 遠近用等比，推拉的速度看起來才平均
	return Cam{a.z * math.Pow(b.z/a.z, t), m(a.cx, b.cx), m(a.cy, b.cy), m(a.yaw, b.yaw), m(a.pitch, b.pitch), m(a.roll, b.roll)}
}

// Spot 把一塊以外的地方壓暗，座標是遊戲畫面的點。
type Spot struct {
	x0, y0, x1, y1 float32
	a              float32
}

type Opt struct {
	power float64 // 1 是全開；開關機時由 0 到 1
	still bool    // 腳架，不晃
	spot  *Spot
	wall  func(col, row int) *Tex // 電視牆，回 nil 是沒有那一台
}

// 一台螢幕佔的寬高，電視牆照這個間隔排。
const cellW, cellH = 3.02, 2.42

// crt 從攝影機看一台映像管螢幕，畫進 dst。
func crt(dst Frame, tex *Tex, cam Cam, t float64, o Opt) {
	if !o.still { // 手持的輕微晃動，拉近時跟著變小
		k := .005 / math.Max(cam.z, 1)
		cam.cx += k * (math.Sin(t*1.7) + .5*math.Sin(t*4.1))
		cam.cy += k * (math.Sin(t*1.3+1) + .4*math.Sin(t*3.3))
	}
	z := float32(cam.z)
	cr, sr := float32(math.Cos(cam.roll)), float32(math.Sin(cam.roll))
	ty, tp := float32(math.Tan(cam.yaw)*.55), float32(math.Tan(cam.pitch)*.55)
	ccx, ccy := float32(cam.cx), float32(cam.cy)
	power := float32(o.power)

	level := 0
	if z < .62 {
		level = 1
	}
	if z < .30 {
		level = 2
	}
	mw, mh := TW>>level, TH>>level
	perTexel := 2.38 * z // 一個點佔成品幾點
	sharp := min(max(perTexel*.62, 1), 5)
	macro := smooth((z - 1.7) / 1.3)
	thick := .36 * (1 - macro) * smooth((z-.5)/.35) // 200 線的掃描線
	thin := .50 * macro                             // 拉近才看得到的 400 線
	triad := 1.58 * z
	mask := smooth((triad - 2.4) / 2.6)
	roll := float32(math.Mod(t*.31, 1.6)*2 - 1.6) // 滾動的暗帶
	crisp := 60 * max(z, .5)

	for py := 0; py < H; py++ {
		sy := (float32(py) + .5 - H/2) / (H / 2)
		for px := 0; px < W; px++ {
			sx := (float32(px) + .5 - W/2) / (H / 2)
			x, y := sx*cr+sy*sr, sy*cr-sx*sr
			d := 1 / ((1 + x*ty + y*tp) * z)
			x, y = x*d+ccx, y*d+ccy
			scr, on := tex, power
			if o.wall != nil {
				col, row := round(x/cellW), round(y/cellH)
				x, y = x-float32(col)*cellW, y-float32(row)*cellH
				if scr = o.wall(col, row); scr == nil {
					i := (py*W + px) * 3
					dst[i], dst[i+1], dst[i+2] = .012, .012, .016
					continue
				}
			}
			bu, bv := x*.75*1.10, y*1.10 // 外殼是平的
			r2 := (x*.75)*(x*.75) + y*y
			bend := 1 + .055*r2
			u, v := bu*bend, bv*bend // 玻璃是弧的
			au, av := abs(u), abs(v)
			edge := max(max(au, av), hypot(max(au-.90, 0), max(av-.90, 0))+.90)
			lit := clamp((1 - edge) * crisp)
			g := (min(int(clamp((v+1)/2)*200), 199)*320 + min(int(clamp((u+1)/2)*320), 319)) * 3
			glow := rgb{scr.glow[g], scr.glow[g+1], scr.glow[g+2]}

			var c rgb
			if lit > 0 && on > 0 {
				tv := v
				gain := lit
				if on < 1 { // 開關機：先一條線，再展開
					b := max(on, .004)
					tv = v / b
					if abs(tv) > 1 {
						gain = 0
					}
					gain *= clamp(1.4 - au/max(min(on*6, 1), .02))
				}
				if gain > 0 {
					fx, fy := (u+1)/2*float32(mw), (tv+1)/2*float32(mh)
					c = bilinear(scr.mip[level], mw, mh, fx, fy, sharp)
					lum := .3*c[0] + .59*c[1] + .11*c[2]
					if thick > 0 || thin > 0 {
						row := (tv + 1) / 2 * TH
						k := 1 - (1-.45*lum)*(thick*(.5-.5*cosTurn(row/2-.5))+thin*(.5-.5*cosTurn(row-.5)))
						c[0], c[1], c[2] = c[0]*k, c[1]*k, c[2]*k
					}
					if mask > 0 { // 三色條
						ph := (u + 1) / 2 * 800
						ph = (ph - floor(ph)) * 3
						for i := range c {
							e := abs(ph - float32(i) - .5)
							e = min(e, 3-e)
							c[i] *= 1 + mask*(1.9*smooth(1-e/.95)-1+.12)
						}
					}
					bar := 1 - .10*exp(-sq((v-roll)/.22))
					k := (1.10 - .20*r2) * bar * 1.20
					for i := range c {
						c[i] = (c[i]*k + glow[i]*.30) * gain
					}
					if on < 1 {
						for i := range c {
							c[i] += (1 - on) * 1.2 * gain
						}
					}
				}
			}
			if lit > 0 { // 玻璃上的反光
				s := clamp(1-abs(u*.7+v+1.15)*2.4)*.030 + .006
				for i := range c {
					c[i] += s * lit
				}
			}
			if o.spot != nil && lit > 0 {
				tx, ty := (u+1)/2*TW, (v+1)/2*TH
				s := o.spot
				out := max(max(s.x0-tx, tx-s.x1), max(s.y0-ty, ty-s.y1))
				k := 1 - .72*s.a*clamp(out*.8+.5)
				line := clamp(1.6-abs(out-1.4)) * s.a
				c[0], c[1], c[2] = c[0]*k+(1-c[0]*k)*line, c[1]*k+(.86-c[1]*k)*line, c[2]*k+(.30-c[2]*k)*line
			}
			if lit < 1 {
				c = add(c, body(bu, bv, edge-1, glow, on, crisp, o.wall != nil), 1-lit)
			}
			i := (py*W + px) * 3
			dst[i], dst[i+1], dst[i+2] = c[0], c[1], c[2]
		}
	}
}

// body 是玻璃以外的部分：外殼、電源燈、桌面與房間。
func body(bu, bv, out float32, glow rgb, on, crisp float32, wall bool) rgb {
	// 外殼的外框，下緣較寬
	const hw, hh, mid, r = 1.21, 1.27, .045, .07
	qx, qy := abs(bu)-hw+r, abs(bv-mid)-hh+r
	dist := hypot(max(qx, 0), max(qy, 0)) + min(max(qx, qy), 0) - r
	in := clamp(.5 - dist*crisp)
	var c rgb
	if in > 0 {
		lip := clamp(1 - abs(out-.022)/.03) // 玻璃與外殼之間的凹槽
		shade := .20 - .045*bv - .02*bu
		bevel := clamp(1+dist/.035) * .10 // 外緣的倒角，上面亮下面暗
		shade += bevel * clampf(-(bv-mid)*1.5, -1, 1)
		k := (1 - .86*lip)
		spill := exp(-max(out, 0)*10) * .52 * min(on, 1)
		c = rgb{shade*k + glow[0]*spill, shade*.94*k + glow[1]*spill, shade*.80*k + glow[2]*spill}
		led := hypot(bu-1.06, bv-1.245)
		if on > 0 {
			g := clamp(1-led/.012)*.9 + exp(-led*38)*.35
			c[1] += g
			c[0] += g * .25
			c[2] += g * .2
		}
		if abs(bv-1.245) < .014 && abs(bu+.98) < .11 { // 銘牌，不寫廠牌
			c = rgb{c[0]*.55 + .02, c[1]*.55 + .02, c[2]*.55 + .025}
		}
	}
	if in < 1 {
		var room rgb
		switch {
		case wall:
			room = rgb{.016, .016, .020}
		case bv > hh+mid: // 桌面映著螢幕的光
			f := bv - hh - mid
			k := exp(-f*2.6) * .30 * min(on, 1) * exp(-sq(max(abs(bu)-.9, 0)*1.6))
			dark := .030 * exp(-f*.8) * (1 - .8*exp(-f*14))
			room = rgb{dark*1.25 + glow[0]*k, dark*.95 + glow[1]*k, dark*.7 + glow[2]*k}
		default: // 牆，螢幕背後有一圈微光
			k := exp(-max(dist, 0)*2.4) * .10 * min(on, 1)
			room = rgb{.018 + glow[0]*k, .020 + glow[1]*k, .030 + glow[2]*k}
		}
		c = add(rgb{c[0] * in, c[1] * in, c[2] * in}, room, 1-in)
	}
	return c
}

func add(a, b rgb, k float32) rgb { return rgb{a[0] + b[0]*k, a[1] + b[1]*k, a[2] + b[2]*k} }

// blur 是失焦，連做兩次方框模糊。
func blur(f Frame, radius int) {
	if radius < 1 {
		return
	}
	line := make([]float32, max(W, H))
	pass := func(start, step, n int) {
		var s float32
		get := func(i int) float32 { return f[start+clampi(i, 0, n-1)*step] }
		for i := -radius; i <= radius; i++ {
			s += get(i)
		}
		for i := 0; i < n; i++ {
			line[i] = s / float32(2*radius+1)
			s += get(i+radius+1) - get(i-radius)
		}
		for i := 0; i < n; i++ {
			f[start+i*step] = line[i]
		}
	}
	for k := 0; k < 2; k++ {
		for y := 0; y < H; y++ {
			for c := 0; c < 3; c++ {
				pass(y*W*3+c, 3, W)
			}
		}
		for x := 0; x < W; x++ {
			for c := 0; c < 3; c++ {
				pass(x*3+c, W*3, H)
			}
		}
	}
}

func clamp(x float32) float32        { return min(max(x, 0), 1) }
func clampf(x, a, b float32) float32 { return min(max(x, a), b) }
func clampi(x, a, b int) int         { return min(max(x, a), b) }
func smooth(x float32) float32       { x = clamp(x); return x * x * (3 - 2*x) }
func sq(x float32) float32           { return x * x }
func abs(x float32) float32          { return math.Float32frombits(math.Float32bits(x) &^ (1 << 31)) }
func floor(x float32) float32        { return float32(math.Floor(float64(x))) }
func round(x float32) int            { return int(math.Floor(float64(x) + .5)) }
func hypot(x, y float32) float32     { return float32(math.Sqrt(float64(x*x + y*y))) }
func ease(t float64) float64         { t = min(max(t, 0), 1); return t * t * (3 - 2*t) }
func easeOut(t float64) float64      { t = min(max(t, 0), 1); return 1 - (1-t)*(1-t)*(1-t) }

var expTable, cosTable = func() (e, c [4096]float32) {
	for i := range e {
		e[i] = float32(math.Exp(-float64(i) / 256))
		c[i] = float32(math.Cos(float64(i) / 4096 * 2 * math.Pi))
	}
	return
}()

// exp 只給負數用，查表就夠。
func exp(x float32) float32 {
	i := int(-x * 256)
	if i < 0 {
		return 1
	}
	if i >= 4096 {
		return 0
	}
	return expTable[i]
}

// cosTurn 以一圈為單位。
func cosTurn(x float32) float32 { return cosTable[int((x-floor(x))*4096)&4095] }
