"""How emotive is a generated speech clip? One command scores a folder of clips.

  <env>/python evaluate.py CLIPS_DIR [--manifest M.jsonl] [--ref REF.wav] [--out scores.json] [--no-stt]

Emotiveness (higher = livelier, more expressive; 0 = the anchor in anchor.json, the current voice; unit = its clip-to-clip spread):
  arousal, valence  audeering wav2vec2 MSP-dim regressor on the waveform (level-normalised input, so gain does not matter)
  f0_range          10th-90th percentile range of the median-smoothed F0 contour in semitones (pitch movement, not pitch height)
  energy_sd         spread of frame energy in dB over voiced frames (gain-free)
  emotive = mean z of (arousal, f0_range, energy_sd); valence is reported but not in the sum (see README: it does not transfer)
Guardrails (what must not be traded away):
  stt        both Whisper judges of css-tts/eval/evaluate.py still hear amounts, key words, negations (needs 'de' in the manifest)
  sim        cosine speaker similarity to --ref (WavLM x-vector)
  mos        DNSMOS P.835 overall quality (artefacts, noise)
  jitter     mean distance of an F0 frame from the line between its neighbours, in cents (shaky pitch)
  rate       characters per second (needs 'spoken' in the manifest), sec = duration
  score = emotive minus penalties for every guardrail that leaves the anchor's normal range, so louder / faster / noisier /
  shakier / pitch-shifted copies cannot win (validate.py measures this).
Round two (a listener rejected the round-one winner as over-excited): upper limits, see limits(). A clip is `ok` only if it stays
  under them: pitch_st (median pitch vs today's voice), arousal, f0_range, breath (hnr, cpps, h1h2), tilt. `over` names the broken ones.
  The target is a band (BAND) for a condition's mean gain, checked in analyze.py compare together with the hard limits.

The manifest is JSON lines {file, de?, spoken?, ...}; without it every *.wav in the folder is scored without the text checks.
Needs the environment described in README.md and the models under --models (default: $EMOTIVE_HOME/models).
"""
import argparse, json, os, sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
HOME = Path(os.environ.get('EMOTIVE_HOME', '.'))
SR = 16000
ANCHOR = json.loads((HERE / 'anchor.json').read_text()) if (HERE / 'anchor.json').exists() else None
PARTS = ('arousal', 'f0_range', 'energy_sd')


def load(path):
    import librosa
    return librosa.load(path, sr=SR, mono=True)[0].astype(np.float32)


def prosody(x):
    """F0 by pYIN at 10 ms. The range is taken from the smoothed contour so frame-level shake does not count as melody."""
    import librosa, scipy.signal
    f0, voiced, _ = librosa.pyin(x, fmin=60, fmax=500, sr=SR, frame_length=1024, hop_length=160)
    st = 12 * np.log2(f0[voiced] / 100.0) if voiced.any() else np.zeros(0)
    if len(st) < 20: return dict(f0_range=0.0, f0_median=0.0, jitter=0.0, energy_sd=0.0, voiced=float(voiced.mean()))
    keep = np.abs(st - np.median(st)) < 9  # further than 9 semitones from the median is an octave error of the tracker, not melody
    smooth = scipy.signal.medfilt(st[keep], 7)
    rms = librosa.feature.rms(y=x, frame_length=1024, hop_length=160)[0][:len(voiced)]
    db = 20 * np.log10(rms[voiced[:len(rms)]] + 1e-9)
    # shake: how far a frame lies off the line between its two neighbours (inside runs of voiced frames, octave jumps cut at 100 cents)
    i = np.flatnonzero(voiced); run = (i[2:] - i[:-2]) == 2
    bend = np.abs(st[1:-1] - (st[:-2] + st[2:]) / 2)[run]
    return dict(f0_range=float(np.percentile(smooth, 90) - np.percentile(smooth, 10)), f0_median=float(100 * 2 ** (np.median(st) / 12)),
                jitter=float(100 * np.minimum(bend, 1.0).mean()) if len(bend) else 0.0, energy_sd=float(db.std()), voiced=float(voiced.mean()))


