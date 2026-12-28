#!/usr/bin/env bash
# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
# 在 tools/package/emulator.sh 開好的模擬器上，用手指玩一遍（docs/spec/016 的驗收）。
#   公開版先匯入原版：選到別的版本要說明原因，再選對的就開機
#   開機 → 點「開始遊戲」→ 方向盤前進 → 設定裡切到簡體、打開「不會受傷」→ 選單 → 點「儲存遊戲」→ 回桌面、收掉程式 → 重開要回到同一個畫面
# 座標依 2400×1080、420 dpi 的版面。截圖在 workplace/package/emu/。
set -euo pipefail
# 管線後面不用 grep -q：它一找到就結束，前面還在輸出的指令會被中斷，pipefail 就當成失敗
root="$(cd "$(dirname "$0")/../.." && pwd)" out="$(cd "$(dirname "$0")/../.." && pwd)/workplace/package/emu"
app=io.github.wicanr2.uukrulcht.app files=/data/data/io.github.wicanr2.uukrulcht.app/files
grep -q ready "$out/state" || { echo "模擬器還沒準備好" >&2; exit 1; }
adb() { docker exec uukrul-emu adb "$@"; }
fail() { echo "失敗：$1" >&2; exit 1; }
shot() { adb exec-out screencap -p >"$out/$1.png"; }
tap() { calm; adb shell input tap "$1" "$2"; }
# 主機忙的時候，模擬器的系統自己會跳出「沒有回應」，蓋住畫面、擋住點擊。按「等候」。說的是我們的 App 就算失敗
calm() {
    local at
    for _ in $(seq 20); do
        at="$(adb shell dumpsys window 2>/dev/null | grep mCurrentFocus || true)"
        [[ $at == *"Not Responding"* ]] || return 0
        [[ $at != *"$app"* ]] || fail "App 沒有回應"
        look || true
        if at="$(spot "等候" "等待" "Wait")"; then adb shell input tap $at; echo "系統的對話框，按了等候"; fi
        sleep 3
    done
    fail "系統的對話框關不掉"
}
game() { tap $((520 + $1 * 4644 / 1000)) $((44 + $2 * 4645 / 1000)); } # 原版 320×200 的座標
image() { adb shell "su 0 md5sum $files/uukrul-cht/save/HOBBIT.IMG" | cut -d' ' -f1; }
magick() { # 在 /w 裡比圖
    docker run --rm --network none --name "uukrul-cmp-$$" --memory 512m --cpus 1 --pids-limit 64 --log-opt max-size=10m --log-opt max-file=3 \
        -v "$out:/w:ro" -w /w --entrypoint bash uukrul-ime:r3 -c "$1"
}
same() { magick "compare -metric AE -fuzz 4% -extract 1486x900+520+60 $1.png $2.png null: 2>&1 || true" | awk '{printf "%d", $1}'; } # 遊戲畫面差多少個點
lit() { magick "convert $1.png -crop $2 +repage -colorspace gray -format '%[fx:int(mean*1000)]' info:"; }                  # 那一塊有多亮
drawn() { (($(lit "$1" 325x120+2040+855) > 20)); }                                                                       # 按鈕畫出來了；系統介面重啟時整片是黑的
# after <名稱> <前一張>：等畫面和前一張不同，而且連續兩張相同。模擬器很慢，不用固定時間
after() {
    for _ in $(seq 40); do
        calm; shot "$1"; sleep 1; shot tmp
        if drawn "$1" && (($(same "$1" "$2") > 300)) && (($(same "$1" tmp) < 300)); then return; fi
        sleep 1
    done
    fail "畫面沒有變成 $1"
}
said() { adb logcat -d 2>/dev/null | grep "$1" >/dev/null; }
wait_for() { for _ in $(seq 120); do said "$1" && return; sleep 1; done; fail "$2"; }
open_app() { adb shell am start -W -n "$app/.MainActivity" >/dev/null 2>&1; }
start() { open_app; wait_for "uukrul：已開機" "沒有開機"; }
look() { # 取得系統介面上有哪些項目。模擬器忙的時候要十幾秒，所以一輪只取一次
    adb shell "rm -f /sdcard/ui.xml; uiautomator dump /sdcard/ui.xml" >/dev/null 2>&1
    adb exec-out cat /sdcard/ui.xml >"$out/ui.xml" 2>/dev/null
}
spot() { # <文字…>：文字或說明以它開頭的項目，照順序找，印出中間的座標。沒有就回 1
    docker exec -i uukrul-emu python3 -I - /out/ui.xml "$@" <<'PY'
import re, sys, xml.etree.ElementTree as tree
try:
    nodes = list(tree.parse(sys.argv[1]).iter('node'))
except tree.ParseError: # 介面還在動，沒取到
    nodes = []
for want in sys.argv[2:]:
    for n in nodes:
        if n.get('text', '').startswith(want) or n.get('content-desc', '').startswith(want):
            a, b, c, d = map(int, re.findall(r'\d+', n.get('bounds')))
            print((a + c) // 2, (b + d) // 2)
            sys.exit()
sys.exit(1)
PY
}
press() { # <文字…>：找到就點，沒有就回 1
    local at
    at="$(spot "$@")" || return 1
    tap $at # 兩個數字，要分開
}
# 主機忙的時候，選檔器沒回應，系統會連同我們的 App 一起收掉，回到桌面。App 自己當掉也是回到桌面，那要算失敗
back_from_home() {
    adb shell dumpsys window 2>/dev/null | grep mCurrentFocus | grep -i launcher >/dev/null || return 0
    if adb logcat -d -b crash 2>/dev/null | grep "$app" >/dev/null; then adb logcat -d -b crash >"$out/crash.txt"; fail "App 當掉了，見 crash.txt"; fi
    echo "回到了桌面，沒有當機紀錄，重新打開 App"
    open_app
}
choose() { # <檔名> <紀錄裡要出現的字>：按「選擇 zip」，在系統的選檔器裡點檔案，直到遊戲有回應。不在眼前就從側邊的選單進「下載」
    for _ in $(seq 40); do # 選檔器太久沒反應會被系統關掉，連剛點的那一下也不算，回到我們的說明就再來一次
        if said "$2"; then return; fi
        calm; back_from_home; look || true
        press "$1" || press "選擇 zip" || press "下載" "Downloads" || press "顯示根目錄" "Show roots" || true
        sleep 4
    done
    fail "選了 $1，沒有等到「$2」"
}
import_original() {
    local zip="$root/The Dark Heart of Uukrul (1989).zip"
    test -f "$zip" || fail "缺 $zip"
    cp "$zip" "$out/zz-game.zip" # 只給本機的模擬器用
    docker run --rm --network none --name "uukrul-fake-$$" --memory 256m --cpus 1 --pids-limit 64 --log-opt max-size=10m --log-opt max-file=3 \
        --user "$(id -u):$(id -g)" -v "$root/ios/test:/t:ro" -v "$out:/w" python:3.12-slim python3 -IB /t/fake.py /w/zz-other.zip >/dev/null
    for f in zz-game zz-other; do adb push "/out/$f.zip" "/sdcard/Download/$f.zip" >/dev/null; done
    rm -f "$out/zz-game.zip"
    adb shell content call --uri content://media --method scan_volume --arg external_primary >/dev/null
    shot 0-no-original
    choose zz-other "不是支援的版本"
    shot 0-other
    choose zz-game "uukrul：已開機"
    echo "匯入原版通過：別的版本不收，選對就開機"
}
adb shell pm clear "$app" >/dev/null
adb logcat -c; open_app
wait_for "uukrul：已開機\\|找不到原版檔案" "沒有開機，也沒有說明"
if ! said "uukrul：已開機"; then import_original; fi
for _ in $(seq 30); do # 片頭按「確定」略過，直到選單出現
    calm; shot 1-title
    # 選單那一塊有字、右邊是黑的、下方有紅框，才是標題選單。片頭的標誌與圖畫不會同時符合
    if drawn 1-title && (($(lit 1-title 700x100+900+830) > 100)) && (($(lit 1-title 330x230+1200+480) > 15)) &&
        (($(lit 1-title 350x250+1520+480) < 5)); then break; fi
    tap 2200 920; sleep 3
done
game 180 99; after 2-maze 1-title
before="$(image)"
tap 325 658; after 3-walk 2-maze          # 方向盤，前進
tap 2200 311; after 3-settings 3-walk     # 「設定」
tap 1263 272; after 3-simplified 3-settings
tap 1567 272; after 3-japanese 3-simplified # 「日本語」
tap 1034 409; after 3-korean 3-japanese     # 「한국어」
tap 1263 272; after 3-again 3-korean        # 「简体中文」
tap 1034 545; after 3-cheat 3-again       # 「不會受傷」
tap 1640 681; after 3-closed 3-cheat      # 「關閉」，和「德行與靈力」同一列
(($(same 3-closed 3-walk) > 300)) || fail "切到簡體之後畫面沒有變"
prefs="$(adb shell "su 0 cat $files/settings.json" | tr -d ' \r\n')"
[[ "$prefs" == *'"lang":"zh-CN"'*'"unhurt":true'* ]] || fail "設定檔是 $prefs"
tap 2200 768; after 4-menu 3-closed       # 「選單」
game 200 78                               # 點「S 儲存遊戲」
for _ in $(seq 30); do [[ "$(image)" != "$before" ]] && break; sleep 1; done
[[ "$(image)" != "$before" ]] || fail "點「儲存遊戲」之後存檔沒有變"
tap 2200 920; after 5-back 4-menu
adb shell input keyevent KEYCODE_HOME; sleep 5
adb shell "su 0 sh -c 'kill -9 \$(pidof $app)'" 2>/dev/null || true
sleep 2
[[ -z "$(adb shell pidof "$app" | tr -d '\r')" ]] || fail "程式沒有收掉"
adb logcat -c; start
for _ in $(seq 20); do sleep 2; calm; shot 6-resumed; drawn 6-resumed && break; done
d="$(same 5-back 6-resumed)"
((d < 300)) || fail "續玩的畫面不同，差 $d 點"
echo "Android 通過：點字、方向盤、設定裡切換語言與作弊、存檔、收掉之後續玩（畫面差 $d 點）"
