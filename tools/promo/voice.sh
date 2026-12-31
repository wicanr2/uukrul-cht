#!/usr/bin/env bash
# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
# 合成推廣影片的旁白，稿子在 narration.tsv（spoken 欄是給合成用的寫法，空的就用 text）。
#   tools/promo/voice.sh say [句號…]     合成，輸出在 workplace/promo/voice/。SEEDS=7,8 換種子重念，已有的不重做；SPEAKER=serena 換聲音
#   tools/promo/voice.sh check [句號…]   用語音辨識聽寫，與稿子比對
# 模型是 Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice（Apache-2.0），用內建的女聲 Vivian，不模仿真人；在本機合成，不連網路。
# 辨識用 openai/whisper-small（Apache-2.0），放在 workplace/promo/asr/。兩個模型都不進版控。
set -euo pipefail
root="$(cd "$(dirname "$0")/../.." && pwd)" revision=0c0e3051f131929182e2c023b9537f8b1c68adfe
cache="${UUKRUL_TTS:-$HOME/.cache/huggingface}"
model="hub/models--Qwen--Qwen3-TTS-12Hz-1.7B-CustomVoice/snapshots/$revision"
test -f "$cache/$model/model.safetensors" || { echo "缺語音模型 $cache/$model" >&2; exit 1; }
test -f "$root/workplace/promo/asr/model.safetensors" || { echo "缺 workplace/promo/asr/，從 huggingface.co/openai/whisper-small 取得" >&2; exit 1; }
mkdir -p "$root/workplace/promo/voice"
# 快取裡是符號連結，所以掛整個目錄；唯讀
timeout "${limit:-1700}" docker run --rm --init --pull=never --name "uukrul-voice-$1-$$" --network none --memory 14g --cpus "${THREADS:-3}" --pids-limit 256 \
    --log-opt max-size=10m --log-opt max-file=3 --user "$(id -u):$(id -g)" -e HOME=/tmp -e HF_HUB_OFFLINE=1 -e OMP_WAIT_POLICY=PASSIVE -e TRANSFORMERS_OFFLINE=1 -e SEEDS="${SEEDS:-1990,2026}" -e SPEAKER="${SPEAKER:-vivian}" -e THREADS="${THREADS:-3}" \
    -v "$root/tools/promo:/promo-src:ro" -v "$cache:/hf:ro" -v "$root/workplace/promo/asr:/asr:ro" -v "$root/workplace/promo/voice:/out" \
    --entrypoint bash eob-voice:qwen3-tts-0.1.1-cpu-20261229-r1 -c 'ln -s "/hf/$0" /tmp/model && exec python3 /promo-src/voice.py "$@"' "$model" "$@"
