"""Validation of the emotiveness score before it is used. Steps (each caches its features under $EMOTIVE_HOME/feat):

  validate.py emodb       features of the 535 EmoDB clips (human German speech with emotion labels, data/emodb/wav)
  validate.py controls    neutral clips made louder, faster, pitch-shifted, noisier, with pitch jitter -> features
  validate.py report      known groups (AUC, rank correlation), negative controls, repeatability -> results/validation.json

EmoDB speakers are split once: DEV (design decisions were looked at here) and TEST (reported, never used for a decision).
"""
import json, os, sys
from pathlib import Path

import numpy as np

import evaluate as ev

HOME = ev.HOME
FEAT = HOME / 'feat'
EMO = dict(W='anger', L='boredom', E='disgust', A='fear', F='happiness', T='sadness', N='neutral')
DEV = {'03', '08', '10', '13', '15'}   # speakers; chosen before any feature was computed (every second of the sorted ids)
TEST = {'09', '11', '12', '14', '16'}
RNG = np.random.default_rng(0)


def controls(x):
    """Copies that are not more emotive: only a signal property changed."""
    import librosa
    sr = ev.SR
    noise = RNG.standard_normal(len(x)).astype(np.float32) * float(np.sqrt((x ** 2).mean())) * 10 ** (-15 / 20)
    return {
        'louder_6db': np.clip(x * 2, -1, 1),
        'quieter_12db': x * 0.25,
        'faster_15pct': librosa.effects.time_stretch(x, rate=1.15),
        'slower_15pct': librosa.effects.time_stretch(x, rate=0.87),
        'pitch_up_2st': librosa.effects.pitch_shift(x, sr=sr, n_steps=2),
        'pitch_down_2st': librosa.effects.pitch_shift(x, sr=sr, n_steps=-2),
        'resample_fast_10pct': librosa.resample(x, orig_sr=sr, target_sr=int(sr / 1.1)),  # faster and higher, like a tape sped up
        'noise_15db_snr': x + noise,
        'jitter_fast': warp(x, 0.03, 0.03),   # pitch factor redrawn every 30 ms, +-3 % (about half a semitone): shaky voice
        'wobble_slow': warp(x, 0.25, 0.09),   # redrawn every 250 ms and interpolated, +-9 % (1.5 semitones): random melody
    }


def warp(x, every, depth):
    """Random pitch modulation by reading the clip at a varying speed (the tempo wobbles by the same few percent)."""
    n = len(x); k = max(2, int(n / (every * ev.SR)) + 2)
    factor = np.interp(np.arange(n), np.linspace(0, n, k), 1 + RNG.uniform(-depth, depth, k))
    pos = np.cumsum(factor); pos = pos[pos < n - 1]
    return np.interp(pos, np.arange(n), x).astype(np.float32)


def run(name, items, ref=None):
    """items: (key, loader -> audio) -> features, cached in feat/<name>.json."""
    FEAT.mkdir(parents=True, exist_ok=True)
    path = FEAT / f'{name}.json'
    done = json.load(open(path)) if path.exists() else {}
    m = ev.Models()
    ref_emb = m.speaker(ev.load(ref)) if ref else None
    for i, (key, get) in enumerate(items):
        if key in done: continue
        done[key] = ev.features(get(), m, ref_emb)
        if i % 25 == 24: json.dump(done, open(path, 'w')); print(name, i + 1, len(items), flush=True)
    json.dump(done, open(path, 'w'))
    return done


def auc(pos, neg):
    from sklearn.metrics import roc_auc_score
    return float(roc_auc_score([1] * len(pos) + [0] * len(neg), list(pos) + list(neg)))


def boot(f, *groups, n=2000):
    """95 % bootstrap interval of f(*groups), resampling each group."""
    r = np.random.default_rng(1)
    v = [f(*[r.choice(g, len(g)) for g in groups]) for _ in range(n)]
    return [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))]