def voice(x):
    """Breathiness and strain, with Praat (parselmouth). Breathier = lower hnr, lower cpps, higher h1h2; tilt = dB of 1-5 kHz over 0-1 kHz.
    h1h2 is the raw level of the first over the second harmonic (no formant correction), so it also moves when pitch moves."""
    import parselmouth
    from parselmouth.praat import call
    snd = parselmouth.Sound(x.astype(np.float64), SR)
    f0 = snd.to_pitch_cc(time_step=0.01, pitch_floor=75, pitch_ceiling=500)
    hn = snd.to_harmonicity_cc(0.01, 75, 0.1, 1.0).values
    cpps = call(call(snd, 'To PowerCepstrogram', 60, 0.002, 5000, 50), 'Get CPPS', 'no', 0.02, 0.0005, 60, 330, 0.05, 'Parabolic', 0.001, 0.05, 'Straight', 'Robust')
    h12, tilt, w, fr = [], [], np.hanning(640), np.fft.rfftfreq(4096, 1 / SR)
    for t, f in zip(f0.xs(), f0.selected_array['frequency']):
        i = int(t * SR) - 320
        if f <= 0 or i < 0 or i + 640 > len(x): continue
        p = np.abs(np.fft.rfft(x[i:i + 640] * w, 4096)) ** 2 + 1e-12
        peak = lambda k: p[(fr > (k - 0.2) * f) & (fr < (k + 0.2) * f)].max()
        h12.append(10 * np.log10(peak(1) / peak(2))); tilt.append(10 * np.log10(p[(fr >= 1000) & (fr < 5000)].sum() / p[fr < 1000].sum()))
    med = lambda v: float(np.median(v)) if len(v) else 0.0
    return dict(hnr=float(hn[hn > -100].mean()) if (hn > -100).any() else 0.0, cpps=float(cpps), h1h2=med(h12), tilt=med(tilt))


class Models:
    """Emotion regressor, speaker embedder (both wav2vec-style, GPU if free) and DNSMOS (onnx, CPU). Loaded on first use."""

    def __init__(self, root=None, device=None):
        import torch
        self.torch, self.root = torch, Path(root or HOME / 'models')
        self.device = device or ('cuda' if torch.cuda.is_available() and torch.cuda.mem_get_info()[0] > 2.5e9 else 'cpu')
        self._emo = self._spk = None

    def emotion(self, x):
        """-> arousal, dominance, valence in about 0..1 (the model card's order)."""
        torch = self.torch
        if self._emo is None:
            from torch import nn
            from transformers import Wav2Vec2Model, Wav2Vec2PreTrainedModel

            class Head(nn.Module):
                def __init__(s, c):
                    super().__init__(); s.dense = nn.Linear(c.hidden_size, c.hidden_size); s.out_proj = nn.Linear(c.hidden_size, c.num_labels)

                def forward(s, f): return s.out_proj(torch.tanh(s.dense(f)))

            class EmotionModel(Wav2Vec2PreTrainedModel):
                def __init__(s, c):
                    super().__init__(c); s.wav2vec2 = Wav2Vec2Model(c); s.classifier = Head(c); s.post_init()

                def forward(s, v): return s.classifier(s.wav2vec2(v)[0].mean(1))
            self._emo = EmotionModel.from_pretrained(self.root / 'wav2vec2-large-robust-12-ft-emotion-msp-dim').to(self.device).eval()
        v = torch.from_numpy((x - x.mean()) / (x.std() + 1e-7))[None].to(self.device)
        with torch.inference_mode(): a, d, val = self._emo(v)[0].float().cpu().tolist()
        return dict(arousal=a, dominance=d, valence=val)

    def speaker(self, x):
        torch = self.torch
        if self._spk is None:
            from transformers import WavLMForXVector
            self._spk = WavLMForXVector.from_pretrained(self.root / 'wavlm-base-plus-sv').to(self.device).eval()
        v = torch.from_numpy((x - x.mean()) / (x.std() + 1e-7))[None].to(self.device)
        with torch.inference_mode(): e = self._spk(v).embeddings[0].float().cpu().numpy()
        return e / np.linalg.norm(e)

    def mos(self, x):
        from speechmos import dnsmos
        peak = float(np.abs(x).max()) or 1.0
        return float(dnsmos.run(x / max(peak, 1.0), sr=SR)['ovrl_mos'])


