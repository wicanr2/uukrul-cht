# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
"""寫出模擬器測試用的假原版（docs/spec/022）。公開的 runner 上不能有原版，所以用自己寫的小程式代替。

fake.py <輸出 zip>      印出裡面 UUKRUL.EXE 的 SHA-256

程式把畫面塗成一個顏色，左上角 40×40 是白的。按一個鍵就換成那個鍵的顏色，按 Esc 結束。
"""
import hashlib, struct, sys, zipfile

SOURCE = '''
    B81300 CD10         mov ax,13h ; int 10h
    B800A0 8EC0         es = A000h
    B009                al = 9，亮藍
    31FF B900FA F3AA    draw：整個畫面塗成 al
    B00F 31FF BA2800    左上角 40×40 塗白
    B92800 F3AA         row：一列
    81C71801 4A 75F4    下一列
    30E4 CD16           等一個鍵
    3C1B 740C           Esc 就到 quit
    08C0 7502 88E0      沒有 ASCII 的鍵用掃描碼
    2407 0C08 EBD2      al = 8 + 鍵的低 3 位元，回 draw
    B80300 CD10         quit：回文字模式
    B8004C CD21         結束
'''
CODE = b''.join(bytes.fromhex(line[4:24]) for line in SOURCE.splitlines() if line)


def exe():
    size = 32 + len(CODE)
    stack = (len(CODE) + 15) // 16  # 堆疊接在程式後面
    head = struct.pack('<2s13H', b'MZ', size % 512, (size + 511) // 512, 0, 2, 0x20, 0xFFFF, stack, 0x100, 0, 0, 0, 0x1C, 0)
    return head.ljust(32, b'\0') + CODE


if __name__ == '__main__':
    with zipfile.ZipFile(sys.argv[1], 'w') as z:
        for name, data in (('fake/UUKRUL.EXE', exe()), ('fake/README.TXT', b'simulator test only\r\n')):
            z.writestr(zipfile.ZipInfo(name), data)
    print(hashlib.sha256(exe()).hexdigest())
