"""The sentences and the job lists. Sentences were fixed (ids below) before any clip was scored.

  plan.py sentences            -> sentences.json (dialect text from translation/data_gen, prepared for the voice like the demo does)
  plan.py jobs NAME OUT.jsonl  -> job lines for gen.py; NAME is one of JOBS below

dev: used to choose layer and strength.  test: only for the final comparison and the listening set.  rep: repeatability.
"""
import json, os, sys
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parents[1]
# group -> split -> (source id, dialect)
PICK = {
    'empathetic': {'dev': [('n0048', 'lu'), ('n1337', 'zh')], 'test': [('n0141', 'lu'), ('n1299', 'zh'), ('n0764', 'be'), ('n1015', 'vs')],
                   'test2': [('n0652', 'lu'), ('n1995', 'zh'), ('n1616', 'be'), ('s0517', 'vs')]},
    'good_news': {'dev': [('n0596', 'be'), ('s0226', 'lu')], 'test': [('n1839', 'lu'), ('n0586', 'zh'), ('n1926', 'be'), ('n0805', 'vs')],
                  'test2': [('n0152', 'lu'), ('n1597', 'zh'), ('n1933', 'be'), ('n0163', 'vs')]},
    'amounts': {'dev': [('a1413', 'zh'), ('a1487', 'be')], 'test': [('a1417', 'lu'), ('a1405', 'zh'), ('a1401', 'be'), ('a1484', 'vs')],
                'test2': [('a1485', 'lu'), ('a1539', 'zh'), ('a1619', 'be'), ('a1656', 'vs')]},
}
# round two. 'test' was looked at in round one, so 'test2' is the fresh test set; chosen by reading the German source text only, before any clip existed.
LISTEN2 = ('n0652_lu', 'n1995_zh', 's0517_vs', 'n0152_lu', 'n1933_be', 'n0163_vs', 'a1539_zh', 'a1619_be')  # the listening set, fixed before scoring
# contrast source for the conversational direction: Standard German service sentences outside dev/test/test2, spoken by the CustomVoice model
CONV_TEXT = ('Ich verstehe, dass Sie mit einer Rechnung Schwierigkeiten haben.', 'Es tut mir leid, dass es so lange gedauert hat.',
             'Wir können das gerne Schritt für Schritt anschauen.', 'Ich warte gerne, bis Sie die Rechnung zur Hand haben.',
             'Rufen Sie gerne wieder an, wenn Sie sich entschieden haben.', 'Ich erkläre es Ihnen gerne an einem einfachen Beispiel.',
             'Die Krankenversicherung übernimmt den verbleibenden Betrag von 500 Franken.', 'Für Kinder unter 18 Jahren liegt der Selbstbehalt bei 350 Franken pro Jahr.',
             'Melden Sie sich gerne wieder, wenn Sie weitere Fragen zur Abrechnung haben.', 'Das ist eine gute Frage, die ich Ihnen gerne erkläre.',
             'Ich verstehe, dass Sie lieber mit einem Menschen sprechen möchten.', 'Da habe ich Sie wohl falsch verstanden, tut mir leid.')
CONV_INSTRUCT = dict(conv='Speak in a relaxed, friendly, conversational tone, like a service agent talking to a customer on the phone.',
                     read='Read the text aloud in a flat, neutral, matter-of-fact voice.')
CONV_SPEAKERS = ('Vivian', 'Serena', 'Ryan', 'Aiden')
WARM = 'Sprich warm, lebhaft und einfühlsam, mit natürlicher Satzmelodie.'


