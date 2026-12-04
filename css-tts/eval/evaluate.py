"""Machine listening test for the read-aloud service: two Whisper models are the judges, a native speaker is still needed.

Every fixed sentence (the calculation with several value sets) is spoken by a running server with a few seeds, then
transcribed by 'swiss' (gcoli/whisper-large-v3-swiss-german-mit, writes Standard German) and 'large' (faster-whisper large-v3).
Something counts as right only if BOTH judges got it. Checked per clip, against the Standard German "display" text:
  amounts   every number written in digits in the display text is heard as that number
  keywords  insurance words (Franchise, Selbstbehalt, Prämie, ...) heard as often as the display text has them
  negation  kein/keine/nicht heard at least as often as in the display text
  differ    share of words that differ from the display text (WER; part of it is normal rewording)
  flags     'long'/'short': audio much longer/shorter per character than the run's median (repeat or cut off);
            'repeat': a 4-word sequence heard more often than the display text has it

Needs faster-whisper, jiwer, numpy, scipy (a test-only environment, not css-tts/.venv) and both models in the HF cache.
Start the server without its answer cache so timings are real:
  set CSS_TTS_CACHE=0& set HF_HUB_OFFLINE=1& .venv\\Scripts\\python server.py
  <test env>\\python eval\\evaluate.py [--voice name] [--seeds 1 2 3] [--clips DIR] [--json FILE]
"""
import argparse, glob, json, os, re, site, statistics, sys, time, urllib.request
from collections import Counter
from urllib.parse import unquote

for sp in site.getsitepackages():  # Windows: the CUDA DLLs of the nvidia-* wheels must be on PATH for ctranslate2
    for d in glob.glob(sp + '/nvidia/*/bin'): os.environ['PATH'] = d + os.pathsep + os.environ['PATH']; os.add_dll_directory(d)
os.environ.setdefault('HF_HUB_OFFLINE', '1')
import jiwer, numpy as np, scipy.io.wavfile, scipy.signal

sys.stdout.reconfigure(encoding='utf-8')
JUDGES = {'swiss': ('gcoli/whisper-large-v3-swiss-german-mit', 'ct2'), 'large': ('Systran/faster-whisper-large-v3', '')}

# bill, deductible -> calculation values; covers every adult deductible and results 370, 570, 630, 700, 1200
CALC = [(1000, 300), (1200, 500), (3000, 1000), (2000, 1500), (2500, 2000), (9000, 2500), (700, 1000)]
YEARS = {'year': 2026, 'next_year': 2027}
USED_UP = [300, 1500, 2500]  # franchise_used_up deductible, one per seed


def calc_values(bill, deductible):
    part = min(bill, deductible); copay = min(round(0.1 * max(0, bill - deductible)), 700)
    return dict(bill=bill, deductible=deductible, deductible_part=part, copay=copay, you_pay=part + copay, insurer_pays=bill - part - copay)


assert calc_values(1000, 300) == dict(bill=1000, deductible=300, deductible_part=300, copay=70, you_pay=370, insurer_pays=630)

# ---- text normalisation: lower case, numbers as digits, so display and transcript compare word by word ----
_ONES = 'null eins zwei drei vier fünf sechs sieben acht neun zehn elf zwölf dreizehn vierzehn fünfzehn sechzehn siebzehn achtzehn neunzehn'.split()
_TENS = 'zwanzig dreissig vierzig fünfzig sechzig siebzig achtzig neunzig'.split()
# 'seben': the swiss judge writes Zurich 'sibe' that way ('zweitausendsebenundzwanzig')
_SMALL = {w: i for i, w in enumerate(_ONES)} | {'ein': 1, 'zwo': 2, 'seben': 7} | {w: 20 + 10 * i for i, w in enumerate(_TENS)}


def _below100(s):
    if s in _SMALL: return _SMALL[s]
    a, und, b = s.partition('und')
    if und and a in _SMALL and _SMALL[a] < 10 and b in _TENS: return _SMALL[a] + _SMALL[b]