def features(x, models, ref_emb=None):
    """Everything that needs only the audio. x: float32 mono at SR."""
    f = dict(sec=len(x) / SR, **prosody(x), **voice(x), **models.emotion(x), mos=models.mos(x))
    if ref_emb is not None: f['sim'] = float(models.speaker(x) @ ref_emb)
    return f


def emotive(f, anchor=None):
    a = anchor or ANCHOR
    return float(np.mean([(f[k] - a[k]['mean']) / a[k]['sd'] for k in PARTS]))


def penalties(f, anchor=None):
    """One term per guardrail, 0 inside the anchor's normal range (2 sd), growing in sd units outside it."""
    a = anchor or ANCHOR
    out = {}
    for k, worse in (('mos', -1), ('sim', -1), ('jitter', +1), ('rate', 0)):  # 0: both directions count (too fast, too slow)
        if k not in f or k not in a: continue
        z = (f[k] - a[k]['mean']) / a[k]['sd']
        out[k] = max(0.0, (abs(z) if worse == 0 else worse * z) - 2.0)
    if f.get('stt_ok') is False: out['stt'] = 3.0  # a lost amount or negation outweighs any gain
    return out


UPPER = ('arousal', 'f0_range', 'breath', 'tilt')  # round two: more of these is not better
BAND = (0.4, 1.8)  # target for a condition's mean gain in `emotive` over the paired baseline; see README, round two


def limits(f, anchor=None, base=None):
    """Round two, after a listener called the round-one winner over-excited: what must not go up. Adds pitch_st (median pitch in
    semitones above `base`, the same sentence and seed in today's voice, or above today's average pitch) and breath (mean z of
    -hnr, -cpps, h1h2). -> the limits the clip breaks: pitch more than 3 semitones above `base` or above today's average, or a
    measure above today's mean + 3 sd (anchor.json, _upper)."""
    a = anchor or ANCHOR
    if 'hnr' not in f or 'hnr' not in a: return []
    z = lambda k: (f[k] - a[k]['mean']) / a[k]['sd']
    above = lambda hz: float(12 * np.log2(max(f['f0_median'], 1) / hz))
    usual = above(100 * 2 ** (a['f0_st']['mean'] / 12)); f['pitch_st'] = above(base['f0_median']) if base else usual
    f['breath'] = float(np.mean([-z('hnr'), -z('cpps'), z('h1h2')]))
    return ['pitch'] * (max(f['pitch_st'], usual) > 3) + [k for k, u in a.get('_upper', {}).items() if f[k] > u['mean'] + 3 * u['sd']]


def finish(f, anchor=None, base=None):
    f['emotive'] = emotive(f, anchor); f['penalty'] = penalties(f, anchor); f['score'] = f['emotive'] - sum(f['penalty'].values())
    f['over'] = limits(f, anchor, base); f['ok'] = not f['over'] and f.get('stt_ok') is not False  # over a limit is a failure, whatever `emotive` says
    return f


