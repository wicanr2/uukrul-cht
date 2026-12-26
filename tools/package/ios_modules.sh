#!/usr/bin/env bash
# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
# 先把編 iPhone 版要用的 Go 模組下載好，之後用 GOPROXY=off GOSUMDB=off 編，不必上網（docs/spec/022）。
#   ios_modules.sh <dosgolem 目錄>
# 模擬器開機時整台機器都慢，那時才下載會連線逾時，所以要排在開模擬器之前。內容在下載時就核對過雜湊。
# ebitenmobile 編譯時會另建兩個模組：一個編它自己的工具，一個編產生出來的程式。這裡照樣建一次，要抓的才會一樣。
set -euo pipefail
src="$(cd "${1:?}" && pwd)" work="$(mktemp -d)" gomobile=github.com/ebitengine/gomobile
trap 'rm -rf "$work"' EXIT
mkdir "$work"/{game,tools,bind}
git -C "$src" archive --format=tar HEAD | tar -C "$work/game" -xf -
version="$(awk -v m="$gomobile" '$1 == m {print $2}' "$work/game/go.mod")"
module() { # <名稱> <套件…>：引入這些套件的程式
    printf 'package main\n\nimport (\n' >"$work/$1/main.go"
    printf '\t_ "%s"\n' "${@:2}" >>"$work/$1/main.go"
    printf ')\n\nfunc main() {}\n' >>"$work/$1/main.go"
}
module tools "$gomobile/cmd/gobind" "$gomobile/cmd/gomobile"
module bind "$gomobile/bind" "$gomobile/bind/objc" github.com/wicanr2/dosgolem/apps/uukrul/mobile
fetch() {
    (cd "$work/tools" && printf 'module tools\n' >go.mod && go get "$gomobile/cmd/gomobile@${version:?}" && go mod tidy) &&
        (cd "$work/game" && go list -m -f '{{if .Main}}replace {{.Path}} => {{.Dir}}{{else}}require {{.Path}} {{.Version}}{{end}}' all >"$work/list") &&
        (cd "$work/bind" && { printf 'module bind\n' && cat "$work/list"; } >go.mod && GOFLAGS=-mod=mod go mod tidy)
}
for wait in 10 30 ""; do
    fetch && exit
    [[ $wait ]] || break
    echo "下載沒有成功，$wait 秒後再試" >&2
    sleep "$wait"
done
exit 1
