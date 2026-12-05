"""conv_x without EmoDB and without the emotion model: only pitch height and HNR are projected out of the `conv` direction.

  pitch_hnr.py OUT.npy   reads $EMOTIVE_HOME/acts/{all,conv}.pt and feat/{rep,conv_src}.json -> vec/conv_ph.pt ({'v': [28, H]}) and OUT.npy (layer 14)

Same as directions.py for `conv_x`, except where the unwanted slopes are estimated: on the 96 CustomVoice source clips (4 preset speakers)
and the 48 baseline takes of today's voice, speaker means removed, instead of on EmoDB. Measures: median pitch in semitones (pYIN) and
-HNR (Praat); arousal (audeering, non-commercial) is not used.
"""
import json, sys

import numpy as np, torch

import directions as d

HOME = d.HOME


def main(out):
    A = torch.load(HOME / 'acts' / 'all.pt'); C = torch.load(HOME / 'acts' / 'conv.pt')
    a = dict(zip(A['keys'], A['a'].float())); a.update(zip(C['keys'], C['a'].float()))
    rep = json.load(open(HOME / 'feat' / 'rep.json', encoding='utf-8')); src = json.load(open(HOME / 'feat' / 'conv_src.json', encoding='utf-8'))
    norm_h = torch.stack([a[r['file'][:-4]] for r in rep]).norm(dim=-1).mean(0)  # [28], as directions.py
    rows = [(r['file'][:-4], 'css-lu', r) for r in rep] + [(r['file'][:-4], r['file'].split('_')[0], r) for r in src]
    X = torch.stack([a[k] for k, _, _ in rows]); spk = np.array([s for _, s, _ in rows])
    Y = {'pitch': np.array([12 * np.log2(max(r['f0_median'], 1) / 100) for *_, r in rows]), 'breath': np.array([-r['hnr'] for *_, r in rows])}
    for s in set(spk):
        m = spk == s
        X[m] -= X[m].mean(0)
        for y in Y.values(): y[m] -= y[m].mean()
    N = {n: torch.einsum('nlh,n->lh', X, torch.tensor(y, dtype=torch.float32)) / float(y @ y) for n, y in Y.items()}
    Q = torch.linalg.qr(torch.stack(list(N.values()), -1)).Q
    dif =torch.stack([a[k] - a[k[:-4] + 'read'] for k in C['keys'] if k.endswith('conv')])
    conv = dif.mean(0)
    clean = conv - torch.einsum('lhk,lk->lh', Q, torch.einsum('lhk,lh->lk', Q, conv))
    for n in N: assert abs(float(torch.cosine_similarity(clean[14], N[n][14], dim=0))) < 1e-3  # self-check: projection worked
    v = d.unit(clean) * norm_h[:, None]
    torch.save({'v': v}, HOME / 'vec' / 'conv_ph.pt')
    np.save(out, v[14].numpy().astype(np.float32))
    old = torch.load(HOME / 'vec' / 'conv_x.pt')['v']
    cos = lambda x, y: round(float(torch.cosine_similarity(x[14], y[14], dim=0)), 3)
    print(json.dumps({'clips': len(rows), 'cos_new_old_L14': cos(v, old), 'cos_new_conv_L14': cos(v, conv), 'cos_old_conv_L14': cos(old, conv),
                      'share_of_conv_removed_L14': round(float(1 - (clean[14].norm() / conv[14].norm()) ** 2), 3),
                      **{f'cos_conv_{n}_L14': cos(conv, N[n]) for n in N}}, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
