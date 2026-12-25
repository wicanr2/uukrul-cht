# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
"""檢查 text/*.zh-TW.tsv。經 tools/run.sh 執行，有錯誤時以 1 結束。"""
import sys
from collections import Counter
from pathlib import Path

from uuktext import unescape

HEADER = ["key", "source", "translation", "status", "note"]
EMPTY = {"skip", "blank"}  # 譯文欄必須留空；blank 是中文裡不顯示的片段（規格 006）
STATUS = {"draft", "reviewed", "final", "part"} | EMPTY  # part 是拼句子的片段，譯文可以是空的（規格 010）
CONTROLS = "~^$[]{}|%\\\x7f"


def controls(text):
    return Counter(c for c in text if c in CONTROLS)


PRONOUNS = "[\\]"


def is_message(key, english):
    """會走整段訊息的路徑：訊息表，以及帶隊員名或代名詞的程式句型。"""
    return key.startswith("msg:") or english.startswith("~ ") or any(ch in english for ch in "^{}[]\x7f")


def same_controls(key, english, translation, part=False):
    """控制碼的種類與數量要相同。訊息與片段裡的代名詞可以少，不能多。"""
    want, got = controls(english), controls(translation)
    if (part or is_message(key, english)) and all(got[ch] <= want[ch] for ch in PRONOUNS):
        for ch in PRONOUNS:
            want[ch] = got[ch] = 0
    return +want == +got


def check(text, source, seen=None):
    """source 是 {key: 英文原文}。seen 供跨檔查重複。"""
    errors, seen = [], set() if seen is None else seen
    lines = text.split("\n")
    if lines[0].split("\t") != HEADER:
        return ["第 1 行 檔頭不符：" + lines[0]]
    for n, line in enumerate(lines[1:], 2):
        if not line:
            continue
        cells = line.split("\t")
        if len(cells) != len(HEADER):
            errors.append(f"第 {n} 行 欄數不是 {len(HEADER)}：{len(cells)}")
            continue
        key, english, translation, status, _ = cells
        if key in seen:
            errors.append(f"第 {n} 行 key 重複：{key}")
            continue
        seen.add(key)
        if key not in source:
            errors.append(f"第 {n} 行 孤兒 key：{key}")
        elif source[key] != unescape(english):
            errors.append(f"第 {n} 行 原文不符：{key}")
        elif status not in STATUS:
            errors.append(f"第 {n} 行 status 不明：{status}")
        elif status in EMPTY:
            if translation:
                errors.append(f"第 {n} 行 {status} 不應有譯文：{key}")
            elif status == "blank" and controls(source[key]):
                errors.append(f"第 {n} 行 控制碼不符：{key}")
        elif not translation and status != "part":
            errors.append(f"第 {n} 行 沒有譯文：{key}")
        elif not same_controls(key, source[key], unescape(translation), status == "part"):
            errors.append(f"第 {n} 行 控制碼不符：{key}")
    return errors


def conflicts(files):
    """files 是 {檔名: 內容}。執行時只用英文原文查譯文，同一句不能有兩種譯文。"""
    errors, first = [], {}
    for name, text in files.items():
        for n, line in enumerate(text.split("\n")[1:], 2):
            cells = line.split("\t")
            if len(cells) != len(HEADER) or cells[3] == "skip":
                continue
            kind = "part" if cells[3] == "part" else cells[0].split(":")[0]
            old, where = first.setdefault((kind if kind in ("item", "join", "monster", "part") else "", cells[1]), (cells[2], name))
            if old != cells[2]:
                errors.append(f"{name} 第 {n} 行 與 {where} 的譯文不同：{cells[1]}")
    return errors


WIDTHS = {" ": 4, ".": 4, ",": 4, ":": 4, "%": 7}  # 不合字寬規則的字，由執行期量得
CELL = 4  # 覆繪一格的寬度，原版像素
CAPTION = 55  # 圖畫的說明另外放在左下角，不受原文寬度限制（docs/spec/023）
MESSAGE_WIDTHS = (125, 275, 304)  # 右側欄、下方訊息框、物品畫面底列，執行期量得


def names(text):
    """把訊息裡的符號換成長度相近的字，供估計行數。英文代名詞四個字元，中文一個字。"""
    chinese = any(ch >= "\u2e80" for ch in text)
    for symbol in "^{|}~\x7f":
        text = text.replace(symbol, " Gandalf ")
    for symbol in "[\\]":
        text = text.replace(symbol, "他" if chinese else " her")
    return text.replace("`", " ").strip()


