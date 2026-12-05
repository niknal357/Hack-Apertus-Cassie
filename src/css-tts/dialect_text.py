"""Text layer for the Swiss German read-aloud service.

number_words(n)          0..9999 -> Zurich German words
prepare(text, dialect, numbers)   any text -> text that is safe to speak (no digits, symbols, markdown, URLs)
SENTENCES, render(key)   fixed bot sentences, Standard German for the screen, Zurich German for the voice

The Zurich German was written by an AI, not a native speaker. See SENTENCES.md.
"""
import re
import unicodedata

# index = value; 0..19, then tens 20..90
_ZH = ('null eis zwöi drü vier füf sächs sibe acht nüün zäh elf zwölf drizäh vierzäh füfzäh sächzäh sibezäh achzäh nüünzäh'.split(),
       'zwänzg drissg vierzg füfzg sächzg sibezg achzg nüünzg'.split(), 'hundert', 'tuusig')
_DE = ('null eins zwei drei vier fünf sechs sieben acht neun zehn elf zwölf dreizehn vierzehn fünfzehn sechzehn siebzehn achtzehn neunzehn'.split(),
       'zwanzig dreissig vierzig fünfzig sechzig siebzig achtzig neunzig'.split(), 'hundert', 'tausend')
_MONTHS_DE = 'Januar Februar März April Mai Juni Juli August September Oktober November Dezember'.split()
_MONTHS_ZH = 'Januar Februar März April Mai Juni Juli Auguscht Septämber Oktober Novämber Dezämber'.split()
_MONTH_RE = '|'.join(sorted(set(_MONTHS_DE + _MONTHS_ZH + ['Jänner']), key=len, reverse=True))

# word -> spelling the voice pronounces best; whole words, case-insensitive. Filled by the listening evaluation.
# Evidence (Whisper judges, research voice dev-eth-zh, which does not ship): eval/results.txt. Shipped voice: eval/results_css-lu.txt.
RESPELL: dict[str, str] = {
    'Chrankekasse': 'Krankekasse',          # heard as Krankenkasse 29/29 takes vs 18/29 (else "Tränkekasse", "Gedankenkasse")
    'tuusigfüfhundert': 'füfzähhundert',    # 1500 heard 28/28 vs 17/28 by the Swiss judge (else "einhundertfünfhundert")
    'tuusigfüfhundertfüfzg': 'füfzähhundertfüfzg',  # 1550 (calculation 2000/1500) heard by both 18/20 vs 4/20
}
# _words (and demo-one dialect.number_words) now say every 1100..1999 as "elfhundert".."nüünzähhundert"; these two entries
# remain for text that already has the words in it (SENTENCES 'franchise_explained', number words a translator wrote)


def _table(dialect) -> tuple:
    """Number words: the caller's table (a tuple, see prepare), else Zurich or Standard German."""
    return dialect if isinstance(dialect, tuple) else _ZH if dialect else _DE


