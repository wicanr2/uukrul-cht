#!/usr/bin/env bash
# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
# 在 osxcross 映像裡原封不動地跑 ios.sh device，由 tools/ios_local.sh 呼叫。
# 這裡沒有 iOS SDK，改用 macOS SDK 附的 Mac Catalyst，它有同一套 UIKit。
# 映像裡沒有的 xcrun、xcodebuild、git，和要改參數的 clang，都由這支腳本的副本頂替，看自己的檔名決定做哪一件。
set -euo pipefail
case $(basename "$0") in
xcrun)
    while [[ $1 == --sdk ]]; do shift 2; done
    case $1 in
    --find) echo "$SHIM/$2" ;;
    --show-sdk-path) echo "$SDK" ;;
    *) exec "$SHIM/$1" "${@:2}" ;;
    esac ;;
xcodebuild)
    [[ $1 == -create-xcframework ]] || exit 0             # 另一種用法是問版本
    [[ $2 == -framework && $4 == -output && $# == 5 ]] || { echo "沒料到的 xcodebuild 參數：$*" >&2; exit 2; }
    mkdir -p "$5/ios-arm64" && cp -r "$3" "$5/ios-arm64/"
    sed -i -E 's/^@import ([A-Za-z]+);/#import <\1\/\1.h>/' "$5"/ios-arm64/*/Headers/*.h ;;
git) # 只有 ios.sh 用到的三種
    case "$*" in
    *archive*) cat /src.tar ;;
    *rev-parse* | hash-object*) echo local ;;
    *) echo "沒料到的 git 參數：$*" >&2; exit 2 ;;
    esac ;;
clang | clang++)
    args=() triple=arm64-apple-ios15.0
    while (($#)); do
        case $1 in
        -target) triple=$2 && shift ;;
        -miphoneos-version-min=*) triple=arm64-apple-ios${1#*=} ;;
        -arch) shift ;;
        -fembed-bitcode | -fmodules) ;; # 開源的 clang 編不動 Apple SDK 的模組，改用一般的引入
        *) args+=("$1") ;;
        esac
        shift
    done
    for f in *.h *.m; do # gobind 產生的檔案
        if [[ -w $f ]] && grep -q '^@import' "$f"; then sed -i -E 's/^@import ([A-Za-z]+);/#import <\1\/\1.h>/' "$f"; fi
    done
    exec "/usr/bin/$(basename "$0")" -Qunused-arguments -target "$triple-macabi" -isysroot "$SDK" -F "$STUB" \
        -iframework "$SDK/System/iOSSupport/System/Library/Frameworks" -isystem "$SDK/System/iOSSupport/usr/include" "-fuse-ld=$TOOL-ld" "${args[@]}" ;;
ios_local.sh)
    eval "$(osxcross-conf | grep -E 'OSXCROSS_(TARGET|SDK)=')"
    export SDK=$OSXCROSS_SDK TOOL=/osxcross/bin/arm64-apple-$OSXCROSS_TARGET SHIM=/tmp/shim STUB=/tmp/stub
    mkdir -p $SHIM $STUB/{OpenGLES,GLKit}.framework/Headers /tmp/src /tmp/tools
    for n in xcrun xcodebuild git clang clang++; do install -m 755 "$0" $SHIM/$n; done
    for n in ar ranlib lipo strip; do ln -s "$TOOL-$n" $SHIM/$n; done
    # Mac Catalyst 沒有這兩個。只寫 Ebitengine 用到的宣告，真正的由 GitHub 上的 iOS SDK 檢查
    cat >$STUB/GLKit.framework/Headers/GLKit.h <<'H'
#import <UIKit/UIKit.h>
typedef NS_ENUM(NSUInteger, EAGLRenderingAPI) { kEAGLRenderingAPIOpenGLES3 = 3 };
@interface EAGLContext : NSObject
- (instancetype)initWithAPI:(EAGLRenderingAPI)api;
+ (BOOL)setCurrentContext:(EAGLContext *)context;
@end
@class GLKView;
@protocol GLKViewDelegate <NSObject>
- (void)glkView:(GLKView *)view drawInRect:(CGRect)rect;
@end
@interface GLKView : UIView
@property(nonatomic, weak) id<GLKViewDelegate> delegate;
@property(nonatomic, retain) EAGLContext *context;
@end
H
    for f in OpenGLES:EAGLContext GLKit:GLKView; do
        printf -- '--- !tapi-tbd\ntbd-version: 4\ntargets: [ arm64-maccatalyst ]\ninstall-name: /System/Library/Frameworks/%s.framework/%s\nexports:\n  - targets: [ arm64-maccatalyst ]\n    objc-classes: [ %s ]\n...\n' \
            "${f%:*}" "${f%:*}" "${f#*:}" >"$STUB/${f%:*}.framework/${f%:*}.tbd"
    done
    tar -C /tmp/tools -xf /tools.tar
    export PATH=$SHIM:/tmp/tools/usr/local/bin:$PATH GOMODCACHE=/tmp/tools/go/pkg/mod GOCACHE=/gocache GOPATH=/tmp/gopath GOPROXY=off GOSUMDB=off GOTOOLCHAIN=local GOWORK=off
    rm -f /out/*
    bash "$(dirname "$0")/ios.sh" device /tmp/src /tmp/out
    "$TOOL-otool" -l /tmp/out/uukrul | awk '/LC_BUILD_VERSION/ {on = 1} on && /platform|minos/ {print $2} /ntools/ {on = 0}' | tr '\n' ' ' | grep -qx '6 15.0 ' ||
        { echo "不是 Mac Catalyst 15.0 的執行檔" >&2; exit 1; }
    cp /tmp/out/uukrul /out/uukrul-catalyst # 名字與平台都和發行的不同，ios_check.sh 不會收
    echo "iPhone 版在本機編譯與連結通過（Mac Catalyst）。模擬器測試與發行用的執行檔要靠 GitHub Actions" ;;
esac
