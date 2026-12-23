# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
"""由繁體譯文產生簡體譯文（docs/spec/011）。經 tools/run.sh simplify 執行。"""
from pathlib import Path

import uukcheck


def table(text, skip_header=False):
    """讀對照表：第一欄繁體，第二欄簡體。OpenCC 的字表用空白列出好幾個候選，取第一個。"""
    pairs = {}
    for line in text.split("\n")[skip_header:]:
        cells = line.split("\t")
        if len(cells) >= 2:
            pairs[cells[0]] = cells[1].split(" ")[0]
    return pairs


def convert(text, tables):
    """依序查各表，都取最長相符；都沒有就照原樣。"""
    longest = [max(map(len, t), default=0) for t in tables]
    out, i = [], 0
    while i < len(text):
        for pairs, limit in zip(tables, longest):
            size = next((n for n in range(min(limit, len(text) - i), 0, -1) if text[i : i + n] in pairs), 0)
            if size:
                out.append(pairs[text[i : i + size]])
                break
        else:
            size = 1
            out.append(text[i])
        i += size
    return "".join(out)


def simplify(tsv, tables):
    """只轉譯文欄，其他欄位不動。"""
    lines = tsv.split("\n")
    for n, line in enumerate(lines[1:], 1):
        cells = line.split("\t")
        if len(cells) == 5:
            cells[2] = convert(cells[2], tables)
            lines[n] = "\t".join(cells)
    return "\n".join(lines)


def side_files(files, tables):
    """譯文以外也要放進簡體目錄的檔：畫成圖的標籤轉簡體，可以用中文打的詞照樣複製。"""
    out = dict(files)
    lines = files["labels.tsv"].split("\n")
    for n, line in enumerate(lines[1:], 1):
        cells = line.split("\t")
        if len(cells) == 3:
            cells[1] = convert(cells[1], tables)
            lines[n] = "\t".join(cells)
    out["labels.tsv"] = "\n".join(lines)
    return out


def load(terms, opencc):
    """依優先順序回傳三張表：本專案的用詞、OpenCC 的詞、OpenCC 的字。"""
    return [table(terms.read_text("utf-8"), skip_header=True)] + [
        table((opencc / name).read_text("utf-8")) for name in ("TSPhrases.txt", "TSCharacters.txt")]


def main():
    tables, out = load(Path("/text/zh-CN.tsv"), Path("/opencc")), Path("/out")
    sources = sorted(Path("/text").glob("*.zh-TW.tsv"))
    for old in out.glob("*.zh-CN.tsv"):
        old.unlink()
    for path in sources:
        name = path.name.replace(".zh-TW.", ".zh-CN.")
        (out / name).write_text(simplify(path.read_text("utf-8"), tables), encoding="utf-8", newline="\n")
    side = {name: Path("/text", name).read_text("utf-8") for name in ("labels.tsv", "input.tsv")}
    for name, text in side_files(side, tables).items():
        (out / name).write_text(text, encoding="utf-8", newline="\n")
    print(f"{len(sources)} 個檔")
    uukcheck.main(out, "zh-CN")


if __name__ == "__main__":
    main()
