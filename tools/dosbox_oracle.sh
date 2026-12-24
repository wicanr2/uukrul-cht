#!/usr/bin/env bash
# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
# 用 DOSBox 跑未經修改的原版，照固定按鍵截圖並留下存檔，供 tools/compare.py 對拍。
#   tools/dosbox_oracle.sh [v|e]   顯示模式，預設 v（VGA）；輸出在 workplace/dosbox-<模式>/
# 映像用 tools/docker/dosbox.Dockerfile 建。
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
work="$root/workplace"
mode=${1:-v}
if [[ "$mode" != inside ]]; then
    [[ $mode == [ve] ]] || { echo "模式是 v 或 e" >&2; exit 2; }
    out="$work/dosbox-$mode"
    test -d "$work/original/drkhrtuu"
    rm -rf "$out" && mkdir -p "$out"
    exec timeout 115 docker run --rm --init --pull=never --name "uukrul-dosbox-$$" --network none --memory 1g --cpus 2 \
        --pids-limit 128 --log-opt max-size=10m --log-opt max-file=3 --user "$(id -u):$(id -g)" -e HOME=/tmp -e SDL_AUDIODRIVER=dummy \
        -v "$work/original/drkhrtuu:/orig:ro" -v "$root/tools:/tools:ro" -v "$out:/out" uukrul-dosbox:r1 \
        bash /tools/dosbox_oracle.sh inside "$mode"
fi

export DISPLAY=:9
Xvfb :9 -screen 0 800x600x24 >/dev/null 2>&1 &
sleep 1
mkdir -p /tmp/c && cp /orig/* /tmp/c/ && chmod u+w /tmp/c/*
cat >/tmp/d.conf <<C
[sdl]
output=surface
[dosbox]
machine=svga_s3
[render]
scaler=none
aspect=false
[cpu]
core=normal
cycles=fixed 4000
[autoexec]
mount c /tmp/c
c:
UUKRUL.EXE -$2 hobbit
exit
C
dosbox -conf /tmp/d.conf >/out/dosbox.log 2>&1 &
for _ in $(seq 60); do win="$(xdotool search --name DOSBox 2>/dev/null | tail -1 || true)"; [[ -n "$win" ]] && break; sleep 0.3; done
sum() { import -window "$win" rgba:- | sha256sum | cut -c1-16; }
shot() { import -window "$win" "/out/$1.png"; }
# press <鍵>：按一次，等畫面改變並穩定。火把會動，所以最多等 6 秒就往下走。
press() {
    local before now last=""
    before="$(sum)"
    xdotool keydown "$1"; sleep 0.1; xdotool keyup "$1"
    for _ in $(seq 24); do
        sleep 0.25
        now="$(sum)"
        if [[ "$now" != "$before" && "$now" == "$last" ]]; then return 0; fi
        last="$now"
    done
}
xdotool windowfocus "$win" 2>/dev/null || true
sleep 6
press space; press space; press space; sleep 3; shot title
press p; sleep 5; shot dungeon
press w; sleep 1; shot moved
press Escape; shot options
press s; sleep 3; cp /tmp/c/HOBBIT.IMG /out/HOBBIT.IMG
press Return
press e; shot party
identify /out/*.png | cut -d' ' -f1-3
od -An -tu1 -j10 -N1 /out/HOBBIT.IMG
