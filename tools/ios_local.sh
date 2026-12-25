#!/usr/bin/env bash
# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
# 在本機試編 iPhone 版，推送之前先抓編譯與連結的錯（docs/spec/022）。
#   bash tools/ios_local.sh
# 編的是 ios/ 目前的內容與 dosgolem 副本的最後一個提交。發行用的執行檔由 GitHub Actions 編，這裡做出來的不能裝到手機。
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)" work="$root/workplace" w="$root/workplace/ios-local"
eval "$(grep -oE '\b(mac|android)_image=[^ ]+' "$root/tools/package.sh")" # 映像與打包用的相同
for d in "$work/dosgolem/.git" "$root/ios" "$root/tools/package"; do test -d "$d" || { echo "缺少 $d，先跑 tools/probe.sh setup" >&2; exit 1; }; done
test -z "$(git -C "$work/dosgolem" status --porcelain)" || { echo "dosgolem 副本還有未提交的改動，這裡編不到" >&2; exit 1; }
box() { # <名稱> <秒> <記憶體> <docker 參數…>
    timeout "$2" docker run --rm --init --pull=never --name "uukrul-$1-$$" --network none --memory "$3" --cpus 2 --pids-limit 1024 \
        --log-opt max-size=10m --log-opt max-file=3 --user "$(id -u):$(id -g)" -e HOME=/tmp "${@:4}"
}
mkdir -p "$w/gocache" "$w/out"
tools="$w/$(tr -c 'a-zA-Z0-9.\n' - <<<"$android_image").tar" # ebitenmobile 與它要的 Go 模組，Android 映像裡就有
if [[ ! -s $tools ]]; then
    box iostools 100 512m "$android_image" tar -C / -cf - go/pkg/mod usr/local/bin/ebitenmobile >"$tools.part"
    mv "$tools.part" "$tools"
fi
git -C "$work/dosgolem" archive --format=tar --prefix=src/ HEAD >"$w/src.tar"
box ioslocal 900 6g --tmpfs "/tmp:exec,uid=$(id -u),gid=$(id -g),size=3g" -v "$root/ios:/repo/ios:ro" -v "$root/tools/package:/repo/tools/package:ro" \
    -v "$tools:/tools.tar:ro" -v "$w/src.tar:/src.tar:ro" -v "$w/gocache:/gocache" -v "$w/out:/out" "$mac_image" bash /repo/tools/package/ios_local.sh