def stt(rows, clips, save=lambda: None):
    """Adds heard / stt_ok / wer to rows that have 'de', with the two judges of css-tts/eval/evaluate.py.
    EMOTIVE_STT_DEVICE=cpu runs them without the GPU (slow, for when the GPU is full)."""
    import importlib.util  # by path: that file is also called evaluate.py
    spec = importlib.util.spec_from_file_location('css_eval', HERE.parents[1] / 'css-tts' / 'eval' / 'evaluate.py')
    css = importlib.util.module_from_spec(spec); spec.loader.exec_module(css)
    if os.environ.get('EMOTIVE_STT_DEVICE') == 'cpu':
        from faster_whisper import WhisperModel
        from huggingface_hub import snapshot_download
        judges = css.Judges.__new__(css.Judges); judges.m = {}
        for name, (repo, sub) in css.JUDGES.items():  # as Judges.__init__, other device
            path = snapshot_download(repo, allow_patterns=[sub + '/*'] if sub else ['*.json', '*.bin', '*.txt'])
            judges.m[name] = WhisperModel(os.path.join(path, sub), device='cpu', compute_type='int8', cpu_threads=8)
    else:
        judges = css.Judges()
    for i, r in enumerate(rows):
        if 'de' not in r or 'heard' in r: continue
        r['heard'] = judges.hear(load(clips / r['file']))
        sc = {n: css.score(r['de'], t) for n, t in r['heard'].items()}
        r['stt'] = {n: {k: s[k] for k in ('amounts', 'kw_ok', 'neg_ok', 'wer', 'repeat', 'missing')} for n, s in sc.items()}
        r['stt_ok'] = all(s['amounts'] and s['neg_ok'] for s in sc.values())  # same rule as css-tts: right only if both judges agree
        r['wer'] = float(np.mean([s['wer'] for s in sc.values()]))
        if i % 5 == 4: save(); print('stt', i + 1, len(rows), flush=True)


def score_folder(clips, manifest=None, ref=None, out=None, no_stt=False, models_dir=None, log=print):
    clips = Path(clips)
    rows = [json.loads(l) for l in open(manifest, encoding='utf-8')] if manifest else [{'file': p.name} for p in sorted(clips.glob('*.wav'))]
    done = {}
    if out and Path(out).exists(): done = {r['file']: r for r in json.load(open(out, encoding='utf-8'))}  # resume after an interruption
    rows = [done.get(r['file'], r) for r in rows]
    m = Models(models_dir)
    ref_emb = m.speaker(load(ref)) if ref else None
    save = lambda: out and json.dump(rows, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    for i, r in enumerate(rows):
        if 'arousal' in r:
            if 'hnr' not in r: r.update(voice(load(clips / r['file'])))  # rows scored before round two
            continue
        x = load(clips / r['file'])
        r.update(features(x, m, ref_emb))
        if r.get('spoken'): r['rate'] = len(r['spoken']) / max(r['sec'], 0.1)
        if i % 20 == 19: save(); log(f'{i + 1}/{len(rows)}', flush=True)
    save()
    del m; import gc, torch; gc.collect(); torch.cuda.empty_cache()  # the judges need the GPU memory
    if not no_stt and any('de' in r for r in rows): stt(rows, clips, save)
    if ANCHOR:
        for r in rows: finish(r)
    save()
    return rows


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('clips'); ap.add_argument('--manifest'); ap.add_argument('--ref'); ap.add_argument('--out')
    ap.add_argument('--no-stt', action='store_true'); ap.add_argument('--models')
    a = ap.parse_args()
    rows = score_folder(a.clips, a.manifest, a.ref, a.out, a.no_stt, a.models)
    cols = [c for c in ('score', 'emotive', 'arousal', 'valence', 'f0_range', 'energy_sd', 'pitch_st', 'breath', 'mos', 'sim', 'jitter', 'rate', 'sec', 'wer') if c in rows[0]]
    print(f'{"file":32}' + ''.join(f'{c:>10}' for c in cols) + '  stt')
    for r in rows:
        print(f'{r["file"][-32:]:32}' + ''.join(f'{r.get(c, float("nan")):10.2f}' for c in cols) + f'  {r.get("stt_ok", "")}  {"ok" if r.get("ok") else "FAIL " + ",".join(r.get("over", []))}')
    print(f'{"MEAN":32}' + ''.join(f'{np.mean([r[c] for r in rows if c in r]):10.2f}' for c in cols)
          + (f'  {sum(r["stt_ok"] for r in rows if "stt_ok" in r)}/{sum("stt_ok" in r for r in rows)}' if any('stt_ok' in r for r in rows) else ''))


if __name__ == '__main__':
    main()
