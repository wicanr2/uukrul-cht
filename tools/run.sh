#!/usr/bin/env bash
# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
# 在容器內跑文字工具。
#   tools/run.sh extract   從原版抽出英文到 text/en.tsv
#   tools/run.sh check [ja|ko]              檢查 text/*.zh-TW.tsv，或 text/<語言>/ 的譯文
#   tools/run.sh lang split|try|merge <語言> [批次]   日文與韓文的分批、檢查、合併，見 tools/langs.py
#   tools/run.sh simplify  由繁體譯文產生並檢查 workplace/text-zh-CN/*.zh-CN.tsv
#   tools/run.sh font      產生 workplace/font/ 的 uukrul-zh-TW.golemfnt（日文以外共用）與 uukrul-ja.golemfnt
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
args=()
case "${1:-}" in
extract) script=extract.py mode=rw orig=$root/workplace/original/drkhrtuu ;;
check | lang) # 沒有原版檔案也能檢查，只是略過寬度
    script=uukcheck.py mode=ro orig=$root/workplace/original/drkhrtuu args=("${@:2}")
    if [[ $1 == lang ]]; then script=langs.py mode=rw; fi
    test -d "$orig" || orig=$root/tools ;;
font) script=font.py mode=ro orig=$root/tools ;;    # 需要 workplace/font/ 的 unifont_t 與 unifont_jp-17.0.05.hex
simplify)
    script=simplify.py mode=ro orig=$root/workplace/original/drkhrtuu
    test -d "$orig" || orig=$root/tools ;;
*) sed -n '3,8p' "$0" >&2; exit 2 ;;
esac
mkdir -p "$root/workplace/font" "$root/workplace/text-zh-CN" "$root/workplace/lang"
for dir in "$orig" "$root/text" "$root/tools" "$root/third_party/opencc"; do
    test -d "$dir" || { echo "缺少 $dir" >&2; exit 1; }
done
exec timeout 60 docker run --rm --init --pull=never --name "uukrul-text-$$" --network none \
    --memory 512m --cpus 1 --pids-limit 64 --log-opt max-size=10m --log-opt max-file=3 \
    --user "$(id -u):$(id -g)" -e PYTHONDONTWRITEBYTECODE=1 \
    -v "$root/tools:/tools:ro" -v "$root/text:/text:$mode" \
    -v "$orig:/orig:ro" -v "$root/workplace/font:/font" -v "$root/workplace/text-zh-CN:/out" -v "$root/third_party/opencc:/opencc:ro" -v "$root/workplace/lang:/lang" -w /tools \
    python:3.12-slim python3 "/tools/$script" "${args[@]}"