def _below1000(s):
    if 'hundert' not in s: return _below100(s)
    a, _, b = s.partition('hundert')
    h = 1 if a in ('', 'ein') else _below100(a)
    r = _below100(b.removeprefix('und')) if b else 0
    if h is not None and r is not None: return 100 * h + r


def number_value(w):
    """German number word (also ordinal) -> int, else None. 'ein' alone is an article, not a number."""
    if w == 'ein': return None
    if 'tausend' in w:
        a, _, b = w.partition('tausend')
        t = 1 if a in ('', 'ein') else _below1000(a)
        r = _below1000(b.removeprefix('und')) if b else 0
        if t is not None and r is not None: return 1000 * t + r
        return None
    v = _below1000(w)
    if v is not None: return v
    for suf in ('sten', 'ste', 'ster', 'stes', 'ten', 'te', 'ter', 'tes'):
        if w.endswith(suf) and len(w) > len(suf) + 2:
            base = w[:-len(suf)]
            v = {'ers': 1, 'erst': 1, 'drit': 3, 'dritt': 3, 'sieb': 7, 'siebt': 7, 'ach': 8}.get(base)
            v = v if v is not None else number_value(base)
            if v is not None: return v


def norm(text, merge=True):
    s = text.lower().replace('ß', 'ss')
    s = re.sub(r"(?<=\d)[’'.](?=\d{3}(?!\d))", '', s)        # 1'000, 1.000 -> 1000
    s = re.sub(r'(?<=\d)\.[-–]+', '', s)                       # 370.-
    s = s.replace('%', ' prozent ')
    s = re.sub(r'\bc\W{0,2}s\W{0,2}s\b', 'css', s)
    s = re.sub(r'selbst\W{1,2}behalt', 'selbstbehalt', s)     # Selbst-Behalt; other hyphens split words (Null-Franken-Selbstbehalt)
    out, p = [], ''
    for w in re.sub(r'[^\w\s]', ' , ', s).split():
        if w == ',': p = ''; continue  # punctuation: never join numbers across it
        w = {'chf': 'franken', 'fr': 'franken'}.get(w, w)
        v = None if w.isdigit() else number_value(w)
        w = str(v) if v is not None else w
        if merge and w.isdigit() and p.isdigit() and int(p) >= 100 and int(w) < 10 ** (len(p) - len(p.rstrip('0'))):
            out[-1] = str(int(p) + int(w))  # 'dreihundert siebzig', 'dreitausend einhundertfünfzig' -> one number
        else:
            out.append(w)
        p = out[-1]
    return out


for raw, want in {"CHF 1'000.-, 10%": 'franken 1000 10 prozent', 'zweitausendfünfhundert': '2500', 'fünfzehnhundert': '1500',
                  'dreihundertsiebzig': '370', 'einunddreissigsten Dezember': '31 dezember', 'am dreissigsten': 'am 30',
                  'eine Franchise, ein Beispiel': 'eine franchise ein beispiel', 'hundertvierundvierzig': '144',
                  'zweitausendsechsundzwanzig': '2026', 'Selbst-Behalt': 'selbstbehalt', 'Null-Franken-Selbstbehalt': '0 franken selbstbehalt',
                  'ersten Januar': '1 januar',
                  'Seite Rente achtzig': 'seite rente 80', '1.500 und 2.000': '1500 und 2000', 'C. S. S.': 'css',
                  'dreihundert siebzig, 300 500 1000': '370 300 500 1000', 'dreitausend einhundertfünfzig': '3150'}.items():
    assert ' '.join(norm(raw)) == want, (raw, norm(raw))

KEYWORDS = {'Franchise': r'franchise', 'Selbstbehalt': r'selbstbehalt', 'Prämie': r'prämie', 'Krankenkasse': r'krankenkasse',
            'Grundversicherung': r'grundversicherung', 'CSS': r'\bd?css\b', 'Rechnung': r'(?<!ab)rechnung', 'Abrechnung': r'abrechnung',
            'Behandlung': r'behand', 'Notfall': r'notfall', 'Versicherungsmodell': r'versicherungsmodell', 'Medikament': r'medikament',
            'Versichertennummer': r'versicherten ?nummer', 'priminfo': r'priminfo', 'myCSS': r'my ?css', 'KVG': r'\bkvg\b', 'Police': r'police'}
