#!/usr/bin/env bash
# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
# 打包 Windows、Linux（AppImage）、macOS、Android、iPhone（docs/spec/015、016、022）。
#   tools/package.sh <版本> [--with-data] [linux] [windows] [macos] [android] [ios]
#     例：tools/package.sh 1.0.0 --with-data
#   不指定平台就是前四個都做。ios 要另外指定：執行檔得先在 Mac 上編好，取回的方法在 docs/spec/022。產物在 dist-all/<版本>/，不進版控。
#   --with-data 是完整版，內含原版遊戲，只留本機，不上傳。沒有這個參數就是公開版，會檢查有沒有混進原版檔案。
# 先跑 tools/probe.sh setup、tools/run.sh font、tools/run.sh check。
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
work="$root/workplace" pkg="$root/workplace/package" upstream="${UUKRUL_DOSGOLEM:-$HOME/cht/dosgolem}"
version="${1:?缺版本，例如 1.0.0}"
[[ $version =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || { echo "版本要寫成 1.0.0 的形式" >&2; exit 2; }
shift
data=public suffix="" want=()
for a in "$@"; do
    case "$a" in
    --with-data) data=with-data suffix=-with-data ;;
    linux | windows | macos | android | ios) want+=("$a") ;;
    *) echo "不認得 $a" >&2; exit 2 ;;
    esac
