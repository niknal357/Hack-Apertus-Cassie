"""Synthesize the same Swiss German (Bernese) + Standard German texts with one TTS engine.

usage: python run_tts.py <engine> <out_dir> [ref_wav]
engines: qwen-custom | qwen-clone | chatterbox | chatterbox-clone | pocket
"""
import sys, os, time, json
import numpy as np, soundfile as sf

TEXTS = {
 "be": "Grüessech. Öii Franchise isch 300 Franke. Bi ere Rächnig vo 1000 Franke zahlet Dir zersch d Franchise vo 300 Franke. "
       "Vom Rescht zahlet Dir zäh Prozänt Sälbschtbehalt, also 70 Franke. Insgesamt sy das 370 Franke.",
 "de": "Grüezi. Ihre Franchise beträgt 300 Franken. Bei einer Rechnung von 1000 Franken zahlen Sie zuerst die Franchise von 300 Franken. "
       "Vom Rest zahlen Sie zehn Prozent Selbstbehalt, also 70 Franken. Insgesamt sind das 370 Franken.",
 "be-words": "Grüessech. Öii Franchise isch drühundert Franke. Bi ere Rächnig vo tuusig Franke zahlet Dir zersch d Franchise vo drühundert Franke. "
       "Vom Rescht zahlet Dir zäh Prozänt Sälbschtbehalt, also sibezg Franke. Insgesamt sy das drühundertsibezg Franke.",
 "de-words": "Grüezi. Ihre Franchise beträgt dreihundert Franken. Bei einer Rechnung von tausend Franken zahlen Sie zuerst die Franchise von dreihundert Franken. "
       "Vom Rest zahlen Sie zehn Prozent Selbstbehalt, also siebzig Franken. Insgesamt sind das dreihundertsiebzig Franken.",
}
if os.environ.get("ONLY"):
    TEXTS = {k: v for k, v in TEXTS.items() if k in os.environ["ONLY"].split(",")}
engine, out_dir = sys.argv[1], sys.argv[2]
ref = sys.argv[3] if len(sys.argv) > 3 else None
os.makedirs(out_dir, exist_ok=True)

import torch
dev = "mps" if torch.backends.mps.is_available() else "cpu"
t0 = time.time()

if engine.startswith("qwen"):
    from qwen_tts import Qwen3TTSModel
    mid = "Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice" if engine == "qwen-custom" else "Qwen/Qwen3-TTS-12Hz-1.7B-Base"
    m = Qwen3TTSModel.from_pretrained(mid, device_map=dev, dtype=torch.bfloat16)
    if engine == "qwen-custom":
        spk = m.get_supported_speakers()
        print("speakers:", spk)
        speaker = next((s for s in spk if s.lower() in ("aiden", "ryan")), spk[0])
        def synth(t):
            w, sr = m.generate_custom_voice(text=t, speaker=speaker, language="German",
                                            instruct="Sprich mit einem natürlichen Schweizer Akzent, ruhig und freundlich.")
            return w[0], sr
    else:
        def synth(t):
            w, sr = m.generate_voice_clone(text=t, language="German", ref_audio=ref, x_vector_only_mode=True)
            return w[0], sr

elif engine.startswith("chatterbox"):
    _load = torch.load  # checkpoints were saved on CUDA; map them onto this machine
    torch.load = lambda *a, **k: _load(*a, **{**k, "map_location": k.get("map_location") or torch.device("cpu")})
    from chatterbox.mtl_tts import ChatterboxMultilingualTTS
    m = ChatterboxMultilingualTTS.from_pretrained(device=torch.device(dev))
    def synth(t):
        kw = {"audio_prompt_path": ref} if engine == "chatterbox-clone" else {}
        w = m.generate(t, language_id="de", **kw)
        return w.squeeze().cpu().numpy(), m.sr

elif engine == "pocket":
    from pocket_tts import TTSModel
    m = TTSModel.load_model(language="german_24l")
    state = m.get_state_for_audio_prompt(
        "hf://kyutai/pocket-tts-without-voice-cloning/languages/german_24l/embeddings/juergen.safetensors")
    def synth(t):
        return m.generate_audio(state, t).squeeze().cpu().numpy(), m.sample_rate
else:
    raise SystemExit(engine)

load_s = time.time() - t0
meta = {"engine": engine, "load_s": round(load_s, 1), "files": {}}
for k, t in TEXTS.items():
    s = time.time()
    with torch.no_grad():
        w, sr = synth(t)
    dt = time.time() - s
    p = os.path.join(out_dir, f"{engine}_{k}.wav")
    sf.write(p, np.asarray(w, dtype=np.float32), sr)
    dur = len(w) / sr
    meta["files"][k] = {"path": p, "secs": round(dt, 1), "audio_s": round(dur, 1), "rtf": round(dt / dur, 2)}
    print(f"{engine} {k}: {dt:.1f}s for {dur:.1f}s audio -> {p}", flush=True)
json.dump(meta, open(os.path.join(out_dir, f"{engine}.json"), "w"), indent=1)
