#!/usr/bin/env python3
# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
"""畫標題畫面的中文字（docs/spec/018）。輸出 EGA 16 色的 PNG，色號 16 是透明。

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
SC, TC = 2, 3  # 在 .ttc 裡的編號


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


def logo(font, face, text, w, h, gap):
    each = (w - 4 - gap * (len(text) - 1)) // len(text)
    m = np.zeros((h, w), bool)
    for i, rune in enumerate(text):
        x = 1 + i * (each + gap)
        m[1:h - 3, x:x + each] = glyph(font, face, rune, each, h - 4)
    return gold(m)


def ribbon(font, face, text, w, h, gap):
    """直排，每個字上白下黃，與原版旗幟上的字相同；右下加暗紅陰影，壓在淺色底上才清楚。"""
    out = np.full((len(text) * (h + gap) - gap + 2, w + 2), CLEAR, np.uint8)
    for i, rune in enumerate(text):
        m = np.zeros(out.shape, bool)
        y = i * (h + gap)
        m[y:y + h, :w] = glyph(font, face, rune, w, h)
        out[shift(m, 1, 1) | shift(m, 2, 2)] = RED
        rows = np.arange(out.shape[0])[:, None] - y
        out[m] = np.broadcast_to(np.where(rows < h * .55, WHITE, YELLOW), m.shape)[m]
    return out


def save(path, pixels, scale=1):
    pixels = np.kron(pixels, np.ones((scale, scale), np.uint8))
    im = Image.fromarray(pixels, "P")
    im.putpalette([c for rgb in EGA + [(0, 0, 0)] for c in rgb])
    im.save(path, transparency=CLEAR, optimize=True)


if __name__ == "__main__":
    font, out = sys.argv[1:]
    save(out + "/logo-tw.png", logo(font, TC, "烏克魯", 204, 84, 3), 2)
    save(out + "/logo-cn.png", logo(font, SC, "乌克鲁", 204, 84, 3), 2)
    save(out + "/ribbon.png", ribbon(font, TC, "黑暗之心", 52, 38, 3))
