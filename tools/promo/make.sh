#!/usr/bin/env bash
# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
# 合成推廣影片。先跑 tools/promo/record.sh，再備妥兩組截圖，放在 workplace/promo/：
#   bar-{tw,cn,ja,ko,en,cheat}.png    取自 tools/keytest.sh ui 的 1-title、2-simplified、2-japanese、2-korean、2-original、4-on
#   phone-{game,tw,cn,ja,ko}.png      取自 tools/package/test_android.sh 的 3-walk、3-settings、3-simplified、3-japanese、3-korean
#   tools/promo/make.sh [版本 [鏡頭編號…]]     不給鏡頭就全部重算，給了就只重算那幾個，再接起來；寫 sound 就只重做聲音
# 輸出 dist-all/<版本>/uukrul-cht-<版本>-promo.mp4 與接觸表 workplace/promo/sheet.png。
# 影片含原版畫面，不進版控。
# 原版遊戲沒有聲音（docs/re/006）。配樂經使用者同意（2026-12-30）用 CC0 的曲子，放在 workplace/promo/audio/，雜湊在 music.sha256：
#   rpgchip*.ogg          Aureolus_Omicron，https://opengameart.org/content/15-melodic-rpg-chiptunes
#   dungeon-ambience.ogg  yd，https://opengameart.org/content/dungeon-ambience （原檔名 dungeon002_0.ogg）
# 電視、錄影機與滑鼠的聲音由 film/sound.go 產生。旁白先用 tools/promo/voice.sh 合成，用哪一份寫在 narration.tsv 的 take 欄。
set -euo pipefail
root="$(cd "$(dirname "$0")/../.." && pwd)" version="${1:-1.1.0}"
work="$root/workplace" out="$root/dist-all/$version" name="uukrul-cht-$version-promo"
[[ $version =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || { echo "版本要寫成 1.0.0 的形式" >&2; exit 2; }
for f in bar-{tw,cn,ja,ko,en,cheat} phone-{game,tw,cn,ja,ko}; do test -f "$work/promo/$f.png" || { echo "缺 workplace/promo/$f.png" >&2; exit 1; }; done
test -d "$work/promo/audio" && (cd "$work/promo/audio" && sha256sum --quiet -c "$root/tools/promo/music.sha256") || { echo "缺配樂或雜湊不符，來源見本檔開頭" >&2; exit 1; }
while IFS=$'\t' read -r n take; do test -f "$work/promo/voice/$n.$take.wav" || { echo "缺旁白 $n.$take.wav，先跑 tools/promo/voice.sh say" >&2; exit 1; }; done \
    < <(awk -F'\t' 'NR>1{printf "%02d\t%s\n", NR-2, $6}' "$root/tools/promo/narration.tsv")
test -f "$work/font/unifont_t-17.0.05.hex" && test -f "$work/font/unifont_jp-17.0.05.hex" && mkdir -p "$out" "$work/promo/shots"
box() { # <名稱> <指令…>
    timeout "${limit:-280}" docker run --rm --init --pull=never --name "uukrul-promo-$1-$$" --network none --memory 2g --cpus "${cpus:-1}" --pids-limit 256 \
        --log-opt max-size=10m --log-opt max-file=3 --user "$(id -u):$(id -g)" -e HOME=/tmp -e GOTOOLCHAIN=local -e GOAMD64=v3 -v "$root/tools/promo/film:/src:ro" -v "$root/tools/promo/narration.tsv:/narration.tsv:ro" \
        -v "$work/promo:/promo" -v "$out:/out" -v "$work/font/unifont_t-17.0.05.hex:/font.hex:ro" -v "$work/font/unifont_jp-17.0.05.hex:/font-ja.hex:ro" kol-media:1.26.7-ebiten2.9.9-20261209-r1 "${@:2}"
}
shot() { limit=1500 box "shot$1" /promo/film-bin shot "$1" "/promo/shots/$(printf %02d "$1").mp4" && echo "鏡頭 $1"; }
export -f box shot
export root work out

cpus=2 box build bash -c 'mkdir /tmp/w && cp /src/*.go /tmp/w && cd /tmp/w && printf "module film\n\ngo 1.26\n" >go.mod && go vet . && go build -o /promo/film-bin .'
count=$(box list /promo/film-bin list) # 不接 head，截斷輸出會讓 pipefail 中止
count=${count%% *}
if [[ ${2:-} == sound ]]; then todo=(); elif (($# > 1)); then todo=("${@:2}"); else mapfile -t todo < <(seq 0 $((count - 1))); fi
((${#todo[@]} == 0)) || printf '%s\n' "${todo[@]}" | xargs -P3 -I{} bash -c 'set -euo pipefail; shot {}' # 一次三個，每個一顆核心

for ((j = 0; j < count; j++)); do printf "file '%02d.mp4'\n" "$j"; done >"$work/promo/shots/list.txt"
# 聲音：曲子解成裸資料，照分鏡表排好，整體響度調到 -16 LUFS，峰值壓在 -1.5 dB 以下
cpus=2 box sound bash -c 'set -euo pipefail; mkdir /tmp/a; cd /promo/audio
for f in *.ogg; do ffmpeg -nostdin -v error -i "$f" -ar 48000 -ac 2 -f f32le "/tmp/a/${f%.ogg}.f32"; done
loud() { ffmpeg -nostdin -hide_banner -nostats "$@" -af ebur128 -f null - 2>&1 | sed -n "s/^ *I: *\([-0-9.]*\) LUFS/\1/p" | tail -1; }
# 旁白：去掉頭尾的靜音，太長就加快一點（最多一成二），每句調到一樣大聲
awk -F"\t" "NR>1{printf \"%02d %s %s\n\", NR-2, \$6, \$3-\$2}" /narration.tsv | while read -r n take room; do
    cut="silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.03"
    ffmpeg -nostdin -v error -y -i "/promo/voice/$n.$take.wav" -af "$cut,areverse,$cut,areverse,highpass=f=70" "/tmp/v.wav"
    d=$(ffprobe -v error -show_entries format=duration -of csv=p=0 /tmp/v.wav)
    speed=$(awk "BEGIN{s=$d/$room; if(s<1)s=1; if(s>1.12){print \"第 $n 句太長：$d 秒，只有 $room 秒\" >\"/dev/stderr\"; exit 1} print s}")
    ffmpeg -nostdin -v error -y -i /tmp/v.wav -af "atempo=$speed,volume=$(awk "BEGIN{print -16.5 - ($(loud -i /tmp/v.wav))}")dB,alimiter=limit=0.8:level=false" -ar 48000 -ac 2 -f f32le "/tmp/a/voice-$n.f32"
done
/promo/film-bin sound /tmp/a /tmp/mix.f32
in=(-f f32le -ar 48000 -ac 2 -i /tmp/mix.f32)
i=$(loud "${in[@]}")
ffmpeg -nostdin -v error -y "${in[@]}" -af "volume=$(awk "BEGIN{print -16 - ($i)}")dB,alimiter=limit=0.72:level=false" /promo/sound.wav'
# 每個鏡頭的編碼設定相同，直接接起來。先寫到工作區，成功才換上，中斷時不會蓋掉前一份
box concat ffmpeg -v error -y -f concat -safe 0 -i /promo/shots/list.txt -i /promo/sound.wav -map 0:v -map 1:a \
    -c:v copy -c:a aac -b:a 192k -movflags +faststart /promo/next.mp4
mv "$work/promo/next.mp4" "$out/$name.mp4"
box sheet ffmpeg -v error -y -i "/out/$name.mp4" -vf "fps=1/2,scale=426:240,tile=6x10:padding=4:color=0x282828" -frames:v 1 /promo/sheet.png
box probe ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate,duration,nb_frames -of compact "/out/$name.mp4"
(cd "$out" && sha256sum uukrul-cht-"$version"*.* >SHA256SUMS.txt)
