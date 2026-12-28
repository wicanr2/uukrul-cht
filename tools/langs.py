# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
"""日文與韓文的文字規則、分批與合併（docs/spec/024）。規則與 apps/uukrul/lang.go 相同。

經 tools/run.sh 執行：
  langs.py split <語言>           把還沒翻的訊息、物品與怪物分批，寫到 /lang/<語言>/
  langs.py try <語言> <批次>      檢查一批交回的譯文，不寫檔
  langs.py merge <語言>           合併各批，寫到 /text/<語言>/
"""
import re
import sys
from pathlib import Path

HEADER = "key\tsource\ttranslation\tstatus\tnote"
JOSA = {"은(는)": ("은", "는"), "이(가)": ("이", "가"), "을(를)": ("을", "를"), "과(와)": ("과", "와"), "아(야)": ("아", "야"),
        "으로(로)": ("으로", "로"), "이(라)": ("이라", "라"), "이(다)": ("이다", "다")}
JOSA_RE = re.compile("|".join(map(re.escape, JOSA)))
CLOSERS = "’”」』)]"
VOWELS = "aeiou"


def ending(word):
    """最後一個字的尾音：0 沒有，8 是 ㄹ，其他數字是別的尾音。英文依字尾估計。"""
    word = word.rstrip(" ")
    if word and word[-1] in CLOSERS:
        word = word[:-1]
    if not word:
        return 0
    last = word[-1].lower()
    if "가" <= last <= "힣":
        return (ord(last) - 0xAC00) % 28
    if last.isdigit() and last.isascii():
        return {"0": 21, "1": 8, "3": 16, "6": 1, "7": 8, "8": 8}.get(last, 0)
    word = word.lower()
    if last == "l":
        return 8
    if last in "mn" or word.endswith("ng"):
        return 4
    if word.endswith("ck"):
        word = word[:-1]
    if last in "bckpt" and len(word) > 1 and word[-2] in VOWELS and word[-3:-2] not in tuple(VOWELS):
        return 1
    return 0


def josa(text):
    """依前一個字的尾音選助詞。"""
    out, at = "", 0
    for m in JOSA_RE.finditer(text):
        out += text[at:m.start()]
        closed, opened = JOSA[m.group()]
        end = ending(out)
        out += closed if end and not (end == 8 and closed == "으로") else opened
        at = m.end()
    return out + text[at:]


def names(text, lang):
    """把訊息裡的符號換成長度相近的字，供估計行數。"""
    for symbol in "^{|}~\x7f":
        text = text.replace(symbol, "Gandalf")
    he, his = {"ja": ("彼女", "彼女の"), "ko": ("그녀", "그녀의")}[lang]
    for symbol, word in (("[", he), ("\\", he), ("]", his)):
        text = text.replace(symbol, word)
    text = text.replace("`", " ").strip()
    return josa(text) if lang == "ko" else text


NOT_AT_START = "，。、；：！？）」』”’…ぁぃぅぇぉっゃゅょゎァィゥェォッャュョヮヵヶー々・"
NOT_AT_END = "（「『“‘"


def cells_of(ch):
    return 2 if ch >= "\u2e80" else 1


def can_break(before, after, lang):
    if after in NOT_AT_START or before in NOT_AT_END:
        return False
    if " " in (before, after):
        return True
    return lang != "ko" and (cells_of(before) == 2 or cells_of(after) == 2)


def wrap(text, cells, lang):
    lines = []
    for rest in text.split("/"):
        while True:
            rest = rest.lstrip(" ")
            n = used = 0
            while n < len(rest) and used + cells_of(rest[n]) <= cells:
                used += cells_of(rest[n])
                n += 1
            if n in (len(rest), 0):
                if n or not lines:
                    lines.append(rest.rstrip(" "))
                break
            cut = n
            while cut and not can_break(rest[cut - 1], rest[cut], lang):
                cut -= 1
            lines.append(rest[: cut or n].rstrip(" "))
            rest = rest[cut or n:]
    return lines


BARE = re.compile(r"[\^{|}~\x7f*<>](?:은|는|이|가|을|를|과|와|으로|로)(?![가-힣(])")


def japanese(ch):
    try:
        return ch in "⋯←→＿" or bool(ch.encode("euc_jp"))
    except UnicodeEncodeError:
        return False


def script_errors(text, lang):
    """找出不屬於這個語言的字，以及名字後面沒寫成兩種的韓文助詞。"""
    if lang == "ja":
        bad = [ch for ch in text if not ch.isascii() and not japanese(ch)]
        return ["不是日文的字：" + "".join(bad)] if bad else []
    errors = []
    bad = [ch for ch in text if "\u3040" <= ch <= "\u30ff" or "\u3400" <= ch <= "\u9fff"]
    if bad:
        errors.append("有漢字或假名：" + "".join(bad))
    return errors + ["助詞要寫成兩種：" + m.group() for m in BARE.finditer(text)]


def width(text):
    return sum(map(cells_of, text.replace("~", "")))


