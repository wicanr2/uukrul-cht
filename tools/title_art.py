#!/usr/bin/env python3
# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
"""畫標題畫面的中文字（docs/spec/018、021）。EGA 版是 16 色，VGA 版用標題畫面那一組色號 C0h 至 CDh。色號 16 是透明。

    title_art.py <NotoSerifCJK-Black.ttc> <輸出目錄>

輸出是兩倍大（640×400）。標題字以 320×200 的格子畫，一格一色，和原版的畫法相同；旗幟上的字較小，
直接畫在兩倍的解析度。只用到字型的字形，沒有用到原版的圖。
"""
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

EGA = [(0, 0, 0), (0, 0, 170), (0, 170, 0), (0, 170, 170), (170, 0, 0), (170, 0, 170), (170, 85, 0), (170, 170, 170),
       (85, 85, 85), (85, 85, 255), (85, 255, 85), (85, 255, 255), (255, 85, 85), (255, 85, 255), (255, 255, 85), (255, 255, 255)]
RED, BROWN, MAGENTA, YELLOW, WHITE, CLEAR = 4, 6, 13, 14, 15, 16
JP, KR, SC, TC = 0, 1, 2, 3  # 在 .ttc 裡的編號

# VGA 標題畫面的色盤，由執行期的 DAC 讀得。C0 黑，C1、C7 米白，C8 至 CD 由淺到深的金褐，C2 至 C6 旗幟的紅。
VGA = {0xC0: (0, 0, 0), 0xC1: (255, 255, 235), 0xC2: (255, 60, 85), 0xC3: (223, 28, 52), 0xC4: (195, 0, 20), 0xC5: (154, 0, 16),
       0xC6: (97, 0, 12), 0xC7: (255, 223, 166), 0xC8: (255, 186, 101), 0xC9: (255, 146, 32), 0xCA: (223, 105, 4),
       0xCB: (146, 65, 4), 0xCC: (97, 48, 12), 0xCD: (65, 24, 0)}


def glyph(font, face, rune, w, h, limit=.5):
    """把一個字撐滿 w×h 格。"""
    big = Image.new("L", (900, 900))
    ImageDraw.Draw(big).text((150, 50), rune, 255, ImageFont.truetype(font, 600, index=face))
    return np.asarray(big.crop(big.getbbox()).resize((w, h), Image.BOX), np.float32) / 255 > limit


def shift(m, dx, dy):
    out = np.zeros_like(m)
    h, w = m.shape
    out[max(dy, 0):h + min(dy, 0), max(dx, 0):w + min(dx, 0)] = m[max(-dy, 0):h - max(dy, 0), max(-dx, 0):w - max(dx, 0)]
    return out


def gold(face_mask):
    """金屬字：白、黃、褐、紫紅由上到下，棋盤格過渡；右下方有厚度，外圍一圈褐色。"""
    h, w = face_mask.shape
    y, x = np.mgrid[:h, :w]
    t, check = y / h, (x + y) % 2 == 0
    face = np.full((h, w), WHITE, np.uint8)
    for start, color in ((.16, YELLOW), (.66, BROWN), (.80, RED), (.86, MAGENTA)):
        face[(t >= start) & ~((t < start + .05) & check)] = color
    out = np.full((h, w), CLEAR, np.uint8)
    m = face_mask
    for d, color in ((3, BROWN), (2, RED), (1, RED)):
        out[shift(m, d, d)] = color
    rim = shift(m, 1, 0) | shift(m, -1, 0) | shift(m, 0, 1) | shift(m, 0, -1)
    out[rim] = BROWN
    out[m] = face[m]
    out[m & ~shift(m, -1, 0) & (t > .16)] = WHITE  # 右緣反光
    return out


