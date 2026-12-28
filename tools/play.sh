#!/usr/bin/env bash
# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
# 開繁中版視窗。程式在容器內執行，畫面透過主機的 X11 顯示。
#   tools/play.sh [uukrul-play 的參數…]     例：tools/play.sh -party hobbit
#   tools/play.sh -lang ja …                一開始就用日文，也可以是 zh-CN 或 ko；不給就用上次在工具列選的
#   tools/play.sh locale                    備妥 zh_TW 語系資料，才能用主機的輸入法打中文名（只需一次）
#   tools/play.sh smoke                     在虛擬顯示器跑一遍，截圖放 workplace/play/smoke/
# 存檔在 workplace/play/save/，第一次由原版複製，之後沿用。截圖在 workplace/play/screenshots/。
# 上方的工具列可以換語言、開作弊選項。有簡體譯文（tools/run.sh simplify）才會出現簡體。F12 中文／原版，F11 全螢幕，F10 截圖。原版沒有聲音。
# 先跑 tools/probe.sh setup、tools/run.sh font、tools/probe.sh build。
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
work="$root/workplace"
test -x "$work/bin/uukrul-play" || { echo "缺 uukrul-play，先跑 tools/probe.sh build" >&2; exit 1; }
test -f "$work/font/uukrul-zh-TW.golemfnt" || { echo "缺字型，先跑 tools/run.sh font" >&2; exit 1; }
test -d "$work/original/drkhrtuu" && test -d "$root/text/ja" && test -d "$root/text/ko"
mkdir -p "$work/play"
if [[ "${1:-}" == locale ]]; then # ibus 的 X 服務不接受 C.UTF-8；資料由測試映像 tools/docker/ime.Dockerfile 取得
    mkdir -p "$work/locale"
    exec timeout 60 docker run --rm --pull=never --name "uukrul-locale-$$" --network none --memory 256m --cpus 1 --pids-limit 32 \
        --log-opt max-size=10m --log-opt max-file=3 --user "$(id -u):$(id -g)" -v "$work/locale:/out" --entrypoint cp \
        uukrul-ime:r3 -r /locale/zh_TW.UTF-8 /out/
fi
text=/text cn=(-v "$root/text/ja:/text-ja:ro" -v "$root/text/ko:/text-ko:ro")
if [[ -d "$work/text-zh-CN" ]]; then cn+=(-v "$work/text-zh-CN:/text-zh-CN:ro"); fi
for ((i = 1; i < $#; i++)); do # 語言決定從哪一個譯文目錄開始，參數照樣交給 uukrul-play
    next=$((i + 1))
    if [[ "${!i}" == -lang && "${!next}" =~ ^(zh-CN|ja|ko)$ ]]; then text=/text-${!next}; fi
done
[[ "$text" != /text-zh-CN || -d "$work/text-zh-CN" ]] || { echo "缺簡體譯文，先跑 tools/run.sh simplify" >&2; exit 1; }
base=(--rm --init --pull=never --network none --memory 2g --cpus 2 --pids-limit 256
    --log-opt max-size=10m --log-opt max-file=3 --user "$(id -u):$(id -g)" -e HOME=/tmp
    -v "$work/bin:/app:ro" -v "$work/original/drkhrtuu:/orig:ro" -v "$root/text:/text:ro" "${cn[@]}"
    -v "$work/font:/font:ro" -v "$work/play:/data")
image=dosgolem-go-ebiten:1.24-r1
game=(/app/uukrul-play -original /orig -text "$text" -font /font/uukrul-zh-TW.golemfnt -audio=false)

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
ime=() # 經 X11 接主機的輸入法，用來打中文名字
if [[ -d "$work/locale/zh_TW.UTF-8" ]]; then
    ime=(-e "XMODIFIERS=${XMODIFIERS:-@im=ibus}" -v "$work/locale:/locale:ro" -e LOCPATH=/locale -e LC_ALL=zh_TW.UTF-8)
else
    echo "沒有語系資料，不能打中文名字；要用的話先跑 tools/play.sh locale" >&2
fi
exec timeout 12h docker run --name "uukrul-play-$$" "${base[@]}" "${gpu[@]}" \
    "${ime[@]}" \
    -e "DISPLAY=$DISPLAY" -e XAUTHORITY=/tmp/xauth -v /tmp/.X11-unix:/tmp/.X11-unix:ro -v "$auth:/tmp/xauth:ro" \
    "$image" "${game[@]}" -save /data/save "$@"
