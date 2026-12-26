# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
"""排出打包用的共同內容，並檢查做好的包。在 tools/package.sh 的容器內執行。

stage.py stage <版本> <輸出目錄> [with-data]
stage.py zip <來源目錄> <輸出 zip>
stage.py assets <stage 目錄> <輸出 zip>      Android 內含的資源
stage.py icons <輸出目錄>
stage.py iosapp <stage 目錄> <執行檔> <輸出 .app> <版本> <版本戳> <iPhoneOS|iPhoneSimulator>
stage.py ipa <.app> <輸出 ipa>
stage.py check <包或目錄> <with-data|public>
"""
import hashlib, io, os, pathlib, shutil, struct, sys, zipfile, zlib

REPO, ORIGINAL = pathlib.Path(__file__).resolve().parents[2], pathlib.Path('/orig')
NEEDED = ['UUKRUL.EXE', 'UUKRUL.OVR', 'UUKRUL.LIB', 'MSG.TBL', 'HOBBIT.IMG']

README = '''《The Dark Heart of Uukrul》繁體中文化　{version}
{line}

{intro}

開始玩
------
Windows：把整個資料夾解開，按兩下 uukrul-cht.exe。
Linux：把 AppImage 設成可執行再開。
macOS：解開後在 uukrul.app 上按右鍵選「打開」，第一次要這樣才放行。
Android：安裝 APK。
iPhone、iPad：.ipa 要先用自己的 Apple ID 簽章，步驟在專案網址的 docs/IPHONE.zh-TW.md。

語言：在視窗上方的工具列選繁體中文、简体中文或英文原版，手機版按「設定」。選過的中文會記住。
想一開始就用簡體，Windows 可以開 uukrul-zh-CN.bat，macOS 開 uukrul-zh-CN.command，Linux 加 -lang zh-CN。

第一次會用附贈的 HOBBIT 隊伍開始，之後接續上次存檔的隊伍。
要開別的隊伍，在命令列加 -party 隊伍名，例如 uukrul-cht -party zorros。

按鍵
----
W、A、D　前進、左轉、右轉
Q W E A S D Z X C 或數字鍵盤　戰鬥移動
畫面上的黃色字母　選該項目
Esc　存檔與離開的選單
F12 中文與原版切換　F11 全螢幕　F10 截圖
全螢幕時工具列會收起來，滑鼠移到最上緣就出現。
隊員的名字可以用輸入法打中文，最多 5 個字。手機版只能打英文。

手機版直接點畫面上的字就會選，左邊是方向盤，右邊是確定、選單、鍵盤與設定。

作弊選項
--------
工具列的「作弊」，手機版在「設定」裡。預設全部關著，選擇會記住。
不會受傷、食物全滿、德行與靈力用不完，另外可以加錢。改掉的數值會跟著存檔，關掉不會還原。

存檔
----
Windows　%AppData%\\uukrul-cht\\save
macOS　~/Library/Application Support/uukrul-cht/save
Linux　~/.local/share/uukrul-cht/save
Android　App 的私有目錄，解除安裝會一起刪掉
iPhone　「檔案」App 的「我的 iPhone › Uukrul › save」，刪掉 App 會一起刪掉
按 Esc 再按 S 存檔，按 Q 離開時也會存。直接關視窗或滑掉手機程式不會存。

已知限制
--------
macOS 版在 Linux 上交叉編譯，只做過靜態檢查，沒有在 Mac 上執行過，也沒有簽章。
Windows 版在 Wine 上測過，沒有在實機上測過。手機版只在模擬器上測過。
原版沒有聲音，所以這裡也沒有。

授權
----
中文化的程式與譯文採 RRSAL-1.0，非商業使用免費，全文在 licenses/uukrul-cht.txt。
字型來自 GNU Unifont，採 SIL OFL 1.1。其他程式庫的授權在 licenses/。
原版遊戲屬於 Digital Studios 與 Brøderbund Software，不在本授權範圍內。
專案網址：https://github.com/wicanr2/uukrul-cht
'''
WITH_DATA = '這是完整版，內含原版遊戲，只供自己使用。請不要上傳或散布。'
PUBLIC = '''這是公開版，不含原版遊戲。請把自己的原版檔案（UUKRUL.EXE 那一整個目錄）改名為 original，
放在程式旁邊，或放在下面「存檔」那個目錄的上一層。手機版第一次打開時按「選擇 zip」，挑原版的 zip 檔。'''


