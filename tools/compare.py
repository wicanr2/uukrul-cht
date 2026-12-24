# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
"""比對 DOSBox 與 dosgolem 跑原版的畫面與存檔。

用法（容器內）：compare.py <DOSBox 目錄> <dosgolem 目錄> <dosgolem 存檔> [e]
兩邊都縮回 320×200。DAC 是 6 位元，兩邊換成 8 位元的算法可能差 1，所以顏色縮回 6 位元再比。
最後加 e 時（EGA）改成量化到 16 色，避開 0x55 與 0x54 這類色階差。
"""
import subprocess
import sys
from pathlib import Path

EGA = [(0, 0, 0), (0, 0, 170), (0, 170, 0), (0, 170, 170), (170, 0, 0), (170, 0, 170), (170, 85, 0), (170, 170, 170),
       (85, 85, 85), (85, 85, 255), (85, 255, 85), (85, 255, 255), (255, 85, 85), (255, 85, 255), (255, 255, 85), (255, 255, 255)]
SCREENS = ("title", "dungeon", "moved", "options", "party")
cache = {}


def ega(rgb):
    if rgb not in cache:
        cache[rgb] = min(range(16), key=lambda i: sum((a - b) ** 2 for a, b in zip(EGA[i], rgb)))
    return cache[rgb]


def six(rgb):
    return tuple(round(c * 63 / 255) for c in rgb)


def load(path, reduce):
    size = subprocess.run(["identify", "-format", "%w %h", path], capture_output=True, text=True, check=True).stdout.split()
    w, h = map(int, size)
    raw = subprocess.run(["convert", path, "-depth", "8", "rgb:-"], capture_output=True, check=True).stdout
    if w % 320 or h % 200 or w // 320 != h // 200:
        sys.exit(f"{path} 是 {w}×{h}，不是 320×200 的整數倍")
    k = w // 320
    return [reduce(tuple(raw[3 * (y * k * w + x * k) : 3 * (y * k * w + x * k) + 3])) for y in range(200) for x in range(320)]


def main():
    left, right, save = map(Path, sys.argv[1:4])
    reduce, total = ega if sys.argv[4:] == ["e"] else six, 0
    for name in SCREENS:
        a, b = load(left / f"{name}.png", reduce), load(right / f"{name}-original.png", reduce)
        diff = [i for i in range(64000) if a[i] != b[i]]
        total += len(diff)
        box = ""
        if diff:
            xs, ys = [i % 320 for i in diff], [i // 320 for i in diff]
            box = f"，範圍 x {min(xs)}–{max(xs)}、y {min(ys)}–{max(ys)}"
        print(f"{name}\t{len(diff)} 點不同{box}")
    a, b = (left / "HOBBIT.IMG").read_bytes(), save.read_bytes()
    bad = [i for i, (x, y) in enumerate(zip(a, b)) if x != y]
    print(f"存檔\t{len(bad)} bytes 不同（長度 {len(a)}、{len(b)}）", [(i, a[i], b[i]) for i in bad[:24]])
    sys.exit(bool(total or bad or len(a) != len(b)))


if __name__ == "__main__":
    main()
