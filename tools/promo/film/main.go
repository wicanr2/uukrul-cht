// SPDX-License-Identifier: LicenseRef-RRSAL-1.0

// film 把錄好的遊戲片段拍成推廣影片。整支片當成一捲錄影帶，從 2026 倒回 1990 再往後播。
//
//	film list                          鏡頭數、總長與每個鏡頭的秒數
//	film shot <編號> <輸出.mp4>        算一個鏡頭
//	film still <編號> <秒> <輸出.png>  取一格
//	film sound <曲子目錄> <輸出.f32>   排出整支影片的聲音
//
// 畫面取自 tools/promo/record.sh 錄下的 PNG（/promo/<片段>/film/），字用 GNU Unifont（/font.hex，日文是 /font-ja.hex）。
// 手法：映像管的弧面、掃描線、三色條、輝光與滾動暗帶；推軌、搖攝、微距、失焦轉合焦、停格打光、電視牆；
// 錄影帶的倒帶、快轉、暫停、色彩外滲、雜訊與跟蹤線；老電視的轉台，雪花、滾動的畫面與螢幕上的綠字。
package main

import (
	"fmt"
	"image"
	"image/color"
	"image/png"
	"os"
	"os/exec"
	"strconv"
)

func main() {
	if err := run(os.Args[1:]); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}

func run(args []string) error {
	if len(args) == 1 && args[0] == "list" {
		total := 0.0
		for _, s := range shots {
			total += s.seconds
		}
		fmt.Printf("%d %.1f\n", len(shots), total)
		for i, s := range shots {
			fmt.Printf("%02d %.1f %s\n", i, s.seconds, s.name)
		}
		return nil
	}
	if len(args) == 3 && args[0] == "sound" {
		s, err := soundtrack(args[1])
		if err != nil {
			return err
		}
		return saveSound(args[2], s)
	}
	if len(args) < 3 {
		return fmt.Errorf("用法：film list | shot <編號> <輸出> | still <編號> <秒> <輸出>")
	}
	if err := loadFont("/font.hex", glyphs); err != nil {
		return err
	}
	if err := loadFont("/font-ja.hex", glyphsJA); err != nil {
		return err
	}
	k, err := strconv.Atoi(args[1])
	if err != nil || k < 0 || k >= len(shots) {
		return fmt.Errorf("沒有鏡頭 %s", args[1])
	}
	s := shots[k]
	draw := s.make(s.seconds)
	f := newFrame()
	switch {
	case args[0] == "still" && len(args) == 4:
		t, err := strconv.ParseFloat(args[2], 64)
		if err != nil {
			return err
		}
		draw(f, t, int(t*FPS))
		return savePNG(args[3], f)
	case args[0] == "shot":
		return encode(args[2], int(s.seconds*FPS+.5), func(n int) Frame {
			draw(f, float64(n)/FPS, n)
			return f
		})
	}
	return fmt.Errorf("不認得 %q", args)
}

func bytes(f Frame, out []byte) {
	for i, v := range f {
		out[i] = uint8(clamp(v)*255 + .5)
	}
}

func savePNG(path string, f Frame) error {
	b := make([]byte, len(f))
	bytes(f, b)
	img := image.NewRGBA(image.Rect(0, 0, W, H))
	for i := 0; i < W*H; i++ {
		img.SetRGBA(i%W, i/W, color.RGBA{b[i*3], b[i*3+1], b[i*3+2], 255})
	}
	w, err := os.Create(path)
	if err != nil {
		return err
	}
	defer w.Close()
	return png.Encode(w, img)
}

// encode 的設定每個鏡頭都一樣，接起來時不必重壓。
func encode(path string, frames int, frame func(int) Frame) error {
	c := exec.Command("ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", fmt.Sprintf("%dx%d", W, H), "-r", strconv.Itoa(FPS), "-i", "-",
		"-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-maxrate", "16M", "-bufsize", "24M", "-pix_fmt", "yuv420p", "-threads", "1",
		"-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-video_track_timescale", "30000", path)
	c.Stderr = os.Stderr
	in, err := c.StdinPipe()
	if err != nil {
		return err
	}
	if err := c.Start(); err != nil {
		return err
	}
	b := make([]byte, W*H*3)
	for n := 0; n < frames; n++ {
		bytes(frame(n), b)
		if _, err := in.Write(b); err != nil {
			return err
		}
	}
	if err := in.Close(); err != nil {
		return err
	}
	return c.Wait()
}
