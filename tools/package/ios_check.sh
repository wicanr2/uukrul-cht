#!/usr/bin/env bash
# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
# 在 osxcross 映像裡檢查 iPhone 的執行檔。由 tools/package.sh 呼叫。
#   ios_check.sh <執行檔>
# Linux 上執行不了 iPhone 程式，檢查通過只代表結構沒問題。
set -euo pipefail
bin=${1:?} t=arm64-apple-$(osxcross-conf | sed -n 's/^export OSXCROSS_TARGET=//p')
fail() { echo "$1" >&2; exit 1; }
"$t-lipo" -info "$bin" | grep -q 'architecture: arm64$' || fail "架構不是只有 arm64"
"$t-otool" -l "$bin" >/tmp/load
awk '/LC_BUILD_VERSION/ {on = 1} on && /platform|minos/ {print $2} /ntools/ {on = 0}' /tmp/load | tr '\n' ' ' | grep -qx '2 15.0 ' || fail "不是 iOS 15.0 的執行檔（模擬器的平台是 7）"
if "$t-otool" -L "$bin" | tail -n +2 | awk '{print $1}' | grep -vE '^(/usr/lib/|/System/Library/)'; then fail "連到系統以外的程式庫"; fi
grep -q b90a2b719146ebfd515e66108c7b1e62247a749861cc101754dc139bb714a6de "$bin" || fail "認得的原版不對，這是測試用的執行檔"
echo "iPhone 靜態檢查通過"
