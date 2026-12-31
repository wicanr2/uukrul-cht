# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
"""合成旁白，並用語音辨識核對每句有沒有念對。由 tools/promo/voice.sh 在容器內執行，不連網路。

    voice.py say   [句號…]    合成，輸出 /out/<句號>.<聲音>.<種子>.wav，一句一段
    voice.py check [句號…]    用 Whisper 聽寫，列出與稿子不同的字
"""
import csv
import json
import os
import re
import sys
import time
import wave
from pathlib import Path

import numpy as np
import torch

SPEAKER = os.environ.get("SPEAKER", "vivian")  # 模型內建的中文女聲。另一個是 serena，咬字較不清楚
INSTRUCT = ("你是電視節目的旁白。使用臺灣國語口音，溫和、親切、沉穩的成年女聲，像在介紹一款老遊戲。"
            "語速平穩從容，不趕，每個字都咬清楚，句中的逗號要停頓。不捲舌、不用兒化音，不用舞臺腔，不加音樂。")
SEEDS = [int(s) for s in os.environ.get("SEEDS", "1990,2026").split(",")]  # 每句做幾份，挑念得對、長度合適的
BATCH = 8  # 一次合成幾句。一份模型約 8 GB，同時念多句比開多個容器省
OUT = Path("/out")


def lines():
    with open("/promo-src/narration.tsv", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def chosen(args):
    rows = lines()
    return [(n, rows[n]) for n in (map(int, args) if args else range(len(rows)))]


def say(args):
    from qwen_tts import Qwen3TTSModel

    begin = time.monotonic()
    model = Qwen3TTSModel.from_pretrained("/tmp/model", device_map="cpu", dtype=torch.float32, attn_implementation="sdpa", local_files_only=True)
    print(f"模型載入 {time.monotonic() - begin:.0f} 秒", flush=True)
    for seed in SEEDS:
        todo = [(n, row) for n, row in chosen(args) if not wav(n, seed).exists()]
        for i in range(0, len(todo), BATCH):
            part = todo[i:i + BATCH]
            torch.manual_seed(seed + part[0][0])
            begin = time.monotonic()
            waves, rate = model.generate_custom_voice(text=[row["spoken"] or row["text"] for _, row in part], language="Chinese", speaker=SPEAKER,
                                                      instruct=INSTRUCT, max_new_tokens=160, do_sample=True, temperature=0.7, top_p=0.9, repetition_penalty=1.05)
            for (n, row), wave_ in zip(part, waves, strict=True):
                save(wav(n, seed), wave_, rate)
                print(f"{wav(n, seed).name} {len(wave_) / rate:.2f} 秒，可用 {float(row['to']) - float(row['from']):.2f} 秒", flush=True)
            print(f"這批 {len(part)} 句，合成 {time.monotonic() - begin:.0f} 秒", flush=True)


def wav(n, seed):
    return OUT / f"{n:02d}.{SPEAKER}.{seed}.wav"


def save(path, x, rate):
    """先寫成 .part 再換名，中斷時不會留下半個檔。"""
    pcm = np.clip(np.asarray(x, dtype=np.float32), -1, 1)
    part = path.with_suffix(".part")
    with wave.open(str(part), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes((pcm * 32767).astype("<i2").tobytes())
    part.rename(path)


def plain(s):
    """去掉標點，數字統一成中文，只比字。「他、它」同音，不分。"""
    for a, b in zip("0123456789", "零一二三四五六七八九"):
        s = s.replace(a, b)
    return re.sub(r"[^\u4e00-\u9fff]", "", s.replace("〇", "零").replace("它", "他"))


def check(args):
    from transformers import WhisperForConditionalGeneration, WhisperProcessor

    processor = WhisperProcessor.from_pretrained("/asr", local_files_only=True)
    model = WhisperForConditionalGeneration.from_pretrained("/asr", local_files_only=True)
    result = {}
    for n, row in chosen(args):
        for path in sorted(OUT.glob(f"{n:02d}.{SPEAKER}.*.wav")):
            with wave.open(str(path)) as w:
                rate, x = w.getframerate(), np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float32) / 32768
            t = np.arange(0, len(x) / rate, 1 / 16000)
            y = np.interp(t, np.arange(len(x)) / rate, x).astype(np.float32)
            inputs = processor(y, sampling_rate=16000, return_tensors="pt")
            prompt = processor.get_prompt_ids("以下是繁體中文的旁白。", return_tensors="pt")
            ids = model.generate(inputs.input_features, language="zh", task="transcribe", prompt_ids=prompt, max_new_tokens=120)
            heard = processor.batch_decode(ids, skip_special_tokens=True)[0].replace("以下是繁體中文的旁白。", "").strip()
            result[path.name] = {"text": row["text"], "heard": heard, "seconds": round(len(x) / rate, 2)}
            same = plain(heard) == plain(row["spoken"] or row["text"])
            print(f"{path.name} {'同' if same else '異'} {len(x) / rate:.2f}s {heard}", flush=True)
    old = json.loads((OUT / "heard.json").read_text()) if (OUT / "heard.json").exists() else {}
    (OUT / "heard.json").write_text(json.dumps(old | result, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    torch.set_num_threads(int(os.environ.get("THREADS", "3")))
    {"say": say, "check": check}[sys.argv[1]](sys.argv[2:])
