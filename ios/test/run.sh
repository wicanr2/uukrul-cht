#!/usr/bin/env bash
# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
# 在 iPhone 模擬器上裝好 App，跑 PlayTests.m。要在 Mac 上跑，需要 xcodegen。
#   run.sh <App 目錄> <假原版 zip> <輸出目錄> [機型]
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)" app=${1:?} zip="$(cd "$(dirname "${2:?}")" && pwd)/$(basename "$2")" model=${4:-iPhone 17}
mkdir -p "${3:?}" && out="$(cd "$3" && pwd)"
work="$(mktemp -d)"
device=uukrul-test
xcrun simctl list devices | grep " $device (" >/dev/null || xcrun simctl create "$device" "$model" # CI 會先開好，省下等開機的時間
trap 'xcrun simctl delete "$device"; rm -rf "$work"' EXIT
xcrun simctl bootstatus "$device" -b | tail -n 1
xcrun simctl install "$device" "$app"
data="$(xcrun simctl get_app_container "$device" io.github.wicanr2.uukrulcht data)"
cp "$here/project.yml" "$here/PlayTests.m" "$work/" && xcodegen generate --quiet --spec "$work/project.yml"
code=0
busy=""
for ((i = 0; i < ${UUKRUL_LOAD:-0}; i++)); do (sleep 60; exec yes >/dev/null) & busy+=" $!"; done # 故意讓機器忙。太早的話 xcodebuild 會問不到模擬器
TEST_RUNNER_UUKRUL_RELAUNCH=${UUKRUL_RELAUNCH:-5} TEST_RUNNER_UUKRUL_DATA=$data TEST_RUNNER_UUKRUL_ZIP=$zip TEST_RUNNER_UUKRUL_OUT=$out xcodebuild test -project "$work/PlayTests.xcodeproj" \
    -scheme PlayTests -destination "platform=iOS Simulator,name=$device" -derivedDataPath "$work/derived" >"$out/xcodebuild.txt" 2>&1 || code=$?
[[ -z $busy ]] || kill $busy || true
grep -E 'error:|warning:|Test Case|\*\* ' "$out/xcodebuild.txt" || true
xcrun simctl spawn "$device" log show --style compact --last 20m --predicate 'process == "uukrul" AND NOT subsystem BEGINSWITH "com.apple"' \
    2>/dev/null | tail -n 200 >"$out/log.txt" || true
((code == 0)) || xcrun simctl spawn "$device" log show --style compact --last 25m --predicate 'process == "SpringBoard" AND eventMessage CONTAINS "uukrul"' \
    2>/dev/null | tail -n 5000 >"$out/springboard.txt" || true
cat "$out/relaunch.txt" 2>/dev/null || true
ls "$out"
exit "$code"
