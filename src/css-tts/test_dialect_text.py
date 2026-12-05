"""Run: python test_dialect_text.py  (plain asserts, prints OK)."""
import importlib.util
import json
import re
import sys
import time
from pathlib import Path

import dialect_text
from dialect_text import RESPELL, SENTENCES, number_words, placeholders, prepare, render

sys.stdout.reconfigure(encoding='utf-8')
DIGIT = re.compile(r'\d')


def eq(got, want):
    assert got == want, f'\n got: {got!r}\nwant: {want!r}'


# number_words
for n, w in {0: 'null', 1: 'eis', 2: 'zwöi', 11: 'elf', 16: 'sächzäh', 17: 'sibezäh', 21: 'einezwänzg', 22: 'zwöiezwänzg',
             27: 'sibenezwänzg', 30: 'drissg', 70: 'sibezg', 81: 'einenachzg', 100: 'hundert', 101: 'hunderteis',
             300: 'drühundert', 370: 'drühundertsibezg', 630: 'sächshundertdrissg', 700: 'sibehundert', 1000: 'tuusig',
             1500: 'füfzähhundert', 2000: 'zwöituusig', 2500: 'zwöituusigfüfhundert', 2026: 'zwöituusigsächsezwänzg',
             9999: 'nüüntuusignüünhundertnüünenüünzg'}.items():
    eq(number_words(n), w)
all_words = [number_words(n) for n in range(10000)]
assert len(set(all_words)) == 10000  # no two numbers sound the same
assert all(w.isalpha() and w.islower() for w in all_words)
for bad in (-1, 1000000, 2.0, '5', True):
    try:
        number_words(bad)
        raise AssertionError(bad)
    except ValueError:
        pass

for n, w in {10000: 'zähtuusig', 21000: 'einezwänzgtuusig', 101000: 'hunderteituusig', 150000: 'hundertfüfzgtuusig',
             999999: 'nüünhundertnüünenüünzgtuusignüünhundertnüünenüünzg'}.items():
    eq(number_words(n), w)
assert len({number_words(n) for n in range(0, 1000000, 7)}) == len(range(0, 1000000, 7))
eq(render('franchise_used_up', deductible=12500)['spoken'][:35], 'Ihri Franchise vo zwölftuusigfüfhun')

# review findings: ranges, dates without a year, letters after numbers, dot as thousands separator, capitals, www
eq(prepare('300 - 2500 Franken'), 'drühundert bis zwöituusigfüfhundert Franken')
eq(prepare('10%-40%', dialect=False), 'zehn bis vierzig Prozent')
eq(prepare('1000 - 300 = 700', dialect=False), 'tausend minus dreihundert gleich siebenhundert')
eq(prepare('bis 30.11. bei der CSS'), 'bis drissgischte Novämber bei der CSS')
eq(prepare('bis 31.12.', dialect=False), 'bis einunddreissigsten Dezember.')
eq(prepare('CHF 12.10.'), 'zwölf Franke zäh.')
eq(prepare('Art. 104a KVG'), 'Artikel hundertvier a KVG')
eq(prepare('1.000 Franken', dialect=False), 'tausend Franken')
eq(prepare('CHF 1.000,50'), 'tuusig Franke füfzg')
eq(prepare('2.5%'), 'zwöi Komma füf Prozänt')
eq(prepare('Z. B. eine Franchise. Ca. 50 Franken.', dialect=False), 'zum Beispiel eine Franchise. zirka fünfzig Franken.')
eq(prepare('Siehe www.priminfo.ch.'), 'Siehe priminfo Punkt Ze Ha.')

