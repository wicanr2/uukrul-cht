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
TEXTS = {'zh-TW': 'text', 'zh-CN': 'text-zh-CN', 'ja': 'text-ja', 'ko': 'text-ko'}  # 語言與包裡的目錄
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

語言：在視窗上方的工具列選繁體中文、简体中文、日本語、한국어或英文原版，手機版按「設定」。選過的會記住。
想一開始就用別的語言，Windows 可以開 uukrul-zh-CN.bat、uukrul-ja.bat 或 uukrul-ko.bat，macOS 開同名的 .command，
Linux 加 -lang zh-CN、-lang ja 或 -lang ko。

第一次會用附贈的 HOBBIT 隊伍開始，之後接續上次存檔的隊伍。
要開別的隊伍，在命令列加 -party 隊伍名，例如 uukrul-cht -party zorros。

按鍵
----
W、A、D　前進、左轉、右轉
Q W E A S D Z X C 或數字鍵盤　戰鬥移動
畫面上的黃色字母　選該項目
Esc　存檔與離開的選單
F12 譯文與原版切換　F11 全螢幕　F10 截圖
全螢幕時工具列會收起來，滑鼠移到最上緣就出現。
隊員的名字可以用輸入法打中文、日文或韓文，最多 5 個字。手機版只能打英文。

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
README_JA = '''『The Dark Heart of Uukrul』日本語版　{version}
{line}

{intro}

遊び方
------
Windows：フォルダーごと展開し、uukrul-ja.bat をダブルクリックします。
Linux：AppImage に実行権限を付け、-lang ja を付けて起動します。
macOS：展開した uukrul-ja.command を開きます。初回は uukrul.app を右クリックして「開く」を選ぶ必要があります。
Android：APK を入れます。端末の言語が日本語なら、日本語で始まります。
iPhone、iPad：.ipa はご自分の Apple ID で署名してから入れてください。

言語は、画面上のツールバーで切り替えられます。スマートフォンでは「設定」を押します。選んだ言語は次回も使われます。
最初は付属の HOBBIT 隊で始まり、次からは最後に保存した隊で再開します。

キー操作
--------
W、A、D　前進、左を向く、右を向く
Q W E A S D Z X C またはテンキー　戦闘中の移動
画面の黄色い文字　その項目を選ぶ
Esc　保存と終了のメニュー
F12　訳文と英語原版の切り替え　F11　全画面　F10　画面の保存
仲間の名前は、日本語入力で 5 文字まで付けられます（パソコン版のみ）。
呪文、祈り、聖域、転送所の名前など、ゲームに打ち込む言葉は英字のままです。

保存
----
Windows　%AppData%\\uukrul-cht\\save
macOS　~/Library/Application Support/uukrul-cht/save
Linux　~/.local/share/uukrul-cht/save
Esc に続けて S を押すと保存されます。ウィンドウを閉じただけでは保存されません。

ご注意
------
訳文は AI が翻訳し、別の AI が校正したものです。日本語を母語とする人の確認は受けていません。
オリジナル版に音はないため、この版にも音はありません。
macOS 版は動作を確かめていません。Windows 版は Wine、スマートフォン版はエミュレーターで確かめました。

ライセンス
----------
日本語化のプログラムと訳文は RRSAL-1.0 です。非商用なら無償で使えます。全文は licenses/uukrul-cht.txt にあります。
フォントは GNU Unifont（SIL OFL 1.1）です。
オリジナル版のゲームは Digital Studios と Brøderbund Software のもので、このライセンスには含まれません。
https://github.com/wicanr2/uukrul-cht
'''
WITH_DATA_JA = 'これはオリジナル版のゲームを含む完全版で、個人で使うためのものです。アップロードや配布はしないでください。'
PUBLIC_JA = '''これは公開版で、オリジナル版のゲームは含まれていません。お持ちのオリジナル版（UUKRUL.EXE のあるフォルダー全体）を original という名前に変え、
プログラムの隣、または下の「保存」のフォルダーの一つ上に置いてください。スマートフォンでは初回に「zip を選ぶ」を押します。'''
README_KO = '''《The Dark Heart of Uukrul》 한국어판　{version}
{line}

{intro}

시작하기
--------
Windows: 폴더째 압축을 풀고 uukrul-ko.bat을 두 번 누릅니다.
Linux: AppImage에 실행 권한을 주고 -lang ko를 붙여 실행합니다.
macOS: 압축을 풀고 uukrul-ko.command를 엽니다. 처음에는 uukrul.app을 오른쪽 클릭해 “열기”를 골라야 합니다.
Android: APK를 설치합니다. 기기 언어가 한국어이면 한국어로 시작합니다.
iPhone, iPad: .ipa는 자신의 Apple ID로 서명한 뒤 설치해 주세요.

언어는 창 위쪽 도구 모음에서 바꿀 수 있습니다. 휴대전화에서는 “설정”을 누릅니다. 고른 언어는 다음에도 그대로 쓰입니다.
처음에는 함께 들어 있는 HOBBIT 일행으로 시작하고, 다음부터는 마지막에 저장한 일행으로 이어집니다.

조작
----
W, A, D　전진, 왼쪽으로 돌기, 오른쪽으로 돌기
Q W E A S D Z X C 또는 숫자 키패드　전투 중 이동
화면의 노란 글자　그 항목 고르기
Esc　저장과 종료 메뉴
F12　번역과 영어 원판 전환　F11　전체 화면　F10　화면 저장
동료의 이름은 한글 입력기로 다섯 글자까지 지을 수 있습니다(컴퓨터판만).
주문, 기도문, 성소, 전송소의 이름처럼 게임에 직접 입력하는 말은 영문 그대로입니다.

저장
----
Windows　%AppData%\\uukrul-cht\\save
macOS　~/Library/Application Support/uukrul-cht/save
Linux　~/.local/share/uukrul-cht/save
Esc를 누르고 S를 누르면 저장됩니다. 창만 닫으면 저장되지 않습니다.

알아 두실 점
------------
번역은 AI가 하고 다른 AI가 교정했습니다. 한국어를 모국어로 쓰는 사람의 검토는 받지 않았습니다.
원판에 소리가 없으므로 이 판에도 소리가 없습니다.
macOS판은 실행해 보지 못했습니다. Windows판은 Wine에서, 휴대전화판은 에뮬레이터에서 확인했습니다.

사용 허락
---------
한국어화 프로그램과 번역은 RRSAL-1.0이며, 비상업적 용도로는 무료입니다. 전문은 licenses/uukrul-cht.txt에 있습니다.
글꼴은 GNU Unifont(SIL OFL 1.1)입니다.
원판 게임은 Digital Studios와 Brøderbund Software의 것이며 이 사용 허락에 포함되지 않습니다.
https://github.com/wicanr2/uukrul-cht
'''
WITH_DATA_KO = '이것은 원판 게임이 들어 있는 완전판이며 개인용입니다. 올리거나 배포하지 말아 주세요.'
PUBLIC_KO = '''이것은 공개판이며 원판 게임이 들어 있지 않습니다. 가지고 계신 원판(UUKRUL.EXE가 있는 폴더 전체)의 이름을 original로 바꾸어
프로그램 옆이나 아래 “저장” 폴더의 바로 위에 두세요. 휴대전화에서는 처음에 “zip 선택”을 누릅니다.'''
WITH_DATA = '這是完整版，內含原版遊戲，只供自己使用。請不要上傳或散布。'
PUBLIC = '''這是公開版，不含原版遊戲。請把自己的原版檔案（UUKRUL.EXE 那一整個目錄）改名為 original，
放在程式旁邊，或放在下面「存檔」那個目錄的上一層。手機版第一次打開時按「選擇 zip」，挑原版的 zip 檔。'''


