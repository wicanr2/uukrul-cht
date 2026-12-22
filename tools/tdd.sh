#!/usr/bin/env bash
# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
# 先紅後綠的收據工具。測試在容器內跑，收據追加到 workplace/tdd.jsonl。
#
#   tools/tdd.sh red    <case> <work-id>
#   tools/tdd.sh green  <case> [測試檔變更理由]
#   tools/tdd.sh verify <case|all>  # 連同其他已綠案例重跑一次，三個一組並行
#   tools/tdd.sh status | self-test
#
# case：py:<模組[.類別[.方法]]>  對 tools/tests/
#       go:<套件>:<測試函式>      對 workplace/dosgolem
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
work="$root/workplace"
gomod="${UUKRUL_GOMODCACHE:-$HOME/cht/dosgolem/workplace/gomodcache}"
mkdir -p "$work/gocache" "$work/tdd"
test -d "$root/tools/tests"

box() { # <名稱> <timeout 秒> <docker 參數與指令…>
    local name=$1 limit=$2; shift 2
    timeout "$limit" docker run --rm --init --pull=never --name "uukrul-tdd-$name-$$" \
        --network none --pids-limit 256 --log-opt max-size=10m --log-opt max-file=3 \
        --user "$(id -u):$(id -g)" -e HOME=/tmp "$@"
}

run_case() { # <case> <輸出檔>：寫出測試輸出，最後一行是 EXIT:<碼>
    local case=$1 out=$2 code=0 id orig=()
    id="$(printf %s "$case" | sha256sum | cut -c1-10)"
    if [[ -d "$work/original/drkhrtuu" ]]; then orig=(-v "$work/original/drkhrtuu:/orig:ro"); fi
    case "$case" in
    py:*) box "$id" 90 --memory 512m --cpus 1 -v "$root/tools:/tools:ro" "${orig[@]}" \
            -e PYTHONPATH=/tools:/tools/tests -e PYTHONDONTWRITEBYTECODE=1 -w /tools/tests \
            python:3.12-slim python3 -m unittest -v "${case#py:}" >"$out" 2>&1 || code=$? ;;
    go:*) local rest=${case#go:}
          test -d "$work/dosgolem" && test -d "$gomod" || { echo "缺 dosgolem 副本或模組快取" >&2; exit 1; }
          box "$id" 170 --memory 3g --cpus 2 -v "$work/dosgolem:/src:ro" -v "$gomod:/gomodcache:ro" \
            -v "$work/gocache:/gocache" "${orig[@]}" -e GOCACHE=/gocache -e GOMODCACHE=/gomodcache \
            -e GOPROXY=off -e CGO_ENABLED=0 -w /src dosgolem-go-ebiten:1.24-r1 \
            go test "${rest%:*}" -run "^${rest##*:}\$" -v >"$out" 2>&1 || code=$? ;;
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
red | green)
    [[ $# -ge 2 ]] || { echo "缺 case" >&2; exit 2; }
    RUN="run-$$.txt"; trap 'rm -f "$work/tdd/$RUN"' EXIT; run_case "$2" "$work/tdd/$RUN"
    judge "$phase" "$2" "${3:-}" ;;
verify)
    [[ $# -ge 2 ]] || { echo "缺 case" >&2; exit 2; }
    rm -f "$work"/tdd/verify-*.txt
    mapfile -t cases < <(judge suite "$2")
    i=0
    for c in "${cases[@]}"; do
        run_case "$c" "$work/tdd/verify-$i.txt" &
        i=$((i + 1))
        if ((i % 3 == 0)); then wait; fi
    done
    wait
    judge verify "$2" ;;
*) echo "未知階段 $phase" >&2; exit 2 ;;
esac