# prepare: amounts, Zurich German
eq(prepare("Das kostet CHF 1'000."), 'Das kostet tuusig Franke.')
eq(prepare('Sie zahled Fr. 370.- selber.'), 'Sie zahled drühundertsibezg Franke selber.')
eq(prepare("Rächnig: 1'000 Franke"), 'Rächnig: tuusig Franke')
eq(prepare('2500 Franke'), 'zwöituusigfüfhundert Franke')
eq(prepare('370.50'), 'drühundertsibezg Komma füf null')
eq(prepare('CHF 370.50'), 'drühundertsibezg Franke füfzg')
eq(prepare('370.50 Franke'), 'drühundertsibezg Franke füfzg')
eq(prepare("1'000.50"), 'tuusig Komma füf null')
eq(prepare("Fr. 1'000.50"), 'tuusig Franke füfzg')
eq(prepare('10%'), 'zäh Prozänt')
eq(prepare('10 Prozent'), 'zäh Prozent')
eq(prepare('Saldo -50 Franke'), 'Saldo minus füfzg Franke')
eq(prepare('Kinder: 100-600 Franke'), 'Kinder: hundert bis sächshundert Franke')
eq(prepare('CHF 12345'), 'zwölftuusigdrühundertfüfevierzg Franke')
eq(prepare('Nummer 0582771111'), 'Nummer null füf acht zwöi sibe sibe eis eis eis eis')
# Standard German
eq(prepare("Das kostet CHF 1'000.", dialect=False), 'Das kostet tausend Franken.')
eq(prepare('Fr. 370.- und 21 Franken', dialect=False), 'dreihundertsiebzig Franken und einundzwanzig Franken')
eq(prepare('10 % Selbstbehalt', dialect=False), 'zehn Prozent Selbstbehalt')
eq(prepare('101000', dialect=False), 'hunderteintausend')
# dates
eq(prepare('bis zum 30. November 2026', dialect=False), 'bis zum dreissigsten November zweitausendsechsundzwanzig')
eq(prepare('bis am 30.11.2026'), 'bis am drissgischte Novämber zwöituusigsächsezwänzg')
eq(prepare('ab 1. Januar 2027', dialect=False), 'ab ersten Januar zweitausendsiebenundzwanzig')
eq(prepare('am 31.12.2026', dialect=False), 'am einunddreissigsten Dezember zweitausendsechsundzwanzig')
assert not DIGIT.search(prepare('32.13.2026'))  # not a date; still no digits
eq(prepare('am 1. 1. 2027', dialect=False), 'am ersten Januar zweitausendsiebenundzwanzig')
# times and "per"
eq(prepare('von 08:00–17:30 Uhr'), 'von acht Uhr bis sibezäh Uhr drissg')
eq(prepare('ab 7:05', dialect=False), 'ab sieben Uhr fünf')
eq(prepare("CHF 300.-/Jahr, 412.35 Franke / Monat"), 'drühundert Franke pro Jahr, vierhundertzwölf Franke füfedrissg pro Monat')# abbreviations
eq(prepare('Siehe KVV Art. 103 Abs. 2, z.B. bei Spitex bzw. Spital.', dialect=False),
   'Siehe KVV Artikel hundertdrei Absatz zwei, zum Beispiel bei Spitex beziehungsweise Spital.')
eq(prepare('z. B. KVG'), 'zum Biispiil KVG')
from engine import split_sentences  # "max." and "lit." split the sentence and the voice paused there
for d, want in ((True, 'Sie erhalten maximal füfhundert Franke pro Jahr, gemäss Artikel füfezwänzg Absatz zwöi Buchstabe a KVG.'),
                (False, 'Sie erhalten maximal fünfhundert Franken pro Jahr, gemäss Artikel fünfundzwanzig Absatz zwei Buchstabe a KVG.')):
    eq(split_sentences(prepare('Sie erhalten max. CHF 500 pro Jahr, gemäss Art. 25 Abs. 2 lit. a KVG.', dialect=d)), [want])
eq(prepare('Das ist eine andere Art.', dialect=False), 'Das ist eine andere Art.')
# markdown, sources, URLs, symbols
eq(prepare('**Franchise** ist wichtig [1].'), 'Franchise ist wichtig.')
eq(prepare('## Titel\n- erster Punkt\n- zweiter Punkt\n* dritter'), 'Titel. erster Punkt. zweiter Punkt. dritter.')
eq(prepare('1. Franchise\n2) Selbstbehalt'), 'Franchise. Selbstbehalt.')
# a lone "3." is the 3rd pillar, not a list marker: the number used to vanish
eq(prepare('3. Säule ist freiwillig.'), 'Dritte Säule ist freiwillig.')
eq(prepare('1. Säule: Die AHV.', dialect=False), 'Erste Säule: Die AHV.')
eq(prepare('Ja. 2. Säule ist Pflicht.'), 'Ja. Zweite Säule ist Pflicht.')
eq(prepare('1. Januar 2027', dialect=False), 'ersten Januar zweitausendsiebenundzwanzig')
eq(prepare('Quelle: https://www.fedlex.admin.ch/eli/cc/1995/3867 und [KVV](https://fedlex.ch/x) [2, 3]'), 'Quelle: und KVV')
eq(prepare('Vergleichen Sie auf priminfo.ch.'), 'Vergleichen Sie auf priminfo Punkt Ze Ha.')
eq(prepare('300 + 70 = 370 😀 → ✅'), 'drühundert plus sibezg gliich drühundertsibezg')
eq(prepare('Franchise (Jahresbetrag) zählt'), 'Franchise, Jahresbetrag, zählt')
eq(prepare('m² und ³'), 'm und')
# nasty inputs
eq(prepare(''), '')
eq(prepare('   \n\n  '), '')
eq(prepare('*** ### --- ••• [1] () {} <> |'), '')
eq(prepare('Grüezi mitenand, wie gaht s?'), 'Grüezi mitenand, wie gaht s?')
long = ('Die Franchise von CHF 2500 gilt ab 1.1.2027, z.B. für 10% Selbstbehalt [1]. ' * 2000)
t = time.perf_counter()
out = prepare(long)
assert time.perf_counter() - t < 5 and not DIGIT.search(out) and len(out) > len(long) // 2
# safe and stable: no digits, nothing left to change on a second pass
for s in ['', "CHF 1'000.50", '- 30.11.2026 **x** [3]', long[:500], '-5 bis 99999999 Franke', 'Rp. 50, ca. 3 Std.', 'a/b & c § 1']:
    for d in (True, False):
        p = prepare(s, dialect=d)
        assert not DIGIT.search(p), p
        eq(prepare(p, dialect=d), p)