def text_width(serif, text):
    """原文印出來的寬度。每列最左的墨點是左緣記號，字寬是最右墨點減左緣加一；
    第 8 欄的墨點凸到下一個字，不計（規格 006）。"""
    total = 0
    for ch in text.replace("~", ""):
        ink = 0
        for bits in serif[ord(ch) * 8 : ord(ch) * 8 + 8]:
            ink |= bits & 0xFE
        low = (ink & -ink).bit_length()
        total += WIDTHS.get(ch, ink.bit_length() - low + 1)
    return total


def overflow(text, serif, wide):
    """找出放不進原文寬度的譯文。wide(字) 回報是不是全形。"""
    errors = []
    for n, line in enumerate(text.split("\n")[1:], 2):
        cells = line.split("\t")
        if len(cells) != len(HEADER) or cells[3] in EMPTY | {"part"}:
            continue
        if cells[0].startswith("join:") or cells[0].startswith("item:") and cells[0].endswith(":desc"):
            continue  # 會嵌進別的句子，或自己印一整行，不以原文寬度為準
        if is_message(cells[0], unescape(cells[1])):
            english, chinese = (names(unescape(c)) for c in cells[1:3])
            for width in MESSAGE_WIDTHS:
                need, room = len(wrap_zh(chinese, width // CELL)), english_lines(serif, english, width)
                if need > room:
                    errors.append(f"第 {n} 行 行數太多：{cells[0]} 寬 {width} 時中文 {need} 行，英文 {room} 行")
                    break
            continue
        english = unescape(cells[1])
        room = CAPTION if cells[0].startswith("draw:") else text_width(serif, english) // CELL
        if cells[0].startswith("item:"):  # 清單與標題裡首字可能是大寫
            room = min(room, text_width(serif, english[:1].upper() + english[1:]) // CELL)
        need = sum(1 + wide(ch) for ch in unescape(cells[2]).replace("~", ""))
        if need > room:
            errors.append(f"第 {n} 行 放不下：{cells[0]} 要 {need} 格，只有 {room} 格")
    return errors


def _can_break(before, after):
    if after in "，。、；：！？）」』”’…" or before in "（「『“‘":
        return False
    return " " in (before, after) or before >= "\u2e80" or after >= "\u2e80"


def wrap_zh(text, cells):
    """中文斷行，規則與 apps/uukrul/message.go 的 wrapZh 相同。"""
    lines = []
    for rest in text.split("/"):
        while True:
            rest = rest.lstrip(" ")
            n = used = 0
            while n < len(rest) and used + 1 + (rest[n] >= "\u2e80") <= cells:
                used += 1 + (rest[n] >= "\u2e80")
                n += 1
            if n in (len(rest), 0):
                if n or not lines:
                    lines.append(rest)
                break
            cut = n
            while cut and not _can_break(rest[cut - 1], rest[cut]):
                cut -= 1
            lines.append(rest[: cut or n])
            rest = rest[cut or n :]
    return lines


def english_lines(serif, text, width):
    """原版把這段英文印成幾行：在空白處斷行，/ 強制換行。"""
    lines = 0
    for part in text.split("/"):
        line = ""
        lines += 1
        for word in part.split(" "):
            longer = f"{line} {word}" if line else word
            if line and text_width(serif, longer) > width:
                lines += 1
                line = word
            else:
                line = longer
    return lines


def read_source(text):
    """讀 text/en.tsv 的內容，回傳 {key: 英文原文}。"""
    rows = [line.split("\t") for line in text.split("\n")[1:] if line]
    return {key: unescape(english) for key, english in rows}


def main(folder=Path("/text"), lang="zh-TW"):
    source = read_source(Path("/text/en.tsv").read_text("utf-8"))
    seen, failed = set(), False
    serif, unifont = Path("/orig/SERIF.FNT"), Path("/font/unifont_t-17.0.05.hex")
    fit = serif.is_file() and unifont.is_file()
    if fit:
        hexes = dict(line.split(":", 1) for line in unifont.read_text("ascii").splitlines())
        wide = lambda ch: len(hexes.get(f"{ord(ch):04X}", "")) == 64
    else:
        print("沒有原版字型或 Unifont，略過寬度檢查")
    for path in sorted(folder.glob(f"*.{lang}.tsv")):
        text = path.read_text("utf-8")
        for error in check(text, source, seen) + (overflow(text, serif.read_bytes(), wide) if fit else []):
            failed = True
            print(f"{path.name} {error}")
    for error in conflicts({p.name: p.read_text("utf-8") for p in sorted(folder.glob(f"*.{lang}.tsv"))}):
        failed = True
        print(error)
    print(f"已收錄 {len(seen & set(source))} / {len(source)}")
    sys.exit(failed)


if __name__ == "__main__":
    main()
