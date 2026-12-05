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

--lang fr: the French sentences in FRENCH below, sent as "text" with lang fr (so through french_text.prepare), judged by
'large' and 'turbo' (faster-whisper large-v3 and large-v3-turbo, language fr); the Swiss German judge cannot hear French.
Amounts, phone numbers, key words and negation are checked the same way, with French number words (see score_fr).

Needs faster-whisper, jiwer, numpy, scipy (a test-only environment, not css-tts/.venv) and the judges' models in the HF cache.
Start the server without its answer cache so timings are real:
  set CSS_TTS_CACHE=0& set HF_HUB_OFFLINE=1& .venv\\Scripts\\python server.py
  <test env>\\python eval\\evaluate.py [--voice name] [--seeds 1 2 3] [--clips DIR] [--json FILE]
  <test env>\\python eval\\evaluate.py --lang fr --voice css-lu > eval\\results_fr_new.txt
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

# ---- French (--lang fr): free text through /speak, French judges, French number words (standard and Swiss) ----
JUDGES_FR = {'large': ('Systran/faster-whisper-large-v3', ''), 'turbo': ('mobiuslabsgmbh/faster-whisper-large-v3-turbo', '')}
FRENCH = {  # customer service sentences; the display text is the sentence itself, french_text.prepare() writes what is spoken
    'franchise_list': 'En Suisse, les adultes choisissent une franchise de 300, 500, 1000, 1500, 2000 ou 2500 francs.',
    'calc_370': "Pour une facture de 1000 francs et une franchise de 300 francs, vous payez 370 francs et l'assurance prend en charge 630 francs.",
    'calc_3150': 'Sur une facture de 9000 francs, vous payez 2500 francs de franchise et 650 francs de quote-part, soit 3150 francs.',
    'copay_max': 'La quote-part est de 10 % des frais, mais au plus 700 francs par an.',
    'copay_children': 'Pour les enfants, la quote-part est de 10 %, au maximum 350 francs par an.',
    'children_franchise': "Pour les enfants, la franchise est de 0 franc et peut aller jusqu'à 600 francs.",
    'seventies': 'Votre prime mensuelle est de CHF 371.75.',
    'eighties': "Le décompte indique un montant de CHF 1'280.80.",
    'nineties': "Il reste 95 francs à payer sur la facture de 1'190 francs.",
    'seventy_one': 'Vous avez 71 ans et votre prime augmente de 81 francs.',
    'premium_year': "Pour 2027, votre prime de l'assurance de base passe de 389 à 412 francs par mois.",
    'reduction': 'Avec la réduction de prime, vous recevez 97 francs par mois, soit 1164 francs par an.',
    'hospital': "Les frais de l'hôpital s'élèvent à CHF 12'450.-.",
    'cents': 'Il manque 18 francs 05 sur votre paiement.',
    'refund': "Nous vous remboursons 1'234.50 francs d'ici le 15.01.2027.",
    'used_up': 'Vous avez déjà atteint votre franchise de 1500 francs, il ne reste que la quote-part.',
    'rebate': 'Le rabais est de 12,5 % pour le modèle médecin de famille.',
    'date_numeric': "Vous pouvez changer de franchise jusqu'au 31.12.2026.",
    'date_words': 'La nouvelle prime est valable dès le 1er janvier 2027.',
    'deadline': 'La résiliation doit nous parvenir au plus tard le 30 novembre.',
    'maternity': 'Les prestations de maternité sont remboursées dès la 13e semaine de grossesse.',
    'opening_hours': 'Notre service client est joignable de 8h à 17h30.',
    'phone_service': 'Pour toute question, appelez-nous au 0844 277 277.',
    'phone_doctor': 'En dehors des heures d\'ouverture, le conseil médical répond au 058 277 11 11.',
    'emergency': "En cas d'urgence, appelez tout de suite le 144.",
    'not_covered': "L'assurance de base ne rembourse pas les lunettes des adultes, et aucun médicament hors liste n'est pris en charge.",
}
_FR_SMALL = {w: i for i, w in enumerate('zéro un deux trois quatre cinq six sept huit neuf dix onze douze treize quatorze quinze seize'.split())}
_FR_TENS = {'vingt': 20, 'trente': 30, 'quarante': 40, 'cinquante': 50, 'soixante': 60, 'septante': 70, 'huitante': 80, 'octante': 80, 'nonante': 90}
_FR_MONTHS = 'janvier février mars avril mai juin juillet août septembre octobre novembre décembre'.split()
PHONE_FR = r"(?<![\w.,'])(?:\+|0)\d[\d ]{7,}\d\b"  # as french_text.py finds them; 144 is an amount ("cent quarante-quatre")


