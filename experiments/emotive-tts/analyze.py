"""Numbers from scored clips (the json files evaluate.py --out writes).

  analyze.py anchor REP.json            -> anchor.json (mean and spread of the current voice) and results/repeatability.json
  analyze.py compare NAME A.json [B.json ...]  -> results/NAME.json and .csv: every condition against 'baseline', paired by sentence and seed
  analyze.py anchor REP.json TEST.json  round two: baseline clips of further files widen the upper limits (anchor.json, _upper)
  analyze.py accept TEST.json LISTEN.json      -> results/acceptance.json: the new limits on the clips a person heard

Intervals are 95 % bootstrap intervals that resample SENTENCES (clips of one sentence are not independent).
"""
import csv, json, sys
from collections import defaultdict
from pathlib import Path

import numpy as np

import evaluate as ev

HERE = Path(__file__).parent
KEYS = ('score', 'emotive', 'arousal', 'valence', 'f0_range', 'energy_sd', 'mos', 'sim', 'jitter', 'rate', 'sec', 'wer', 'f0_median', 'pitch_st', 'breath', 'hnr', 'cpps', 'h1h2', 'tilt')


def anchor(path, *more):
    """more: further score files; their baseline clips widen the round-two limits only (the z-scores of `emotive` stay on round one's 48 clips)."""
    rows = json.load(open(path, encoding='utf-8'))
    a = {k: dict(mean=float(np.mean([r[k] for r in rows])), sd=float(np.std([r[k] for r in rows], ddof=1))) for k in (*ev.PARTS, 'mos', 'sim', 'jitter', 'rate')}
    if 'hnr' in rows[0]:  # round two: pitch height and voice quality of today's voice, and how much one sentence varies over seeds
        for r in rows: r['f0_st'] = 12 * np.log2(r['f0_median'] / 100)
        wide = rows + [r for p in more for r in json.load(open(p, encoding='utf-8')) if r['cond'] == 'baseline']
        for r in wide: r['f0_st'] = 12 * np.log2(r['f0_median'] / 100)
        stat = lambda k: dict(mean=float(np.mean([r[k] for r in wide])), sd=float(np.std([r[k] for r in wide], ddof=1)))
        a.update({k: stat(k) for k in ('f0_st', 'hnr', 'cpps', 'h1h2', 'tilt')})
        for r in wide: ev.limits(r, a)
        a['_upper'] = {k: stat(k) for k in ev.UPPER}  # limits come from these: mean + 3 sd
        a['_upper_from'] = f'{len(wide)} baseline clips, {len({r["id"] for r in wide})} sentences'
        ids = sorted({r['id'] for r in rows})
        a['_seed_sd'] = {k: float(np.sqrt(np.mean([np.var([r[k] for r in rows if r['id'] == i], ddof=1) for i in ids]))) for k in ('sim', 'sec', 'f0_st', 'breath')}
    a['_from'] = f'{len(rows)} baseline clips: {len({r["id"] for r in rows})} dev sentences x {len({r["seed"] for r in rows})} seeds, voice css-lu'
    json.dump(a, open(HERE / 'anchor.json', 'w'), indent=1)
    for r in rows: ev.finish(r, a)
    by = defaultdict(list)
    for r in rows: by[r['id']].append(r)
    rep = {}
    for k in ('emotive', 'score', 'arousal', 'f0_range', 'energy_sd'):
        within = float(np.sqrt(np.mean([np.var([r[k] for r in v], ddof=1) for v in by.values()])))  # pooled over sentences
        between = float(np.std([np.mean([r[k] for r in v]) for v in by.values()], ddof=1))
        rep[k] = {'sd_over_seeds_same_sentence': round(within, 3), 'sd_between_sentences': round(between, 3),
                  # smallest true difference found with 80 % power at p<0.05, two conditions with n clips each, seeds not paired
                  **{f'detectable_n{n}': round(2.8 * within * np.sqrt(2 / n), 3) for n in (1, 3, 8, 36)}}
    rep['stt_ok'] = f'{sum(r.get("stt_ok", False) for r in rows)}/{sum("stt_ok" in r for r in rows)}'
    rep['baseline_mean'] = {k: round(float(np.mean([r[k] for r in rows if k in r])), 3) for k in KEYS if any(k in r for r in rows)}
    json.dump(rep, open(HERE / 'results' / 'repeatability.json', 'w'), indent=1)
    print(json.dumps(a, indent=1)); print(json.dumps(rep, indent=1))


