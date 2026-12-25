# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
"""《The Dark Heart of Uukrul》文字解碼：DICTION.TBL 字典與 Pascal 字串常數。

訊息的編碼：
  0x01-0x1F  雙字母表（DICTION.TBL 0x182，31 組）
  0x20-0x7F  ASCII 原字元
  0x80-0xCA  共用詞，0xCB 起是情境詞，由呼叫端選一個起點
字典裡每個詞的第一個位元組 bit 7 設為 1，0xFF 是填充。
"""

import re
import struct

PAIRS = 0x182
COMMON_END = 0x180
CONTEXT_SHOP = 0x480
CONTEXTS = {1: 0x200, 2: 0x340, 3: CONTEXT_SHOP}
HIGH_BANK = 1024
HIGH_BANK_SHIFT = 0x800


class TextError(ValueError):
    pass


def escape(text):
    """TSV 欄位的寫法：反斜線寫成兩個，控制字元 7F 寫成 \\x7f。"""
    return text.replace("\\", "\\\\").replace("\x7f", "\\x7f")


def unescape(text):
    return re.sub(r"\\(\\|x7f)", lambda m: "\\" if m[1] == "\\" else "\x7f", text)


def _words(data):
    words, cur = [], None
    for b in data:
        if b == 0xFF:
            if cur is not None:
                words.append(cur)
                cur = None
        elif b & 0x80:
            if cur is not None:
                words.append(cur)
            cur = chr(b & 0x7F)
        elif cur is not None and 0x20 <= b < 0x7F:
            cur += chr(b)
        elif cur is not None:
            words.append(cur)
            cur = None
    if cur is not None:
        words.append(cur)
    return words


class Dictionary:
    def __init__(self, data):
        self.data = data
        self.pairs = [data[PAIRS + 2 * i : PAIRS + 2 * i + 2].decode("ascii") for i in range(31)]
        self.common = _words(data[:COMMON_END])

    def context(self, start):
        """情境詞從 start 起，到第一段 0xFF 填充為止。"""
        end = self.data.find(b"\xff", start)
        return _words(self.data[start : end if end >= 0 else len(self.data)])

    def expand(self, raw, context):
        words = self.common + self.context(context)
        out = []
        for i, b in enumerate(raw):
            if 0x01 <= b <= 0x1F:
                out.append(self.pairs[b - 1])
            elif 0x20 <= b <= 0x7F:
                out.append(chr(b))
            elif 0x80 <= b < 0x80 + len(words):
                out.append(words[b - 0x80])
            else:
                raise TextError(f"位移 {i} 的碼 {b:02X} 不在字典內")
        return "".join(out)


def pascal_strings(code, base):
    """找出有 `mov di, 位移` 指著的 Pascal 字串，回傳 (檔案位移, 文字)。

    7F 代表隊員的名字，算文字。base 是這段程式碼位移 0 在檔案中的位置。其他取址方式掃不到，結果是下界。
    """
    refs = {code[i + 1] | code[i + 2] << 8 for i in range(len(code) - 2) if code[i] == 0xBF}
    found = []
    for off in sorted(refs):
        if off >= len(code):
            continue
        n = code[off]
        body = code[off + 1 : off + 1 + n]
        if n and len(body) == n and all(0x20 <= c <= 0x7F for c in body):
            found.append((base + off, body.decode("ascii")))
    return found


def _record(data, pos, dictionary):
    if pos >= len(data) or data[pos] & 3 not in CONTEXTS:
        raise TextError(f"{pos:X} 沒有可用的首位元組")
    context, title = CONTEXTS[data[pos] & 3], data[pos] >> 2
    body = pos + 1 + title
    parts = []
    if title:
        raw = data[pos + 1 : body]
        if 0 not in raw and data[body : body + 1] == b"\0":
            raw += b"\0"  # MSG.TBL 752 的長度沒算進結尾的 00。標題完整，本文是空的
        if raw.find(0) != len(raw) - 1:
            raise TextError(f"{pos:X} 的標題長度 {title} 沒有落在第一個 00")
        parts.append(("title", dictionary.expand(raw[:-1], context)))
    end = data.find(0, body)
    if end < 0:
        raise TextError(f"{pos:X} 沒有結尾 00")
    if end > body or not parts:
        parts.append(("body", dictionary.expand(data[body:end], context)))
    return parts


