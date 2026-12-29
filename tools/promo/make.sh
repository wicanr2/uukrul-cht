#!/usr/bin/env bash
# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
# 合成推廣影片。先跑 tools/promo/record.sh，再備妥兩組截圖，放在 workplace/promo/：
#   bar-{tw,cn,ja,ko,en,cheat}.png    取自 tools/keytest.sh ui 的 1-title、2-simplified、2-japanese、2-korean、2-original、4-on
#   phone-{game,tw,cn,ja,ko}.png      取自 tools/package/test_android.sh 的 3-walk、3-settings、3-simplified、3-japanese、3-korean
#   tools/promo/make.sh [版本 [鏡頭編號…]]     不給鏡頭就全部重算，給了就只重算那幾個，再接起來
# 輸出 dist-all/<版本>/uukrul-cht-<版本>-promo.mp4 與接觸表 workplace/promo/sheet.png。
# 影片含原版畫面，只留本機，不進版控。沒有配樂：原版沒有聲音，不拿別的音樂頂替。
set -euo pipefail
root="$(cd "$(dirname "$0")/../.." && pwd)" version="${1:-1.1.0}"
work="$root/workplace" out="$root/dist-all/$version" name="uukrul-cht-$version-promo"
[[ $version =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || { echo "版本要寫成 1.0.0 的形式" >&2; exit 2; }
for f in bar-{tw,cn,ja,ko,en,cheat} phone-{game,tw,cn,ja,ko}; do test -f "$work/promo/$f.png" || { echo "缺 workplace/promo/$f.png" >&2; exit 1; }; done
test -f "$work/font/unifont_t-17.0.05.hex" && test -f "$work/font/unifont_jp-17.0.05.hex" && mkdir -p "$out" "$work/promo/shots"
box() { # <名稱> <指令…>
    timeout "${limit:-280}" docker run --rm --init --pull=never --name "uukrul-promo-$1-$$" --network none --memory 2g --cpus "${cpus:-1}" --pids-limit 256 \
        --log-opt max-size=10m --log-opt max-file=3 --user "$(id -u):$(id -g)" -e HOME=/tmp -e GOTOOLCHAIN=local -e GOAMD64=v3 -v "$root/tools/promo/film:/src:ro" \
        -v "$work/promo:/promo" -v "$out:/out" -v "$work/font/unifont_t-17.0.05.hex:/font.hex:ro" -v "$work/font/unifont_jp-17.0.05.hex:/font-ja.hex:ro" kol-media:1.26.7-ebiten2.9.9-20261209-r1 "${@:2}"
}
shot() { limit=900 box "shot$1" /promo/film-bin shot "$1" "/promo/shots/$(printf %02d "$1").mp4" && echo "鏡頭 $1"; }
export -f box shot
export root work out

cpus=2 box build bash -c 'mkdir /tmp/w && cp /src/*.go /tmp/w && cd /tmp/w && printf "module film\n\ngo 1.26\n" >go.mod && go vet . && go build -o /promo/film-bin .'
count=$(box list /promo/film-bin list | head -1 | cut -d' ' -f1)
if (($# > 1)); then todo=("${@:2}"); else mapfile -t todo < <(seq 0 $((count - 1))); fi
printf '%s\n' "${todo[@]}" | xargs -P3 -I{} bash -c 'set -euo pipefail; shot {}' # 一次三個，每個一顆核心

for ((j = 0; j < count; j++)); do printf "file '%02d.mp4'\n" "$j"; done >"$work/promo/shots/list.txt"
# 每個鏡頭的編碼設定相同，直接接起來。加一條無聲音軌，有些播放器沒有音軌就不放。
# 先寫到工作區，成功才換上，中斷時不會蓋掉前一份
box concat ffmpeg -v error -y -f concat -safe 0 -i /promo/shots/list.txt -f lavfi -i anullsrc=r=48000:cl=stereo -map 0:v -map 1:a -shortest \
    -c:v copy -c:a aac -b:a 64k -movflags +faststart /promo/next.mp4
mv "$work/promo/next.mp4" "$out/$name.mp4"
box sheet ffmpeg -v error -y -i "/out/$name.mp4" -vf "fps=1/2,scale=426:240,tile=6x10:padding=4:color=0x282828" -frames:v 1 /promo/sheet.png
box probe ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate,duration,nb_frames -of compact "/out/$name.mp4"
(cd "$out" && sha256sum uukrul-cht-"$version"*.* >SHA256SUMS.txt)
