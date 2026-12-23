#!/usr/bin/env bash
# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
# 在容器內跑文字工具。
#   tools/run.sh extract   從原版抽出英文到 text/en.tsv
#   tools/run.sh check     檢查 text/*.zh-TW.tsv
#   tools/run.sh simplify  由繁體譯文產生並檢查 workplace/text-zh-CN/*.zh-CN.tsv
#   tools/run.sh font      產生 workplace/font/uukrul-zh-TW.golemfnt，繁簡共用
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
case "${1:-}" in
extract) script=extract.py mode=rw orig=$root/workplace/original/drkhrtuu ;;
check) # 沒有原版檔案也能檢查，只是略過寬度
    script=uukcheck.py mode=ro orig=$root/workplace/original/drkhrtuu
    test -d "$orig" || orig=$root/tools ;;
font) script=font.py mode=ro orig=$root/tools ;;    # 需要 workplace/font/unifont_t-17.0.05.hex
simplify)
    script=simplify.py mode=ro orig=$root/workplace/original/drkhrtuu
    test -d "$orig" || orig=$root/tools ;;
*) sed -n '3,7p' "$0" >&2; exit 2 ;;
esac
mkdir -p "$root/workplace/font" "$root/workplace/text-zh-CN"
for dir in "$orig" "$root/text" "$root/tools" "$root/third_party/opencc"; do
    test -d "$dir" || { echo "缺少 $dir" >&2; exit 1; }
done
exec timeout 60 docker run --rm --init --pull=never --name "uukrul-text-$$" --network none \
    --memory 512m --cpus 1 --pids-limit 64 --log-opt max-size=10m --log-opt max-file=3 \
    --user "$(id -u):$(id -g)" -e PYTHONDONTWRITEBYTECODE=1 \
    -v "$root/tools:/tools:ro" -v "$root/text:/text:$mode" \
    -v "$orig:/orig:ro" -v "$root/workplace/font:/font" -v "$root/workplace/text-zh-CN:/out" -v "$root/third_party/opencc:/opencc:ro" -w /tools \
    python:3.12-slim python3 "/tools/$script"