def put(path, text, crlf=True):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.replace('\n', '\r\n' if crlf else '\n').encode('utf-8-sig' if crlf else 'utf-8'))


def stage(version, out, data):
    out = pathlib.Path(out)
    shutil.rmtree(out, ignore_errors=True)
    for lang, source in (('zh-TW', REPO / 'text'), ('zh-CN', pathlib.Path('/zh-CN'))):
        target = out / ('text' if lang == 'zh-TW' else 'text-zh-CN')
        target.mkdir(parents=True)
        files = sorted(source.glob(f'*.{lang}.tsv')) + [source / 'labels.tsv', source / 'input.tsv']
        assert len(files) > 10, source
        for f in files:
            shutil.copyfile(f, target / f.name)
    (out / 'font').mkdir()
    shutil.copyfile('/font/uukrul-zh-TW.golemfnt', out / 'font/uukrul-zh-TW.golemfnt')
    lic = out / 'licenses'
    lic.mkdir()
    for src, name in ((REPO / 'LICENSE', 'uukrul-cht.txt'), (pathlib.Path('/dosgolem/LICENSE'), 'dosgolem.txt'),
                      (REPO / 'third_party/unifont/OFL-1.1.txt', 'unifont-OFL-1.1.txt'),
                      (REPO / 'third_party/opencc/LICENSE', 'opencc-Apache-2.0.txt')):
        shutil.copyfile(src, lic / name)
    mods = pathlib.Path('/gomodcache')
    for mod in ('github.com/hajimehoshi/ebiten/v2@v2.9.9', 'github.com/ebitengine/gomobile@v0.0.0-20250923094054-ea854a63cce1',
                'github.com/ebitengine/hideconsole@v1.0.0', 'github.com/ebitengine/oto/v3@v3.4.0', 'github.com/ebitengine/purego@v0.9.0',
                'github.com/jezek/xgb@v1.1.1', 'golang.org/x/sync@v0.17.0', 'golang.org/x/sys@v0.36.0'):
        found = [f for f in (mods / mod).iterdir() if f.name.upper().startswith(('LICENSE', 'COPYING'))]
        assert found, mod
        for f in found:
            shutil.copyfile(f, lic / f"{mod.split('@')[0].replace('/', '_')}-{f.name.lower().removesuffix('.txt')}.txt")
    shutil.copyfile('/goroot-license', lic / 'go.txt')
    title = f'《The Dark Heart of Uukrul》繁體中文化　{version}'
    put(out / 'README-CHT.txt', README.format(version=version, line='=' * 2 * len(title), intro=WITH_DATA if data else PUBLIC))
    if data:
        shutil.copytree(ORIGINAL, out / 'original')
        for f in (out / 'original').iterdir():
            f.chmod(0o644)
    print(sum(1 for p in out.rglob('*') if p.is_file()), '個檔案')


def add_tree(z, root, top):
    for p in sorted(root.rglob('*')):
        info = zipfile.ZipInfo.from_file(p, str(pathlib.PurePosixPath(top) / p.relative_to(root).as_posix()) if top else p.relative_to(root).as_posix())
        info.create_system = 3
        if p.is_dir():
            info.filename = info.filename.rstrip('/') + '/'
            z.writestr(info, b'')
        else:
            assert info.filename.isascii(), info.filename
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, p.read_bytes())


def pack(src, out):
    src = pathlib.Path(src)
    with zipfile.ZipFile(out, 'w') as z:
        add_tree(z, src, src.name)


def assets(src, out):
    """Android：只放遊戲要讀的，不放給人看的說明。"""
    src = pathlib.Path(src)
    with zipfile.ZipFile(out, 'w') as z:
        for name in ('text', 'text-zh-CN', 'font', 'original'):
            if (src / name).is_dir():
                add_tree(z, src / name, name)


# 圖示是自己畫的：黑曜石心臟，每個字一格。
HEART = ['................', '...kkk....kkk...', '..kppbk..kppbk..', '.kppbbbkkpbbbbk.', '.kpbbbbbbbbbbbk.', '.kpbbbbbbbbbbbk.',
         '.kbbbbbbbbbbbdk.', '..kbbbbbbbbbdk..', '..kbbbbbbbbbdk..', '...kbbbbbbbdk...', '....kbbbbbdk....', '.....kbbbdk.....',
         '......kbdk......', '.......kk.......', '................', '................']