# RESPELL: whole words, case-insensitive
saved = dict(RESPELL)
RESPELL['Sälbschtbehalt'] = 'Selbst-Behalt'
eq(prepare('de sälbschtbehalt, Sälbschtbehaltes'), 'de Selbst-Behalt, Sälbschtbehaltes')
RESPELL.clear()
RESPELL.update(saved)
# the entries from the listening evaluation reach the fixed sentences
assert 'Krankekasse übernimmt' in render('how_together')['spoken'] and 'Chrankekasse' not in render('how_together')['spoken']
eq(render('franchise_used_up', deductible=1500)['spoken'][:41], 'Ihri Franchise vo füfzähhundert Franke is')
eq(prepare("CHF 1'500 und 1550 Franke, 1555"), 'füfzähhundert Franke und füfzähhundertfüfzg Franke, füfzähhundertfüfefüfzg')
# 1100..1999 as hundreds in Swiss German (the voice's "tuusigfüfhundert" was misheard 11 of 28); 1000..1099 and 2000 stay
for h, w in enumerate('elf zwölf drizäh vierzäh füfzäh sächzäh sibezäh achzäh nüünzäh'.split(), 11):
    eq(number_words(h * 100), w + 'hundert')
    eq(prepare(f'{h * 100} Franke'), f'{w}hundert Franke')
for n, w in {1000: 'tuusig', 1099: 'tuusignüünenüünzg', 1550: 'füfzähhundertfüfzg', 1999: 'nüünzähhundertnüünenüünzg',
             2000: 'zwöituusig'}.items():
    eq(prepare(f'{n}'), w)
eq(prepare("CHF 1'001'500"), 'e Million füfzähhundert Franke')
eq(prepare('D Franchise isch 1500 Franke.'), 'D Franchise isch füfzähhundert Franke.')
eq(prepare('seit 1996, 1996 Franke'), 'seit nüünzähhundertsächsenüünzg, nüünzähhundertsächsenüünzg Franke')
# Standard German: amounts stay "tausend...", years stay "neunzehnhundert..."
for h, w in enumerate('tausendhundert tausendzweihundert tausenddreihundert tausendvierhundert tausendfünfhundert tausendsechshundert '
                      'tausendsiebenhundert tausendachthundert tausendneunhundert'.split(), 11):
    eq(prepare(f'{h * 100} Franken', dialect=False), f'{w} Franken')
eq(prepare('Die Franchise ist 1500 Franken, seit 1996.', dialect=False), 'Die Franchise ist tausendfünfhundert Franken, seit neunzehnhundertsechsundneunzig.')
eq(prepare('1555 Franken', dialect=False), 'tausendfünfhundertfünfundfünfzig Franken')

# SENTENCES and render
assert 15 <= len(SENTENCES) <= 22
examples = {'bill': 1000, 'deductible': 300, 'deductible_part': 300, 'copay': 70, 'you_pay': 370, 'insurer_pays': 630,
            'year': 2026, 'next_year': 2027}
for key, s in SENTENCES.items():
    assert set(s) - {'seed'} == {'display', 'spoken'}, key
    eq(placeholders(s['spoken']), placeholders(s['display']))
    assert not DIGIT.search(s['spoken']), key
    assert not re.search(r'\b(du|dich|dir|dis|dini?)\b', s['spoken'], re.I), key  # formal "Sie" only
    r = render(key, **{k: examples[k] for k in placeholders(s['display'])})
    assert not DIGIT.search(r['spoken']) and '{' not in r['display'] + r['spoken'], key
    eq(prepare(r['spoken']), r['spoken'])
