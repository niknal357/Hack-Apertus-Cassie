"""Listening set for a human: the chosen sentences at seed 1, baseline plus the named conditions (no take is picked by ear or score).

  listen.py SCORES.json CLIPS_DIR OUT_DIR COND[,COND...] [ID,ID,...]

Round one: listen.py test.json clips/test listen steer,emo_ref.  Round two: the ids are plan.LISTEN2; pitch_st is against the baseline take.
"""
import json, shutil, sys
from pathlib import Path

import evaluate as ev

scores, clips, out, conds = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3]), ['baseline'] + sys.argv[4].split(',')
ids = sys.argv[5].split(',') if len(sys.argv) > 5 else None
out.mkdir(parents=True, exist_ok=True)
rows = json.load(open(scores, encoding='utf-8'))
base = {r['id']: r for r in rows if r['cond'] == 'baseline' and r['seed'] == 1}
items = []
for r in sorted(rows, key=lambda r: (r['group'], r['id'], conds.index(r['cond']) if r['cond'] in conds else 0)):
    if r['seed'] != 1 or r['cond'] not in conds or (ids and r['id'] not in ids): continue
    ev.finish(r, base=base[r['id']])
    name = f'{r["group"]}_{r["id"]}_{r["cond"]}.wav'
    shutil.copy(clips / r['file'], out / name)  # already 24 kHz PCM16
    items.append(dict(file=name, group=r['group'], dialect=r['dialect'], text=r['de'], spoken=r['spoken'], condition=r['cond'], seed=1,
                      scores={k: round(r[k], 3) for k in ('score', 'emotive', 'arousal', 'valence', 'f0_range', 'energy_sd', 'mos', 'sim', 'jitter', 'sec', 'wer', 'f0_median',
                                                          'pitch_st', 'breath', 'hnr', 'cpps', 'h1h2', 'tilt') if k in r}
                      | {'stt_ok': r.get('stt_ok'), 'over': r.get('over'), 'ok': r.get('ok')}))
json.dump(items, open(out / 'listen.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(len(items), 'clips ->', out)
