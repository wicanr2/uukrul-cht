# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
"""產生 8×16 的 GOLEMFNT：全部漢字，加上譯文用到的其他字。經 tools/run.sh font 執行。

來源是 GNU Unifont 的 hex 檔。全形字拆成左右兩個 8×16 字模，右半的碼點加 0x100000。
"""
import hashlib
import struct
import sys
from pathlib import Path

RIGHT_HALF = 0x100000
UNIFONT_SHA256 = "169634258e4037b507beaafad5d72edc2e44b3faeaa856d9669e4657d1eee454"


class FontError(ValueError):
    pass


def characters(files):
    """譯文檔內容用到的字，加上全部可列印 ASCII。"""
    chars = {chr(c) for c in range(0x20, 0x7F)} | set("↵£←→「」“”：他她的")  # 執行時才產生：圖示、代名詞、箭頭、引號（規格 006、007、009）
    for text in files:
        for line in text.split("\n")[1:]:
            cells = line.split("\t")
            if len(cells) >= 4 and cells[3] not in ("skip", "blank"):
                chars.update(cells[2].replace("\\x7f", ""))
    return "".join(sorted(chars))


def han(hex_text):
    """hex 檔裡有字模的漢字（4E00–9FFF）。"""
    codes = (int(line.split(":", 1)[0], 16) for line in hex_text.splitlines() if ":" in line)
    return "".join(chr(c) for c in codes if 0x4E00 <= c <= 0x9FFF)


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
    source = Path("/font/unifont_t-17.0.05.hex").read_bytes()
    if hashlib.sha256(source).hexdigest() != UNIFONT_SHA256:
        sys.exit("unifont_t-17.0.05.hex 的雜湊不符")
    files = sorted(Path("/text").glob("*.zh-TW.tsv")) + sorted(Path("/out").glob("*.zh-CN.tsv"))
    hex_text = source.decode("ascii")
    chars = "".join(sorted(set(characters([p.read_text("utf-8") for p in files])) | set(han(hex_text))))
    data = build(hex_text, chars)
    Path("/font/uukrul-zh-TW.golemfnt").write_bytes(data)
    print(f"{len(chars)} 字，{len(data)} bytes，SHA-256 {hashlib.sha256(data).hexdigest()}")


if __name__ == "__main__":
    main()
