#!/usr/bin/env bash
# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
# 先紅後綠的收據工具。測試在容器內跑，收據追加到 workplace/tdd.jsonl。
#
#   tools/tdd.sh red    <case> <work-id>
#   tools/tdd.sh green  <case> [測試檔變更理由]
#   tools/tdd.sh guard  <case> <work-id> <突變說明>  # 為既有行為補測試：先以突變確認會失敗
#   tools/tdd.sh verify <case|all> [測試檔變更理由]  # 連同其他已綠案例重跑一次，同套件合成一批，三批並行
#   tools/tdd.sh status | self-test
#
# case：py:<模組[.類別[.方法]]>  對 tools/tests/
#       go:<套件>:<測試函式>      對 workplace/dosgolem
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
work="$root/workplace"
gomod="${UUKRUL_GOMODCACHE:-$HOME/cht/dosgolem/workplace/gomodcache}"
mkdir -p "$work/gocache" "$work/tdd" "$work/font"
test -d "$root/tools/tests" && test -d "$root/text/ja" && test -d "$root/text/ko"

box() { # <名稱> <timeout 秒> <docker 參數與指令…>
    local name=$1 limit=$2; shift 2
    timeout "$limit" docker run --rm --init --pull=never --name "uukrul-tdd-$name-$$" \
        --network none --pids-limit 256 --log-opt max-size=10m --log-opt max-file=3 \
        --user "$(id -u):$(id -g)" -e HOME=/tmp "$@"
}

run_case() { # <輸出檔> <同一批的 case…>：寫出測試輸出，最後一行是 EXIT:<碼>
    local out=$1 case=$2 code=0 id orig=(); shift
    id="$(printf %s "$*" | sha256sum | cut -c1-10)"
    if [[ -d "$work/original/drkhrtuu" ]]; then orig=(-v "$work/original/drkhrtuu:/orig:ro"); fi
    if [[ -d "$work/text-zh-CN" ]]; then orig+=(-v "$work/text-zh-CN:/text-zh-CN:ro"); fi
    for l in ja ko; do orig+=(-v "$root/text/$l:/text-$l:ro"); done
    case "$case" in
    py:*) box "$id" 90 --memory 512m --cpus 1 -v "$root/tools:/tools:ro" -v "$root/text:/text:ro" \
            -v "$root/third_party/opencc:/opencc:ro" "${orig[@]}" \
            -e PYTHONPATH=/tools:/tools/tests -e PYTHONDONTWRITEBYTECODE=1 -w /tools/tests \
            python:3.12-slim python3 -m unittest -v "${@#py:}" >"$out" 2>&1 || code=$? ;;
    go:*) local rest=${case#go:} names
          names="$(printf "%s|" "${@##*:}")"
          test -d "$work/dosgolem" && test -d "$gomod" || { echo "缺 dosgolem 副本或模組快取" >&2; exit 1; }
          box "$id" 170 --memory 3g --cpus 2 -v "$work/dosgolem:/src:ro" -v "$gomod:/gomodcache:ro" \
            -v "$work/gocache:/gocache" -v "$root/text:/text:ro" -v "$work/font:/font:ro" "${orig[@]}" -e GOCACHE=/gocache -e GOMODCACHE=/gomodcache \
            -e GOPROXY=off -e CGO_ENABLED=0 -w /src dosgolem-go-ebiten:1.24-r1 \
            go test "${rest%:*}" -run "^(${names%|})\$" -count=1 -v >"$out" 2>&1 || code=$? ;;
    *) echo "case 要以 py: 或 go: 開頭" >&2; exit 2 ;;
    esac
    echo "EXIT:$code" >>"$out"
}

judge() { # 判定與寫收據
    box judge 60 --memory 256m --cpus 1 -e "RUN=${RUN:-}" -v "$root/tools:/tools:ro" -v "$work:/work" \
        python:3.12-slim python3 -IB /tools/tdd.py "$@"
}

phase=${1:-status}
case "$phase" in
status | self-test) judge "$phase" ;;
red | green | guard)
    [[ $# -ge 2 ]] || { echo "缺 case" >&2; exit 2; }
    RUN="run-$$.txt"; trap 'rm -f "$work/tdd/$RUN"' EXIT; run_case "$work/tdd/$RUN" "$2"
    judge "$phase" "$2" "${@:3}" ;;
verify)
    [[ $# -ge 2 ]] || { echo "缺 case" >&2; exit 2; }
    rm -f "$work"/tdd/verify-*.txt
    list="$(judge suite "$2" "${3:-}")"
    mapfile -t groups <<<"$list"
    i=0
    for g in "${groups[@]}"; do
        read -ra group <<<"$g"
        while (($(jobs -rp | wc -l) >= 3)); do wait -n || true; done # 有空位就補，同時最多三批
        run_case "$work/tdd/verify-$i.txt" "${group[@]}" &
        i=$((i + 1))
    done
    wait
    judge verify "$2" "${3:-}" ;;
*) echo "未知階段 $phase" >&2; exit 2 ;;
esac
