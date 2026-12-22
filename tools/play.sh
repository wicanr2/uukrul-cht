#!/usr/bin/env bash
# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
# 開繁中版視窗。程式在容器內執行，畫面透過主機的 X11 顯示。
#   tools/play.sh [uukrul-play 的參數…]     例：tools/play.sh -party hobbit
#   tools/play.sh smoke                     在虛擬顯示器跑一遍，截圖放 workplace/play/smoke/
# 存檔在 workplace/play/save/，第一次由原版複製，之後沿用。截圖在 workplace/play/screenshots/。
# F12 中文／原版，F11 全螢幕，F10 截圖。容器內沒有音訊裝置，目前無聲。
# 先跑 tools/probe.sh setup、tools/run.sh font、tools/probe.sh build。
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
work="$root/workplace"
test -x "$work/bin/uukrul-play" || { echo "缺 uukrul-play，先跑 tools/probe.sh build" >&2; exit 1; }
test -f "$work/font/uukrul-zh-TW.golemfnt" || { echo "缺字型，先跑 tools/run.sh font" >&2; exit 1; }
test -d "$work/original/drkhrtuu" && test -d "$root/text"
mkdir -p "$work/play"
base=(--rm --init --pull=never --network none --memory 2g --cpus 2 --pids-limit 256
    --log-opt max-size=10m --log-opt max-file=3 --user "$(id -u):$(id -g)" -e HOME=/tmp
    -v "$work/bin:/app:ro" -v "$work/original/drkhrtuu:/orig:ro" -v "$root/text:/text:ro"
    -v "$work/font:/font:ro" -v "$work/play:/data")
image=dosgolem-go-ebiten:1.24-r1
game=(/app/uukrul-play -original /orig -text /text -font /font/uukrul-zh-TW.golemfnt -audio=false)

if [[ "${1:-}" == smoke ]]; then
    rm -rf "$work/play/smoke" && mkdir -p "$work/play/smoke"
    keys="60:Space,150:Space,270:Space"
    shoot() { # <名稱> <畫格> <腳本>
        timeout 110 docker run --name "uukrul-smoke-$1-$$" "${base[@]}" "$image" xvfb-run -a -s "-screen 0 1280x800x24" \
            "${game[@]}" -save "/data/smoke/save-$1" -frames "$2" -script "$3" -shot "/data/smoke/$1.png" 2>&1 | tail -n 3
    }
    shoot title 640 "$keys" &
    shoot original 640 "$keys,630:F12" &
    shoot dungeon 900 "$keys,640:p" &
    wait
    for n in title original dungeon; do test -s "$work/play/smoke/$n.png" || { echo "沒有 $n.png" >&2; exit 1; }; done
    echo "截圖在 $work/play/smoke/"
    exit
fi

: "${DISPLAY:?需要主機的 X11 顯示}"
auth="${XAUTHORITY:-$HOME/.Xauthority}"
test -f "$auth" && test -d /tmp/.X11-unix || { echo "找不到 X 授權檔或 /tmp/.X11-unix" >&2; exit 1; }
gpu=()
if [[ -e /dev/dri/renderD128 ]]; then # 有 GPU 就帶進容器，沒有時用軟體繪圖
    gpu=(--device /dev/dri --group-add "$(stat -c %g /dev/dri/renderD128)")
fi
exec timeout 12h docker run --name "uukrul-play-$$" "${base[@]}" "${gpu[@]}" \
    -e "DISPLAY=$DISPLAY" -e XAUTHORITY=/tmp/xauth -v /tmp/.X11-unix:/tmp/.X11-unix:ro -v "$auth:/tmp/xauth:ro" \
    "$image" "${game[@]}" -save /data/save "$@"