def put(path, text, crlf=True):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.replace('\n', '\r\n' if crlf else '\n').encode('utf-8-sig' if crlf else 'utf-8'))


def stage(version, out, data):
    out = pathlib.Path(out)
    shutil.rmtree(out, ignore_errors=True)
    for lang, folder in TEXTS.items():
        source = {'zh-TW': REPO / 'text', 'zh-CN': pathlib.Path('/zh-CN')}.get(lang, REPO / 'text' / lang)
        target = out / folder
        target.mkdir(parents=True)
        files = sorted(source.glob(f'*.{lang}.tsv')) + [source / 'labels.tsv', source / 'input.tsv']
        assert len(files) > 10, source
        for f in files:
            shutil.copyfile(f, target / f.name)
    (out / 'font').mkdir()
    for name in ('uukrul-zh-TW', 'uukrul-ja'):  # 日文的漢字字形不同，自己一份（docs/spec/024）
        shutil.copyfile(f'/font/{name}.golemfnt', out / f'font/{name}.golemfnt')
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
    for name, text, intro in (('CHT', README, WITH_DATA if data else PUBLIC), ('JA', README_JA, WITH_DATA_JA if data else PUBLIC_JA),
                              ('KO', README_KO, WITH_DATA_KO if data else PUBLIC_KO)):
        title = text.split('\n')[0].format(version=version)
        put(out / f'README-{name}.txt', text.format(version=version, line='=' * 2 * len(title), intro=intro))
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
        for name in (*TEXTS.values(), 'font', 'original'):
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
    for name in (*TEXTS.values(), 'font', 'original', 'licenses'):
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
        if base in ('README-CHT.TXT', 'README-JA.TXT', 'README-KO.TXT'):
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
