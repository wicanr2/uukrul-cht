# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
"""從原版檔案抽出英文，寫到 text/en.tsv。經 tools/run.sh 執行。

key：code:<檔名>:<長度位元組的檔案位移>、msg:<檔名>:<索引>:<title|body>
"""
import struct
import sys
from pathlib import Path

import uuktext

TABLES = (("MSG.TBL", 0xA00), ("CGMSG.TBL", 0x200), ("ENDMSG.TBL", 0x20))


def mz_segments(data):
    """回傳 MZ 檔各程式段的檔案起點，取自重定位項指到的段值。"""
    last, pages, relocs, header = struct.unpack_from("<4H", data, 2)
    table = struct.unpack_from("<H", data, 24)[0]
    base = header * 16
    end = pages * 512 - (512 - last if last else 0)
    segments = {0}
    for i in range(relocs):
        off, seg = struct.unpack_from("<2H", data, table + 4 * i)
        pos = base + seg * 16 + off
        if pos + 2 <= end:
            segments.add(struct.unpack_from("<H", data, pos)[0])
    return sorted({base + s * 16 for s in segments if base + s * 16 < end}), end


def ovr_units(data):
    """UUKRUL.OVR 檔頭從位移 4 起是 u32 單元起點，遇 0 結束。0x100 起的區段一併掃描。"""
    starts, pos = [0x100], 4
    while (value := struct.unpack_from("<I", data, pos)[0]) != 0:
        starts.append(value)
        pos += 4
    return starts, len(data)


def collect(orig):
    rows, unresolved = {}, []
    for name, split in (("UUKRUL.EXE", mz_segments), ("UUKRUL.LIB", mz_segments), ("UUKRUL.OVR", ovr_units)):
        data = (orig / name).read_bytes()
        starts, end = split(data)
        for a, b in zip(starts, starts[1:] + [end]):
            for off, text in uuktext.pascal_strings(data[a:b], a):
                rows[f"code:{name}:{off:X}"] = text
    dictionary = uuktext.Dictionary((orig / "DICTION.TBL").read_bytes())
    for name, size in TABLES:
        found, bad = uuktext.messages((orig / name).read_bytes(), dictionary, size)
        rows.update({f"msg:{name}:{i}:{part}": text for i, part, text in found})
        unresolved += [f"msg:{name}:{i}" for i in bad]
    return list(rows.items()), unresolved


def catalog(rows):
    return "key\tsource\n" + "".join(f"{key}\t{uuktext.escape(text)}\n" for key, text in rows)


def main():
    rows, unresolved = collect(Path("/orig"))
    Path("/text/en.tsv").write_text(catalog(rows), encoding="utf-8", newline="\n")
    for prefix in ("code:UUKRUL.EXE", "code:UUKRUL.LIB", "code:UUKRUL.OVR", *(f"msg:{n}" for n, _ in TABLES)):
        chosen = [t for k, t in rows if k.startswith(prefix)]
        print(f"{prefix}\t{len(chosen)} 條\t{sum(map(len, chosen))} 字元")
    print("未解：" + "、".join(unresolved), file=sys.stderr)


if __name__ == "__main__":
    main()
