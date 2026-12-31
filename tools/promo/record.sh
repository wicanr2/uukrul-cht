#!/usr/bin/env bash
# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
# 錄推廣影片的遊戲片段。以遊戲畫格計，和主機快慢無關，重跑結果相同。
#   tools/promo/record.sh [片段[:語言]…]   不指定就全部重錄，輸出在 workplace/promo/<片段>/film/，其他語言在 <片段>-<語言>/
# 語言是 cn、ja、ko，不寫就是繁體。同一段各語言的格數相同，剪接時可以直接互換。
# 每格各存譯文與原版一張（30 格／秒），其他語言只留譯文。畫面含原版美術，只留 workplace/，不進版控。
# 不錄謎題的答案與結局。
set -euo pipefail
root="$(cd "$(dirname "$0")/../.." && pwd)" work="$(cd "$(dirname "$0")/../.." && pwd)/workplace"
boot="60:Space,150:Space,270:Space"
declare -A scene=(
    [title]="-party hobbit -frames 700 -film 11:700:2"
    [menu]="-party hobbit -script $boot -frames 900 -film 400:900:2"
    [walk]="-party hobbit -at 0:6:0:3 -script $boot,560:p,800:w,838:w,876:w,914:w,952:w,990:d,1028:w,1066:w,1104:w,1142:w,1180:w,1218:d,1256:w -frames 1300 -film 780:1300:2"
    [market]="-party hobbit -at 1:8:4:0 -script $boot,560:p,800:w,846:w,892:a,938:w,990:w,1130:b,1250:a -frames 1400 -film 760:1400:2"
    [combat]="-party tornado -script $boot,560:p,720:Enter,756:Enter,792:Enter,828:Enter,864:s,900:Enter,936:s,972:Enter,1110:s,1146:Enter,1250:s,1286:Enter,1390:s,1426:Enter -frames 1700 -film 980:1700:2"
    [sage]="-party hobbit -at 3:12:14:2 -script $boot,560:p,790:w,884:Enter,954:1,1034:c,1140:y -frames 1400 -film 780:1400:2"
    [choice]="-party hobbit -at 0:0:14:0 -script $boot,560:p,800:w,1060:1 -frames 1300 -film 780:1300:2"
    [rune]="-party hobbit -at 1:23:7:1 -script $boot,560:p,790:w,900:r,1010:t -frames 1420 -film 780:1420:2"
    [name]="-party hobbit -script $boot,560:u,700:1 -type 860:王,900:小,940:安,1040:Enter -frames 1160 -film 760:1160:2"
    [name-ja]="-party hobbit -script $boot,560:u,700:1 -type 860:さ,900:く,940:ら,1040:Enter -frames 1160 -film 760:1160:2"
    [name-ko]="-party hobbit -script $boot,560:u,700:1 -type 860:김,900:철,940:수,1040:Enter -frames 1160 -film 760:1160:2"
    [drawing]="-party hobbit -at 1:19:0:2 -script $boot,560:p,790:r -frames 1080 -film 780:1080:2"
    [sanctuary]="-party hobbit -script $boot,560:p,720:d,760:d,820:w -frames 1160 -film 700:1160:2"
    [shop]="-party hobbit -at 1:7:6:3 -script $boot,560:p,790:w,884:b -frames 1180 -film 780:1180:2"
    [mausoleum]="-party game -at 1:16:13:2 -script $boot,560:p,790:w -frames 1140 -film 780:1140:2"
    [station]="-party hobbit -at 14:1:5:0 -script $boot,560:p,790:w -frames 1140 -film 780:1140:2"
    # 實際遊玩：走路、遇到老鼠、移動、攻擊、施法、自動戰鬥、撿寶物，一次玩完。戰況只跟動作順序有關，改時間不會變
    [play]="-party hobbit -at 0:7:0:0 -script $boot,560:p,800:w,838:w,876:w,914:w,952:a,990:w,1028:a,1066:w,1421:d,1486:Enter,1601:s,1901:s,2246:p,2306:c,2340:a,2352:m,2364:r,2376:a,2388:s,2412:Enter,2530:c,2856:Escape,2900:a,4570:Enter,4650:4 -frames 4800 -film 780:4800:2"
    [profile]="-party hobbit -script $boot,560:p,760:e,820:3,920:i -frames 1140 -film 740:1140:2"
)
order=(title menu walk market combat sage choice rune name drawing sanctuary shop mausoleum station profile play name-ja:ja name-ko:ko
    {menu,combat,sage}:{cn,ja,ko} {sanctuary,drawing,walk}:cn {shop,market,station}:ja {mausoleum,profile,choice}:ko)
for d in "$work/original/drkhrtuu" "$work/bin" "$work/font" "$root/text" "$work/text-zh-CN" "$root/text/ja" "$root/text/ko"; do test -d "$d" || { echo "缺少 $d" >&2; exit 1; }; done
(($#)) && order=("$@")
record() {
    local name=${1%%:*} lang="" text=/text dir
    if [[ $1 == *:* ]]; then lang=${1#*:}; fi
    dir=$name
    case $lang in
    "") ;;
    cn) lang=zh-CN text=/text-zh-CN dir+=-cn ;;
    ja | ko) text=/text-$lang; [[ $name == *-"$lang" ]] || dir+=-$lang ;; # name-ja 本來就是日文的片段
    *) echo "不認得語言 $lang" >&2; exit 2 ;;
    esac
    local out="$work/promo/$dir"
    rm -rf "${work:?}/promo/${dir:?}" && mkdir -p "$out"
    # shellcheck disable=SC2086 # 參數本來就要拆開
    timeout 280 docker run --rm --init --pull=never --name "uukrul-film-$dir" --network none --memory 1g --cpus 1 --pids-limit 256 \
        --log-opt max-size=10m --log-opt max-file=3 --user "$(id -u):$(id -g)" -e HOME=/tmp -v "$work/original/drkhrtuu:/orig:ro" \
        -v "$work/bin:/b:ro" -v "$root/text:/text:ro" -v "$work/text-zh-CN:/text-zh-CN:ro" -v "$root/text/ja:/text-ja:ro" -v "$root/text/ko:/text-ko:ro" -v "$work/font:/font:ro" -v "$out:/out" python:3.12-slim \
        /b/uukrul-trace -original /orig -save /tmp/save -text "$text" -lang "$lang" -font /font/uukrul-zh-TW.golemfnt -out /out ${scene[$name]} >"$out/trace.txt" 2>&1
    if [[ -n $lang || $name == play ]]; then find "$out/film" -name 'en-*.png' -delete; fi
    echo "${scene[$name]}" >"$out/scene.txt" # 分鏡程式從這裡知道按了哪些鍵
    echo "$dir $(find "$out/film" -name 'zh-*.png' | wc -l) 格"
}
while ((${#order[@]})); do # 一次三個，每個一顆核心
    pids=()
    for name in "${order[@]:0:3}"; do
        [[ -n "${scene[${name%%:*}]:-}" ]] || { echo "沒有片段 $name" >&2; exit 2; }
        record "$name" & pids+=($!)
    done
    order=("${order[@]:3}")
    for p in "${pids[@]}"; do wait "$p"; done
done