calc = render('calculation', **{k: examples[k] for k in placeholders(SENTENCES['calculation']['display'])})
assert '1000 Franken' in calc['display'] and '630 Franken' in calc['display']
assert 'tuusig Franke' in calc['spoken'] and 'sächshundertdrissg Franke' in calc['spoken']
assert 'drissgischte Novämber zwöituusigsächsezwänzg' in render('change_franchise_december', year=2026, next_year=2027)['spoken']
for bad in ({}, {'deductible': '300'}, {'deductible': 300.0}, {'deductible': True}, {'deductible': -1}, {'deductible': 1000000},
            {'deductible': 300, 'extra': 1}):
    try:
        render('franchise_used_up', **bad)
        raise AssertionError(bad)
    except ValueError:
        pass
try:
    render('nope')
    raise AssertionError
except KeyError:
    pass

# number review (Dec 5): spaced thousands, ordinals, millions, long .ch addresses, times with a dot, Rappen, years, Dr.
for said, want in {
        'Die Franchise beträgt CHF 10 000.': 'Die Franchise beträgt zähtuusig Franke.',
        'Sie zahlen 2 500 Franken pro Jahr.': 'Sie zahlen zwöituusigfüfhundert Franken pro Jahr.',
        'In 2026 300 Fälle.': 'In zwöituusigsächsezwänzg drühundert Fälle.',
        'Ab dem 18. Altersjahr zahlen Sie mehr.': 'Ab dem achzähte Altersjahr zahlen Sie mehr.',
        'Die 3. Säule ist freiwillig.': 'Die dritte Säule ist freiwillig.',
        'Das kostet 50. Kinder zahlen nichts.': 'Das kostet füfzg. Kinder zahlen nichts.',
        'Kinder bis 18. Danach zahlen Sie.': 'Kinder bis achzäh. Danach zahlen Sie.',
        'Die Deckung beträgt CHF 1 Mio.': 'Die Deckung beträgt e Million Franke.',
        'Es sind 2.5 Mio. Versicherte.': 'Es sind zwöi Komma füf Millione Versicherte.',
        "Es sind 1'000'000 Franken.": 'Es sind e Million Franken.',
        'Mehr auf www.priminfo.admin.ch. Dort sehen Sie alles.': 'Mehr auf priminfo Punkt admin Punkt Ze Ha. Dort sehen Sie alles.',
        'Siehe https://www.css.ch/de/x. Dort steht es.': 'Siehe. Dort steht es.',
        'Wir sind von 8.00–17.30 Uhr erreichbar.': 'Wir sind von acht Uhr bis sibezäh Uhr drissg erreichbar.',
        'Das kostet Fr. 0.35 pro Tag.': 'Das kostet füfedrissg Rappe pro Tag.',
        'Sie sind seit 1996 versichert.': 'Sie sind seit nüünzähhundertsächsenüünzg versichert.',
        'Fragen Sie Dr. Müller.': 'Fragen Sie Dokter Müller.'}.items():
    eq(prepare(said), want)
eq(prepare('Ab dem 18. Altersjahr, die 3. Säule.', dialect=False), 'Ab dem achtzehnten Altersjahr, die dritte Säule.')
eq(prepare('Seit 1996 und CHF 1 Mio.', dialect=False), 'Seit neunzehnhundertsechsundneunzig und eine Million Franken.')

# phone numbers: digit by digit in their groups; "061 123" used to crash _spell, "0800 444 333" became thousands
eq(prepare('Rüefed Si a: 061 123 45 67.'), 'Rüefed Si a: null sächs eis, eis zwöi drü, vier füf, sächs sibe.')
eq(prepare('Rufen Sie an: 061 123 45 67.', dialect=False), 'Rufen Sie an: null sechs eins, eins zwei drei, vier fünf, sechs sieben.')
eq(prepare('Tel. 058 277 11 11'), 'Tel. null füf acht, zwöi sibe sibe, eis eis, eis eis')
eq(prepare('Tel. 058 277 11 11', dialect=False), 'Tel. null fünf acht, zwei sieben sieben, eins eins, eins eins')
eq(prepare('+41 61 123 45 67', dialect=False), 'plus vier eins, sechs eins, eins zwei drei, vier fünf, sechs sieben')
for said in ('Kids Line: 0800 444 333.', 'Die CSS: 0844 277 277.'):
    for d in (True, False):
        got = prepare(said, dialect=d)
        assert 'null acht' in got and not re.search('tuusig|tausend|hundert', got), got