def sentences():
    sys.path[:0] = [str(ROOT / 'demo-one' / 'backend'), str(ROOT / 'css-tts')]
    import dialect, dialect_text
    data = ROOT / 'translation' / 'data_gen'
    rows = lambda pat: (json.loads(l) for f in sorted(data.glob(pat)) for l in f.read_text(encoding='utf-8').splitlines())
    de = {r['id']: r['de'] for r in rows('sources*.jsonl')}
    out = []
    for group, splits in PICK.items():
        for split, picks in splits.items():
            for sid, d in picks:
                gsw = next(r['gsw'] for r in rows(f'out/{d}*.jsonl') if r['id'] == sid)
                spoken = dialect_text.prepare(dialect.for_voice(dialect.spell_numbers(gsw, d)), True, dialect.voice_numbers(d))  # demo-one, then css-tts /speak
                out.append(dict(id=f'{sid}_{d}', group=group, split=split, dialect=d, de=de[sid], gsw=gsw, spoken=spoken))
    json.dump(out, open(HERE / 'sentences.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    for r in out: print(r['split'], r['group'], r['dialect'], '|', r['spoken'])


def jobs(name):
    S = json.load(open(HERE / 'sentences.json', encoding='utf-8'))
    pick = lambda split: [s for s in S if s['split'] == split]
    job = lambda s, seed, cond, **kw: dict({k: s[k] for k in ('id', 'de', 'spoken', 'dialect', 'group')}, seed=seed, cond=cond, **kw)
    excl = lambda s: dict(s, spoken=s['spoken'].rstrip('.') + '!') if s['spoken'].endswith('.') else s
    if name == 'conv_src':  # same speaker, sentence and seed under both instructions
        return [dict(key=f'{sp}_{i:02d}_{k}', speaker=sp, text=t, instruct=ins, seed=i + 1) for sp in CONV_SPEAKERS for i, t in enumerate(CONV_TEXT) for k, ins in CONV_INSTRUCT.items()]
    if name == 'rep':      # 6 dev sentences x 8 seeds, baseline: the spread over seeds, and the anchor of the score
        return [job(s, seed, 'baseline') for s in pick('dev') for seed in range(1, 9)]
    if name == 'pilot':    # one dev sentence, wide strengths: where does it break?
        s = pick('dev')[0]
        return [job(s, 1, f'L{l}_a{a}', layer=l, alpha=a) for l in (6, 10, 14, 18, 22) for a in (1, 2, 4, 8, 16)]
    if name.startswith('grid'):  # dev sentences x seeds 1-2; grid:6,14:2,4 = layers and strengths, each with its random twin
        _, layers, alphas = name.split(':')
        out = []
        for l in map(int, layers.split(',')):
            for a in map(float, alphas.split(',')):
                for vec in ('emodb', 'random'):
                    out += [job(s, seed, f'{vec}_L{l}_a{a:g}', layer=l, alpha=a, vec=vec) for s in pick('dev') for seed in (1, 2)]
        return out
    if name == 'trivial_dev':
        return [job(s2, seed, cond, **kw) for s in pick('dev') for seed in (1, 2, 3)
                for cond, s2, kw in (('exclaim', excl(s), {}), ('temp1.1', s, dict(temperature=1.1)), ('temp0.7', s, dict(temperature=0.7)), ('instruct', s, dict(instruct=WARM)))]
    if name.startswith('test:'):  # test:14:4[:vecname] = the chosen layer and strength; everything on the 12 test sentences, seeds 1-3
        parts = name.split(':'); l, a = int(parts[1]), float(parts[2]); vec = parts[3] if len(parts) > 3 else 'emodb'
        out = []
        for s in pick('test'):
            for seed in (1, 2, 3):
                out += [job(s, seed, 'baseline'), job(s, seed, 'steer', layer=l, alpha=a, vec=vec), job(s, seed, 'random', layer=l, alpha=a, vec='random'),
                        job(excl(s), seed, 'exclaim'), job(s, seed, 'temp1.1', temperature=1.1), job(s, seed, 'instruct', instruct=WARM),
                        job(s, seed, 'emo_ref', ref=os.path.join(os.environ['EMOTIVE_HOME'], 'emo_ref'))]  # the liveliest baseline take as reference
        return out
    # ---- round two. alpha is a fraction of the layer's residual norm (directions.py); vectors are files in $EMOTIVE_HOME/vec
    word = lambda s: dict(s, spoken='Also, ' + s['spoken'][0].lower() + s['spoken'][1:])  # trivial competitor: a conversational opening word
    rnd = lambda s, seed, a: job(s, seed, f'random_a{a:g}', steer=[[14, a, 'random']], norm_of='happy_x')
    if name.startswith('dev2:'):  # dev2:conv,own_x:0.1,0.2 = directions and strengths at layer 14, plus baseline, random twin and the wording competitor
        _, vecs, alphas = name.split(':'); alphas = [float(a) for a in alphas.split(',')]
        return [j for s in pick('dev') for seed in (1, 2) for j in
                [job(s, seed, 'baseline'), job(word(s), seed, 'wording')] + [rnd(s, seed, a) for a in alphas]
                + [job(s, seed, f'{v}_a{a:g}', steer=[[14, a, v]]) for v in vecs.split(',') for a in alphas]]
    if name.startswith('dev2b:'):  # dev2b:conv:0.2 = gentler ways to apply one direction: generated frames only, five layers with a fifth each, and both
        _, v, a = name.split(':'); a = float(a); five = [[l, a / 5, v] for l in (12, 13, 14, 15, 16)]
        return [j for s in pick('dev') for seed in (1, 2) for j in
                (job(s, seed, f'{v}_a{a:g}_gen', steer=[[14, a, v]], gen_only=True), job(s, seed, f'{v}_a{a:g}_5L', steer=five),
                 job(s, seed, f'{v}_a{a:g}_5L_gen', steer=five, gen_only=True))]
    if name.startswith('test2:'):  # test2:mild=conv@0.1,strong=own_x@0.2g:0.2 = named candidates (g = generated frames only, m = five layers), random strength
        _, cands, ra = name.split(':'); out = []
        for s in pick('test2'):
            for seed in (1, 2, 3):
                out += [job(s, seed, 'baseline'), rnd(s, seed, float(ra)), job(word(s), seed, 'wording'),
                        job(s, seed, 'ref_lively', ref=os.path.join(os.environ['EMOTIVE_HOME'], 'emo_ref'))]
                for c in cands.split(','):
                    cond, spec = c.split('='); v, a = spec.split('@'); flags = a.lstrip('0123456789.'); a = float(a[:len(a) - len(flags)])
                    out.append(job(s, seed, cond, steer=[[l, a / 5, v] for l in (12, 13, 14, 15, 16)] if 'm' in flags else [[14, a, v]], gen_only='g' in flags))
        return out
    raise SystemExit(f'unknown job list {name}')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    if sys.argv[1] == 'sentences': sentences()
    else:
        with open(sys.argv[3], 'w', encoding='utf-8') as f:
            for j in jobs(sys.argv[2]): f.write(json.dumps(j, ensure_ascii=False) + '\n')
