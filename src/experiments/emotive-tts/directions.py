"""Round two: steering directions from per-clip activations (gen.py acts), on CPU.

  directions.py   reads $EMOTIVE_HOME/acts/{all,conv}.pt and feat/*.json -> vec/<name>.pt ({'v': [28, H]}) and results/directions.json

Sources (difference of means, paired so that speaker and words cancel):
  happy  EmoDB happy minus neutral (round one's direction, vec/emodb.pt)
  conv   CustomVoice model, instruction "relaxed, friendly, conversational ..." minus "flat, neutral ...": same speaker, sentence, seed
  own    today's voice itself: the 3 liveliest minus the 3 flattest of 8 baseline takes of the same sentence (by pitch range)
Unwanted parts, estimated on the 535 EmoDB clips (speaker means removed): how the activation moves per unit of
  pitch height (median F0 in semitones), arousal (emotion model) and breathiness (minus HNR).
<name>_x = the direction with those three projected out.
Every saved direction has the layer's mean residual norm (measured on today's voice), so a job's alpha is a fraction of the residual.
"""
import json
from pathlib import Path

import numpy as np, torch

import evaluate as ev

HOME, HERE = ev.HOME, Path(__file__).parent
unit = lambda v: v / v.norm(dim=-1, keepdim=True)


def main():
    A = torch.load(HOME / 'acts' / 'all.pt'); a = dict(zip(A['keys'], A['a'].float()))
    emo = json.load(open(HOME / 'feat' / 'emodb.json')); voice = json.load(open(HOME / 'feat' / 'emodb_voice.json'))
    rep = json.load(open(HOME / 'feat' / 'rep.json', encoding='utf-8'))
    norm_h = torch.stack([a[r['file'][:-4]] for r in rep]).norm(dim=-1).mean(0)  # [28]
    # unwanted directions: slope of the (speaker-centred) activation on the (speaker-centred) measure
    keys = sorted(emo)
    X = torch.stack([a[k] for k in keys]); spk = np.array([k[:2] for k in keys])
    Y = {'pitch': np.array([12 * np.log2(max(emo[k]['f0_median'], 1) / 100) for k in keys]), 'arousal': np.array([emo[k]['arousal'] for k in keys]),
         'breath': np.array([-voice[k]['hnr'] for k in keys])}
    for s in set(spk):
        m = spk == s
        X[m] -= X[m].mean(0)
        for y in Y.values(): y[m] -= y[m].mean()
    N = {n: torch.einsum('nlh,n->lh', X, torch.tensor(y, dtype=torch.float32)) / float(y @ y) for n, y in Y.items()}
    Q = torch.linalg.qr(torch.stack(list(N.values()), -1)).Q  # [28, H, 3]
    clean = lambda v: v - torch.einsum('lhk,lk->lh', Q, torch.einsum('lhk,lh->lk', Q, v))

    def pairs(P):  # mean difference and how well one pair agrees with the mean of the others
        d = torch.stack([a[p] - a[q] for p, q in P])
        loo = torch.nn.functional.cosine_similarity(d, (d.sum(0) - d) / (len(d) - 1), dim=-1).mean(0)
        return d.mean(0), loo
    D, info = {}, {}
    def emodb(pos, neg):  # as gen.py vectors: one pair per speaker and sentence
        P = {}
        for k in keys:
            if k[5] == pos and k[:5] not in P:
                n = sorted(q for q in keys if q[:5] == k[:5] and q[5] == neg)
                if n: P[k[:5]] = (k, n[0])
        return list(P.values())
    hp = emodb('F', 'N')
    D['happy'], info['happy_loo'] = pairs(hp)
    D['unbored'], info['unbored_loo'] = pairs(emodb('N', 'L'))  # neutral minus bored: "less flat" without acted joy
    by = {}
    for r in rep: by.setdefault(r['id'], []).append(r)
    own = [(t[-1 - i]['file'][:-4], t[i]['file'][:-4]) for t in (sorted(v, key=lambda r: r['f0_range']) for v in by.values()) for i in range(3)]
    D['own'], info['own_loo'] = pairs(own)
    if (HOME / 'acts' / 'conv.pt').exists():
        C = torch.load(HOME / 'acts' / 'conv.pt'); a.update(zip(C['keys'], C['a'].float()))
        D['conv'], info['conv_loo'] = pairs([(k, k[:-4] + 'read') for k in C['keys'] if k.endswith('conv')])
    out = {'residual_norm': {l: round(float(norm_h[l]), 1) for l in (6, 10, 14, 18, 22)}, 'pairs': {'happy': len(hp), 'own': len(own)}}
    old = torch.load(HOME / 'vec' / 'emodb.pt')['v']
    out['round_one_alpha_0.5_as_fraction_of_residual_L14'] = round(float(0.5 * old[14].norm() / norm_h[14]), 3)
    out['happy_vs_round_one_cos_L14'] = round(float(torch.cosine_similarity(D['happy'][14], old[14], dim=0)), 3)
    (HOME / 'vec').mkdir(exist_ok=True)
    out['pairs']['unbored'] = len(emodb('N', 'L'))
    for n, v in list(D.items()): D[n + '_x'] = clean(v)
    for n, v in D.items():
        torch.save({'v': unit(v) * norm_h[:, None]}, HOME / 'vec' / f'{n}.pt')
        out[n] = {'raw_norm_over_residual_L14': round(float(v[14].norm() / norm_h[14]), 3),
                  **{f'cos_{m}_L14': round(float(torch.cosine_similarity(v[14], N[m][14], dim=0)), 3) for m in N},
                  **({'pair_agreement_L14': round(float(info[n + '_loo'][14]), 3), 'share_of_norm_in_unwanted_L14': round(float(1 - (clean(v)[14].norm() / v[14].norm()) ** 2), 3)} if n + '_loo' in info else {}),
                  **{f'cos_{m}_L14': round(float(torch.cosine_similarity(v[14], D[m][14], dim=0)), 3) for m in ('happy', 'conv', 'own', 'unbored') if m in D and m != n}}
    assert all(abs(float(torch.cosine_similarity(D[n][14], N[m][14], dim=0))) < 1e-3 for n in D if n.endswith('_x') for m in N)  # self-check: projection worked
    if (HOME / 'feat' / 'conv_src.json').exists():  # is the instruction contrast audible to the measures? conv minus read, 48 pairs
        r = {x['file'][:-4]: x for x in json.load(open(HOME / 'feat' / 'conv_src.json', encoding='utf-8'))}; rng = np.random.default_rng(0); res = {}
        for k in ('f0_median', 'f0_range', 'energy_sd', 'arousal', 'hnr', 'cpps', 'h1h2', 'tilt', 'sec'):
            d = np.array([12 * np.log2(x[k] / r[n[:-4] + 'read'][k]) if k == 'f0_median' else x[k] - r[n[:-4] + 'read'][k] for n, x in r.items() if n.endswith('conv')])
            bs = [rng.choice(d, len(d)).mean() for _ in range(2000)]
            res['pitch_st' if k == 'f0_median' else k] = [round(float(d.mean()), 3), [round(float(np.percentile(bs, q)), 3) for q in (2.5, 97.5)]]
        out['conv_source_clips_conv_minus_read'] = res
    json.dump(out, open(HERE / 'results' / 'directions.json', 'w'), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