def _words(n: int, dialect) -> str:
    ones, tens, hundred, thousand = _table(dialect)[:4]
    if n < 20:
        return ones[n]
    if n < 100:
        t, o = tens[n // 10 - 2], n % 10
        if not o:
            return t
        if not dialect:
            return ('ein' if o == 1 else ones[o]) + 'und' + t
        if isinstance(dialect, tuple):  # the caller's compounds, as number_words() in demo-one/backend/dialect.py
            return dialect[4][o - 1] + (dialect[5] if t[0] in 'aäeioöuü' else '') + t
        o = 'ein' if o == 1 else ones[o]
        # einezwänzg, sibenezwänzg, einenachzg
        return o + ('ne' if o.endswith('e') else 'e') + ('n' if t[0] == 'a' else '') + t
    if n < 1000 or (dialect and 1100 <= n < 2000):  # 1500 -> füfzähhundert: heard 28/28, "tuusigfüfhundert" 17/28
        h, r = divmod(n, 100)
        return (ones[h] if h > 1 else '') + hundred + (_words(r, dialect) if r else '')
    if n >= 1000000:  # CHF 1'000'000 -> e Million, 2'500'000 -> zwöi Millione füfhunderttuusig
        mi, r = divmod(n, 1000000)
        head = ('e Million' if dialect else 'eine Million') if mi == 1 else _words(mi, dialect) + (' Millione' if dialect else ' Millionen')
        return head + (' ' + _words(r, dialect) if r else '')
    th, r = divmod(n, 1000)
    head = _words(th, dialect) if th > 1 else ''
    if head.endswith('eins' if not dialect else 'eis'):
        head = head[:-1]  # hunderteintausend, hunderteituusig
    return head + thousand + (_words(r, dialect) if r else '')


def number_words(n: int) -> str:
    """Zurich German words for 0..999999, e.g. 370 -> 'drühundertsibezg'."""
    if isinstance(n, bool) or not isinstance(n, int) or not 0 <= n <= 999999:
        raise ValueError(f'number_words needs an int in 0..999999, got {n!r}')
    return _words(n, True)


def _ordinal(n: int, dialect) -> str:
    """Day of the month, dative form: 'am drissgischte' / 'am dreissigsten'."""
    if isinstance(dialect, tuple):  # from the caller's words: säggste, sibte (sibe, sibu), achte, einedrissigschte
        w = _words(n, dialect)
        if n in (1, 3):
            return 'erschte' if n == 1 else 'dritte'
        if n >= 20:
            return w + ('schte' if w.endswith('ig') else 'ischte')
        return w + 'e' if w.endswith('t') else re.sub('[eau]$', '', w) + 'te'
    if dialect:
        if n <= 12:
            return 'erscht zweit dritt viert füft sächst sibt acht nüünt zäht elft zwölft'.split()[n - 1] + 'e'
        return _words(n, True) + ('te' if n < 20 else 'ischte')
    irregular = {1: 'ersten', 3: 'dritten', 7: 'siebten', 8: 'achten'}
    return irregular.get(n) or _words(n, False) + ('ten' if n < 20 else 'sten')


def _spell(num: str, dialect) -> str:
    """'1'000', '370', '370.50', '007' -> words. Decimals are read digit by digit, as 'Komma'."""
    grouped = bool(re.fullmatch(r"[1-9]\d{0,2}(?:[.'’  \xa0]\d{3}){1,2}", num))
    if grouped:
        num = re.sub(r'\D', '', num)  # 1'000, 1.000, 10 000, 1'000'000
    whole, _, dec = re.sub(r"['’]", '', num).replace(',', '.').partition('.')
    ones = _table(dialect)[0]
    if not grouped and (len(whole) > 6 or (len(whole) > 1 and whole[0] == '0')):
        out = ' '.join(ones[int(c)] for c in whole if c.isdecimal())  # phone or customer numbers: digit by digit
    else:
        out = _words(int(re.sub(r'\D', '', whole)), dialect)  # '1 000,5': never int() a separator
    if dec:
        out += ' Komma ' + ' '.join(ones[int(c)] for c in dec if c.isdecimal())
    return out


# a space groups thousands too (CHF 10 000), but only between digit groups: "2026 300" stays two numbers
_NUM = r"\d{1,3}(?:['’]\d{3})+|(?<!\d)\d{1,3}(?:[  \xa0]\d{3})+(?!\d)|\d{1,3}(?:\.\d{3})+(?!\d)|\d+"
# ordinals: "ab dem 18. Altersjahr", "die 3. Säule"; only after these words, so "Das kostet 50. Kinder ..." stays a number
_BEFORE_ORDINAL = r'dem|den|der|die|das|des|im|am|vom|zum|zur|beim|ihre[mnrs]?|eine[mnrs]?|jede[mnrs]?'
# "3. Säule ist freiwillig." at the start of a sentence: an ordinal in every language (the 3rd pillar), never dropped
_LEADING_ORDINAL = r'(?:^|(?<=[.!?]\s))([1-9]\d?)\.\s+(?=[^\W\d_])'
_DATIVE = {'dem', 'den', 'des', 'im', 'am', 'vom', 'zum', 'zur', 'beim', 'ihrem', 'ihren', 'einem', 'einen', 'einer', 'jedem', 'jeden'}
_SENTENCE_START = (r'Danach|Dann|Das|Die|Der|Den|Dem|Sie|Dazu|Davon|Ab|Bei|Für|Wenn|Ihre?|Diese[rs]?|Es|Er|Mit|Ich|Wir|So|Aber|'
                   r'Und|Auch|Im|In|Am|Wie|Was|Bitte')
_ABBREV = [  # (pattern, Standard German, Zurich German)
    (r'\bz\.\s?B\.', 'zum Beispiel', 'zum Biispiil'),
    (r'\bd\.\s?h\.', 'das heisst', 'das heisst'),
    (r'\bu\.\s?a\.', 'unter anderem', 'unter anderem'),
    (r'\bbzw\.', 'beziehungsweise', 'beziehigswiis'),
    (r'\busw\.', 'und so weiter', 'und so wiiter'),
    (r'\betc\.', 'et cetera', 'et cetera'),
    (r'\bca\.', 'zirka', 'zirka'),
    (r'\binkl\.', 'inklusive', 'inklusiv'),
    (r'\bArt\.(?=\s*\d)', 'Artikel', 'Artikel'),
    (r'\bAbs\.(?=\s*\d)', 'Absatz', 'Absatz'),
    (r'\bBst\.(?=\s*[a-z]\b)', 'Buchstabe', 'Buchstabe'),
    (r'\blit\.(?=\s*[a-z]\b)', 'Buchstabe', 'Buchstabe'),  # litera: "Art. 4 lit. e"
    (r'\bmax\.', 'maximal', 'maximal'),  # "max. CHF 500" was cut into two sentences after "max."
    (r'\bNr\.(?=\s*\d)', 'Nummer', 'Nummere'),
    (r'\bRp\.', 'Rappen', 'Rappe'),
    (r'\bDr\.(?=\s*[A-ZÄÖÜ])', 'Doktor', 'Dokter'),  # "Dr. Müller" was cut into two sentences after "Dr."
]


def _plain(text: str) -> str:
    """Without markdown, links, source markers and bullets."""
    text = re.sub(r'\[([^\]]+)\]\([^)]*\)', r'\1', text)
    # www.priminfo.admin.ch -> priminfo Punkt admin Punkt Ze Ha below; other links go, but the full stop after a link
    # stays: it ends the sentence ("Mehr auf https://x.ch/a. Dort ..." must not become one sentence)
    text = re.sub(r'\bwww\.((?:[\w-]+\.)+ch)\b(?![/\w])', r'\1', text)
    text = re.sub(r'(?:https?://|www\.)\S+?(?=[.,;:!?)]*(?:\s|$))', ' ', text)
    text = re.sub(r'\[\s*\d+(?:\s*[,–-]\s*\d+)*\s*\]', ' ', text)
    lines = text.splitlines()
    # "1. " opens a list item only when several lines are numbered; a lone "3. Säule" keeps its number (_LEADING_ORDINAL)
    marks = '.)' if sum(bool(re.match(r'\s*\d{1,2}[.)]\s', l)) for l in lines) > 1 else ')'
    lines = [re.sub(rf'^\s*(?:#+|>+|[-*•+▪◦]|\d{{1,2}}[{marks}](?!\s*(?:{_MONTH_RE})\b))\s+', '', l).strip() for l in lines]
    lines = [l for l in lines if re.search(r'\w', l)]
    if len(lines) > 1:  # a bullet list becomes sentences with pauses
        lines = [l if l[-1] in '.!?:;,' else l + '.' for l in lines]
    return ' '.join(lines)


def _tidy(text: str, respell: dict[str, str]) -> str:
    """The last step of prepare() in every language."""
    text = re.sub(r'[*#_`~|<>\[\]{}^\\/•·▪◦]', ' ', text)
    text = re.sub(r'\s[-–—]+\s|[()]', ', ', text)
    text = ''.join(c for c in text if c.isspace() or not (unicodedata.category(c)[0] in 'SC' or unicodedata.category(c) == 'No'))
    text = re.sub(r'\d', '', text)  # unicode digits that \d-based rules above did not cover

    for word, spelling in respell.items():
        text = re.sub(rf'(?<!\w){re.escape(word)}(?!\w)', spelling, text, flags=re.I)

    # tidy spaces and punctuation left over from removals
    text = re.sub(r'\s+', ' ', text)
    text = re.sub(r'\s+([.,!?:;])', r'\1', text)
    text = re.sub(r'([,;:])(?:\s*[,;:])+', r'\1', text)
    text = re.sub(r'[,;:]\s*([.!?])', r'\1', text)
    text = re.sub(r'([.!?])(?:\s*\.)+', r'\1', text)
    return re.sub(r'^[\s.,;:!?]+', '', text).strip()


def prepare(text: str, dialect: bool = True, numbers: dict | None = None) -> str:
    """Make any text safe for the speech model, changing as little as possible.

    Numbers become Zurich German words (dialect=True) or Standard German words. `numbers` (with dialect=True): another
    dialect's number words, shaped as "numbers" in demo-one/backend/dialects/<code>.json, used instead of Zurich's.
    Acronyms such as KVG, KVV, CSS stay as written; add a RESPELL entry if the voice reads one badly.
    """
    if dialect and numbers:  # from here on `dialect` carries the table; it is still true
        dialect = tuple(numbers[k] for k in ('ones', 'tens', 'hundred', 'thousand', 'compound', 'before_vowel'))
    sp = (lambda m: _spell(m, dialect))
    franken = 'Franke' if dialect else 'Franken'

    text = _plain(text)
    text = re.sub(r'\b((?:[\w-]+\.)*[\w-]+)\.ch\b', lambda m: m[1].replace('.', ' Punkt ') + ' Punkt Ze Ha', text)

    for pattern, de, zh in _ABBREV:
        text = re.sub(pattern, zh if dialect else de, text, flags=re.I)  # also 'Z. B.', 'Ca.' at a sentence start

    # phone numbers, digit by digit in their groups: 0844 277 277, +41 58 277 77 77; before amounts, which read "0800 444 333" as thousands
    ones = _table(dialect)[0]
    text = re.sub(r"(?<![\w.,'’])(\+|0)(\d[\d  \xa0]{7,}\d)\b",
                  lambda m: ('plus ' if m[1] == '+' else '') + ', '.join(' '.join(ones[int(c)] for c in g) for g in m[0].lstrip('+').split()), text)

    # millions: CHF 1 Mio. -> e Million Franke; the dot stays when it also ends the sentence
    def millions(m):
        out = ('e Million' if dialect else 'eine Million') if m[2] == '1' else f"{sp(m[2])} {'Millione' if dialect else 'Millionen'}"
        return out + (f' {franken}' if m[1] or m[3] else '')
    text = re.sub(rf"(?:\b(CHF|SFr\.|Fr\.)\s*)?\b(\d+(?:[.,]\d+)?)\s*(?:Mio\b(?:\.(?=\s+(?!(?:{_SENTENCE_START})\b)\w))?|Millionen\b|"
                  r"Million\b)(\s*Franke?n?\b)?", millions, text)

    # dates: 30.11.2026 and 30. November 2026; the year is spelled out below
    months = _MONTHS_ZH if dialect else _MONTHS_DE

    def numeric_date(m):
        d, mo = int(m[1]), int(m[2])
        return f'{_ordinal(d, dialect)} {months[mo - 1]} {m[3]}' if 1 <= d <= 31 and 1 <= mo <= 12 else m[0]
    text = re.sub(r'\b(\d{1,2})\.\s?(\d{1,2})\.\s?(\d{4})\b', numeric_date, text)
    text = re.sub(r'(?<!CHF)(?<!CHF\s)(?<!Fr\.)(?<!Fr\.\s)\b(\d{1,2})\.(\d{1,2})\.(?!\d)(\s*$)?',  # 30.11. without a year, not CHF 12.10.
                  lambda m: f'{_ordinal(int(m[1]), dialect)} {months[int(m[2]) - 1]}' + ('.' if m[3] is not None else '')
                  if 1 <= int(m[1]) <= 31 and 1 <= int(m[2]) <= 12 else m[0], text)
    text = re.sub(rf'\b(\d{{1,2}})\.\s*({_MONTH_RE})\b',
                  lambda m: f'{_ordinal(int(m[1]), dialect)} {m[2]}' if 1 <= int(m[1]) <= 31 else m[0], text)

    def ordinal(m):  # Standard German: dem dritten Jahr, die dritte Säule
        word = _ordinal(int(m[2]), dialect)
        return m[1] + (word if dialect or m[1].split()[-1].lower() in _DATIVE else word[:-1]) + ' '
    text = re.sub(rf'(\b(?i:{_BEFORE_ORDINAL})\s+)([1-9]\d?)\.\s+(?!(?:{_SENTENCE_START})\b)(?=\w)', ordinal, text)
    text = re.sub(rf'{_LEADING_ORDINAL}(?!(?:{_SENTENCE_START})\b)',  # nominative: Dritte Säule, not Dritten
                  lambda m: (_ordinal(int(m[1]), dialect) if dialect else _ordinal(int(m[1]), False)[:-1]).capitalize() + ' ', text)
    # years: seit 1996 -> sit nüünzähhundertsächsenüünzg, not tuusignüünhundert...; only after words that announce a year
    hundred = _table(dialect)[2]
    text = re.sub(r'(\b(?i:seit|Jahrgang|Jahr|Jahre|im|anno)\s+)(1[1-9]\d\d)\b(?!\s*(?:Franke|Franken|CHF|Fr\.|Rappe|%|Prozent))',
                  lambda m: m[1] + _words(int(m[2]) // 100, dialect) + hundred + (_words(int(m[2]) % 100, dialect) if int(m[2]) % 100 else ''),
                  text)

    text = re.sub(r"(?<=\d)\s+[-–]\s+(?=[\d'’.]+\s*=)", ' minus ', text)  # 1000 - 300 = 700
    text = re.sub(r'(?<=\d)%?\s*[-–]\s*(?=\d)', ' bis ', text)  # 100-600, 300 - 2500, 10%-40%
    text = re.sub(r'(?<=\d)([a-z])\b', r' \1', text)  # Art. 104a
    text = re.sub(r"(?<![\w.,'’])[-−–]\s?(?=\d)", ' minus ', text)
    # times: 08:00 -> acht Uhr, 17:30 Uhr -> sibezäh Uhr drissg; with a dot only before "Uhr": 8.00 bis 17.30 Uhr
    text = re.sub(r'\b([01]?\d|2[0-3])(?::|\.(?=\d\d\s*(?:Uhr\b|bis\s+\d{1,2}[.:]\d\d\s*Uhr\b)))([0-5]\d)\b(?:\s*Uhr\b)?',
                  lambda m: f'{_words(int(m[1]), dialect)} Uhr' + (f' {_words(int(m[2]), dialect)}' if int(m[2]) else ''), text)
    text = re.sub(r'\s?/\s?(Jahr|Monat|Woche|Tag|Person)\b', r' pro \1', text)  # CHF 300.-/Jahr

    # amounts: CHF 1'000, Fr. 370.-, 370.50 Franken, 2500 Franke
    amt = rf"({_NUM})(?:[.,](\d{{1,2}})(?!\d)|\.[-–]{{1,2}})?"

    def money(n, rp, word):
        rp = int(rp.ljust(2, '0')) if rp else 0
        if rp and n == '0':  # Fr. 0.35 -> füfedrissg Rappe, not "null Franke füfedrissg"
            return f"{_words(rp, dialect)} {'Rappe' if dialect else 'Rappen'}"
        return f'{sp(n)} {word}' + (f' {_words(rp, dialect)}' if rp else '')
    text = re.sub(rf'\b(?:CHF|SFr\.|Fr\.)\s*{amt}', lambda m: money(m[1], m[2], franken), text)
    text = re.sub(rf'{amt}\s*(CHF|Fr\.|Franken|Franke)(?!\w)',
                  lambda m: money(m[1], m[2], m[3] if m[3].startswith('Frank') else franken), text)
    text = re.sub(r'\bCHF\b', franken, text)

    dec = rf"(?:{_NUM})(?:[.,]\d+)?"
    text = re.sub(rf'({dec})\s*%', lambda m: f"{sp(m[1])} {'Prozänt' if dialect else 'Prozent'}", text)
    text = re.sub(dec, lambda m: sp(m[0]), text)

    # symbols: say a few, drop the rest (emoji, arrows, currency signs, markdown leftovers)
    for sym, de, zh in (('&', 'und', 'und'), ('+', 'plus', 'plus'), ('=', 'gleich', 'gliich'), ('§', 'Paragraf', 'Paragraf')):
        text = text.replace(sym, f' {zh if dialect else de} ')
    return _tidy(text, RESPELL)


# Fixed bot sentences. Amounts that code computes are {placeholders}; fixed legal amounts are written in.
# Refusals follow CSS-LEGAL-RULES.md "Prepared replies"; facts follow FINDINGS.md "Insurance facts (2026)".
SENTENCES: dict[str, dict] = {
    'greeting': {
        'display': 'Guten Tag! Ich bin ein KI-Assistent, kein Mensch, und kann Fehler machen. Ich erkläre Ihnen Franchise und Selbstbehalt in der Grundversicherung. Wie kann ich Ihnen helfen?',
        'spoken': 'Grüezi! Ich bi en KI-Assischtänt, kei Mänsch, und chan Fähler mache. Ich erchläre Ihne d Franchise und de Sälbschtbehalt i de Grundversicherig. Wie chan ich Ihne hälfe?',
    },
    'franchise_explained': {
        'seed': 2,  # take picked by ear by a Swiss German speaker (4 Dec): 'Chind' does not end in a hard t
        'display': 'Die Franchise ist der Betrag, den Sie pro Kalenderjahr an Ihre Behandlungskosten selbst bezahlen. Erwachsene wählen 300, 500, 1000, 1500, 2000 oder 2500 Franken. Für Kinder ist sie 0 Franken, wählbar bis 600 Franken.',
        'spoken': 'D Franchise isch de Betrag, wo Sie pro Kaländerjahr a Ihri Behandligschöschte sälber zahled. Erwachseni wähled drühundert, füfhundert, tuusig, tuusigfüfhundert, zwöituusig oder zwöituusigfüfhundert Franke. Für Chind isch sie null Franke, wählbar bis sächshundert Franke.',
    },
    'selbstbehalt_explained': {
        'seed': 2,  # take picked by ear by a Swiss German speaker (4 Dec): 'Chind' does not end in a hard t
        'display': 'Der Selbstbehalt sind 10 Prozent der Kosten über der Franchise. Er beträgt höchstens 700 Franken pro Jahr für Erwachsene und 350 Franken für Kinder. Das ist das gesetzliche Maximum, Ihr Versicherungsmodell kann tiefer liegen. Bei einigen Medikamenten sind es 40 Prozent.',
        'spoken': 'De Sälbschtbehalt sind zäh Prozänt vo de Chöschte über de Franchise. Er isch höchschtens sibehundert Franke pro Jahr für Erwachseni und drühundertfüfzg Franke für Chind. Das isch s gsetzliche Maximum, bi Ihrem Versicherigsmodäll chan er tüüfer sii. Bi es paar Medikamänt sinds vierzg Prozänt.',
    },
    'how_together': {
        'display': 'Zuerst bezahlen Sie die Kosten bis zur Höhe Ihrer Franchise. Von allem, was darüber liegt, bezahlen Sie 10 Prozent Selbstbehalt, bis höchstens 700 Franken im Jahr. Den Rest übernimmt die Krankenkasse. Ein Beispiel: Bei einer Rechnung von 1000 Franken und einer Franchise von 300 Franken bezahlen Sie 300 plus 70, also 370 Franken. Die Krankenkasse übernimmt 630 Franken.',
        'spoken': 'Zerscht zahled Sie d Chöschte bis zur Höchi vo Ihrere Franchise. Vo allem, wo drüber isch, zahled Sie zäh Prozänt Sälbschtbehalt, bis höchschtens sibehundert Franke im Jahr. De Rescht übernimmt d Chrankekasse. Es Biispiil: Bi ere Rächnig vo tuusig Franke und ere Franchise vo drühundert Franke zahled Sie drühundert plus sibezg, also drühundertsibezg Franke. D Chrankekasse übernimmt sächshundertdrissg Franke.',
    },
    'calculation': {
        'display': 'Wenn die Grundversicherung die Behandlung übernimmt, gilt: Bei einer Rechnung von {bill} Franken und einer Franchise von {deductible} Franken bezahlen Sie {deductible_part} Franken an die Franchise und {copay} Franken Selbstbehalt, zusammen {you_pay} Franken. Die Krankenkasse übernimmt {insurer_pays} Franken. Das ist eine unverbindliche Schätzung aufgrund Ihrer Angaben. Massgebend ist die Abrechnung der CSS.',
        'spoken': 'Wänn d Grundversicherig d Behandlig übernimmt, gilt: Bi ere Rächnig vo {bill} Franke und ere Franchise vo {deductible} Franke zahled Sie {deductible_part} Franke a d Franchise und {copay} Franke Sälbschtbehalt, zäme {you_pay} Franke. D Chrankekasse übernimmt {insurer_pays} Franke. Das isch e unverbindlichi Schätzig uf Grund vo Ihrne Aagabe. Massgäbend isch d Abrächnig vo de CSS.',
    },
    'franchise_used_up': {
        'seed': 2,  # take picked by ear by a Swiss German speaker (4 Dec): 'Chind' does not end in a hard t
        'display': 'Ihre Franchise von {deductible} Franken ist für dieses Jahr bereits aufgebraucht. Sie bezahlen deshalb nur noch 10 Prozent Selbstbehalt, bis Sie die Obergrenze erreicht haben: 700 Franken für Erwachsene, 350 Franken für Kinder.',
        'spoken': 'Ihri Franchise vo {deductible} Franke isch für das Jahr scho ufbruucht. Drum zahled Sie nur no zäh Prozänt Sälbschtbehalt, bis Sie d Obergränze erreicht händ: sibehundert Franke für Erwachseni, drühundertfüfzg Franke für Chind.',
    },
    'treatment_date': {
        'display': 'Massgebend ist das Datum der Behandlung, nicht das Datum der Rechnung. Eine Behandlung im Dezember zählt zur Franchise dieses Jahres, auch wenn die Rechnung erst im Januar kommt.',
        'spoken': 'Massgäbend isch s Datum vo de Behandlig, nöd s Datum vo de Rächnig. E Behandlig im Dezämber zellt zur Franchise vo dem Jahr, au wänn d Rächnig erscht im Januar chunnt.',
    },
    # until 30 November of {year}
    'change_franchise_open': {
        'display': 'Eine tiefere Franchise für {next_year} muss bis zum 30. November {year} bei der CSS eintreffen. Eine höhere Franchise können Sie der CSS bis zum 31. Dezember {year} schriftlich mitteilen. Melden Sie sich am besten frühzeitig.',
        'spoken': 'Wänn Sie für {next_year} e tüüferi Franchise wänd, mues das bis am drissgischte Novämber {year} bi de CSS iitreffe. E höcheri Franchise chönd Sie de CSS bis am einedrissgischte Dezämber {year} schriftlich mälde. Mälded Sie sich am beschte früezitig.',
    },
    # 1 to 31 December of {year}; word for word from CSS-LEGAL-RULES.md
    'change_franchise_december': {
        'display': 'Eine höhere Franchise für {next_year} können Sie der CSS noch bis zum 31. Dezember {year} schriftlich mitteilen. Melden Sie sich am besten frühzeitig. Für eine tiefere Franchise ist die Frist am 30. November {year} abgelaufen. Falls Sie die Prämienmitteilung verspätet erhalten haben, fragen Sie bitte die CSS.',
        'spoken': 'E höcheri Franchise für {next_year} chönd Sie de CSS no bis am einedrissgischte Dezämber {year} schriftlich mälde. Mälded Sie sich am beschte früezitig. Für e tüüferi Franchise isch d Frischt am drissgischte Novämber {year} abgloffe. Falls Sie d Prämiemitteilig z spaat überchoo händ, fröged Sie bitte d CSS.',
    },
    'ask_franchise': {
        'display': 'Wie hoch ist Ihre Franchise?',
        'spoken': 'Wie höch isch Ihri Franchise?',
    },
    'ask_previous_costs': {
        'display': 'Wie viel haben Sie dieses Jahr schon an die Franchise und an den Selbstbehalt bezahlt? Die zwei Beträge stehen auf Ihrer letzten Abrechnung. Wenn Sie noch keine Kosten hatten, sagen Sie einfach: keine.',
        'spoken': 'Wie vill händ Sie das Jahr scho a d Franchise und a de Sälbschtbehalt zahlt? Die zwee Beträg stönd uf Ihrere letschte Abrächnig. Wänn Sie no kei Chöschte gha händ, säged Sie eifach: kei.',
    },
    'ask_treatment_date': {
        'display': 'Wann war die Behandlung?',
        'spoken': 'Wänn isch d Behandlig gsi?',
    },
    'no_recommendation': {
        'display': 'Ich empfehle keine bestimmte Franchise. Wichtig sind drei Punkte: die Prämie bei jeder Franchise, Ihre erwarteten Gesundheitskosten und wie viel Sie bei einer unerwarteten Behandlung selbst bezahlen könnten. Ich kann Ihnen alle Stufen an einem Beispiel ausrechnen. Prämien vergleichen Sie auf priminfo.ch, und die CSS berät Sie persönlich.',
        'spoken': 'Ich empfihle kei bestimmti Franchise. Wichtig sind drü Pünkt: d Prämie bi jedere Franchise, Ihri erwartete Gsundheitschöschte und wie vill Sie bi ere unerwartete Behandlig sälber chönted zahle. Ich chan Ihne alli Stufe amene Biispiil usrächne. Prämie vergliiched Sie uf Priminfo Punkt Ze Ha, und d CSS beratet Sie persönlich.',
    },
    'no_medical_advice': {
        'display': 'Das kann ich medizinisch nicht beurteilen. Bitte wenden Sie sich an eine Ärztin oder einen Arzt.',
        'spoken': 'Das chan ich medizinisch nöd beurteile. Bitte wänded Sie sich a e Ärztin oder en Arzt.',
    },
    'no_legal_advice': {
        'display': 'Ich kann Ihnen die gesetzliche Regel erklären, aber keine Rechtsberatung für Ihren Fall geben. Bitte wenden Sie sich dafür an die CSS.',
        'spoken': 'Ich chan Ihne d gsetzlichi Regle erchläre, aber kei Rächtsberatig für Ihre Fall gäh. Bitte wänded Sie sich defür a d CSS.',
    },
    'emergency': {
        'display': 'Wenn es ein Notfall sein könnte, rufen Sie 144 an.',
        'spoken': 'Wänns en Notfall chönnt sii, rüefed Sie hundertvierevierzg aa.',
    },
    'no_personal_data': {
        'display': 'Ich habe keinen Zugriff auf Ihre Abrechnungen. Bitte nennen Sie mir keine Versichertennummer und keine Rechnungsdaten. Ihre Abrechnungen finden Sie in myCSS, oder Sie fragen die CSS direkt.',
        'spoken': 'Ich ha kei Zuegriff uf Ihri Abrächnige. Bitte säged Sie mir kei Versichertenummere und kei Rächnigsdate. Ihri Abrächnige finded Sie im myCSS, oder Sie fröged diräkt d CSS.',
    },
    'no_source': {
        'display': 'Dazu habe ich keine verlässliche Quelle. Bitte fragen Sie die CSS.',
        'spoken': 'Dezue han ich kei verlässlichi Quälle. Bitte fröged Sie d CSS.',
    },
    'handover': {
        'display': 'Diese Frage kann ich nicht sicher beantworten. Bitte wenden Sie sich an eine Beraterin oder einen Berater der CSS.',
        'spoken': 'Die Fraag chan ich nöd sicher beantworte. Bitte wänded Sie sich a e Beraterin oder en Berater vo de CSS.',
    },
    'not_understood': {
        'display': 'Entschuldigung, das habe ich nicht verstanden. Können Sie es bitte wiederholen?',
        'spoken': 'Äxgüsi, das han ich nöd verstande. Chönd Sie das bitte nomal säge?',
    },
    'goodbye': {
        'display': 'Danke für Ihre Fragen. Auf Wiedersehen!',
        'spoken': 'Merci für Ihri Frage. Uf Widerluege!',
    },
}


def placeholders(template: str) -> set[str]:
    return set(re.findall(r'\{(\w+)\}', template))


def render(key: str, **values) -> dict:
    """Fill a fixed sentence. Values are whole francs or years, 0..999999 (the calculation rounds Rappen first)."""
    s = SENTENCES[key]
    need = placeholders(s['display'])
    if need != values.keys() or any(type(v) is not int for v in values.values()):
        raise ValueError(f'{key} needs int values for exactly {sorted(need)}, got {values!r}')
    return {'display': s['display'].format(**{k: str(v) for k, v in values.items()}),
            'spoken': prepare(s['spoken'].format(**{k: number_words(v) for k, v in values.items()}))}
