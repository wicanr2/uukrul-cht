#!/usr/bin/env bash
# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
# 用做好的包冷開機，截圖放 workplace/package/test-<平台>/（docs/spec/015 的驗收）。
#   tools/package/test.sh linux|windows <包>
# 兩次都不給路徑參數，程式要自己找到檔案。第一次停在標題選單，第二次進迷宮、前進一步、存檔。
set -euo pipefail
if [[ "${1:-}" != inside ]]; then
    root="$(cd "$(dirname "$0")/../.." && pwd)" os="${1:?平台}" pack="$(realpath "${2:?包}")"
    out="$root/workplace/package/test-$os"
    case "$os" in linux) image=uukrul-ime:r2 ;; windows) image=kol-wine-verify:ubuntu-noble-20261209-r2 ;; *) exit 2 ;; esac
    test -f "$pack" && mkdir -p "$out"
    exec timeout 420 docker run --rm --init --pull=never --name "uukrul-package-test-$os-$$" --network none --memory 3g --cpus 3 --pids-limit 512 \
        --log-opt max-size=10m --log-opt max-file=3 --user "$(id -u):$(id -g)" -e HOME=/tmp/home -e LC_ALL=C.UTF-8 \
        --tmpfs "/tmp:exec,uid=$(id -u),gid=$(id -g),size=2g" -v "$pack:/pack/$(basename "$pack"):ro" -v "$out:/out" -v "$root/tools/package:/tools:ro" \
        --entrypoint bash "$image" /tools/test.sh inside "$os" "/pack/$(basename "$pack")"
fi
os=$2 pack=$3
mkdir -p /tmp/home /tmp/x && cd /tmp/x
export DISPLAY=:9
Xvfb :9 -screen 0 1300x850x24 >/dev/null 2>&1 &
sleep 1
keys="60:Space,150:Space,270:Space"
if [[ $os == linux ]]; then
    # 沒有 FUSE，解開來跑；APPIMAGE 照掛載時的樣子設定
    "$pack" --appimage-extract >/dev/null
    export APPIMAGE="$pack" XDG_DATA_HOME=/tmp/home/data
    run() { ./squashfs-root/AppRun "$@"; }
    shot() { echo "/out/$1.png"; }
    save=/tmp/home/data/uukrul-cht/save
else
    python3 -c 'import sys, zipfile; zipfile.ZipFile(sys.argv[1]).extractall(".")' "$pack"
    export WINEPREFIX=/tmp/home/wine WINEDEBUG=-all WINEDLLOVERRIDES='mscoree,mshtml='
    wineboot -i >/dev/null 2>&1
    run() { (cd uukrul-cht && wine uukrul-cht.exe "$@"); }
    shot() { echo "Z:\\out\\$1.png"; }
    save="$(echo "$WINEPREFIX"/drive_c/users/*/AppData/Roaming)/uukrul-cht/save"
fi
run -version
run -frames 640 -script "$keys" -shot "$(shot title)"
cksum "$save/HOBBIT.IMG" >/tmp/before
run -lang zh-CN -frames 1060 -script "$keys,640:p,800:w,860:Escape,920:s" -shot "$(shot saved)"
run -frames 900 -script "$keys,640:p,800:e" -shot "$(shot party)"
if [[ "$(cksum "$save/HOBBIT.IMG")" == "$(cat /tmp/before)" ]]; then echo "失敗：存檔沒有寫進 $save" >&2; exit 1; fi
for n in title saved party; do test -s "/out/$n.png" || { echo "失敗：沒有 $n.png" >&2; exit 1; }; done
echo "$os 冷開機通過，存檔在 $save"