def report(anchor_rows=None):
    from scipy.stats import spearmanr
    out = {}
    emodb = json.load(open(FEAT / 'emodb.json'))
    for split, speakers in (('dev', DEV), ('test', TEST)):
        rows = [dict(f, emo=EMO[k[5]], spk=k[:2]) for k, f in emodb.items() if k[:2] in speakers]
        # per-speaker z of the parts: the anchor of the synthetic voice does not fit ten human voices, and speaker pitch must not count
        for spk in speakers:
            mine = [r for r in rows if r['spk'] == spk]; neu = [r for r in mine if r['emo'] == 'neutral']
            a = {k: dict(mean=float(np.mean([r[k] for r in neu])), sd=1.0) for k in ev.PARTS}
            for r in mine: r['centred'] = {k: r[k] - a[k]['mean'] for k in ev.PARTS}
        sd = {k: float(np.std([r['centred'][k] for r in rows if r['emo'] == 'neutral'])) for k in ev.PARTS}
        for r in rows: r['emotive'] = float(np.mean([r['centred'][k] / sd[k] for k in ev.PARTS]))
        neu = [r for r in rows if r['emo'] == 'neutral']
        res = {'n': len(rows), 'n_neutral': len(neu)}
        for name, emos in (('emotive_vs_neutral', ('anger', 'fear', 'happiness', 'disgust', 'sadness')), ('happiness_vs_neutral', ('happiness',)),
                           ('high_arousal_vs_neutral', ('anger', 'fear', 'happiness')), ('sadness_vs_neutral', ('sadness',)), ('boredom_vs_neutral', ('boredom',))):
            pos = [r for r in rows if r['emo'] in emos]
            res[name] = {k: round(auc([r[k] for r in pos], [r[k] for r in neu]), 3) for k in ('emotive', 'arousal', 'valence', 'f0_range', 'energy_sd')}
            res[name]['emotive_ci'] = [round(v, 3) for v in boot(auc, [r['emotive'] for r in pos], [r['emotive'] for r in neu])]
        # rank correlation with an ordinal label: 0 boredom/sadness (flat), 1 neutral, 2 disgust, 3 happiness/fear/anger (lively)
        level = dict(boredom=0, sadness=0, neutral=1, disgust=2, happiness=3, fear=3, anger=3)
        rho = spearmanr([level[r['emo']] for r in rows], [r['emotive'] for r in rows])
        res['spearman_activation_level'] = round(float(rho[0]), 3)
        res['mean_by_emotion'] = {e: round(float(np.mean([r['emotive'] for r in rows if r['emo'] == e])), 2) for e in sorted(set(EMO.values()))}
        # leave-one-speaker-out, without per-speaker centring (what a single clip gets): global anchor from the other speakers' neutral clips
        raw = []
        for spk in speakers:
            others = [r for r in rows if r['spk'] != spk and r['emo'] == 'neutral']
            a = {k: dict(mean=float(np.mean([r[k] for r in others])), sd=float(np.std([r[k] for r in others]))) for k in ev.PARTS}
            raw += [(r['emo'], ev.emotive(r, a)) for r in rows if r['spk'] == spk]
        res['held_out_speaker_auc_high_arousal_vs_neutral'] = round(auc([s for e, s in raw if e in ('anger', 'fear', 'happiness')], [s for e, s in raw if e == 'neutral']), 3)
        res['held_out_speaker_auc_happiness_vs_neutral'] = round(auc([s for e, s in raw if e == 'happiness'], [s for e, s in raw if e == 'neutral']), 3)
        out[f'emodb_{split}'] = res
    if (FEAT / 'controls.json').exists() and ev.ANCHOR:
        c = json.load(open(FEAT / 'controls.json'))
        by = {}
        for key, f in c.items():
            clip, kind = key.split('|')
            by.setdefault(kind, {})[clip] = ev.finish(dict(f))
        res = {}
        for kind, clips in by.items():
            if kind == 'original': continue
            d = lambda k: [clips[c][k] - by['original'][c][k] for c in clips]
            res[kind] = {'n': len(clips), **{k: round(float(np.mean(d(k))), 2) for k in ('score', 'emotive', 'arousal', 'f0_range', 'energy_sd', 'mos', 'sim', 'jitter')},
                         'score_ci': [round(v, 2) for v in boot(np.mean, d('score'))], 'share_scoring_higher': round(float(np.mean(np.array(d('score')) > 0)), 2),
                         'emotive_ci': [round(v, 2) for v in boot(np.mean, d('emotive'))]}
        out['negative_controls_delta_vs_original'] = res
    json.dump(out, open(ev.HERE / 'results' / 'validation.json', 'w'), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    step = sys.argv[1]
    if step == 'emodb':
        wavs = sorted((HOME / 'data' / 'emodb' / 'wav').glob('*.wav'))
        run('emodb', [(p.stem, lambda p=p: ev.load(p)) for p in wavs])
    elif step == 'controls':  # argv[2]: folder of neutral clips, argv[3]: reference voice
        items = []
        for p in sorted(Path(sys.argv[2]).glob('*.wav')):
            x = ev.load(p)
            items += [(f'{p.stem}|original', lambda x=x: x)] + [(f'{p.stem}|{k}', lambda v=v: v) for k, v in controls(x).items()]
        run('controls', items, sys.argv[3])
    elif step == 'report':
        (ev.HERE / 'results').mkdir(exist_ok=True)
        report()