def _fr_word(w):
    """French number word, also ordinal -> (value, kind) or None. Kinds say what may follow."""
    w = {'cents': 'cent', 'vingts': 'vingt', 'zero': 'zéro', 'première': 'un', 'premier': 'un'}.get(w, w)
    if w.endswith('ième'):  # quatr-ième, cinqu-ième, neuv-ième, vingt et un-ième
        b = w[:-4]
        return next((v for c in (b, b + 'e', b[:-1], b[:-1] + 'f') if c and (v := _fr_word(c))), None)
    if w in _FR_SMALL: return _FR_SMALL[w], 'zero' if w == 'zéro' else 'unit' if _FR_SMALL[w] < 10 else 'teen'
    if w in _FR_TENS: return _FR_TENS[w], 'tens'
    if w in ('cent', 'mille'): return {'cent': 100, 'mille': 1000}[w], w


def _fr_numbers(ws):
    """Each run of number words -> one digit token: 'mille deux cent quatre vingt' -> '1280'. A word that cannot continue the
    number ('deux trois', 'huit quatre' in a phone number) starts a new one. 'un' is always 1 (articles too: harmless for the checks).
    shortcut: no millions, no 'dix-sept cents'; a list said without commas ('trois cents cinq cents') is misread. Add when a sentence needs it."""
    out, i = [], 0
    while i < len(ws):
        total = cur = 0; last = None; j = i
        while j < len(ws):
            w = ws[j]
            if w == 'et' and last == 'tens' and j + 1 < len(ws) and ws[j + 1] in ('un', 'une', 'onze', 'unième'): j += 1; continue
            v = _fr_word('un' if w == 'une' and j > i and ws[j - 1] == 'et' else w)
            if v is None: break
            n, kind = v; r = cur % 100
            ok = {'zero': last is None,
                  'unit': last in (None, 'cent', 'mille') or (last == 'tens' and r % 10 == 0) or (last == 'teen' and r in (10, 70, 90)),
                  'teen': last in (None, 'cent', 'mille') or (last == 'tens' and r in (60, 80)),
                  'tens': last in (None, 'cent', 'mille') or (n == 20 and last == 'unit' and r == 4),  # quatre-vingt
                  'cent': last in (None, 'mille') or (last == 'unit' and 1 < cur < 10),
                  'mille': total == 0 and last in (None, 'unit', 'teen', 'tens', 'cent')}[kind]
            if not ok: break
            if kind == 'cent': cur = (cur or 1) * 100
            elif kind == 'mille': total, cur = (cur or 1) * 1000, 0
            else: cur += 76 if kind == 'tens' and last == 'unit' else n
            last = kind; j += 1
        out.append(str(total + cur) if j > i else ws[i]); i = max(j, i + 1)
    return out


def norm_fr(text, words=True):
    """Like norm(), for French. words=False: only numbers written in digits become numbers (the amounts of a display text).
    Decimals become two numbers (12.50 -> 12 50, as 'douze francs cinquante'); dates d.m.yyyy -> 'd month yyyy'; 8h30 -> '8 heures 30'."""
    s = re.sub(r'[\xa0  ]', ' ', text.lower()).replace('’', "'")
    s = re.sub(r"(?<=\d)['.](?=\d{3}(?!\d))", '', s)                                       # 1'200, 1.200 -> 1200
    # 1 200 (French thousands): shortcut: a list written without commas ('300 500') is read as one number, Whisper puts the commas
    s = re.sub(r'(?<!\d)(?<!\d )([1-9]\d{0,2})((?: \d{3})+)(?!\d)', lambda m: m[0].replace(' ', ''), s)
    s = re.sub(r'(?<=\d)\.[-–]+', '', s)                                                    # 370.-
    s = re.sub(r'\b(\d{1,2})[./](\d{1,2})[./](\d{4})\b', lambda m: f'{m[1]} {_FR_MONTHS[int(m[2]) - 1]} {m[3]}' if 1 <= int(m[2]) <= 12 else m[0], s)
    s = re.sub(r'\b(\d{1,3})(?:er|re|ère|ème|e)\b', r'\1', s)                              # 1er, 13e
    s = re.sub(r'\b(\d{1,2}) ?[h:] ?(\d\d)\b', lambda m: f'{m[1]} heures' + (f' {m[2]}' if m[2] != '00' else ''), s)
    s = re.sub(r'\b(\d{1,2}) ?h\b', r'\1 heures', s)
    s = re.sub(r'(?<=\d)[.,](?=\d)', ' ', s)                                                # 12.50, 12,5
    s = re.sub(r'%|\bpour ?cent\b', ' pourcent ', s)                                        # not the number 100
    s = re.sub(r'\bc\W{0,2}s\W{0,2}s\b', 'css', s)
    out = []
    for part in re.sub(r'[^\w\s-]', ' , ', s).replace('-', ' ').split(','):                # punctuation: never join numbers across it
        ws = [{'chf': 'francs', 'fr': 'francs', 'franc': 'francs'}.get(w, w) for w in part.split()]
        out += _fr_numbers(ws) if words else ws
    return out