NEG = r'\b(?:kein\w*|nicht|nichts)\b'


def score(display, heard):
    d, h = norm(display), norm(heard)
    dj, hj = ' '.join(d), ' '.join(h)
    want = Counter(norm(' '.join(re.findall(r"\d+(?:['’.]\d{3})*", display)), merge=False))
    got = Counter(w for w in h if w.isdigit())
    kw = {k: (min(len(re.findall(p, hj)), n), n) for k, p in KEYWORDS.items() if (n := len(re.findall(p, dj)))}
    grams = lambda t: Counter(tuple(t[i:i + 4]) for i in range(len(t) - 3))
    gd, gh = grams(d), grams(h)
    return {'amounts': all(got[n] >= c for n, c in want.items()), 'missing': sorted((want - got).elements()), 'n_amt': want.total(),
            'kw': kw, 'kw_ok': all(a == b for a, b in kw.values()),
            'neg': len(re.findall(NEG, dj)), 'neg_ok': len(re.findall(NEG, hj)) >= len(re.findall(NEG, dj)),
            'wer': jiwer.wer(dj, hj) if hj else 1.0, 'repeat': any(c >= 2 and c > gd[g] for g, c in gh.items())}


# ---- server and judges ----
def speak(server, body):
    """-> (float32 audio at 16 kHz, seconds, spoken text, display text, seconds to first audio, total seconds)"""
    req = urllib.request.Request(server + '/speak', json.dumps(body).encode(), {'Content-Type': 'application/json'})
    t = time.perf_counter(); first = None; buf = b''
    with urllib.request.urlopen(req, timeout=300) as r:
        spoken, display = unquote(r.headers.get('X-Spoken-Text', '')), unquote(r.headers.get('X-Display-Text', ''))
        sr = int.from_bytes(r.read(44)[24:28], 'little')
        while b := r.read1(1 << 16):
            if first is None: first = time.perf_counter() - t
            buf += b
    total = time.perf_counter() - t
    x = np.frombuffer(buf[:len(buf) // 2 * 2], '<i2').astype(np.float32) / 32767
    return scipy.signal.resample_poly(x, 16000, sr).astype(np.float32), len(x) / sr, spoken, display, first or total, total


class Judges:
    def __init__(self):
        from faster_whisper import WhisperModel
        from huggingface_hub import snapshot_download
        self.m = {}
        for name, (repo, sub) in JUDGES.items():
            p = snapshot_download(repo, allow_patterns=[sub + '/*'] if sub else ['*.json', '*.bin', '*.txt'])
            self.m[name] = WhisperModel(os.path.join(p, sub), device='cuda', compute_type='int8_float16')

    def hear(self, x):
        return {n: ' '.join(s.text.strip() for s in m.transcribe(x, language='de', beam_size=5, condition_on_previous_text=False)[0])
                for n, m in self.m.items()}


def baseline_cases(server, voice, seeds):
    keys = json.load(urllib.request.urlopen(server + '/sentences'))
    cases = []
    for key, s in keys.items():
        for i, seed in enumerate(seeds):
            if key == 'calculation':
                for bill, ded in CALC:
                    cases.append((f'calculation {bill}/{ded}', {'sentence': key, 'values': calc_values(bill, ded), 'seed': seed}))
                continue
            vals = {k: YEARS[k] if k in YEARS else USED_UP[i % len(USED_UP)] for k in s['placeholders']}
            label = key + (f' {vals["deductible"]}' if 'deductible' in vals else '')
            cases.append((label, {'sentence': key, 'values': vals, 'seed': seed}))
    for _, b in cases: b['voice'] = voice
    return cases


def run(cases, server, judges, clips=None, log=print):
    """cases: (label, /speak body[, display text]) -> one record per clip. Prints one line per clip."""
    recs = []
    for case in cases:
        label, body = case[0], case[1]
        x, sec, spoken, display, ttfa, total = speak(server, body)
        display = case[2] if len(case) > 2 else display
        heard = judges.hear(x)
        r = {'label': label, 'seed': body.get('seed'), 'spoken': spoken, 'display': display, 'sec': sec, 'ttfa': ttfa, 'total': total,
             'heard': heard, 'score': {n: score(display, t) for n, t in heard.items()}}
        r['cached'] = total < 0.05
        if clips:
            os.makedirs(clips, exist_ok=True)
            r['wav'] = os.path.join(clips, f'{len(recs):03d}_{re.sub(r"[^\w]+", "_", label)}_s{body.get("seed")}.wav')
            scipy.io.wavfile.write(r['wav'], 16000, (x * 32767).astype(np.int16))
        recs.append(r)
        sc = r['score']
        log(f'{label:34} s{body.get("seed")} {sec:5.1f}s ttfa {ttfa:4.2f} total {total:5.2f} | '
            + ' | '.join(f'{n}: amt {"ok" if s["amounts"] else "MISS " + ",".join(s["missing"])} kw {"ok" if s["kw_ok"] else "MISS"} '
                         f'neg {"ok" if s["neg_ok"] else "LOST"} differ {s["wer"]:.0%}' for n, s in sc.items()), flush=True)
        for n, t in heard.items(): log(f'    {n:5}: {t}')
    return flag(recs)


def flag(recs):
    # seconds of speech per character, without the 0.3 s pauses between sentences and ~0.5 s of silence at the ends
    per_char = lambda r: max(0.0, r['sec'] - 0.3 * (len(re.findall(r'[.!?](?:\s|$)', r['spoken'])) - 1) - 0.5) / max(1, len(r['spoken']))
    rate = statistics.median(per_char(r) for r in recs) if recs else 0
    for r in recs:
        q = per_char(r) / rate if rate and len(r['spoken']) >= 60 else 1  # very short texts vary too much to judge
        r['flags'] = (['long'] if q > 1.35 else []) + (['short'] if q < 0.7 else []) + (['repeat'] if all(s['repeat'] for s in r['score'].values()) else [])
    return recs


def both(r, k):
    return all(s[k] for s in r['score'].values())


def report(recs, log=print):
    """Table per case label, then totals, key words, disagreements."""
    pct = lambda a, b: f'{a}/{b}' if b else '-'
    groups = {}
    for r in recs: groups.setdefault(r['label'].split(' ')[0] if r['label'].startswith('calculation') else r['label'], []).append(r)
    log(f'\n{"sentence":30} {"clips":>5} {"amounts":>8} {"keywords":>8} {"negation":>8} {"differ swiss/large":>18} {"flags":>6} '
        f'{"ttfa":>5} {"total":>5} {"audio":>5}')
    for g, rs in groups.items():
        has_amt = [r for r in rs if re.search(r'\d', r['display'])]
        has_neg = [r for r in rs if r['score']['swiss']['neg']]
        log(f'{g:30} {len(rs):5} {pct(sum(both(r, "amounts") for r in has_amt), len(has_amt)):>8} '
            f'{pct(sum(both(r, "kw_ok") for r in rs if r["score"]["swiss"]["kw"]), sum(1 for r in rs if r["score"]["swiss"]["kw"])):>8} '
            f'{pct(sum(both(r, "neg_ok") for r in has_neg), len(has_neg)):>8} '
            f'{statistics.mean(r["score"]["swiss"]["wer"] for r in rs):8.0%} /{statistics.mean(r["score"]["large"]["wer"] for r in rs):4.0%}     '
            f'{sum(bool(r["flags"]) for r in rs):6} {statistics.median(r["ttfa"] for r in rs):5.2f} {statistics.median(r["total"] for r in rs):5.2f} '
            f'{statistics.median(r["sec"] for r in rs):5.1f}')
    has_amt = [r for r in recs if re.search(r'\d', r['display'])]
    has_kw = [r for r in recs if r['score']['swiss']['kw']]
    has_neg = [r for r in recs if r['score']['swiss']['neg']]
    log(f'\nTOTAL {len(recs)} clips. Right for both judges: amounts {pct(sum(both(r, "amounts") for r in has_amt), len(has_amt))} clips, '
        f'(single amounts {sum(r["score"]["swiss"]["n_amt"] - (Counter(r["score"]["swiss"]["missing"]) | Counter(r["score"]["large"]["missing"])).total() for r in has_amt)}'
        f'/{sum(r["score"]["swiss"]["n_amt"] for r in has_amt)}), key words {pct(sum(both(r, "kw_ok") for r in has_kw), len(has_kw))}, negation {pct(sum(both(r, "neg_ok") for r in has_neg), len(has_neg))}. '
        f'Words that differ: swiss {statistics.mean(r["score"]["swiss"]["wer"] for r in recs):.1%}, large {statistics.mean(r["score"]["large"]["wer"] for r in recs):.1%}. '
        f'Flagged long/short/repeat: {sum(bool(r["flags"]) for r in recs)}.')
    ttfa = sorted(r['ttfa'] for r in recs); tot = [r['total'] / r['sec'] for r in recs if r['sec']]
    log(f'Speed: first audio median {statistics.median(ttfa):.2f} s, 90th pct {ttfa[int(0.9 * (len(ttfa) - 1))]:.2f} s, max {ttfa[-1]:.2f} s; '
        f'generation {statistics.median(tot):.2f} s per s of audio (median). Cached answers: {sum(r["cached"] for r in recs)}.')
    log('\nKey words, occurrences heard by: both / swiss only / large only / neither')
    kws = {}
    for r in recs:
        s, l = r['score']['swiss']['kw'], r['score']['large']['kw']
        for k in s:
            for i in range(s[k][1]):
                a, b = i < s[k][0], i < l[k][0]
                kws.setdefault(k, Counter())[(a, b)] += 1
    for k, c in kws.items():
        log(f'  {k:20} {c[(True, True)]:4} / {c[(True, False)]:3} / {c[(False, True)]:3} / {c[(False, False)]:3}   of {sum(c.values())}')
    log('\nJudges disagree (one right, the other wrong):')
    for r in recs:
        for k, name in (('amounts', 'amounts'), ('kw_ok', 'key words'), ('neg_ok', 'negation')):
            a, b = r['score']['swiss'][k], r['score']['large'][k]
            if a != b: log(f'  {r["label"]} s{r["seed"]}: {name} only {"swiss" if a else "large"} right')
    log('\nFlagged clips:')
    for r in recs:
        if r['flags']: log(f'  {r["label"]} s{r["seed"]}: {",".join(r["flags"])} ({r["sec"]:.1f} s for {len(r["spoken"])} characters)')


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--server', default='http://127.0.0.1:8020')
    ap.add_argument('--voice', help='voice to test (default: the server default)')
    ap.add_argument('--seeds', type=int, nargs='+', default=[1, 2, 3])
    ap.add_argument('--clips', help='folder to save every clip (16 kHz wav)')
    ap.add_argument('--json', help='file to save all records')
    ap.add_argument('--rescore', help='score the transcripts in this --json file again (after changing the checks); no server needed')
    a = ap.parse_args()
    if a.rescore:
        recs = json.load(open(a.rescore, encoding='utf-8'))
        for r in recs: r['score'] = {n: score(r['display'], t) for n, t in r['heard'].items()}
        return report(flag(recs))
    health = json.load(urllib.request.urlopen(a.server + '/health'))
    if health['status'] != 'ready': sys.exit(f'server not ready: {health}')
    voice = a.voice or health['default_voice']
    print(f'voice {voice}, model {health["model"]}, seeds {a.seeds}')
    judges = Judges()
    recs = run(baseline_cases(a.server, voice, a.seeds), a.server, judges, a.clips)
    report(recs)
    if a.json: json.dump(recs, open(a.json, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
