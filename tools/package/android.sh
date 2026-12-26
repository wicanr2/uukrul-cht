#!/usr/bin/env bash
# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
# 在 Android 映像裡建 APK：ebitenmobile bind → javac → d8 → aapt2 → zipalign → apksigner，不用 Gradle。
# 由 tools/package.sh 呼叫。做法沿用 kol 專案的 tools/build_android_apk.sh。中間檔都在容器的 /tmp，結束就消失，只有 Go 的編譯快取留在 workplace/package/gocache-android。
#   android.sh <版本> <輸出 apk> <授權全文的目錄>
set -euo pipefail
version=$1 out=$2 pkg=io.github.wicanr2.uukrulcht
jar=$ANDROID_HOME/platforms/android-35/android.jar
w=/tmp/work
mkdir -p "$w"/{src,aar,classes,dex,apk/lib,res/drawable}
export LC_ALL=C.UTF-8 JAVA_TOOL_OPTIONS=-Dfile.encoding=UTF-8 # gomobile 把中文註解抄進 Java
# ebitenmobile 要改 go.mod，所以用副本
tar -C /src --exclude=./.git --exclude=./docs -cf - . | tar -C "$w/src" -xf -
cp /pkg/assets.zip "$w/src/apps/uukrul/mobile/assets.zip"
cp -a /go/pkg/mod "$w/mod"
export GOMODCACHE=$w/mod GOCACHE=/pkg/gocache-android GOPATH=$w/gopath GOPROXY=off GOSUMDB=off GOFLAGS='-mod=mod -p=3' GOTOOLCHAIN=local GOWORK=off
cd "$w/src"
ebitenmobile bind -target android/arm64,android/amd64 -androidapi 23 -javapkg "$pkg" -tags uukrul_assets -ldflags "-s -w" -o "$w/uukrul.aar" ./apps/uukrul/mobile
unzip -q "$w/uukrul.aar" -d "$w/aar"
mapfile -t sources < <(find /android/java -name '*.java')
javac -source 8 -target 8 -Xlint:-options -encoding UTF-8 -bootclasspath "$jar" -classpath "$w/aar/classes.jar" -d "$w/classes" "${sources[@]}"
mapfile -t classes < <(find "$w/classes" -name '*.class')
d8 --release --min-api 23 --lib "$jar" --output "$w/dex" "${classes[@]}" "$w/aar/classes.jar"
cp /pkg/icons/icon.png "$w/res/drawable/icon.png"
aapt2 compile --dir "$w/res" -o "$w/res.zip"
code=$(awk -F. '{print $1 * 10000 + $2 * 100 + $3}' <<<"$version")
aapt2 link -o "$w/base.apk" -I "$jar" --manifest /android/AndroidManifest.xml --min-sdk-version 23 --target-sdk-version 35 \
    --version-code "$code" --version-name "$version" "$w/res.zip"
cp "$w/dex/classes.dex" "$w/apk/" && cp -r "$w/aar/jni/." "$w/apk/lib/" && mkdir "$w/apk/assets" && cp -r "${3:?授權全文}" "$w/apk/assets/licenses"
(cd "$w/apk" && zip -qr -X "$w/base.apk" classes.dex lib assets)
zipalign -p -f 4 "$w/base.apk" "$w/aligned.apk"
sign=/pkg/signing # 金鑰只留本機，之後沿用，才能覆蓋安裝
if [[ ! -f $sign/uukrul.keystore ]]; then
    (umask 077 && head -c 24 /dev/urandom | base64 >"$sign/password.txt")
    keytool -genkeypair -keystore "$sign/uukrul.keystore" -storetype PKCS12 -storepass:file "$sign/password.txt" -keypass:file "$sign/password.txt" \
        -alias uukrul -keyalg RSA -keysize 3072 -validity 10000 -dname "CN=uukrul-cht" >/dev/null
fi
apksigner sign --v4-signing-enabled false --ks "$sign/uukrul.keystore" --ks-pass "file:$sign/password.txt" --ks-key-alias uukrul --out "$out" "$w/aligned.apk"
apksigner verify "$out"
unzip -l "$out" | grep -c assets/licenses/uukrul-cht.txt >/dev/null || { echo "APK 裡沒有授權全文" >&2; exit 1; }
aapt2 dump badging "$out" | grep -E "^package|native-code|sdkVersion"