def compare(name, *paths):
    rows = [r for p in paths for r in json.load(open(p, encoding='utf-8'))]
    key = lambda r: (r['id'], r['seed'])
    base = {key(r): r for r in rows if r['cond'] == 'baseline'}
    for r in rows: ev.finish(r, base=base.get(key(r)))  # pitch is measured against the same sentence and seed in today's voice
    conds = sorted({r['cond'] for r in rows})
    rng = np.random.default_rng(0)
    table = []
    for c in conds:
        mine = [r for r in rows if r['cond'] == c and key(r) in base]
        if not mine: continue
        line = {'cond': c, 'n': len(mine), 'sentences': len({r['id'] for r in mine})}
        ids = sorted({r['id'] for r in mine})
        for k in KEYS:
            d = defaultdict(list)
            for r in mine:
                if k in r and k in base[key(r)]: d[r['id']].append(r[k] - base[key(r)][k])
            if not d: continue
            per = [np.mean(d[i]) for i in ids if i in d]
            line[k] = round(float(np.mean([r[k] for r in mine if k in r])), 3)
            line[f'd_{k}'] = round(float(np.mean(per)), 3)
            if c != 'baseline' and len(per) > 1:
                bs = [np.mean(rng.choice(per, len(per))) for _ in range(4000)]
                line[f'd_{k}_ci'] = [round(float(np.percentile(bs, 2.5)), 3), round(float(np.percentile(bs, 97.5)), 3)]
        if c != 'baseline':
            dd = [r['emotive'] - base[key(r)]['emotive'] for r in mine]
            line['paired_sd_emotive'] = round(float(np.std(dd, ddof=1)), 3)
        st = [r for r in mine if 'stt_ok' in r]
        line['stt_ok'] = f'{sum(r["stt_ok"] for r in st)}/{len(st)}'
        line['penalised_clips'] = sum(1 for r in mine if sum(r['penalty'].values()) > 0)
        line['gen_s_per_s_audio'] = round(float(np.median([r['gen_s'] / r['sec'] for r in mine if r.get('gen_s')])), 3)
        line['ttfa'] = round(float(np.median([r['ttfa'] for r in mine if r.get('ttfa')])), 3)
        if 'pitch_st' in mine[0]:  # round two: the hard limits a candidate must hold (README, round two)
            sd = ev.ANCHOR['_seed_sd']; b = [base[key(r)] for r in mine]
            line['pitch_st_worst'] = round(max(r['pitch_st'] for r in mine), 2)
            line['clips_ok'] = f'{sum(r["ok"] for r in mine)}/{len(mine)}'
            line['over'] = {k: sum(k in r['over'] for r in mine) for k in ('pitch', *ev.UPPER) if any(k in r['over'] for r in mine)}
            line['limits'] = {'pitch_mean_within_1st': abs(line['d_pitch_st']) <= 1, 'no_clip_3st_up': line['pitch_st_worst'] <= 3,
                              'no_breath_rise': line.get('d_breath_ci', [0])[0] <= 0, 'no_arousal_over': not line['over'].get('arousal'),
                              'text_no_worse': sum(r.get('stt_ok', True) for r in mine) >= sum(x.get('stt_ok', True) for x in b),
                              'similarity_same': abs(line['d_sim']) <= sd['sim'], 'duration_same': abs(line['d_sec']) <= sd['sec']}
            line['pass_limits'] = all(line['limits'].values())
            line['in_band'] = bool(ev.BAND[0] <= line['d_emotive'] <= ev.BAND[1])
        table.append(line)
    json.dump(table, open(HERE / 'results' / f'{name}.json', 'w'), indent=1)
    cols = ['cond', 'n', 'd_score', 'd_score_ci', 'd_emotive', 'd_emotive_ci', 'd_arousal', 'd_f0_range', 'd_energy_sd', 'd_valence', 'stt_ok', 'd_wer', 'd_sim', 'd_mos',
            'd_jitter', 'd_rate', 'd_sec', 'f0_median', 'd_f0_median', 'penalised_clips', 'gen_s_per_s_audio', 'ttfa',
            'd_pitch_st', 'd_pitch_st_ci', 'pitch_st_worst', 'd_breath', 'd_breath_ci', 'd_hnr', 'd_cpps', 'd_h1h2', 'd_tilt', 'clips_ok', 'over', 'pass_limits', 'in_band', 'limits']
    with open(HERE / 'results' / f'{name}.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f); w.writerow(cols)
        for l in table: w.writerow([l.get(c, '') for c in cols])
    for l in table:
        print(f'{l["cond"]:22} n{l["n"]:3} score {l.get("d_score", 0):+.2f} {str(l.get("d_score_ci", "")):18} emotive {l.get("d_emotive", 0):+.2f} {str(l.get("d_emotive_ci", "")):18} '
              f'aro {l.get("d_arousal", 0):+.3f} f0 {l.get("d_f0_range", 0):+.2f} en {l.get("d_energy_sd", 0):+.2f} | stt {l["stt_ok"]:6} wer {l.get("d_wer", 0):+.3f} '
              f'sim {l.get("d_sim", 0):+.3f} mos {l.get("d_mos", 0):+.2f} jit {l.get("d_jitter", 0):+.1f} sec {l.get("d_sec", 0):+.2f} pen {l["penalised_clips"]}'
              + (f' || pitch {l.get("d_pitch_st", 0):+.2f}st worst {l["pitch_st_worst"]:+.2f} breath {l.get("d_breath", 0):+.2f} {l.get("d_breath_ci", "")} ok {l["clips_ok"]} '
                 f'{"PASS" if l["pass_limits"] else "FAIL " + ",".join(k for k, v in l["limits"].items() if not v)} {"in band" if l["in_band"] else "out of band"}' if 'pitch_st_worst' in l else ''))


def accept(scores, listen):
    """Round two acceptance test: does the new evaluation agree with the listener on the clips he heard (steer: rejected, baseline: fine)?"""
    rows = json.load(open(scores, encoding='utf-8')); key = lambda r: (r['id'], r['seed'])
    base = {key(r): r for r in rows if r['cond'] == 'baseline'}
    heard = {x['file'] for x in json.load(open(listen, encoding='utf-8'))}
    out = {}
    for c in sorted({r['cond'] for r in rows}):
        for part, mine in (('heard_seed1', [r for r in rows if r['cond'] == c and r['seed'] == 1 and f'{r["group"]}_{r["id"]}_{c}.wav' in heard]), ('all', [r for r in rows if r['cond'] == c])):
            if not mine: continue
            for mode in ('single_clip', 'paired'):
                m = [ev.finish(dict(r), base=base[key(r)] if mode == 'paired' else None) for r in mine]
                out[f'{c}|{part}|{mode}'] = {'n': len(m), 'under_limits': sum(not r['over'] for r in m), 'ok_with_text_check': sum(r['ok'] for r in m),
                                             'broken': {k: sum(k in r['over'] for r in m) for k in ('pitch', *ev.UPPER) if any(k in r['over'] for r in m)}}
    json.dump(out, open(HERE / 'results' / 'acceptance.json', 'w'), indent=1)
    for k, v in out.items(): print(f'{k:36} {v["under_limits"]:2}/{v["n"]:2} under the limits, {v["ok_with_text_check"]:2} also pass the text check  {v["broken"]}')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    {'anchor': anchor, 'compare': compare, 'accept': accept}[sys.argv[1]](*sys.argv[2:])
