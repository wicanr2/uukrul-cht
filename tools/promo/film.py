# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
"""把錄好的遊戲片段拍成推廣影片：映像管螢幕、運鏡、錄影帶質感。

film.py shot <編號> <輸出.mp4>     算一個鏡頭
film.py list                       列出鏡頭與長度
film.py sheet <影片> <輸出.png>    每兩秒取一格的接觸表

畫面取自 tools/promo/record.sh 錄下的 PNG，在 /promo/<片段>/film/。字用 GNU Unifont。
手法：映像管的弧面、掃描線、三色條、輝光與滾動亮帶；推軌、搖攝、斜拍、微距、失焦轉合焦；錄影帶的色偏、雜訊與跟蹤線。
"""
import math, subprocess, sys
import numpy as np
from PIL import Image, ImageFilter

W, H, FPS = 1280, 720, 30
GLYPHS = {}
for line in open('/font.hex'):
    code, bits = line.strip().split(':')
    GLYPHS[int(code, 16)] = bits


def text(s, k=2):
    """Unifont 的點陣字，放大 k 倍，回 0..1 的遮罩。"""
    cols = []
    for ch in s:
        bits = GLYPHS[ord(ch)]
        w = len(bits) // 4
        rows = [int(bits[i:i + w // 4], 16) for i in range(0, len(bits), w // 4)]
        cols.append(np.array([[r >> (w - 1 - x) & 1 for x in range(w)] for r in rows], np.float32))
    return np.kron(np.hstack(cols), np.ones((k, k), np.float32))


def put(img, mask, x, y, color, alpha=1.0, outline=True):
    h, w = mask.shape
    x, y = int(x), int(y)
    if outline:
        for dx in (-3, 0, 3):
            for dy in (-3, 0, 3):
                blend(img, mask, x + dx, y + dy, (0, 0, 0), alpha)
    blend(img, mask, x, y, color, alpha)


def blend(img, mask, x, y, color, alpha):
    h, w = mask.shape
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, W), min(y + h, H)
    if x0 >= x1 or y0 >= y1:
        return
    m = mask[y0 - y:y1 - y, x0 - x:x1 - x, None] * alpha
    img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - m) + np.array(color, np.float32) * m


def ease(t):
    t = min(max(t, 0), 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    return [p + (q - p) * t for p, q in zip(a, b)]


class Clip:
    """一段錄好的畫面。"""
    def __init__(self, name, start=0, lang='zh', speed=1.0):
        self.name, self.start, self.lang, self.speed = name, start, lang, speed
        self.cache = (None, None)

    def frame(self, t, lang=None):
        n = self.start + int(t * FPS * self.speed) + 1
        lang = lang or self.lang
        if self.cache[0] != (n, lang):
            path = f'/promo/{self.name}/film/{lang}-%05d.png'
            while True:
                try:
                    img = Image.open(path % n).convert('RGB')
                    break
                except FileNotFoundError:
                    n -= 1
                    assert n > 0, path
            self.cache = ((n, lang), np.asarray(img, np.float32) / 255)
        return self.cache[1]


YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
SX, SY = (XX - W / 2) / (H / 2), (YY - H / 2) / (H / 2)
STRIPE = np.stack([np.where(XX % 3 == i, 1.10, 0.95) for i in range(3)], -1).astype(np.float32)
RNG = np.random.default_rng(1990)
GRAIN = RNG.normal(0, 1, (8, H, W, 1)).astype(np.float32)


def crt(tex, cam, t, power=1.0, focus=0.0):
    """從攝影機看一台映像管螢幕。cam＝(zoom, cx, cy, yaw, pitch, roll)；zoom 1 是整個螢幕高。"""
    zoom, cx, cy, yaw, pitch, roll = cam
    # 手持的輕微晃動
    cx += 0.004 * math.sin(t * 1.7) + 0.002 * math.sin(t * 4.1)
    cy += 0.004 * math.sin(t * 1.3 + 1)
    c, s = math.cos(roll), math.sin(roll)
    x, y = SX * c + SY * s, SY * c - SX * s
    depth = 1 + x * math.tan(yaw) * 0.55 + y * math.tan(pitch) * 0.55
    x, y = x / depth / zoom + cx, y / depth / zoom + cy
    x = x * 0.75                              # 4:3
    r2 = x * x + y * y
    u, v = x * (1 + 0.055 * r2), y * (1 + 0.055 * r2)
    u, v = u * 1.10, v * 1.10                 # 螢幕四周留給外殼
    au, av = np.abs(u), np.abs(v)
    edge = np.maximum(np.maximum(au, av), (np.hypot(np.maximum(au - .90, 0), np.maximum(av - .90, 0)) / .10) * .10 + .90)
    lit = np.clip((1.0 - edge) * 60, 0, 1)
    px = np.clip(((u + 1) / 2 * 640).astype(np.int32), 0, 639)
    fy = (v + 1) / 2 * 200
    py = np.clip((fy * 2).astype(np.int32), 0, 399)
    if power < 1:                             # 開關機：先一條線，再展開
        band = np.clip(1 - np.abs(v) / max(power, .004), 0, 1)
        wide = np.clip(1.4 - np.abs(u) / max(min(power * 6, 1), .02), 0, 1)
        lit = lit * np.where(band > 0, 1, 0) * np.clip(wide, 0, 1)
        py = np.clip(((v / max(power, .004) + 1) * 200).astype(np.int32), 0, 399)
    img = tex[py, px]
    # 相鄰的點互相滲一點，再加掃描線與三色條
    img = img * .74 + tex[py, np.clip(px - 1, 0, 639)] * .13 + tex[py, np.clip(px + 1, 0, 639)] * .13
    beam = .5 + .5 * np.cos((fy - np.floor(fy) - .5) * 2 * math.pi)
    lines = min(max((zoom * H / 200 / 1.1 - 2.2) / 2, .25), 1)
    img = img * (1 - lines * .42 * (1 - beam))[..., None] * STRIPE * 1.22
    small = Image.fromarray((np.clip(tex, 0, 1) * 255).astype(np.uint8)).resize((80, 60), Image.BOX).filter(ImageFilter.GaussianBlur(3)).resize((640, 400), Image.BICUBIC)
    glow = np.asarray(small, np.float32) / 255
    img = (img + glow[py, px] * .30) * (1.03 + .05 * np.sin(v * 3.2 - t * 5.1))[..., None]
    img *= (1.06 - .22 * r2)[..., None]
    if power < 1:
        img = img + (1 - power) * 1.2
    # 玻璃反光與外殼
    shine = np.clip(1 - np.abs(u * .7 + v + 1.15) * 2.4, 0, 1) * .035
    img = (img + shine[..., None]) * lit[..., None]
    out = edge - 1.0
    lip = np.clip(1 - np.abs(out - .02) / .03, 0, 1)
    shell = np.clip(1 - np.maximum(out - .22, 0) * 30, 0, 1) * np.clip(out * 40, 0, 1)
    shade = .36 - .10 * v - .05 * u + .05 * np.clip(1 - out / .22, 0, 1)
    case = np.stack([shade * 1.0, shade * .95, shade * .82], -1)
    spill = tex.mean((0, 1)) * np.exp(-np.maximum(out, 0) * 9)[..., None] * .55
    img = img + (case * (1 - .85 * lip[..., None]) + spill * power) * shell[..., None]
    room = np.clip(1 - shell - lit, 0, 1)[..., None]
    img = img + room * (np.array([.020, .022, .030], np.float32) + spill * .25 * power)
    if focus > .3:
        img = np.asarray(Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(focus)), np.float32) / 255
    return img.astype(np.float32)


def tape(img, n, strength=1.0, tear=0.0):
    """錄影帶：色彩左右錯開、雜訊、跟蹤線。tear 是畫面撕裂的程度。"""
    d = 1 + int(strength * 1.5)
    img = np.stack([np.roll(img[..., 0], d, 1), img[..., 1], np.roll(img[..., 2], -d, 1)], -1)
    if tear > 0:
        rows = np.arange(H)
        wave = (np.sin(rows * .021 + n * .9) * 60 + np.sin(rows * .17 + n * 2.3) * 22) * tear
        band = np.exp(-((rows - (n * 53) % H) / 60.0) ** 2) * 160 * tear
        idx = (np.arange(W)[None] + (wave + band).astype(int)[:, None]) % W
        img = np.take_along_axis(img, idx[..., None].repeat(3, 2), 1)
        img = img + np.where(np.abs(GRAIN[n % 8]) > 2.2 - tear, .55 * tear, 0)
    img = img + GRAIN[n % 8] * .018 * strength
    y = (n * 5) % (H * 4)
    if y < H - 6:
        img[y:y + 3] = img[y:y + 3] * .7 + .16
    return img


def osd(img, t, word='PLAY'):
    if int(t * 1.6) % 4 != 3:
        put(img, text(word + ' ', 3), 70, 54, (.95, .95, .95))
        # 播放是三角形，停止是方塊
        tri = np.array([[1 if (x <= 2 * min(y, 15 - y) if word == 'PLAY' else 2 <= y < 14 and x < 12) else 0 for x in range(16)] for y in range(16)], np.float32)
        put(img, np.kron(tri, np.ones((2, 2), np.float32)), 70 + 24 * len(word) + 18, 62, (.95, .95, .95))


def caption(img, lines, t, total):
    a = ease(t / .35) * ease((total - t) / .35)
    if a <= 0:
        return
    marks = [text(line, 3) for line in lines]
    if max(m.shape[1] for m in marks) > W - 80:
        marks = [text(line, 2) for line in lines]
    step = marks[0].shape[0] + 14
    y = H - 34 - step * len(marks)
    # 字幕底下壓暗，畫面再花也讀得到
    top = y - 26
    fade = np.clip((np.arange(top, H) - top) / 40, 0, 1)[:, None, None] * .72 * a
    img[top:] = img[top:] * (1 - fade)
    for m in marks:
        put(img, m, (W - m.shape[1]) / 2, y, (1, .96, .72), a)
        y += step


FULL = (.92, 0, 0, 0, 0, 0)


def play(clip, cam_a, cam_b, lines, seconds, focus_in=0, tear_in=0, tear_out=0, lang=None, extra=None):
    """一般的鏡頭：從 cam_a 移到 cam_b。"""
    def draw(t, n):
        cam = mix(cam_a, cam_b, ease(t / seconds))
        tex = clip.frame(t, lang(t) if lang else None)
        img = crt(tex, cam, t, focus=max(focus_in * (1 - t / .8), 0) if focus_in else 0)
        if extra:
            extra(img, t)
        img = tape(img, n, 1, max(tear_in * (1 - t / .4), tear_out * (1 - (seconds - t) / .3), 0))
        caption(img, lines, t - .3, seconds - .3)
        return img
    return seconds, draw


def opening():
    clip, seconds = Clip('title', 60, 'en'), 6.0
    def draw(t, n):
        power = 0 if t < .7 else min(((t - .7) / .55) ** 3 + .004, 1)
        tex = clip.frame(max(t - 1.2, 0)) if t > 1.2 else np.zeros((400, 640, 3), np.float32)
        img = crt(tex, mix((.80, 0, 0, .10, -.04, .006), (.90, 0, 0, .02, 0, 0), ease(t / seconds)), t, power=power) if power else np.zeros((H, W, 3), np.float32) + .012
        img = tape(img, n, 1.2, .8 if t < .25 else 0)
        osd(img, t)
        if t > 2:
            caption(img, ['一九九〇年，DOS 上有一款地城遊戲'], t - 2, seconds - 2)
        return img
    return seconds, draw


def switch():
    """按下 F12：同一格畫面，英文換成中文。"""
    clip, seconds, at = Clip('menu', 236), 5.0, 1.7
    def draw(t, n):
        tex = clip.frame(0, 'en' if t < at else 'zh')
        near = mix((1.35, 0, .22, 0, 0, 0), (1.42, 0, .22, 0, 0, 0), min(t / at, 1))
        img = crt(tex, mix(near, (.94, 0, .10, 0, 0, 0), ease((t - at) / 1.6)), t)  # 換成中文之後往後拉，露出整個標題
        img = tape(img, n, 1, max(0, 1 - abs(t - at) / .28))
        caption(img, ['三十多年後'] if t < at else ['它會說中文了'], t if t < at else t - at - .2, at if t < at else seconds - at - .2)
        return img
    return seconds, draw


def split():
    """同一格畫面，左邊原文，右邊中文，分界線來回掃過。"""
    clip, seconds = Clip('sage', 270), 6.0
    def draw(t, n):
        en, zh = clip.frame(0, 'en'), clip.frame(0, 'zh')
        x = int(320 + 300 * math.cos(t / seconds * 2 * math.pi))
        tex = np.concatenate([zh[:, :x], en[:, x:]], 1)
        tex = tex.copy()
        tex[:, max(x - 1, 0):x + 2] = (1, 1, .4)
        img = crt(tex, mix((.84, 0, .20, 0, 0, 0), (1.0, 0, .34, 0, 0, 0), ease(t / seconds)), t)
        img = tape(img, n, 1)
        caption(img, ['原版照常執行，中文畫在上面', '按 F12 隨時對照原文'], t - .3, seconds - .3)
        return img
    return seconds, draw


def phone():
    """手機版：模擬器截圖，放進一支手機的外框。"""
    seconds, shot = 6.0, np.asarray(Image.open('/promo/phone.png').convert('RGB').resize((1000, 450), Image.LANCZOS), np.float32) / 255
    back = Clip('market', 60)
    def draw(t, n):
        img = crt(back.frame(t), (.70, -.5, .1, -.35, 0, .02), t, focus=9) * .45
        y, x = 90 + int(8 * math.sin(t * 1.2)), 140 + int(10 * math.sin(t * .8))
        img[y - 22:y + 472, x - 34:x + 1034] = (.045, .045, .055)
        img[y - 20:y + 470, x - 32:x + 1032] = (.10, .10, .12)
        img[y - 8:y + 458, x - 8:x + 1008] = 0
        img[y:y + 450, x:x + 1000] = shot
        img = tape(img, n, .8)
        caption(img, ['Windows、Linux、macOS，還有手機', '點畫面上的字就能選'], t - .3, seconds - .3)
        return img
    return seconds, draw


def toolbar():
    """桌面版的視窗截圖（tools/keytest.sh ui 拍的），依序點過工具列。"""
    seconds, hold = 7.0, 1.4
    shots = [np.asarray(Image.open(f'/promo/bar-{k}.png').convert('RGB').resize((832, 541), Image.LANCZOS), np.float32) / 255
             for k in ('tw', 'cn', 'en', 'cheat')]
    back = Clip('menu', 100)
    def draw(t, n):
        img = crt(back.frame(0), (.70, .5, .1, .35, 0, -.02), t, focus=9) * .45
        k = min(int(t / hold), len(shots) - 1)
        tex = shots[k] if k == 0 or t - k * hold > .18 else mix_images(shots[k - 1], shots[k], (t - k * hold) / .18)
        y, x = 34 + int(5 * math.sin(t * 1.1)), 224 + int(6 * math.sin(t * .7))
        img[y - 3:y + 544, x - 3:x + 835] = (.32, .32, .36)
        img[y:y + 541, x:x + 832] = tex
        img = tape(img, n, .8)
        first = 3 * hold
        caption(img, ['工具列隨時切換繁體、簡體與原文'] if t < first else ['想輕鬆一點，還有作弊選項'], t - .3 if t < first else t - first, first - .3 if t < first else seconds - first)
        return img
    return seconds, draw


def mix_images(a, b, t):
    return a * (1 - t) + b * t


def ending():
    seconds = 9.0
    rows = [('The Dark Heart of Uukrul', 3, 160, (.95, .35, .35)), ('繁體中文化', 5, 222, (1, .92, .45)),
            ('github.com/wicanr2/uukrul-cht', 2, 346, (.6, .9, 1)), ('本專案不附原版遊戲，請自備合法取得的檔案', 2, 404, (.9, .9, .9)),
            ('原版屬於 Digital Studios 與 Brøderbund Software', 2, 476, (.62, .62, .66)), ('原版沒有聲音，這支影片也沒有', 2, 520, (.62, .62, .66))]
    tex_base = np.zeros((400, 640, 3), np.float32) + np.array([.01, .01, .05], np.float32)
    def draw(t, n):
        power = 1 if t < seconds - 1.0 else max((1 - (t - seconds + 1.0) / .35) ** 3, 0)
        img = crt(tex_base, mix((.92, 0, 0, 0, 0, 0), (.99, 0, 0, 0, 0, 0), ease(t / seconds)), t, power=max(power, .002)) if t < seconds - .45 else np.zeros((H, W, 3), np.float32) + .008
        if power > .9:
            for i, (s, k, y, c) in enumerate(rows):
                m = text(s, k)
                blend(img, m, int((W - m.shape[1]) / 2), y - 24, c, ease((t - .3 - i * .35) / .4))
        img = tape(img, n, 1, .5 if t < .2 else 0)
        if t < seconds - 1.0:
            osd(img, t, 'STOP' if t > seconds - 2.2 else 'PLAY')
        return img
    return seconds, draw


SHOTS = [
    opening,
    lambda: play(Clip('menu', 110, 'en'), (.86, 0, 0, -.06, .03, 0), (1.12, 0, .06, 0, 0, 0), ['那時候，它只有英文'], 4.0, focus_in=9),
    switch,
    lambda: play(Clip('walk', 4), (.90, .05, 0, .16, 0, -.01), (1.22, -.16, -.10, .02, 0, 0), ['議會派出四個新手，從密道走進廢棄的山城'], 7.5),
    lambda: play(Clip('market', 172), (1.05, 0, 0, 0, 0, 0), (1.42, .10, -.02, -.05, 0, 0), ['城裡還有人做生意'], 5.0),
    lambda: play(Clip('combat', 8, speed=1.5), (1.30, .42, .10, -.18, 0, .012), (1.05, 0, .03, 0, 0, 0), ['戰鬥的每一行，都讀得懂'], 7.8, tear_in=.7),
    split,
    lambda: play(Clip('choice', 70), (1.9, .30, -.35, 0, 0, 0), (1.02, 0, 0, 0, 0, 0), ['面對一道牆，要推，還是用法杖？'], 5.5, focus_in=8),
    lambda: play(Clip('rune', 90), (1.08, 0, .39, .10, 0, 0), (1.5, 0, .53, 0, 0, 0), ['牆上的符文，解出幾個字母', '中文就露出幾分'], 7.0),
    lambda: play(Clip('name', 40), (1.7, -.10, .28, 0, 0, 0), (1.45, .0, .16, 0, 0, 0), ['隊員可以用輸入法取中文名'], 6.0, tear_in=.5),
    phone,
    toolbar,
    ending,
]


def render(index, out):
    seconds, draw = SHOTS[index]()
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                           '-threads', '2', '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    for n in range(round(seconds * FPS)):
        ff.stdin.write((np.clip(draw(n / FPS, n), 0, 1) * 255 + .5).astype(np.uint8).tobytes())
    ff.stdin.close()
    assert ff.wait() == 0


def sheet(video, out, step=2.0):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', video, '-vf', f'fps=1/{step},scale=427:240', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True, check=True).stdout
    frames = np.frombuffer(raw, np.uint8).reshape(-1, 240, 427, 3)
    cols = 4
    grid = np.zeros((math.ceil(len(frames) / cols) * 244, cols * 431, 3), np.uint8) + 40
    for i, f in enumerate(frames):
        y, x = i // cols * 244, i % cols * 431
        grid[y:y + 240, x:x + 427] = f
    Image.fromarray(grid).save(out)


if __name__ == '__main__':
    if sys.argv[1] == 'shot':
        render(int(sys.argv[2]), sys.argv[3])
    elif sys.argv[1] == 'still':  # still <鏡頭> <秒> <輸出>
        seconds, draw = SHOTS[int(sys.argv[2])]()
        t = float(sys.argv[3])
        Image.fromarray((np.clip(draw(t, int(t * FPS)), 0, 1) * 255).astype(np.uint8)).save(sys.argv[4])
    elif sys.argv[1] == 'sheet':
        sheet(sys.argv[2], sys.argv[3])
    else:
        lengths = [6.0 if i == 10 else s()[0] for i, s in enumerate(SHOTS)]
        print(len(SHOTS), sum(lengths), lengths)