for raw, want in {"CHF 1'200.-, 10 %": 'francs 1200 10 pourcent', 'mille deux cents francs': '1200 francs', '1 200 francs': '1200 francs',
                  'trois cent septante': '370', 'trois cent soixante-dix': '370', 'quatre-vingts, huitante, octante': '80 80 80',
                  'quatre-vingt-dix-sept, nonante-sept': '97 97', 'soixante et onze, septante et un, vingt et une semaines': '71 71 21 semaines',
                  'mille deux cent quatre-vingts francs et quatre-vingts centimes': '1280 francs et 80 centimes',
                  'deux mille vingt-six, 2026': '2026 2026', 'le premier janvier, le 1er janvier': 'le 1 janvier le 1 janvier',
                  'trente et un décembre, 31.12.2026': '31 décembre 31 décembre 2026', 'la treizième semaine, la 13e': 'la 13 semaine la 13',
                  'CHF 1’234.50, 12,5 %': 'francs 1234 50 12 5 pourcent', '370.- fr.': '370 francs', 'de 8h à 17h30, 17:30, 8 h 00': 'de 8 heures à 17 heures 30 17 heures 30 8 heures',
                  'zéro huit quatre quatre, deux sept sept': '0 8 4 4 2 7 7', '0844 277 277': '0844 277 277', 'cent quarante-quatre': '144',
                  'douze mille quatre cent cinquante': '12450', "l'assurance C. S. S.": 'l assurance css', 'dix-huit, dix-sept': '18 17'}.items():
    assert ' '.join(norm_fr(raw)) == want, (raw, norm_fr(raw))
assert norm_fr('deux mille francs, 1 200', words=False) == ['deux', 'mille', 'francs', '1200']

KEYWORDS_FR = {'franchise': r'franchise', 'quote-part': r'quote ?part', 'prime': r'\bprimes?\b', 'assurance de base': r'assurance de base',
               'facture': r'\bfactures?\b', 'décompte': r'décompte', 'médicament': r'médicament', 'urgence': r'urgence', 'CSS': r'\bcss\b',
               'LAMal': r'\blamal\b'} | {m: rf'\b{m}\b' for m in _FR_MONTHS}  # months: a date with the wrong month is a key word MISS
NEG_FR = r'\b(?:pas|aucune?|jamais|rien)\b'  # "ne" is dropped too often to count


def score(display, heard, lang='de'):
    if lang == 'fr': return score_fr(display, heard)
    d, h = norm(display), norm(heard)
    want = Counter(norm(' '.join(re.findall(r"\d+(?:['’.]\d{3})*", display)), merge=False))
    got = Counter(w for w in h if w.isdigit())
    return _score(d, h, want, got, KEYWORDS, NEG)


def score_fr(display, heard):
    """Amounts: every number written in digits in the display text, compared as a number (so 05 centimes = 'cinq centimes' = 5).
    Phone numbers: a run of numbers heard one after the other whose digits are exactly the phone number's, however grouped
    ('0844 277 277', '08 44 27 72 77', 'zéro huit ...'); one digit more or less is a miss.
    Dates count day and year here, the month as a key word; times hour and minutes.
    shortcut: amounts are compared as a set, so two amounts heard in each other's place pass; decimals as two numbers, so '18,5' passes
    for 18.05; a number right after a phone number, even in the next sentence, joins it (a miss). Tighten when a sentence needs it."""
    d, h = norm_fr(display), norm_fr(heard)
    phones = [re.sub(r'\D', '', p) for p in re.findall(PHONE_FR, display)]
    want = Counter(str(int(w)) for w in norm_fr(re.sub(PHONE_FR, ',', display), words=False) if w.isdigit()) + Counter(phones)
    runs = re.findall(r'\d+', ' '.join(w if w.isdigit() else '|' for w in h).replace(' ', ''))  # digits of numbers heard back to back
    got = Counter(str(int(w)) for w in h if w.isdigit()) + Counter(r for r in runs if r in phones)
    return _score(d, h, want, got, KEYWORDS_FR, NEG_FR)