def gold_vga(m):
    """VGA 的金屬字，配色照原版：字面由上到下是米白、橙金，過了地平線轉深褐；左上描深邊，右下是受光的厚度。"""
    h, w = m.shape
    y, x = np.mgrid[:h, :w]
    t, check = y / h, (x + y) % 2 == 0
    face = np.full((h, w), 0xC1, np.uint8)
    for start, color in ((.08, 0xC7), (.22, 0xC8), (.42, 0xC9), (.60, 0xCA), (.68, 0xCD), (.76, 0xCC), (.84, 0xCB)):
        soft = .0 if color == 0xCD else .06  # 地平線是硬邊
        face[(t >= start) & ~((t < start + soft) & check)] = color
    out = np.full((h, w), CLEAR, np.uint8)
    side = np.where(t < .3, 0xC7, np.where(t < .55, 0xC8, np.where(t < .8, 0xC9, 0xC7)))
    out[shift(m, 4, 4)] = 0xCD
    for d in (3, 2):
        hit = shift(m, d, d)
        out[hit] = side[hit]
    edge = shift(m, 3, 3) & ~shift(m, 2, 2) & ~shift(m, 1, 1)
    out[edge] = 0xC1
    out[shift(m, 1, 1)] = 0xCD
    rim = shift(m, -1, 0) | shift(m, 0, -1) | shift(m, -1, -1)
    out[rim & ~m & (out == CLEAR)] = 0xCB
    out[m] = face[m]
    lit = m & ~shift(m, 1, 0) & (t > .08) & (t < .66)  # 左緣反光
    out[lit] = 0xC7
    dark = m & ~shift(m, -1, 0) & (t < .66)
    out[dark] = 0xCB
    return out


def logo(font, face, text, w, h, gap, paint=gold):
    each = (w - 4 - gap * (len(text) - 1)) // len(text)
    m = np.zeros((h, w), bool)
    for i, rune in enumerate(text):
        x = 1 + i * (each + gap)
        m[1:h - 3, x:x + each] = glyph(font, face, rune, each, h - 4)
    return paint(m)


def ribbon(font, face, text, w, h, gap, tones=((.55, WHITE), (1, YELLOW)), shadow=RED):
    """直排，每個字上白下黃，與原版旗幟上的字相同；右下加暗紅陰影，壓在淺色底上才清楚。"""
    out = np.full((len(text) * (h + gap) - gap + 2, w + 2), CLEAR, np.uint8)
    for i, rune in enumerate(text):
        m = np.zeros(out.shape, bool)
        y = i * (h + gap)
        m[y:y + h, :w] = glyph(font, face, rune, w, h)
        out[shift(m, 1, 1) | shift(m, 2, 2)] = shadow
        rows = np.broadcast_to(np.arange(out.shape[0])[:, None] - y, m.shape)
        for until, color in reversed(tones):
            out[m & (rows < h * until + (until == 1))] = color
    return out


def save(path, pixels, scale=1):
    pixels = np.kron(pixels, np.ones((scale, scale), np.uint8))
    im = Image.fromarray(pixels, "P")
    colors = EGA + [(0, 0, 0)] + [VGA.get(i, (0, 0, 0)) for i in range(17, 256)]
    im.putpalette([c for rgb in colors[:max(17, int(pixels.max()) + 1)] for c in rgb])
    im.save(path, transparency=CLEAR, optimize=True)


if __name__ == "__main__":
    font, out = sys.argv[1:]
    for name, face, text in (("tw", TC, "烏克魯"), ("cn", SC, "乌克鲁"), ("ja", JP, "ウクルル"), ("ko", KR, "우크룰")):
        save(f"{out}/logo-{name}.png", logo(font, face, text, 204, 84, 3), 2)
        save(f"{out}/logo-{name}-vga.png", logo(font, face, text, 204, 84, 3, gold_vga), 2)
    for name, face, text, h in (("", TC, "黑暗之心", 38), ("-ja", JP, "闇の心臓", 38), ("-ko", KR, "어둠의심장", 30)):  # 繁簡共用一張
        save(f"{out}/ribbon{name}.png", ribbon(font, face, text, 52, h, 3))
        save(f"{out}/ribbon{name}-vga.png", ribbon(font, face, text, 52, h, 3, ((.35, 0xC1), (.6, 0xC7), (1, 0xC8)), 0xC6))
