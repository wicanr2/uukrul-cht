#!/usr/bin/env bash
# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
# 編 iPhone 的執行檔（docs/spec/022）。要在裝了 Xcode 的 Mac 上跑，平常由 .github/workflows/ios.yml 執行。
#   ios.sh device <dosgolem 目錄> <輸出目錄>                 實機用
#   ios.sh simulator <dosgolem 目錄> <輸出目錄> <EXE 雜湊>   模擬器用，把認得的原版換成 ios/test/fake.py 寫的那一支
#   ios.sh source <dosgolem 目錄>                            印出這份執行檔的來源，本機打包時用來核對，哪裡都能跑
# 只編執行檔。譯文、字型、圖示由 tools/package/stage.py 放進去。需要 go 與同版本的 ebitenmobile。
set -euo pipefail
root="$(cd "$(dirname "$0")/../.." && pwd)" kind=${1:?} src="$(cd "${2:?}" && pwd)"
source_of() {
    echo "dosgolem $(git -C "$src" rev-parse 'HEAD^{tree}')"
    (cd "$root" && for f in ios/main.m tools/package/ios.sh; do echo "$f $(git hash-object "$f")"; done)
}
if [[ $kind == source ]]; then source_of; exit; fi
out=${3:?} min=15.0 go_flags="-s -w"
mkdir -p "$out" && out="$(cd "$out" && pwd)"
case $kind in
device) target=ios/arm64 sdk=iphoneos triple=arm64-apple-ios$min slice=ios-arm64 ;;
simulator) # ebitenmobile 不收單獨的 iossimulator，只能連實機的一起編
    target=ios sdk=iphonesimulator triple=arm64-apple-ios$min-simulator slice=ios-arm64_x86_64-simulator
    go_flags+=" -X github.com/wicanr2/dosgolem/apps/uukrul/play.exeSHA256=${4:?}" ;;
*) sed -n '4,6p' "$0" >&2; exit 2 ;;
esac
export GOFLAGS=-mod=mod # ebitenmobile 要補 go.mod
work="$(mktemp -d)"
trap 'chmod -R u+w "$work" && rm -rf "$work"' EXIT
git -C "$src" archive --format=tar --prefix=src/ HEAD | tar -C "$work" -xf - # ebitenmobile 要改 go.mod，所以用副本
(cd "$work/src" && ebitenmobile bind -target "$target" -iosversion "$min" -ldflags "$go_flags" -o "$work/Uukrul.xcframework" ./apps/uukrul/mobile)
frameworks=()
for f in Uukrul Foundation CoreFoundation Security UIKit UniformTypeIdentifiers QuartzCore CoreGraphics Metal GLKit OpenGLES AVFoundation CoreHaptics GameController; do
    frameworks+=(-framework "$f")
done
xcrun --sdk "$sdk" clang -target "$triple" -fobjc-arc -fmodules -O2 -Wall -Werror -F"$work/Uukrul.xcframework/$slice" \
    "$root/ios/main.m" "${frameworks[@]}" -lresolv -o "$out/uukrul"
xcrun --sdk "$sdk" strip -x "$out/uukrul"
source_of >"$out/source.txt"
xcrun lipo -info "$out/uukrul"
