# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
"""檢查 text/*.zh-TW.tsv。經 tools/run.sh 執行，有錯誤時以 1 結束。"""
import sys
from collections import Counter
from pathlib import Path

from uuktext import unescape

HEADER = ["key", "source", "translation", "status", "note"]
STATUS = {"draft", "reviewed", "final", "skip"}
CONTROLS = "~^$[]{}|%\\\x7f"


def controls(text):
    return Counter(c for c in text if c in CONTROLS)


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
        elif status == "skip":
            if translation:
                errors.append(f"第 {n} 行 skip 不應有譯文：{key}")
        elif not translation:
            errors.append(f"第 {n} 行 沒有譯文：{key}")
        elif controls(source[key]) != controls(unescape(translation)):
            errors.append(f"第 {n} 行 控制碼不符：{key}")
    return errors


def read_source(text):
    """讀 text/en.tsv 的內容，回傳 {key: 英文原文}。"""
    rows = [line.split("\t") for line in text.split("\n")[1:] if line]
    return {key: unescape(english) for key, english in rows}


def main():
    source = read_source(Path("/text/en.tsv").read_text("utf-8"))
    seen, failed = set(), False
    for path in sorted(Path("/text").glob("*.zh-TW.tsv")):
        for error in check(path.read_text("utf-8"), source, seen):
            failed = True
            print(f"{path.name} {error}")
    print(f"已收錄 {len(seen & set(source))} / {len(source)}")
    sys.exit(failed)


if __name__ == "__main__":
    main()
