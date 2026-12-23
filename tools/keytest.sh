#!/usr/bin/env bash
# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
# 在虛擬顯示器開遊戲視窗，用 xdotool 送真正的 X11 鍵盤事件，走一次開機、移動、存檔、離開。
#   tools/keytest.sh            截圖與紀錄在 workplace/keytest/
#   tools/keytest.sh ime        改測中文隊員名，截圖在 workplace/keytest-ime/。
#                               由真正的 ibus 拼音輸入法打字，要先建 tools/docker/ime.Dockerfile 的映像
# 全部通過才回 0。
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
work="$root/workplace"
mode=play out=keytest image=kol-platform-verify:1.26.7-ebiten2.9.9-20261209-r2 lang=(-e LC_ALL=C.UTF-8)
if [[ "${1:-}" == ime ]]; then # ibus 的 X 服務不接受 C.UTF-8
    mode=ime out=keytest-ime image=uukrul-ime:r1 lang=(-e LOCPATH=/locale -e LC_ALL=zh_TW.UTF-8)
    shift
fi
if [[ "${1:-}" != inside ]]; then
    test -x "$work/bin/uukrul-play" && test -f "$work/font/uukrul-zh-TW.golemfnt" && test -d "$work/original/drkhrtuu"
    rm -rf "$work/$out" && mkdir -p "$work/$out"
    printf 'player:x:%s:%s::/tmp:/bin/bash\n' "$(id -u)" "$(id -g)" >"$work/$out/passwd" # dbus 要查得到使用者
    test -f "$work/$out/passwd"
    exec timeout 115 docker run --rm --init --pull=never --name "uukrul-$out-$$" --network none --memory 2g --cpus 4 \
        --pids-limit 256 --log-opt max-size=10m --log-opt max-file=3 --user "$(id -u):$(id -g)" -e HOME=/tmp \
        -v "$work/bin:/app:ro" -v "$work/original/drkhrtuu:/orig:ro" -v "$root/text:/text:ro" -v "$work/font:/font:ro" \
        -v "$root/tools:/tools:ro" -v "$work/$out:/out" -v "$work/$out/passwd:/etc/passwd:ro" "${lang[@]}" --entrypoint bash \
        "${UUKRUL_X_IMAGE:-$image}" /tools/keytest.sh inside "$mode"
fi

# 以下在容器內。
export DISPLAY=:9
Xvfb :9 -screen 0 1300x850x24 >/dev/null 2>&1 &
sleep 1
if [[ "${2:-}" == ime ]]; then # 開輸入法，切到拼音
    export XMODIFIERS=@im=ibus XDG_RUNTIME_DIR=/tmp/run
    mkdir -m 700 /tmp/run
    eval "$(dbus-launch --sh-syntax)"
    ibus-daemon --xim --daemonize --replace --panel=disable 2>/out/ibus.log
    for _ in $(seq 40); do ibus list-engine 2>/dev/null | grep -q libpinyin && break; sleep 0.25; done
    # 視窗只在開啟時接一次輸入法，所以要等 X 服務登記好才開遊戲
    for _ in $(seq 60); do xprop -root XIM_SERVERS 2>/dev/null | grep -q ibus && break; sleep 0.25; done
    xprop -root XIM_SERVERS | grep -q ibus || { echo "失敗：ibus 的 X 服務沒有起來" >&2; exit 1; }
fi
/app/uukrul-play -original /orig -text /text -font /font/uukrul-zh-TW.golemfnt -audio=false -save /out/save -party hobbit 2>/out/play.log &
game=$!
save=/out/save/HOBBIT.IMG
for _ in $(seq 60); do win="$(xdotool search --name Uukrul 2>/dev/null | head -1 || true)"; [[ -n "$win" ]] && break; sleep 0.3; done
xdotool windowfocus "$win"
fail() { echo "失敗：$1" >&2; import -window root /out/fail.png; exit 1; }
sum() { import -window "$win" -crop 1280x800+0+0 rgba:- | sha256sum | cut -c1-16; }
shot() { import -window "$win" "/out/$1.png"; }
# press <鍵> <說明>：按一次，等畫面改變並穩定。
press() {
    local before now last=""
    before="$(sum)"
    xdotool key "$1"
    for _ in $(seq 50); do
        sleep 0.25
        now="$(sum)"
        if [[ "$now" != "$before" && "$now" == "$last" ]]; then return 0; fi
        last="$now"
    done
    fail "按 $1 之後畫面沒有變（$2）"
}
engine() { # 切輸入法。ibus engine 成功時也可能回 1，所以看結果
    ibus engine "$1" 2>/dev/null || true
    sleep 1
    [[ "$(ibus engine 2>/dev/null)" == "$1" ]] || fail "切不到輸入法 $1"
}
at() { od -An -tu1 -j"$1" -N1 "$save" | tr -d ' '; }

sleep 3
press space "第一頁"
press space "第二頁"
press space "標題選單"; shot 1-title
if [[ "${2:-}" == ime ]]; then
    press u "工具程式"
    press 1 "改名畫面"; sleep 1
    engine libpinyin
    sleep 1
    xdotool type --delay 150 fuluoduo; sleep 1; xdotool key space # 選第一個候選詞
    sleep 3; shot 2-typed
    xdotool key Return
    for _ in $(seq 40); do [[ -s /out/save/uukrul-names.tsv ]] && break; sleep 0.25; done
    grep -qP '^Fuluoduo\t\p{Han}{3}$' /out/save/uukrul-names.tsv || fail "對照檔的內容是 $(cat /out/save/uukrul-names.tsv 2>&1)"
    engine xkb:us::eng # 之後的按鍵不經過拼音
    for _ in 1 2 3 4 5 6 7 8; do sleep 1; xdotool key Return; done
    sleep 1; press p "開始遊戲"; sleep 3; shot 3-roster
    [[ "$(dd if="$save" bs=1 skip=129 count=8 2>/dev/null)" == Fuluoduo ]] || fail "存檔裡的名字不是 Fuluoduo"
    echo "中文名試玩通過：以拼音輸入法打出 $(cut -f2 /out/save/uukrul-names.tsv)，對照檔與存檔正確"
    exit
fi
press F12 "切到原版"; shot 2-english
press F12 "切回中文"
press p "開始遊戲"; sleep 2; shot 3-dungeon
press w "前進"
press Escape "遊戲選單"; shot 4-options
xdotool key s
for _ in $(seq 40); do [[ "$(at 10)" == 11 ]] && break; sleep 0.25; done
[[ "$(at 10)" == 11 ]] || fail "按 s 存檔後位置是 $(at 10)，應為 11"
press Return "回到遊戲"
press e "隊伍資料"; shot 5-party
press Return "離開隊伍資料"
press Escape "遊戲選單"
xdotool key q
for _ in $(seq 40); do kill -0 "$game" 2>/dev/null || break; sleep 0.25; done
if kill -0 "$game" 2>/dev/null; then fail "按 q 之後程式沒有結束"; fi
echo "鍵盤試玩通過：開機、F12 切換、前進、存檔（位置 11）、隊伍資料、離開"