def pad(translation, like):
    """繁體譯文用兩格以上的空白靠右時，照它的右緣補空白。"""
    if not like.startswith("  "):
        return translation
    translation = translation.lstrip(" ")
    return " " * (width(like) - width(translation)) + translation


def assemble(rows, done, lang):
    """照繁體譯文檔的列與狀態排出這個語言的檔。done 是 {key: (譯文, 備註)}。"""
    out, errors, left = [HEADER], [], dict(done)
    for line in rows.split("\n")[1:]:
        if not line:
            continue
        key, source, chinese, status, note = line.split("\t")
        if status == "skip":
            out.append(line)
            continue
        if status == "blank":
            out.append("\t".join((key, source, "", status, "")))
            continue
        if key not in left:
            errors.append("沒有譯文：" + key)
            continue
        translation, remark = left.pop(key)
        out.append("\t".join((key, source, pad(translation, chinese), status, remark)))
    return "\n".join(out) + "\n", errors + ["多出來的 key：" + key for key in left]


# 一批大約多少個英文字元。訊息照順序切，前後文才連得起來。
BATCH = 26000


def batches(text_dir):
    """回傳 {批次名: [(key, 英文, 繁體, 備註)]}，只有要翻的列。"""
    out = {}
    for name in ("messages", "items", "monsters"):
        rows = [line.split("\t") for line in (text_dir / f"{name}.zh-TW.tsv").read_text("utf-8").split("\n")[1:] if line]
        rows = [(r[0], r[1], r[2], r[4]) for r in rows if r[3] not in ("skip", "blank")]
        group = "messages" if name == "messages" else "names"
        if group == "names":
            out.setdefault("names", []).extend(rows)
            continue
        n, size = 1, 0
        for row in rows:
            if size > BATCH:
                n, size = n + 1, 0
            out.setdefault(f"{group}-{n}", []).append(row)
            size += len(row[1])
    return out


def read_batch(path):
    """讀交回的譯文：key、譯文，可以有第三欄備註。"""
    done, errors = {}, []
    for n, line in enumerate(path.read_text("utf-8").split("\n"), 1):
        cells = line.split("\t")
        if not line.strip():
            continue
        if len(cells) not in (2, 3):
            errors.append(f"第 {n} 行 欄數是 {len(cells)}")
        elif cells[0] in done:
            errors.append(f"第 {n} 行 key 重複：{cells[0]}")
        else:
            done[cells[0]] = (cells[1], cells[2] if len(cells) == 3 else "")
    return done, errors


def files_for(lang, done, text_dir):
    """把所有批次的譯文分到各個檔。只處理每一列都有譯文的檔，回傳 {檔名: 內容} 與錯誤。"""
    out, errors, left = {}, [], dict(done)
    for path in sorted(text_dir.glob("*.zh-TW.tsv")):
        rows = path.read_text("utf-8")
        keys = {line.split("\t")[0] for line in rows.split("\n")[1:] if line}
        mine = {k: left.pop(k) for k in list(left) if k in keys}
        text, bad = assemble(rows, mine, lang)
        errors += [f"{path.name}：{e}" for e in bad]
        out[path.name.replace(".zh-TW.", f".{lang}.")] = text
    return out, errors + ["不認得的 key：" + k for k in left]


def main(argv):
    import uukcheck

    command, lang = argv[:2]
    text_dir, work = Path("/text"), Path("/lang") / lang
    if command == "split":
        work.mkdir(parents=True, exist_ok=True)
        for name, rows in batches(text_dir).items():
            (work / f"{name}.in.tsv").write_text("".join("\t".join(r) + "\n" for r in rows), "utf-8")
            print(name, len(rows), "則", sum(len(r[1]) for r in rows), "個英文字元")
        return 0
    if command == "try":
        want = [line.split("\t") for line in (work / f"{argv[2]}.in.tsv").read_text("utf-8").split("\n") if line]
        done, errors = read_batch(work / f"{argv[2]}.out.tsv")
        errors += ["沒有譯文：" + r[0] for r in want if r[0] not in done]
        errors += ["不是這一批的 key：" + k for k in done if k not in {r[0] for r in want}]
        rows = "\n".join([HEADER] + ["\t".join((r[0], r[1], done[r[0]][0], "draft", "")) for r in want if r[0] in done])
        errors += uukcheck.examine(rows, lang)
        print("\n".join(errors) if errors else f"{argv[2]}：{len(done)} 則都通過")
        return bool(errors)
    if command == "merge":
        done, errors = {}, []
        for path in sorted(work.glob("*.out.tsv")):
            more, bad = read_batch(path)
            errors += [f"{path.name} {e}" for e in bad] + [f"{path.name} key 重複：{k}" for k in more if k in done]
            done |= more
        files, bad = files_for(lang, done, text_dir)
        if errors + bad:
            print("\n".join(errors + bad))
            return 1
        for name, text in files.items():
            (text_dir / lang / name).write_text(text, "utf-8", newline="\n")
        print(f"{len(files)} 個檔")
        return 0
    raise SystemExit("不認得 " + command)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
