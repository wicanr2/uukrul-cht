# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
"""產生 8×16 的 GOLEMFNT：全部漢字、假名與韓文，加上譯文用到的其他字。經 tools/run.sh font 執行。

有兩份：日文的漢字字形不同，自己一份，其他語言共用一份（docs/spec/024）。兩份收的字相同。

來源是 GNU Unifont 的 hex 檔。全形字拆成左右兩個 8×16 字模，右半的碼點加 0x100000。
"""
import hashlib
import struct
import sys
from pathlib import Path

RIGHT_HALF = 0x100000
SOURCES = {  # 產物: (Unifont 17.0.05 的 hex 檔, SHA-256)
    "uukrul-zh-TW": ("unifont_t-17.0.05.hex", "169634258e4037b507beaafad5d72edc2e44b3faeaa856d9669e4657d1eee454"),
    "uukrul-ja": ("unifont_jp-17.0.05.hex", "3e88e5e98470e7547555202cebb13bcd4c393d417e2296a0f0f8adade7d37f43"),
}


class FontError(ValueError):
    pass


def characters(files):
    """譯文檔內容用到的字，加上全部可列印 ASCII。"""
    chars = {chr(c) for c in range(0x20, 0x7F)} | set("↵£←→「」“”：他她的彼女？（）・")  # 執行時才產生：圖示、代名詞、箭頭、引號、介面（規格 006、007、009、024）
    for text in files:
        for line in text.split("\n")[1:]:
            cells = line.split("\t")
            if len(cells) >= 4 and cells[3] not in ("skip", "blank"):
                chars.update(cells[2].replace("\\x7f", "").replace("＿", ""))
    return "".join(sorted(chars))


def letters(hex_text):
    """hex 檔裡有字模、玩家取名會用到的字：假名、漢字、韓文音節（docs/spec/012、024）。"""
    codes = (int(line.split(":", 1)[0], 16) for line in hex_text.splitlines() if ":" in line)
    return "".join(chr(c) for c in codes if 0x3041 <= c <= 0x3096 or 0x30A1 <= c <= 0x30FC or 0x4E00 <= c <= 0x9FFF or 0xAC00 <= c <= 0xD7A3)


def build(hex_text, chars):
    rows = dict(line.split(":", 1) for line in hex_text.splitlines() if ":" in line)
    glyphs, missing = [], []
    for ch in chars:
        bits = bytes.fromhex(rows.get(f"{ord(ch):04X}", ""))
        if len(bits) == 16:
            glyphs.append((ord(ch), bits))
        elif len(bits) == 32:
            glyphs += [(ord(ch), bits[0::2]), (ord(ch) + RIGHT_HALF, bits[1::2])]
        else:
            missing.append(ch)
    if missing:
        raise FontError("缺字模：" + "".join(missing))
    body = b"".join(struct.pack("<IB", code, 1) + bits for code, bits in sorted(glyphs))
    return b"GOLEMFNT" + struct.pack("<HHI", 8, 16, len(glyphs)) + body


def main():
    files = sorted(Path("/text").glob("*.zh-TW.tsv")) + sorted(Path("/out").glob("*.zh-CN.tsv")) + sorted(Path("/text").glob("*/*.*.tsv"))
    used = set(characters([p.read_text("utf-8") for p in files]))
    for name, (source, digest) in SOURCES.items():
        raw = Path("/font", source).read_bytes()
        if hashlib.sha256(raw).hexdigest() != digest:
            sys.exit(f"{source} 的雜湊不符")
        hex_text = raw.decode("ascii")
        chars = "".join(sorted(used | set(letters(hex_text))))
        data = build(hex_text, chars)
        Path("/font", name + ".golemfnt").write_bytes(data)
        print(f"{name}：{len(chars)} 字，{len(data)} bytes，SHA-256 {hashlib.sha256(data).hexdigest()}")


if __name__ == "__main__":
    main()
