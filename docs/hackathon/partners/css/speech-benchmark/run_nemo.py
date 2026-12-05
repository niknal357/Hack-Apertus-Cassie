"""Transcribe the 10 CSS clips with a NeMo ASR model (Parakeet); write JSON results.

usage: python run_nemo.py <model_id> <data_dir> <out_json>
"""
import json, sys, time, glob, os
import soundfile as sf
import nemo.collections.asr as nemo_asr

model_id, data_dir, out = sys.argv[1:4]
clips = sorted(glob.glob(os.path.join(data_dir, "*.wav")))
t0 = time.time()
model = nemo_asr.models.ASRModel.from_pretrained(model_id, map_location="cpu").eval()
load_s = time.time() - t0

res = {"model": model_id, "kind": "nemo", "load_s": round(load_s, 1), "clips": {}}
model.transcribe([clips[0]], verbose=False)  # warm-up
for p in clips:
    t = time.time()
    hyp = model.transcribe([p], verbose=False)[0]
    text = (hyp.text if hasattr(hyp, "text") else str(hyp)).strip()
    dt = time.time() - t
    res["clips"][os.path.basename(p)] = {"text": text, "secs": round(dt, 2), "audio_s": round(sf.info(p).duration, 1)}
    print(f"{os.path.basename(p)} {dt:5.1f}s | {text}", flush=True)

os.makedirs(os.path.dirname(out), exist_ok=True)
json.dump(res, open(out, "w"), ensure_ascii=False, indent=1)