eq(prepare('Kids Line: 0800 444 333.'), 'Kids Line: null acht null null, vier vier vier, drü drü drü.')
for d in (True, False):  # amounts, dates and customer numbers as before
    eq(prepare('CHF 10 000', dialect=d), 'zähtuusig Franke' if d else 'zehntausend Franken')
    eq(prepare('In 2026 300 Fälle.', dialect=d), 'In zwöituusigsächsezwänzg drühundert Fälle.' if d else 'In zweitausendsechsundzwanzig dreihundert Fälle.')
eq(prepare('Am 01.01.2026'), 'Am erschte Januar zwöituusigsächsezwänzg')
for odd in ('1 000,5', '10 000.5%', '9\xa0066.8', '5.640,33'):  # used to crash _spell on the separator
    prepare(odd), prepare(odd, dialect=False)
# a caller's dialect table (Dec 5): every number form in that dialect's words, none in Zurich's; no table: Zurich as before
SCENES = ('370 Franke, das sind 10 % vo 3700 Franke', 'CHF 12.50 bis 31.12.2026')
eq([prepare(t) for t in SCENES], ['drühundertsibezg Franke, das sind zäh Prozänt vo drütuusigsibehundert Franke',
                                  'zwölf Franke füfzg bis einedrissgischte Dezämber zwöituusigsächsezwänzg'])
TABLES = Path(__file__).resolve().parent.parent / 'demo-one' / 'backend' / 'dialects'
if not TABLES.is_dir():
    print('skipped the dialect tables: no', TABLES)
else:
    tables = {f.stem: json.loads(f.read_text(encoding='utf-8'))['numbers'] for f in TABLES.glob('*.json')}
    bs = tables['bs']
    for said, want in {
            SCENES[0]: 'dreihundertsibzig Franke, das sind zäh Prozänt vo dreituusigsibehundert Franke',
            SCENES[1]: 'zwölf Franke fufzig bis einedrissigschte Dezämber zweituusigsäggsezwanzig',
            'Das sind 3.5 Prozent.': 'Das sind drei Komma fünf Prozent.',
            'Ab dem 18. Altersjahr.': 'Ab dem achtzähte Altersjahr.',
            'Am 3. Januar und am 6. Mai.': 'Am dritte Januar und am säggste Mai.',
            'Das kostet Fr. 0.35.': 'Das kostet fünfedrissig Rappe.',
            'Ab 08:30 Uhr.': 'Ab acht Uhr drissig.',
            'Sie sind seit 1996 versichert.': 'Sie sind seit nünzähhundertsäggsenünzig versichert.',
            'Die Nummer 0844.': 'Die Nummer null acht vier vier.',
            'Rüefed Si a: 061 123 45 67, 1500 Franke.': 'Rüefed Si a: null säggs eis, eis zwei drei, vier fünf, säggs sibe, fufzähhundert Franke.',
            'CHF 2.5 Mio.': 'zwei Komma fünf Millione Franke.'}.items():
        eq(prepare(said, numbers=bs), want)
    eq(prepare('Am 3. Januar.', dialect=False, numbers=bs), prepare('Am 3. Januar.', dialect=False))  # Standard German ignores it
    # the same words as demo-one/backend/dialect.py number_words(), which spells the whole numbers before css-tts sees them
    spec = importlib.util.spec_from_file_location('backend_dialect', TABLES.parent / 'dialect.py')
    backend = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(backend)
    # the table as the backend sends it, in the voice spelling: endings are added to the respelled words
    eq(prepare('Am 16. Juni, 16.5 %.', numbers=backend.voice_numbers('be')), 'Am sähхzähte Juni, sähхzäh Komma füf Prozänt.')
    assert all(re.fullmatch(r'[^\W\d_]+', w) for d in tables if tables[d] for v in backend.voice_numbers(d).values()
               for w in ([v] if isinstance(v, str) else v) if w), 'css-tts refuses a table word that is not letters only'
    for d, t in tables.items():
        if t:
            tab = tuple(t[k] for k in ('ones', 'tens', 'hundred', 'thousand', 'compound', 'before_vowel'))
            for n in [*range(10000), *range(10000, 100000, 7)]:
                assert dialect_text._words(n, tab) == backend.number_words(n, d), (d, n)

print('OK')