COLORS = {'.': (0, 0, 0, 0), 'k': (12, 12, 20, 255), 'p': (190, 170, 255, 255), 'b': (74, 52, 140, 255), 'd': (38, 26, 80, 255)}


def png(size, back=(0, 0, 0, 0)):
    k = size / 16
    color = lambda c: bytes(back if c == '.' else COLORS[c])
    raw = b''.join(b'\0' + b''.join(color(HEART[int(y / k)][int(x / k)]) for x in range(size)) for y in range(size))
    chunk = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
    return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', size, size, 8, 6, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b'')


def icons(out):
    out = pathlib.Path(out)
    out.mkdir(parents=True, exist_ok=True)
    big = png(256)
    (out / 'uukrul.png').write_bytes(big)
    (out / 'icon.png').write_bytes(png(192))
    (out / 'uukrul.icns').write_bytes(b'icns' + struct.pack('>I', len(big) + 16) + b'ic08' + struct.pack('>I', len(big) + 8) + big)


def iosapp(src, binary, out, version, build, platform):
    """iPhone：資源直接放在 App 裡，程式讀得到，不必解開（docs/spec/022）。"""
    src, out = pathlib.Path(src), pathlib.Path(out)
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    for name in ('text', 'text-zh-CN', 'font', 'original', 'licenses'):
        if (src / name).is_dir():
            shutil.copytree(src / name, out / name)
    shutil.copyfile(binary, out / 'uukrul')
    (out / 'uukrul').chmod(0o755)
    plist = (REPO / 'ios/Info.plist').read_text('utf-8')
    for key, value in (('@VERSION@', version), ('@BUILD@', build), ('@PLATFORM@', platform)):
        assert key in plist, key
        plist = plist.replace(key, value)
    (out / 'Info.plist').write_text(plist, 'utf-8')
    (out / 'PkgInfo').write_bytes(b'APPL????')
    for name, size in (('60x60@2x', 120), ('60x60@3x', 180), ('76x76@2x~ipad', 152), ('83.5x83.5@2x~ipad', 167)):
        (out / f'AppIcon{name}.png').write_bytes(png(size, (232, 226, 246, 255)))  # iOS 的圖示不能透明


def ipa(app, out):
    app = pathlib.Path(app)
    with zipfile.ZipFile(out, 'w') as z:
        add_tree(z, app, f'Payload/{app.name}')


def walk(path):
    """列出包裡的每個檔案，zip 裡的 zip 也打開。"""
    path = pathlib.Path(path)
    if path.is_dir():
        for p in path.rglob('*'):
            if p.is_file():
                yield p.relative_to(path).as_posix(), p.read_bytes()
        return
    def inside(name, data):
        yield name, data
        if data[:4] == b'PK\3\4':
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                for n in z.namelist():
                    if not n.endswith('/'):
                        yield from inside(f'{name}!{n}', z.read(n))
    for name, data in inside(path.name, path.read_bytes()):
        yield name, data


def check(path, mode):
    originals = {f.name.upper(): hashlib.sha256(f.read_bytes()).hexdigest() for f in ORIGINAL.iterdir() if f.is_file()}
    hashes, seen, hits = set(originals.values()), {}, []
    for name, data in walk(path):
        base = name.replace('!', '/').rsplit('/', 1)[-1].upper()
        seen[base] = hashlib.sha256(data).hexdigest()
        if seen[base] in hashes or base in originals:
            hits.append(name)
        if name.endswith('.bat'):
            assert data.isascii() and data.count(b'\r\n') == data.count(b'\n'), name
        if base == 'README-CHT.TXT':
            assert data.startswith(b'\xef\xbb\xbf') and data.count(b'\r\n') == data.count(b'\n'), name
    if mode == 'public' and hits:
        sys.exit(f'公開版裡有原版檔案：{hits[:5]}')
    if mode == 'with-data':
        missing = [n for n in NEEDED if seen.get(n) != originals[n]]
        if missing or len(hits) < len(originals):
            sys.exit(f'完整版少了原版檔案：{missing}，{len(hits)}/{len(originals)}')
    print(pathlib.Path(path).name, len(seen), '個檔名，原版檔案', len(hits), '個')


if __name__ == '__main__':
    what, *args = sys.argv[1:]
    if what == 'stage':
        stage(args[0], args[1], len(args) > 2 and args[2] == 'with-data')
    else:
        {'zip': pack, 'assets': assets, 'icons': icons, 'iosapp': iosapp, 'ipa': ipa, 'check': check}[what](*args)
