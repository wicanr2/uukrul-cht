#!/usr/bin/env bash
# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
# 反組譯 trace -dump-on 存下的 mem.bin。位址都是十六進位。
#   tools/disasm.sh <trace 名稱> <段> <起點> <終點>
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
dir="$root/workplace/probe/${1:?缺名稱}"
test -f "$dir/mem.bin"
seg=$((16#$2)) lo=$((16#$3)) hi=$((16#$4))
timeout 60 docker run --rm --pull=never --name "uukrul-disasm-$$" --network none --memory 256m --cpus 1 --pids-limit 32 \
    --log-opt max-size=10m --log-opt max-file=3 --user "$(id -u):$(id -g)" -v "$dir:/m:ro" dosgolem-go-ebiten:1.24-r1 \
    sh -c "tail -c +$((seg * 16 + 1)) /m/mem.bin | head -c 65536 >/tmp/s.bin && objdump -D -b binary -m i8086 -M intel \
        --start-address=$lo --stop-address=$hi /tmp/s.bin" | sed -n '8,$p'
