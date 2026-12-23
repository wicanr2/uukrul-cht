#!/usr/bin/env bash
# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
# 重畫標題畫面的中文字（docs/spec/018），輸出到 dosgolem 副本的 apps/uukrul/art/。
# 需要主機的 Noto Serif CJK Black（Debian 套件 fonts-noto-cjk-extra，OFL-1.1）。
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)" fonts=/usr/share/fonts/opentype/noto out="$(cd "$(dirname "$0")/.." && pwd)/workplace/dosgolem/apps/uukrul/art"
test -f "$fonts/NotoSerifCJK-Black.ttc" || { echo "缺 $fonts/NotoSerifCJK-Black.ttc" >&2; exit 1; }
mkdir -p "$out"
exec timeout 60 docker run --rm --init --pull=never --name "uukrul-art-$$" --network none --memory 1g --cpus 1 --pids-limit 64 \
    --log-opt max-size=10m --log-opt max-file=3 --user "$(id -u):$(id -g)" -v "$root/tools:/t:ro" -v "$fonts:/f:ro" -v "$out:/out" \
    kol-media:1.26.7-ebiten2.9.9-20261209-r1 python3 -I /t/title_art.py /f/NotoSerifCJK-Black.ttc /out
