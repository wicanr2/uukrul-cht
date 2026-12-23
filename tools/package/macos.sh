#!/usr/bin/env bash
# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
# 在 osxcross 映像裡建 macOS 雙架構執行檔並做靜態檢查。由 tools/package.sh 呼叫。
# Linux 上執行不了 macOS 程式，檢查通過只代表結構沒問題。
set -euo pipefail
eval "$(osxcross-conf)"
min=11.0
export GOMODCACHE=/mod GOCACHE=/tmp/gocache GOPATH=/tmp/gopath GOPROXY=off GOSUMDB=off GOTOOLCHAIN=local GOFLAGS=-mod=readonly
export CGO_ENABLED=1 GOOS=darwin MACOSX_DEPLOYMENT_TARGET=$min CGO_CFLAGS="-mmacosx-version-min=$min" CGO_LDFLAGS="-mmacosx-version-min=$min"
for arch in arm64 amd64; do
    case $arch in arm64) pre=arm64-apple-$OSXCROSS_TARGET ;; *) pre=x86_64-apple-$OSXCROSS_TARGET ;; esac
    GOARCH=$arch CC=$pre-clang CXX=$pre-clang++ go build -trimpath -buildvcs=false -ldflags "$FLAGS" -o "/tmp/$arch" ./cmd/uukrul-play
done
t=x86_64-apple-$OSXCROSS_TARGET
"$t-lipo" -create /tmp/arm64 /tmp/amd64 -output /out/uukrul-macos
"$t-lipo" -info /out/uukrul-macos
for arch in arm64 x86_64; do
    "$t-lipo" -thin $arch /out/uukrul-macos -output /tmp/thin
    "$t-otool" -l /tmp/thin >/tmp/load
    if [[ $arch == arm64 ]]; then grep -q LC_CODE_SIGNATURE /tmp/load || { echo "arm64 沒有簽章，Apple Silicon 會直接結束它" >&2; exit 1; }; fi
    grep -qE "(minos|version) $min" /tmp/load || { echo "$arch 的最低系統版本不是 $min" >&2; exit 1; }
    if "$t-otool" -L /tmp/thin | tail -n +2 | awk '{print $1}' | grep -vE '^(/usr/lib/|/System/Library/)'; then
        echo "$arch 連到系統以外的程式庫" >&2; exit 1
    fi
done
echo "macOS 靜態檢查通過"
