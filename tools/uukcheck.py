# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
"""檢查 text/*.zh-TW.tsv，或 text/<語言>/ 的日文、韓文譯文。經 tools/run.sh check [ja|ko] 執行，有錯誤時以 1 結束。"""
import sys
from collections import Counter
from pathlib import Path

import langs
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


def option_conflicts(files):
    """訊息裡用 / 分開的選項，畫面上一次印一個。同一個選項不能有兩種譯文，比對規則同 apps/uukrul/loose.go。"""
    loosen = lambda text: text.strip().removesuffix(".").lower()
    errors, first = [], {}
    for name, text in files.items():
        for n, line in enumerate(text.split("\n")[1:], 2):
            cells = line.split("\t")
            if len(cells) != len(HEADER) or not cells[0].startswith("msg:") or cells[3] in EMPTY:
                continue
            source, translation = cells[1].split("/"), cells[2].split("/")
            pairs = [(cells[1], cells[2])]
            if len(source) > 1 and len(source) == len(translation):
                pairs += [(s, t.strip()) for s, t in zip(source, translation)]
            for s, t in pairs:
                if not loosen(s) or not t:
                    continue
                old, where = first.setdefault(loosen(s), (t, f"{name} 第 {n} 行"))
                if old != t:
                    errors.append(f"{name} 第 {n} 行 選項與 {where} 的譯文不同：{loosen(s)}")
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


def overflow(text, serif, wide, lang="zh-TW"):
    """找出放不進原文寬度的譯文。wide(字) 回報是不是全形。"""
    errors = []
    local = lang in ("ja", "ko")
    for n, line in enumerate(text.split("\n")[1:], 2):
        cells = line.split("\t")
        if len(cells) != len(HEADER) or cells[3] in EMPTY | {"part"}:
            continue
        if cells[0].startswith("join:") or cells[0].startswith("item:") and cells[0].endswith(":desc"):
            continue  # 會嵌進別的句子，或自己印一整行，不以原文寬度為準
        if is_message(cells[0], unescape(cells[1])):
            english, chinese = names(unescape(cells[1])), unescape(cells[2])
            chinese = langs.names(chinese, lang) if local else names(chinese)
            for width in MESSAGE_WIDTHS:
                lines = langs.wrap(chinese, width // CELL, lang) if local else wrap_zh(chinese, width // CELL)
                need, room = len(lines), english_lines(serif, english, width)
                if need > room:
                    errors.append(f"第 {n} 行 行數太多：{cells[0]} 寬 {width} 時譯文 {need} 行，英文 {room} 行")
                    break
            continue
        english = unescape(cells[1])
        room = CAPTION if cells[0].startswith("draw:") else text_width(serif, english) // CELL
        if cells[0].startswith("item:"):  # 清單與標題裡首字可能是大寫
            room = min(room, text_width(serif, english[:1].upper() + english[1:]) // CELL)
        shown = unescape(cells[2]).replace("~", "")
        need = sum(1 + wide(ch) for ch in (langs.josa(shown) if lang == "ko" else shown))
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


def scripts(text, lang, glyphs=None):
    """日文與韓文另外查：混進別的語言的字、助詞的寫法、字型裡沒有的字。"""
    errors = []
    for n, line in enumerate(text.split("\n")[1:], 2):
        cells = line.split("\t")
        if len(cells) == len(HEADER) and cells[3] not in EMPTY:
            shown = unescape(cells[2])
            missing = [ch for ch in shown if ch > "~" and ch != "\x7f" and ch not in "→＿" and glyphs is not None and ch not in glyphs]
            bad = langs.script_errors(shown, lang) + (["字型沒有：" + "".join(missing)] if missing else [])
            errors += [f"第 {n} 行 {cells[0]} {e}" for e in bad]
    return errors


def measure(lang):
    """讀原版字型與 Unifont，回傳 (原版字型, 全形判斷, 有字模的字)；缺檔時是 None。"""
    serif, unifont = Path("/orig/SERIF.FNT"), Path("/font", "unifont_jp-17.0.05.hex" if lang == "ja" else "unifont_t-17.0.05.hex")
    if not (serif.is_file() and unifont.is_file()):
        print("沒有原版字型或 Unifont，略過寬度檢查")
        return None
    glyphs = {chr(int(code, 16)): len(bits) == 64 for code, bits in (line.split(":", 1) for line in unifont.read_text("ascii").splitlines())}
    return serif.read_bytes(), lambda ch: glyphs.get(ch, False), glyphs


def examine(text, lang):
    """檢查一批日文或韓文譯文，內容是完整的五欄。"""
    errors, fit = check(text, read_source(Path("/text/en.tsv").read_text("utf-8"))), measure(lang)
    return errors + scripts(text, lang, fit and fit[2]) + (overflow(text, fit[0], fit[1], lang) if fit else [])


def main(folder=Path("/text"), lang="zh-TW"):
    source = read_source(Path("/text/en.tsv").read_text("utf-8"))
    seen, failed = set(), False
    fit = measure(lang)
    for path in sorted(folder.glob(f"*.{lang}.tsv")):
        text = path.read_text("utf-8")
        extra = scripts(text, lang, fit and fit[2]) if lang in ("ja", "ko") else []
        for error in check(text, source, seen) + extra + (overflow(text, fit[0], fit[1], lang) if fit else []):
            failed = True
            print(f"{path.name} {error}")
    everything = {p.name: p.read_text("utf-8") for p in sorted(folder.glob(f"*.{lang}.tsv"))}
    for error in conflicts(everything) + option_conflicts(everything):
        failed = True
        print(error)
    print(f"已收錄 {len(seen & set(source))} / {len(source)}")
    sys.exit(failed)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        main(Path("/text", sys.argv[1]), sys.argv[1])
    main()
