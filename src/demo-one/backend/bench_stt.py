"""Seconds per utterance of the local speech-to-text (the same path as a turn: decode_wav -> transcribe on STT_POOL).

Usage: ./.venv/bin/python bench_stt.py clip1.wav clip2.wav ...   (16 kHz mono 16-bit WAV, like the browser sends)
Model and backend as for the server: STT_BACKEND (mlx | faster-whisper), LOCAL_STT_MODEL (repo id or folder).
Each clip runs 3 times; the first run of the first clip is not counted (it is already warm, but caches settle).
Prints the transcript, so do not run it on real customer audio in a shared log.
"""
import statistics
import sys
import threading
import time

import main

main.whisper = main.STT_POOL.submit(main.load_whisper).result()
times = []
for i, path in enumerate(sys.argv[1:]):
    x = main.decode_wav(open(path, "rb").read())
    for r in range(3):
        t0 = time.perf_counter()
        text, lang = main.STT_POOL.submit(main.transcribe, x, threading.Event()).result()
        dt = time.perf_counter() - t0
        if i or r:
            times.append(dt / (len(x) / 16000))
        if r == 2:
            print(f"{path.rsplit('/', 1)[-1]:>10} {len(x) / 16000:4.1f}s audio  {dt:5.2f}s  {lang}  {text}")
print(f"\n{main.whisper.name} {main.LOCAL_STT} ({main.whisper.device}): "
      f"median {statistics.median(times):.2f} s per second of audio")
