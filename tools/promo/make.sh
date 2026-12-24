#!/usr/bin/env bash
# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
# 合成推廣影片。先跑 tools/promo/record.sh，並把手機版截圖放在 workplace/promo/phone.png，
# 工具列截圖放在 workplace/promo/bar-{tw,cn,en,cheat}.png（取自 tools/keytest.sh ui 的 1-title、2-simplified、2-original、4-on）。
#   tools/promo/make.sh [版本]      輸出 dist-all/<版本>/uukrul-cht-<版本>-promo.mp4 與接觸表
# 影片含原版畫面，只留本機，不進版控。沒有配樂：原版沒有聲音，不拿別的音樂頂替。
set -euo pipefail
root="$(cd "$(dirname "$0")/../.." && pwd)" version="${1:-1.0.0}"
work="$root/workplace" out="$root/dist-all/$version" shots=13
[[ $version =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || { echo "版本要寫成 1.0.0 的形式" >&2; exit 2; }
for f in phone bar-tw bar-cn bar-en bar-cheat; do test -f "$work/promo/$f.png" || { echo "缺 workplace/promo/$f.png" >&2; exit 1; }; done
test -f "$work/font/unifont_t-17.0.05.hex" && mkdir -p "$out" "$work/promo/shots"
box() { # <名稱> <指令…>
    timeout "${limit:-600}" docker run --rm --init --pull=never --name "uukrul-promo-$1-$$" --network none --memory 2g --cpus "${cpus:-1}" --pids-limit 256 \
        --log-opt max-size=10m --log-opt max-file=3 --user "$(id -u):$(id -g)" -e HOME=/tmp -v "$root/tools/promo:/t:ro" \
        -v "$work/promo:/promo" -v "$out:/out" -v "$work/font/unifont_t-17.0.05.hex:/font.hex:ro" kol-media:1.26.7-ebiten2.9.9-20261209-r1 "${@:2}"
}
for ((i = 0; i < shots; i += 3)); do # 一次三個，每個一顆核心
    pids=()
    for ((j = i; j < i + 3 && j < shots; j++)); do
        n=$(printf %02d "$j")
        clip="$work/promo/shots/$n.mp4"
        # 腳本與手機截圖都沒變的鏡頭不重算。重錄過片段時先刪掉 workplace/promo/shots
        [[ -s "$clip" && "$clip" -nt "$root/tools/promo/film.py" ]] && { ((j != 10)) || [[ "$clip" -nt "$work/promo/phone.png" ]]; } && continue
        box "shot$n" python3 -I /t/film.py shot "$j" "/promo/shots/$n.mp4" & pids+=($!)
    done
    for p in "${pids[@]}"; do wait "$p"; done
done
for ((j = 0; j < shots; j++)); do printf "file '%02d.mp4'\n" "$j"; done >"$work/promo/shots/list.txt"
name="uukrul-cht-$version-promo"
# 加一條無聲音軌，有些播放器沒有音軌就不放。先寫到工作區，成功才換上，中斷時不會蓋掉前一份
limit=2400 cpus=2 box concat ffmpeg -v error -y -f concat -safe 0 -i /promo/shots/list.txt -f lavfi -i anullsrc=r=48000:cl=stereo -map 0:v -map 1:a -shortest \
    -c:v libx264 -preset medium -crf 25 -pix_fmt yuv420p -threads 2 -c:a aac -b:a 64k -movflags +faststart /promo/next.mp4
mv "$work/promo/next.mp4" "$out/$name.mp4"
box sheet python3 -I /t/film.py sheet "/out/$name.mp4" /promo/sheet.png
box probe ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate,duration -of compact "/out/$name.mp4"
(cd "$out" && sha256sum uukrul-cht-"$version"*.* >SHA256SUMS.txt)
