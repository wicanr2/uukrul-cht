# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
"""統計主訊息表有哪些在觸發它的場合出現過，並列出走訪時留在畫面上的英文。經 tools/probe.sh coverage 執行。

讀 workplace/survey/ 底下走訪留下的紀錄，和 text/messages.zh-TW.tsv 的原文對照，列出還沒看過的。
英文依畫面座標歸在一起：整欄都是英文的位置，多半是漏接的欄位；人名與玩家打的字本來就是英文。
"""
import ast
import csv
import re
import sys
from pathlib import Path

SYMBOLS = re.compile(r"[\x7f~^\[\]{}|\\<>%]")


def norm(text):
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


def seen_in(lines):
    """紀錄有兩種：逐步的「E 原文」，以及以 Tab 分欄、最後一欄是引號括起的原文。"""
    for line in lines:
        text = line.strip()
        if text.startswith("E "):
            yield norm(text[2:])  # 後面附註的中文會一併濾掉
        elif "\t訊息" in text:
            try:
                yield norm(ast.literal_eval(text.split("\t")[-1]))
            except (SyntaxError, ValueError):
                pass


def matcher(seen):
    """回傳判斷一則原文有沒有出現過的函式。符號代入名字，最多六個字。"""
    joined = "\n".join(sorted(seen))

    def hit(source):
        if norm(source) in seen:
            return True
        parts = SYMBOLS.split(source)
        if len(parts) == 1:
            return False
        body = r" ?(?:\w+ ?){0,6}".join(re.escape(norm(p)) for p in parts)
        return re.search(rf"^ ?{body} ?$", joined, re.M) is not None

    return hit


def english_in(lines):
    """逐步紀錄裡的「印英 x,y 文字」，單獨一個字母與名單欄（x=38）不算。"""
    for line in lines:
        found = re.match(r"\s*印英 (\d+),(\d+) (.*[A-Za-z]{2}.*)", line)
        if found and found[1] != "38" and "@" not in found[3]:
            yield (int(found[1]), int(found[2])), found[3].strip()


def main(text, logs):
    seen, english = set(), {}
    for path in sorted(Path(logs).rglob("*.txt")):
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        seen.update(seen_in(lines))
        for place, words in english_in(lines):
            english.setdefault(place, set()).add(words)
    hit = matcher(seen)
    with open(Path(text) / "messages.zh-TW.tsv", encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE)
                if r["key"].startswith("msg:MSG.TBL:") and r["status"] != "skip"]
    missing = [r for r in rows if not hit(r["source"].replace("\\x7f", "\x7f").replace("\\\\", "\\"))]
    for r in missing:
        print(f"{r['key'][12:]}\t{r['source'].strip()[:100]}")
    for (x, y), words in sorted(english.items()):
        print(f"# 畫面上的英文 {x},{y}：{'、'.join(sorted(words)[:6])}{'⋯⋯' if len(words) > 6 else ''}")
    print(f"# 主訊息 {len(rows)} 則，在現場看過 {len(rows) - len(missing)} 則，還沒 {len(missing)} 則")


if __name__ == "__main__":
    main(*sys.argv[1:3])