def messages(data, dictionary, table_size):
    """解 MSG.TBL、CGMSG.TBL、ENDMSG.TBL。

    回傳 ([(索引, "title" 或 "body", 文字)], [未解的索引])。檔頭是 u16 指標表，
    指到表內或表尾的是空指標。每筆的首位元組低 2 位元選情境詞起點，高 6 位元是
    標題長度（含結尾 00），0 代表沒有標題。索引 1024 起的指標要加 0x800。
    """
    rows, unresolved = [], []
    for i in range(table_size // 2):
        pos = data[2 * i] | data[2 * i + 1] << 8
        if pos <= table_size:
            continue
        if i >= HIGH_BANK:
            pos += HIGH_BANK_SHIFT
        try:
            rows += [(i, part, text) for part, text in _record(data, pos, dictionary)]
        except TextError:
            unresolved.append(i)
    return rows, unresolved


ITEM_WORDS = ("the ", "with ", "has ", "of ", "it ", "is ", "it is a", "there ", "are ")
ITEM_TEXT = 0x300  # 指標表之後；指標減 B000h 再加這個值
MONSTER_NAMES = 0x550


def _marked(data, start):
    """從 start 起，每段第一個字元 bit 7 為 1。回傳各段原文。"""
    out = []
    for b in data[start:]:
        if b >= 0x80:
            out.append([b & 0x7F])
        elif out:
            out[-1].append(b)
    return [bytes(x) for x in out]


def items(data):
    """ITEMNAME.TBL：{編號: (未鑑定名, 鑑定後名, 描述)}，格式見 docs/spec/008。"""
    pointers = struct.unpack_from("<384H", data, 0)

    def text(pointer, base):
        raw = _marked(data, pointer - 0xB000 + ITEM_TEXT)[0]
        words = {i + 1: w for i, w in enumerate(ITEM_WORDS)} | {0x7F: base + " "}
        return "".join(words.get(b) or chr(b) for b in raw).rstrip(" ")

    out = {}
    for i in range(128):
        base = text(pointers[i], "")
        out[i] = (base, text(pointers[128 + i], base), text(pointers[256 + i], base))
    return out


def monsters(data):
    """MONSTERS.TBL 的名稱：{編號: 名稱}。00 與 $ 是空位。"""
    names = (raw.decode("latin1") for raw in _marked(data, MONSTER_NAMES))
    return {i: n for i, n in enumerate(names) if n.isprintable() and n != "$"}


def drawings(data):
    """INSCRIPS.TBL 裡牆上的圖：{第幾張: 圖裡的字}，依印出的順序，以一個空白分開（docs/spec/023）。

    首位元組是橫向位置，之後逐行，每行最後一個字元加 80h，80h 是全圖結束。
    3 至 9 是後面那個字元的重複次數，a 至 z 是英文字母，其餘是線條。沒有三個字母以上的字就不收。
    """
    starts = []
    while (at := struct.unpack_from("<H", data, 2 * len(starts))[0]) != 0:
        starts.append(at)
    ends = dict(zip(sorted(starts), sorted(starts)[1:] + [len(data)]))
    out = {}
    for n, at in enumerate(starts):
        text, repeat = "", 1
        for b in data[at + 1 : ends[at]]:
            if b == 0x80:
                break
            if 0x33 <= b <= 0x39:
                repeat = b - 0x30
                continue
            text += chr(b & 0x7F) * repeat + (" " if b >= 0x80 else "")
            repeat = 1
        words = re.findall("[a-z]+", text)
        if any(len(w) > 2 for w in words):
            out[n] = " ".join(words)
    return out
