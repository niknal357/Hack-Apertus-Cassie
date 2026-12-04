"""Transcribe the 10 CSS clips with one Hugging Face model; write JSON results.

usage: python run_hf.py <kind> <model_id> <data_dir> <out_json>
kind: whisper | cohere | voxtral[:adapter_id]
"""
import json, sys, time, glob, os
import torch, librosa

kind, model_id, data_dir, out = sys.argv[1:5]
dev = "mps" if torch.backends.mps.is_available() else "cpu"
dtype = torch.float16
clips = sorted(glob.glob(os.path.join(data_dir, "*.wav")))
lang_of = lambda p: "fr" if "_french_" in p else "de"

t0 = time.time()
if kind == "whisper":
    from transformers import WhisperForConditionalGeneration, WhisperProcessor
    proc = WhisperProcessor.from_pretrained(model_id)
    model = WhisperForConditionalGeneration.from_pretrained(model_id, torch_dtype=dtype).to(dev).eval()

    def transcribe(audio, lang):
        feats = proc(audio, sampling_rate=16000, return_tensors="pt").input_features.to(dev, dtype=dtype)
        ids = model.generate(feats, language=lang, task="transcribe", num_beams=1, max_new_tokens=440)
        return proc.batch_decode(ids, skip_special_tokens=True)[0]

elif kind == "cohere":
    from transformers import AutoProcessor, CohereAsrForConditionalGeneration
    proc = AutoProcessor.from_pretrained(model_id)
    model = CohereAsrForConditionalGeneration.from_pretrained(model_id, torch_dtype=dtype).to(dev).eval()

    def transcribe(audio, lang):
        inputs = proc(audio, sampling_rate=16000, return_tensors="pt", language=lang)
        inputs = inputs.to(dev, dtype=dtype)
        outs = model.generate(**inputs, max_new_tokens=512)
        txt = proc.decode(outs, skip_special_tokens=True,
                          audio_chunk_index=inputs.get("audio_chunk_index"), language=lang)
        return txt[0] if isinstance(txt, list) else txt

elif kind.startswith("voxtral"):
    from transformers import VoxtralForConditionalGeneration, AutoProcessor
    proc = AutoProcessor.from_pretrained(model_id)
    model = VoxtralForConditionalGeneration.from_pretrained(model_id, torch_dtype=dtype).to(dev).eval()
    if ":" in kind:
        from peft import PeftModel
        model = PeftModel.from_pretrained(model, kind.split(":", 1)[1]).eval()

    def transcribe(audio, lang):
        inputs = proc.apply_transcription_request(language=lang, audio=audio, sampling_rate=16000,
                                                  model_id=model_id, format=["WAV"])
        inputs = inputs.to(dev, dtype=dtype)
        outs = model.generate(**inputs, max_new_tokens=400, do_sample=False)
        return proc.batch_decode(outs[:, inputs.input_ids.shape[1]:], skip_special_tokens=True)[0]
else:
    raise SystemExit(f"unknown kind {kind}")
load_s = time.time() - t0

res = {"model": model_id, "kind": kind, "load_s": round(load_s, 1), "clips": {}}
for p in clips:
    audio, _ = librosa.load(p, sr=16000, mono=True)
    t = time.time()
    with torch.inference_mode():
        text = transcribe(audio, lang_of(p)).strip()
    if dev == "mps":
        torch.mps.synchronize()
    dt = time.time() - t
    res["clips"][os.path.basename(p)] = {"text": text, "secs": round(dt, 2), "audio_s": round(len(audio) / 16000, 1)}
    print(f"{os.path.basename(p)} {dt:5.1f}s | {text}", flush=True)

os.makedirs(os.path.dirname(out), exist_ok=True)
json.dump(res, open(out, "w"), ensure_ascii=False, indent=1)