done
((${#want[@]})) || want=(linux windows macos android)
go_image=dosgolem-go-ebiten:1.24-r1 py_image=python:3.12-slim
mac_image=kol-osxcross-go:1.26.7-sdk15.5-r3 appimage_image=fd2-rust-appimage:1.99.1-r2
android_image=kol-android:1.26.7-ebiten2.9.9-sdk35-20261211-r1
for d in "$work/dosgolem" "$work/original/drkhrtuu" "$work/font" "$work/gocache" "$upstream/workplace/gomodcache"; do
    test -d "$d" || { echo "缺少 $d，先跑 tools/probe.sh setup" >&2; exit 1; }
done
test -f "$work/font/uukrul-zh-TW.golemfnt" && test -f "$work/font/uukrul-ja.golemfnt" || { echo "缺字型，先跑 tools/run.sh font" >&2; exit 1; }
test -z "$(git -C "$work/dosgolem" status --porcelain)" || { echo "dosgolem 副本還有未提交的改動" >&2; exit 1; }
bash "$root/tools/run.sh" simplify >/dev/null # 簡體一律由目前的繁體重新產生
for l in ja ko; do bash "$root/tools/run.sh" check "$l" >/dev/null || { echo "$l 的譯文檢查沒過" >&2; exit 1; }; done
name="uukrul-cht-$version$suffix" out="$root/dist-all/$version" stage="$pkg/stage$suffix/uukrul-cht"
mkdir -p "$out" "$pkg/bin" "$pkg/signing" "$pkg/stage$suffix" "$pkg/gocache-macos"
stamp="$version ($(git -C "$root" rev-parse --short HEAD))"

box() { # <名稱> <秒> <記憶體> <CPU> <docker 參數…>
    timeout "$2" docker run --rm --init --pull=never --name "uukrul-$1-$$" --network none --memory "$3" --cpus "$4" --pids-limit 1024 \
        --log-opt max-size=10m --log-opt max-file=3 --user "$(id -u):$(id -g)" -e HOME=/tmp "${@:5}"
}
py() {
    box package 120 1g 1 -v "$root:/repo:ro" -v "$work/dosgolem:/dosgolem:ro" -v "$work/font:/font:ro" -v "$work/text-zh-CN:/zh-CN:ro" \
        -v "$work/original/drkhrtuu:/orig:ro" -v "$upstream/workplace/gomodcache:/gomodcache:ro" -v "$pkg/go-license:/goroot-license:ro" \
        -v "$pkg:/pkg" -v "$out:/out" "$py_image" python3 -I /repo/tools/package/stage.py "$@"
}
golang() { # 在主要的 Go 映像裡建置
    box build 170 3g 3 -v "$work/dosgolem:/src:ro" -v "$upstream/workplace/gomodcache:/gomodcache:ro" -v "$work/gocache:/gocache" \
        -v "$pkg/bin:/out" -e GOCACHE=/gocache -e GOMODCACHE=/gomodcache -e GOPROXY=off -w /src "$go_image" "$@"
}
fresh() { # 清掉上一次排出來的目錄，只限 workplace/package 底下的固定名稱
    rm -rf "${pkg:?}/${1:?}"
}
box golicense 60 128m 1 "$go_image" sh -c 'cat "$(go env GOROOT)/LICENSE"' >"$pkg/go-license"
test -s "$pkg/go-license"
py stage "$version" "/pkg/stage$suffix/uukrul-cht" "$data"
py icons /pkg/icons
flags="-s -w -X 'main.version=$stamp'"

linux() {
    golang go build -buildvcs=false -trimpath -ldflags "$flags" -o /out/uukrul-linux ./cmd/uukrul-play
    local app="$pkg/AppDir" image="$name-linux-x86_64.AppImage"
    fresh AppDir && cp -r "$stage" "$app"
    cp "$pkg/bin/uukrul-linux" "$app/uukrul"
    cp "$pkg/icons/uukrul.png" "$app/uukrul.png" && ln -s uukrul.png "$app/.DirIcon"
    ln -s uukrul "$app/AppRun"
    cat >"$app/uukrul.desktop" <<'DESK'
[Desktop Entry]
Type=Application
Name=The Dark Heart of Uukrul
Name[zh_TW]=The Dark Heart of Uukrul 繁體中文版
Name[ja]=The Dark Heart of Uukrul 日本語版
Name[ko]=The Dark Heart of Uukrul 한국어판
Exec=uukrul
Icon=uukrul
Categories=Game;RolePlaying;
Terminal=false
DESK
    box appimage 170 2g 2 -v "$app:/app:ro" -v "$out:/out" -e ARCH=x86_64 --tmpfs "/tmp:exec,uid=$(id -u),gid=$(id -g),size=1g" \
        --entrypoint sh "$appimage_image" -c "/opt/appimage-tools/appimagetool.AppImage --appimage-extract-and-run --no-appstream \
        --runtime-file /opt/appimage-tools/runtime-x86_64 /app /out/$image" 2>&1 | tail -n 2
    test -x "$out/$image"
    py check /pkg/AppDir "$data"
}
windows() {
    golang env CGO_ENABLED=0 GOOS=windows GOARCH=amd64 go build -buildvcs=false -trimpath -ldflags "$flags -H windowsgui" -o /out/uukrul-cht.exe ./cmd/uukrul-play
    local dir="$pkg/windows/uukrul-cht"
    fresh windows && mkdir -p "$pkg/windows" && cp -r "$stage" "$dir"
    cp "$pkg/bin/uukrul-cht.exe" "$dir/" # 不叫 uukrul.exe，免得和原版混淆
    for l in zh-CN ja ko; do printf '@echo off\r\nstart "" "%%~dp0uukrul-cht.exe" -lang %s\r\n' "$l" >"$dir/uukrul-$l.bat"; done
    py zip /pkg/windows/uukrul-cht "/out/$name-windows-x86_64.zip"
    py check "/out/$name-windows-x86_64.zip" "$data"
}
macos() {
    box macos 900 6g 3 -v "$work/dosgolem:/src:ro" -v "$upstream/workplace/gomodcache:/mod:ro" -v "$pkg/gocache-macos:/gocache" -v "$pkg/bin:/out" -w /src \
        --tmpfs "/tmp:exec,uid=$(id -u),gid=$(id -g),size=3g" -v "$root/tools/package:/tools:ro" -e "FLAGS=$flags" "$mac_image" bash /tools/macos.sh
    local top="$pkg/macos/uukrul-cht" app="$pkg/macos/uukrul-cht/uukrul.app/Contents"
    fresh macos && mkdir -p "$app/MacOS"
    cp -r "$stage" "$app/Resources"
    mv "$app/Resources"/README-*.txt "$top/" && cp -r "$app/Resources/licenses" "$top/"
    cp "$pkg/bin/uukrul-macos" "$app/MacOS/uukrul" && cp "$pkg/icons/uukrul.icns" "$app/Resources/"
    sed "s/@VERSION@/$version/g" "$root/tools/package/Info.plist" >"$app/Info.plist"
    for l in zh-CN ja ko; do printf '#!/bin/sh\nopen "$(dirname "$0")/uukrul.app" --args -lang %s\n' "$l" >"$top/uukrul-$l.command"; done
    chmod 755 "$app/MacOS/uukrul" "$top"/uukrul-*.command
    py zip /pkg/macos/uukrul-cht "/out/$name-macos-universal.zip"
    py check "/out/$name-macos-universal.zip" "$data"
}
android() {
    py assets "/pkg/stage$suffix/uukrul-cht" /pkg/assets.zip
    box android 1700 6g 3 -v "$work/dosgolem:/src:ro" -v "$root/android:/android:ro" -v "$root/tools/package:/tools:ro" -v "$pkg:/pkg" \
        --tmpfs "/tmp:exec,uid=$(id -u),gid=$(id -g),size=6g" -v "$out:/out" "$android_image" bash /tools/android.sh "$version" "/out/$name-android.apk" "/pkg/stage$suffix/uukrul-cht/licenses"
    py check /pkg/assets.zip "$data" # 資源包在 .so 裡面，檢查放進去的那一份
}
ios() {
    local bin="$pkg/ios-bin" app="$pkg/ios/Uukrul.app"
    test -f "$bin/uukrul" && test -f "$bin/source.txt" || { echo "缺 workplace/package/ios-bin/：先取回 CI 編好的執行檔（docs/spec/022）" >&2; exit 1; }
    diff "$bin/source.txt" <(bash "$root/tools/package/ios.sh" source "$work/dosgolem") >&2 || { echo "iPhone 的執行檔和目前的程式不同，要重編" >&2; exit 1; }
    box ioscheck 60 512m 1 -v "$bin:/bin-ios:ro" -v "$root/tools/package:/tools:ro" --entrypoint bash "$mac_image" /tools/ios_check.sh /bin-ios/uukrul
    fresh ios && mkdir -p "$pkg/ios"
    py iosapp "/pkg/stage$suffix/uukrul-cht" /pkg/ios-bin/uukrul /pkg/ios/Uukrul.app "$version" "$stamp" iPhoneOS
    py ipa /pkg/ios/Uukrul.app "/out/$name-ios.ipa"
    py check "/out/$name-ios.ipa" "$data"
}
for p in "${want[@]}"; do echo "== $p" && "$p"; done
(cd "$out" && sha256sum uukrul-cht-"$version"*.* >SHA256SUMS.txt && ls -la)
