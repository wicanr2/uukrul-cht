#!/usr/bin/env bash
# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
# 用 dosgolem 執行原版並觀測。
#   tools/probe.sh setup                   解壓原版、建立 dosgolem 副本並套修補
#   tools/probe.sh build                   建 workplace/bin/ 的 probe、uukrul-trace、uukrul-survey、uukrul-play
#   tools/probe.sh export                  把 dosgolem 副本的提交匯出到 patches/dosgolem/
#   tools/probe.sh run <名稱> <probe 參數…> 輸出在 workplace/probe/<名稱>/，容器內為 /out
#   tools/probe.sh trace <名稱> <參數…>    用 uukrul-trace 跑，列出印字事件與截圖，存檔在同目錄的 save/
#   tools/probe.sh survey [參數…]          走過各關的事件格，列出還是英文的訊息，輸出在 workplace/survey/
#                                          三個容器並行，全部關卡約半小時；例：survey -levels 1,3
#                                          -messages story|sage|quiz 改成讓原版逐則印出訊息表
#                                          -tree 25 -only 0:12:4 改成把事件的每個選擇都試過，印出英中對照
#   tools/probe.sh cases <種類>            照劇本走要特定條件的場合：rooms、oneway、again、sage、use、guild、listen
#   tools/probe.sh coverage                列出主訊息還有哪些沒在觸發它的場合出現過
# 原版在容器內是 /orig。從檢查點續跑時要用同一個名稱，暫存層才對得上。
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
work="$root/workplace"
upstream="${UUKRUL_DOSGOLEM:-$HOME/cht/dosgolem}"
zip="The Dark Heart of Uukrul (1989).zip"
box() {
    timeout "$1" docker run --rm --init --pull=never --network none --pids-limit 256 \
        --log-opt max-size=10m --log-opt max-file=3 --user "$(id -u):$(id -g)" -e HOME=/tmp "${@:2}"
}
case "${1:-}" in
setup)
    mkdir -p "$work"/{original,bin,font,gocache,probe,tdd}
    if [[ ! -d "$work/original/drkhrtuu" ]]; then
        test -f "$root/$zip"
        box 60 --name "uukrul-unzip-$$" --memory 512m --cpus 1 -v "$root:/in:ro" -v "$work/original:/out" \
            python:3.12-slim python3 -I -c 'import sys, zipfile; zipfile.ZipFile(sys.argv[1]).extractall("/out")' "/in/$zip"
    fi
    if [[ ! -d "$work/dosgolem" ]]; then
        base="$(cat "$root/patches/dosgolem/BASE")"
        git clone -q "$upstream" "$work/dosgolem"
        git -C "$work/dosgolem" switch -q -c uukrul "$base"
        git -C "$work/dosgolem" config user.email wicanr2@gmail.com
        git -C "$work/dosgolem" am -q "$root"/patches/dosgolem/*.patch
    fi ;;
export)
    test -z "$(git -C "$work/dosgolem" status --porcelain)" || { echo "dosgolem 副本還有未提交的改動" >&2; exit 1; }
    rm -f "$root"/patches/dosgolem/*.patch
    git -C "$work/dosgolem" format-patch -q --no-signature --zero-commit -o "$root/patches/dosgolem" "$(cat "$root/patches/dosgolem/BASE")" ;;
build)
    for d in "$work/dosgolem" "$work/gocache" "$work/bin" "$upstream/workplace/gomodcache"; do
        test -d "$d" || { echo "缺少 $d，先跑 setup" >&2; exit 1; }
    done
    box 170 --name "uukrul-build-$$" --memory 3g --cpus 3 -v "$work/dosgolem:/src:ro" \
        -v "$upstream/workplace/gomodcache:/gomodcache:ro" -v "$work/gocache:/gocache" -v "$work/bin:/out" \
        -e GOCACHE=/gocache -e GOMODCACHE=/gomodcache -e GOPROXY=off -w /src dosgolem-go-ebiten:1.24-r1 \
        sh -c 'CGO_ENABLED=0 go build -buildvcs=false -trimpath -o /out/ ./cmd/probe ./cmd/uukrul-trace ./cmd/uukrul-survey &&
               go build -buildvcs=false -trimpath -o /out/ ./cmd/uukrul-play' ;;
run)
    name=${2:?缺名稱}; [[ $name =~ ^[a-z0-9-]+$ ]] || { echo "名稱只用小寫英數與連字號" >&2; exit 2; }
    shift 2
    test -x "$work/bin/probe" && test -d "$work/original/drkhrtuu" || { echo "先跑 setup 與 build" >&2; exit 1; }
    mkdir -p "$work/probe/$name/scratch"
    code=0
    box 60 --name "uukrul-probe-$name" --memory 1g --cpus 1 -v "$work/original/drkhrtuu:/orig:ro" \
        -v "$work/bin:/b:ro" -v "$work/probe/$name:/out" python:3.12-slim \
        /b/probe -root /orig -scratch /out/scratch -log-calls "$@" >"$work/probe/$name/log.txt" 2>&1 || code=$?
    grep -E '停止原因|視訊模式|^probe:' "$work/probe/$name/log.txt" || true
    exit "$code" ;;
survey | cases)
    # cases 先由原版的關卡檔算出劇本，再交給同一支走訪工具；紀錄各留一份，coverage 才統計得到。
    # UUKRUL_LANG=ja、ko 或 zh-CN 換成那個語言的譯文，紀錄檔名加上語言。
    lang=${UUKRUL_LANG:-zh-TW} tag="" name=part extra=()
    if [[ $lang != zh-TW ]]; then [[ $lang =~ ^(ja|ko|zh-CN)$ ]] || { echo "語言只能是 ja、ko 或 zh-CN" >&2; exit 2; }; tag="-$lang"; fi
    texts=$root/text; [[ -z $tag ]] || texts=$root/text/$lang
    if [[ $lang == zh-CN ]]; then texts=$work/text-zh-CN; test -d "$texts" || { echo "缺簡體譯文，先跑 tools/run.sh simplify" >&2; exit 1; }; fi
    for d in "$work/original/drkhrtuu" "$work/bin" "$work/font" "$root/text" "$root/tools"; do test -d "$d" || { echo "缺少 $d" >&2; exit 1; }; done
    mkdir -p "$work/survey"
    if [[ $1 == cases ]]; then
        kind=${2:?缺種類，見 tools/cases.py}; [[ $kind =~ ^[a-z]+$ ]] || { echo "種類只用小寫英文" >&2; exit 2; }
        name=cases-$kind extra=(-cases "/cases/$kind.tsv")
        box 60 --name "uukrul-cases-$$" --memory 512m --cpus 1 -v "$work/original/drkhrtuu:/orig:ro" -v "$root/tools:/tools:ro" \
            -e PYTHONDONTWRITEBYTECODE=1 python:3.12-slim python3 /tools/cases.py "$kind" >"$work/survey/$kind.tsv"
        shift
    fi
    shift
    name=$name$tag
    rm -f "$work/survey/$name"-?.txt
    pids=() code=0
    for p in 0 1 2; do
        box 3600 --name "uukrul-survey-$$-$p" --memory 1g --cpus 1 -v "$work/original/drkhrtuu:/orig:ro" -v "$work/bin:/b:ro" \
            -v "$work/survey:/cases:ro" -v "$texts:/text:ro" -v "$work/font:/font:ro" python:3.12-slim \
            /b/uukrul-survey -original /orig -save /tmp/save -text /text -lang "$lang" -font /font/uukrul-zh-TW.golemfnt -part "$p/3" "${extra[@]}" "$@" \
            >"$work/survey/$name-$p.txt" 2>&1 &
        pids+=($!)
    done
    for pid in "${pids[@]}"; do wait "$pid" || code=$?; done
    grep -h '^#\|失敗\|uukrul-survey：' "$work/survey/$name"-?.txt | grep -v '^## ' || true
    exit "$code" ;;
coverage)
    for d in "$work/survey" "$root/text" "$root/tools"; do test -d "$d" || { echo "缺少 $d" >&2; exit 1; }; done
    box 60 --name "uukrul-coverage-$$" --memory 1g --cpus 1 -v "$work/survey:/logs:ro" -v "$root/text:/text:ro" -v "$root/tools:/tools:ro" \
        -e PYTHONDONTWRITEBYTECODE=1 python:3.12-slim python3 /tools/coverage.py /text /logs ;;
trace)
    name=${2:?缺名稱}; [[ $name =~ ^[a-z0-9-]+$ ]] || { echo "名稱只用小寫英數與連字號" >&2; exit 2; }
    shift 2
    for d in "$work/original/drkhrtuu" "$work/bin" "$work/font" "$root/text"; do test -d "$d" || { echo "缺少 $d" >&2; exit 1; }; done
    mkdir -p "$work/probe/$name"
    code=0
    box 100 --name "uukrul-trace-$name" --memory 1g --cpus 1 -v "$work/original/drkhrtuu:/orig:ro" \
        -v "$work/bin:/b:ro" -v "$root/text:/text:ro" -v "$work/font:/font:ro" -v "$work/probe/$name:/out" python:3.12-slim \
        /b/uukrul-trace -original /orig -save /out/save -text /text -font /font/uukrul-zh-TW.golemfnt -out /out "$@" \
        >"$work/probe/$name/trace.txt" 2>&1 || code=$?
    tail -n 3 "$work/probe/$name/trace.txt"
    exit "$code" ;;
*) sed -n '3,9p' "$0" >&2; exit 2 ;;
esac
