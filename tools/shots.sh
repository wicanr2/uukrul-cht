#!/usr/bin/env bash
# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
# 重拍 README 的遊戲畫面，輸出到 docs/images/。改了譯文或畫面之後跑一次，再看過每一張。
#   tools/shots.sh [名稱…]     不給名稱就全部重拍
# 需要先 tools/probe.sh build、tools/run.sh font、tools/run.sh simplify。工具列與手機的截圖另外拍（tools/keytest.sh ui、tools/package/test_android.sh，縮成 1200 點寬）。
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)" work="$(cd "$(dirname "$0")/.." && pwd)/workplace"
boot="60:Space,150:Space,270:Space,560:p"
# 名稱|語言|隊伍|位置（關卡:x:y:朝向，可空）|接在開機後面的按鍵|拍哪一格|打字（畫格:字，可空）
list=(
    "title||hobbit||-|500|"
    "shop||hobbit|1:7:6:3|790:w,884:b|975|"
    "shop-zh-CN|zh-CN|hobbit|1:7:6:3|790:w,884:b|975|"
    "station||hobbit|14:1:5:0|790:w|900|"
    "sage||hobbit|3:12:14:2|790:w,884:Enter,954:1,1034:c,1114:y|1285|"
    "mausoleum||game|1:16:13:2|790:w|900|"
    "combat||tornado||720:Enter,756:Enter,792:Enter,828:Enter,864:s,900:Enter,936:s,972:Enter,1008:s,1044:Enter|1006|"
    "inscription||game||750:r|870|"
    "chinese-name||hobbit||-620:u,700:1,910:Enter,960:Enter,1010:Enter,1060:Enter,1110:Enter,1160:Enter,1210:Enter,1260:Enter,1310:Enter,1500:p|1800|780:弗羅多,860:Enter"
    "maze||hobbit||760:d,800:d|860|"
    "profile||hobbit||760:e,800:3|845|"
    "backpack||hobbit||760:e,800:3,850:i|890|"
    "sanctuary||hobbit||760:d,800:d,840:w|920|"
    "drawing||hobbit|1:19:0:2|790:r|920|"
    "title-ja|ja|hobbit||-|500|"
    "maze-ja|ja|hobbit||760:d,800:d|860|"
    "combat-ja|ja|tornado||720:Enter,756:Enter,792:Enter,828:Enter,864:s,900:Enter,936:s,972:Enter,1008:s,1044:Enter|1006|"
    "sage-ja|ja|hobbit|3:12:14:2|790:w,884:Enter,954:1,1034:c,1114:y|1285|"
    "title-ko|ko|hobbit||-|500|"
    "maze-ko|ko|hobbit||760:d,800:d|860|"
    "combat-ko|ko|tornado||720:Enter,756:Enter,792:Enter,828:Enter,864:s,900:Enter,936:s,972:Enter,1008:s,1044:Enter|1006|"
    "sage-ko|ko|hobbit|3:12:14:2|790:w,884:Enter,954:1,1034:c,1114:y|1285|"
    "quiz||hobbit||-560:g,900:Enter,1150:A,1200:n,1250:Enter,1350:f,1450:y,1600:Enter,1800:Enter|1990|"
)
for d in "$work/original/drkhrtuu" "$work/bin" "$work/font" "$root/text" "$work/text-zh-CN" "$root/docs/images"; do test -d "$d" || { echo "缺少 $d" >&2; exit 1; }; done
out="$work/shots/readme"
mkdir -p "$out"
take() {
    local name lang party at keys frame typed text=/text script=$boot
    IFS='|' read -r name lang party at keys frame typed <<<"$1"
    case $keys in
    -) script=${boot%,*} ;;              # 停在標題選單
    -*) script="${boot%,*},${keys#-}" ;; # 選單上按別的鍵
    *) script="$boot,$keys" ;;
    esac
    [[ -z $lang ]] || text="/text-$lang"
    timeout 100 docker run --rm --init --pull=never --name "uukrul-shot-$name" --network none --memory 1g --cpus 1 --pids-limit 128 \
        --log-opt max-size=10m --log-opt max-file=3 --user "$(id -u):$(id -g)" -e HOME=/tmp -v "$work/original/drkhrtuu:/orig:ro" \
        -v "$work/bin:/b:ro" -v "$root/text:/text:ro" -v "$work/text-zh-CN:/text-zh-CN:ro" -v "$root/text/ja:/text-ja:ro" -v "$root/text/ko:/text-ko:ro" -v "$work/font:/font:ro" -v "$out:/out" python:3.12-slim \
        /b/uukrul-trace -original /orig -save /tmp/save -text "$text" -lang "$lang" -font /font/uukrul-zh-TW.golemfnt -party "$party" \
        ${at:+-at "$at"} ${typed:+-type "$typed"} -script "$script" -frames "$((frame + 2))" -shots "$frame:$name" -out /out >"$out/$name.txt" 2>&1 ||
        { echo "$name 失敗，見 $out/$name.txt" >&2; return 1; }
    cp "$out/$name.png" "$root/docs/images/$name.png"
    echo "$name"
}
export -f take; export root work boot out
for row in "${list[@]}"; do
    [[ $# -eq 0 || " $* " == *" ${row%%|*} "* ]] && printf '%s\0' "$row"
done | xargs -0 -P3 -I{} bash -c 'set -euo pipefail; take "$1"' _ {}
