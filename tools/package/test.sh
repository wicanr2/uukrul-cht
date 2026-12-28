#!/usr/bin/env bash
# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
# 用做好的包冷開機，截圖放 workplace/package/test-<平台>/（docs/spec/015 的驗收）。
#   tools/package/test.sh linux|windows <包>
# 兩次都不給路徑參數，程式要自己找到檔案。第一次停在標題選單，第二次進迷宮、前進一步、存檔。
# 公開版（檔名沒有 -with-data）先不放原版，直接開與指定簡體開都要看得到說明，再照讀我把原版放在程式旁邊。
set -euo pipefail
if [[ "${1:-}" != inside ]]; then
    root="$(cd "$(dirname "$0")/../.." && pwd)" os="${1:?平台}" pack="$(realpath "${2:?包}")"
    out="$root/workplace/package/test-$os"
    case "$os" in linux) image=uukrul-ime:r3 ;; windows) image=kol-wine-verify:ubuntu-noble-20261209-r2 ;; *) exit 2 ;; esac
    [[ $pack == *-with-data* ]] || out+=-public
    test -f "$pack" && test -d "$root/workplace/original/drkhrtuu" && mkdir -p "$out"
    exec timeout 420 docker run --rm --init --pull=never --name "uukrul-package-test-$os-$$" --network none --memory 3g --cpus 3 --pids-limit 512 \
        --log-opt max-size=10m --log-opt max-file=3 --user "$(id -u):$(id -g)" -e HOME=/tmp/home -e LC_ALL=C.UTF-8 \
        --tmpfs "/tmp:exec,uid=$(id -u),gid=$(id -g),size=2g" -v "$pack:/pack/$(basename "$pack"):ro" -v "$out:/out" -v "$root/tools/package:/tools:ro" \
        -v "$root/workplace/original/drkhrtuu:/orig:ro" \
        --entrypoint bash "$image" /tools/test.sh inside "$os" "/pack/$(basename "$pack")"
fi
os=$2 pack=$3
mkdir -p /tmp/home /tmp/x && cd /tmp/x
export DISPLAY=:9
mkdir -p /tmp/fb
Xvfb :9 -screen 0 1300x850x24 -fbdir /tmp/fb >/dev/null 2>&1 &
sleep 1
keys="60:Space,150:Space,270:Space"
if [[ $os == linux ]]; then
    # 沒有 FUSE，解開來跑；APPIMAGE 照掛載時的樣子設定
    "$pack" --appimage-extract >/dev/null
    mkdir /tmp/pack # 玩家會把原版放在 AppImage 旁邊
    export APPIMAGE="/tmp/pack/$(basename "$pack")" XDG_DATA_HOME=/tmp/home/data
    run() { ./squashfs-root/AppRun "$@"; }
    shot() { echo "/out/$1.png"; }
    save=/tmp/home/data/uukrul-cht/save beside=/tmp/pack
else
    python3 -c 'import sys, zipfile; zipfile.ZipFile(sys.argv[1]).extractall(".")' "$pack"
    export WINEPREFIX=/tmp/home/wine WINEDEBUG=-all WINEDLLOVERRIDES='mscoree,mshtml='
    wineboot -i >/dev/null 2>&1
    run() { (cd uukrul-cht && wine uukrul-cht.exe "$@"); }
    shot() { echo "Z:\\out\\$1.png"; }
    save="$(echo "$WINEPREFIX"/drive_c/users/*/AppData/Roaming)/uukrul-cht/save" beside=uukrul-cht
fi
run -version
find_window() { # 視窗開起來才算，最多等 50 秒
    win=""
    for _ in $(seq 100); do win="$(xdotool search --name Uukrul 2>/dev/null | head -1 || true)"; [[ -n "$win" ]] && return; sleep 0.5; done
    return 1
}
if [[ $pack != *-with-data* ]]; then
    for lang in "" zh-CN ja ko; do
        (run ${lang:+-lang $lang} >/dev/null 2>&1 || true) &
        find_window || { echo "失敗：沒有原版時${lang:+，指定 $lang}沒有視窗說明" >&2; exit 1; }
        sleep 3; cp /tmp/fb/Xvfb_screen0 "/out/notice$lang.xwd"
        if [[ $os == windows ]]; then wineserver -k; else xdotool windowkill "$win"; fi # Wine 的視窗關了，程式還在
        wait $! || true
    done
    echo "沒有原版時看得到說明"
    cp -r /orig "$beside/original"
fi
run -frames 640 -script "$keys" -shot "$(shot title)"
cksum "$save/HOBBIT.IMG" >/tmp/before
run -lang zh-CN -frames 1060 -script "$keys,640:p,800:w,860:Escape,920:s" -shot "$(shot saved)"
run -frames 900 -script "$keys,640:p,800:e" -shot "$(shot party)"
for l in ja ko; do run -lang $l -frames 640 -script "$keys" -shot "$(shot title-$l)"; done
if [[ "$(cksum "$save/HOBBIT.IMG")" == "$(cat /tmp/before)" ]]; then echo "失敗：存檔沒有寫進 $save" >&2; exit 1; fi
for n in title saved party title-ja title-ko; do test -s "/out/$n.png" || { echo "失敗：沒有 $n.png" >&2; exit 1; }; done
# 照玩家的方式開視窗，用滑鼠在工具列切到簡體，選擇要寫進設定檔（docs/spec/019）
prefs="$(dirname "$save")/settings.json"
(run >/dev/null 2>&1 || true) &
find_window || { echo "失敗：視窗沒有開起來" >&2; exit 1; }
for _ in $(seq 20); do # 剛開時還在載入，按到有反應為止
    sleep 1
    xdotool mousemove --window "$win" 120 16 mousedown 1; sleep 0.3; xdotool mouseup 1
    grep -q '"lang": "zh-CN"' "$prefs" 2>/dev/null && break
done
grep -q '"lang": "zh-CN"' "$prefs" || { echo "失敗：工具列沒有作用" >&2; exit 1; }
sleep 1; [[ "$(xdotool getwindowname "$win")" == *简体中文版 ]] || { echo "失敗：視窗標題是 $(xdotool getwindowname "$win")" >&2; exit 1; }
cp /tmp/fb/Xvfb_screen0 /out/toolbar.xwd # Wine 的映像沒有截圖工具，直接存畫面記憶體
echo "$os 冷開機與工具列通過，存檔在 $save"