def _score(d, h, want, got, keywords, neg):
    dj, hj = ' '.join(d), ' '.join(h)
    kw = {k: (min(len(re.findall(p, hj)), n), n) for k, p in keywords.items() if (n := len(re.findall(p, dj)))}
    grams = lambda t: Counter(tuple(t[i:i + 4]) for i in range(len(t) - 3))
    gd, gh = grams(d), grams(h)
    return {'amounts': all(got[n] >= c for n, c in want.items()), 'missing': sorted((want - got).elements()), 'n_amt': want.total(),
            'kw': kw, 'kw_ok': all(a == b for a, b in kw.values()),
            'neg': len(re.findall(neg, dj)), 'neg_ok': len(re.findall(neg, hj)) >= len(re.findall(neg, dj)),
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
    def __init__(self, lang='de'):
        from faster_whisper import WhisperModel
        from huggingface_hub import snapshot_download
        self.m, self.lang = {}, lang
        for name, (repo, sub) in (JUDGES_FR if lang == 'fr' else JUDGES).items():
            p = snapshot_download(repo, allow_patterns=[sub + '/*'] if sub else ['*.json', '*.bin', '*.txt'])
            self.m[name] = WhisperModel(os.path.join(p, sub), device='cuda', compute_type='int8_float16')

    def hear(self, x):
        return {n: ' '.join(s.text.strip() for s in m.transcribe(x, language=self.lang, beam_size=5, condition_on_previous_text=False)[0])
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


def french_cases(voice, seeds):
    return [(key, {'text': text, 'lang': 'fr', 'voice': voice, 'seed': seed}, text) for key, text in FRENCH.items() for seed in seeds]


def run(cases, server, judges, clips=None, log=print):
    """cases: (label, /speak body[, display text]) -> one record per clip. Prints one line per clip."""
    recs = []
    for case in cases:
        label, body = case[0], case[1]
        x, sec, spoken, display, ttfa, total = speak(server, body)
        display = case[2] if len(case) > 2 else display
        heard = judges.hear(x)
        r = {'label': label, 'seed': body.get('seed'), 'spoken': spoken, 'display': display, 'sec': sec, 'ttfa': ttfa, 'total': total,
             'heard': heard, 'score': {n: score(display, t, judges.lang) for n, t in heard.items()}}
        r['cached'] = total < 0.05
        if judges.lang != 'de': r['lang'] = judges.lang  # for --rescore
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
    j1, j2 = recs[0]['score']  # the two judges: swiss/large for German, large/turbo for French
    groups = {}
    for r in recs: groups.setdefault(r['label'].split(' ')[0] if r['label'].startswith('calculation') else r['label'], []).append(r)
    log(f'\n{"sentence":30} {"clips":>5} {"amounts":>8} {"keywords":>8} {"negation":>8} {f"differ {j1}/{j2}":>18} {"flags":>6} '
        f'{"ttfa":>5} {"total":>5} {"audio":>5}')
    for g, rs in groups.items():
        has_amt = [r for r in rs if re.search(r'\d', r['display'])]
        has_neg = [r for r in rs if r['score'][j1]['neg']]
        log(f'{g:30} {len(rs):5} {pct(sum(both(r, "amounts") for r in has_amt), len(has_amt)):>8} '
            f'{pct(sum(both(r, "kw_ok") for r in rs if r["score"][j1]["kw"]), sum(1 for r in rs if r["score"][j1]["kw"])):>8} '
            f'{pct(sum(both(r, "neg_ok") for r in has_neg), len(has_neg)):>8} '
            f'{statistics.mean(r["score"][j1]["wer"] for r in rs):8.0%} /{statistics.mean(r["score"][j2]["wer"] for r in rs):4.0%}     '
            f'{sum(bool(r["flags"]) for r in rs):6} {statistics.median(r["ttfa"] for r in rs):5.2f} {statistics.median(r["total"] for r in rs):5.2f} '
            f'{statistics.median(r["sec"] for r in rs):5.1f}')
    has_amt = [r for r in recs if re.search(r'\d', r['display'])]
    has_kw = [r for r in recs if r['score'][j1]['kw']]
    has_neg = [r for r in recs if r['score'][j1]['neg']]
    log(f'\nTOTAL {len(recs)} clips. Right for both judges: amounts {pct(sum(both(r, "amounts") for r in has_amt), len(has_amt))} clips, '
        f'(single amounts {sum(r["score"][j1]["n_amt"] - (Counter(r["score"][j1]["missing"]) | Counter(r["score"][j2]["missing"])).total() for r in has_amt)}'
        f'/{sum(r["score"][j1]["n_amt"] for r in has_amt)}), key words {pct(sum(both(r, "kw_ok") for r in has_kw), len(has_kw))}, negation {pct(sum(both(r, "neg_ok") for r in has_neg), len(has_neg))}. '
        f'Words that differ: {j1} {statistics.mean(r["score"][j1]["wer"] for r in recs):.1%}, {j2} {statistics.mean(r["score"][j2]["wer"] for r in recs):.1%}. '
        f'Flagged long/short/repeat: {sum(bool(r["flags"]) for r in recs)}.')
    ttfa = sorted(r['ttfa'] for r in recs); tot = [r['total'] / r['sec'] for r in recs if r['sec']]
    log(f'Speed: first audio median {statistics.median(ttfa):.2f} s, 90th pct {ttfa[int(0.9 * (len(ttfa) - 1))]:.2f} s, max {ttfa[-1]:.2f} s; '
        f'generation {statistics.median(tot):.2f} s per s of audio (median). Cached answers: {sum(r["cached"] for r in recs)}.')
    log(f'\nKey words, occurrences heard by: both / {j1} only / {j2} only / neither')
    kws = {}
    for r in recs:
        s, l = r['score'][j1]['kw'], r['score'][j2]['kw']
        for k in s:
            for i in range(s[k][1]):
                a, b = i < s[k][0], i < l[k][0]
                kws.setdefault(k, Counter())[(a, b)] += 1
    for k, c in kws.items():
        log(f'  {k:20} {c[(True, True)]:4} / {c[(True, False)]:3} / {c[(False, True)]:3} / {c[(False, False)]:3}   of {sum(c.values())}')
    log('\nJudges disagree (one right, the other wrong):')
    for r in recs:
        for k, name in (('amounts', 'amounts'), ('kw_ok', 'key words'), ('neg_ok', 'negation')):
            a, b = r['score'][j1][k], r['score'][j2][k]
            if a != b: log(f'  {r["label"]} s{r["seed"]}: {name} only {j1 if a else j2} right')
    log('\nFlagged clips:')
    for r in recs:
        if r['flags']: log(f'  {r["label"]} s{r["seed"]}: {",".join(r["flags"])} ({r["sec"]:.1f} s for {len(r["spoken"])} characters)')


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--server', default='http://127.0.0.1:8020')
    ap.add_argument('--voice', default='css-lu', help='voice to test (default: css-lu, the voice that ships)')
    ap.add_argument('--seeds', type=int, nargs='+', default=[1, 2, 3])
    ap.add_argument('--clips', help='folder to save every clip (16 kHz wav)')
    ap.add_argument('--json', help='file to save all records')
    ap.add_argument('--lang', choices=['de', 'fr'], default='de', help='fr: the French sentences (FRENCH) and French judges')
    ap.add_argument('--rescore', help='score the transcripts in this --json file again (after changing the checks); no server needed')
    a = ap.parse_args()
    if a.rescore:
        recs = json.load(open(a.rescore, encoding='utf-8'))
        for r in recs: r['score'] = {n: score(r['display'], t, r.get('lang', a.lang)) for n, t in r['heard'].items()}
        return report(flag(recs))
    health = json.load(urllib.request.urlopen(a.server + '/health'))
    if health['status'] != 'ready': sys.exit(f'server not ready: {health}')
    if a.voice not in health['voices']: sys.exit(f'voice {a.voice} is not on the server (it has {health["voices"]}); pass --voice')
    voice = a.voice or health['default_voice']
    print(f'voice {voice}, model {health["model"]}, seeds {a.seeds}' + (f', lang {a.lang}' if a.lang != 'de' else ''))
    judges = Judges(a.lang)
    recs = run(french_cases(voice, a.seeds) if a.lang == 'fr' else baseline_cases(a.server, voice, a.seeds), a.server, judges, a.clips)
    report(recs)
    if a.json: json.dump(recs, open(a.json, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
