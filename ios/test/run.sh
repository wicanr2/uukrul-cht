#!/usr/bin/env bash
# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
# 在 iPhone 模擬器上裝好 App，跑 PlayTests.m。要在 Mac 上跑，需要 xcodegen。
#   run.sh <App 目錄> <假原版 zip> <輸出目錄> [機型]
# UUKRUL_RELAUNCH 是反覆重開的次數。不要在旁邊加負載：機器太忙時，模擬器連 Apple 自己的行程都開不起來。
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)" app=${1:?} zip="$(cd "$(dirname "${2:?}")" && pwd)/$(basename "$2")" model=${4:-iPhone 17}
mkdir -p "${3:?}" && out="$(cd "$3" && pwd)"
work="$(mktemp -d)"
device=uukrul-test quiet=${UUKRUL_QUIET:-240}

within() { perl -e 'alarm shift; exec @ARGV' "$@"; } # within <秒> <指令…>：模擬器沒反應時也收得了尾

# 記下 App 與系統現在在做什麼：呼叫堆疊、畫面、系統紀錄。
probe() {
    local at="$out/probe-$1" name pid up=""
    sudo -n true 2>/dev/null && up="sudo -n"
    ps -Ao pid,ppid,etime,stat,%cpu,command | grep -E 'uukrul|SpringBoard|PlayTests|DocumentManager|xpcproxy' >"$at-ps.txt"
    grep xpcproxy_sim "$at-ps.txt" && echo "上面是模擬器的啟動代理。它還沒換成目標程式，那支程式一行都還沒執行，是模擬器卡住"
    for name in uukrul SpringBoard; do
        pid="$(pgrep -nx "$name")" && within 40 $up sample "$pid" 3 -file "$at-$name.txt" >/dev/null 2>&1
    done
    within 30 xcrun simctl io "$device" screenshot "$at.png" >/dev/null 2>&1
    within 60 xcrun simctl spawn "$device" log show --style compact --last 4m --predicate '(process == "uukrul" OR eventMessage CONTAINS "uukrul") AND subsystem != "com.apple.dt.xctest"' >"$at-log.txt" 2>/dev/null </dev/null # 不接管線：log 開不起來時，tail 會一直等
}

# 看著測試：它留下 look.txt 就去看一次；太久沒印東西就是卡住了，看完把它收掉。
watch() {
    local n=0
    while kill -0 "$1" 2>/dev/null; do
        if [[ -e $out/look.txt ]]; then
            n=$((n + 1))
            mv "$out/look.txt" "$out/look-$n.txt"
            probe "$n"
        fi
        if (($(perl -e 'print time - (stat shift)[9]' "$out/xcodebuild.txt") > quiet)); then
            echo "error: 測試 $quiet 秒沒有動靜，停在：$(tail -n 1 "$out/xcodebuild.txt")"
            probe stuck
            kill "$1"
            sleep 10
            kill -9 "$1" 2>/dev/null
            return
        fi
        sleep 2
    done
}

xcrun simctl list devices | grep " $device (" >/dev/null || xcrun simctl create "$device" "$model" # CI 會先開好，省下等開機的時間
trap 'within 60 xcrun simctl delete "$device"; rm -rf "$work"' EXIT
xcrun simctl bootstatus "$device" -b | tail -n 1
for _ in $(seq 30); do # 剛開機的模擬器還在忙，這時測試，連系統的 App 都可能開不起來。最多等五分鐘
    load=$(sysctl -n vm.loadavg | awk '{print int($2)}')
    ((load > 2 * $(sysctl -n hw.ncpu))) || break
    sleep 10
done
echo "開始測試，等了 $SECONDS 秒，負載 $load"
xcrun simctl install "$device" "$app"
data="$(xcrun simctl get_app_container "$device" io.github.wicanr2.uukrulcht data)"
cp "$here/project.yml" "$here/PlayTests.m" "$work/" && xcodegen generate --quiet --spec "$work/project.yml"
code=0
TEST_RUNNER_UUKRUL_RELAUNCH=${UUKRUL_RELAUNCH:-12} TEST_RUNNER_UUKRUL_DATA=$data TEST_RUNNER_UUKRUL_ZIP=$zip TEST_RUNNER_UUKRUL_OUT=$out xcodebuild test -project "$work/PlayTests.xcodeproj" \
    -scheme PlayTests -destination "platform=iOS Simulator,name=$device" -derivedDataPath "$work/derived" >"$out/xcodebuild.txt" 2>&1 &
test=$!
(set +e; watch "$test") &
watcher=$!
wait "$test" || code=$?
wait "$watcher" || true
grep -E 'error:|warning:|Test Case|\*\* ' "$out/xcodebuild.txt" || true
within 120 xcrun simctl spawn "$device" log show --style compact --last 20m --predicate 'process == "uukrul" AND NOT subsystem BEGINSWITH "com.apple"' \
    >"$out/log.txt" 2>/dev/null </dev/null || true
cat "$out/relaunch.txt" 2>/dev/null || true
ls "$out"
exit "$code"
