"""Italian text -> text the voice can read: every number, date and amount as Italian words.

The model garbles digits in Italian too ("CHF 1'234.50" was understood in 0 of 3 takes, "1.1.2027" in 0 of 3), words it
reads well (no number misheard in 73 clips). Swiss amounts (1'234.50) and Italian ones (1.234,50) are both understood.
"""
import re

from dialect_text import _LEADING_ORDINAL, _plain, _tidy

_ONES = ('zero uno due tre quattro cinque sei sette otto nove dieci undici dodici tredici quattordici quindici sedici '
         'diciassette diciotto diciannove').split()
_TENS = 'venti trenta quaranta cinquanta sessanta settanta ottanta novanta'.split()
_MONTHS = 'gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre'.split()
_MONTH = '|'.join(_MONTHS)
# 1200, 1'200, 1.200 (a dot before exactly three digits groups thousands; 1.5 is a decimal)
# a plain space groups too (2 500), only before exactly three digits: "Art. 64 2 500" stays two numbers
_NUM = r"(?<!\d)\d{1,3}(?:(?:['’  \xa0]|\.(?=\d{3}(?!\d)))\d{3})+(?!\d)|\d+"
_DEC = r"(?:[.,]\d+(?!['’]?\d))?"
_ABBREV = [(r'\becc\.', 'eccetera'), (r'\bca\.(?=\s*\d)', 'circa'), (r'\bart\.(?=\s*\d)', 'articolo'), (r'\bcpv\.(?=\s*\d)', 'capoverso'),
           (r'\bn\.(?=\s*\d)', 'numero'), (r'\bp\.\s?es\.', 'per esempio'), (r'\bincl\.', 'incluso'),
           (r'\bmax\.', 'massimo'), (r'\b(?:lett|lit)\.(?=\s*[a-z]\b)', 'lettera')]
_PER = {'anno': "all'anno", 'mese': 'al mese', 'settimana': 'alla settimana', 'giorno': 'al giorno', 'persona': 'a persona'}
RESPELL: dict[str, str] = {'myCSS': 'my ci esse esse', 'CSS': 'ci esse esse', 'UFSP': 'u effe esse pi', 'LAMal': 'Lamal'}


def words(n: int) -> str:
    """23 -> 'ventitré', 1998 -> 'millenovecentonovantotto', 2500000 -> 'due milioni cinquecentomila'"""
    if n < 20: return _ONES[n]
    if n < 100:
        t, u = _TENS[n // 10 - 2], n % 10
        return (t[:-1] if u in (1, 8) else t) + ('tré' if u == 3 else _ONES[u] if u else '')  # ventuno, ventotto, ventitré
    if n < 1000:
        r = words(n % 100) if n % 100 else ''
        return ('' if n < 200 else _ONES[n // 100]) + ('cent' if r[:1] == 'o' else 'cento') + r  # centotto, trecentottanta
    if n < 10**6: return ('mille' if n < 2000 else words(n // 1000) + 'mila') + (words(n % 1000) if n % 1000 else '')
    for size, one, many in ((10**9, 'un miliardo', 'miliardi'), (10**6, 'un milione', 'milioni')):
        if n >= size:
            return (one if n < 2 * size else f'{words(n // size)} {many}') + (f' {words(n % size)}' if n % size else '')


def _digits(s: str) -> str:
    return ' '.join(_ONES[int(c)] for c in s if c.isdecimal())


def _number(num: str, amount: bool = False) -> str:
    """"1'200", '1.200', '12.5', '4,4', '007' -> words"""
    m = re.fullmatch(rf'({_NUM})(?:[.,](\d+))?', num)
    whole, dec = re.sub(r"['’.  \xa0]", '', m[1]), m[2]
    grouped = amount or not m[1].isdecimal()
    out = _digits(whole) if len(whole) > (12 if grouped else 6) or (len(whole) > 1 and whole[0] == '0') else words(int(whole))
    return out + (f' virgola {_digits(dec)}' if dec else '')


def _money(num: str, cents: str | None) -> str:
    c = int((cents or '0').ljust(2, '0'))
    n = _number(num, True)
    out = 'un franco' if n == 'uno' else f"{n}{' di' if n.endswith(('milione', 'milioni', 'miliardo', 'miliardi')) else ''} franchi"
    return out + (f" e {'un centesimo' if c == 1 else words(c) + ' centesimi'}" if c else '')


def _ordinal(n: int, fem: bool) -> str:
    """2 -> 'secondo', 21 -> 'ventunesimo', 23 -> 'ventitreesimo'; fem: 'seconda'"""
    if 1 <= n <= 10:
        w = 'primo secondo terzo quarto quinto sesto settimo ottavo nono decimo'.split()[n - 1]
    else:
        c = words(n)
        w = (c if c.endswith('sei') else c[:-1] + 'e' if c.endswith('tré') else c[:-1]) + 'esimo'
    return w[:-1] + 'a' if fem else w


_MASC_A = {'problema', 'sistema', 'programma', 'tema', 'schema', 'clima', 'diploma', 'cinema', 'dramma'}
_NOT_NOUN = {'per', 'con', 'tra', 'fra', 'del', 'dal', 'nel', 'sul', 'dei', 'dai', 'nei', 'sui', 'che', 'non', 'più', 'meno',
             'alla', 'alle', 'allo', 'agli', 'dalla', 'dalle', 'dallo', 'dagli', 'della', 'delle', 'dello', 'degli',
             'nella', 'nelle', 'nello', 'negli', 'sulla', 'sulle', 'sullo', 'sugli', 'oppure', 'circa', 'anche', 'virgola'}


def _one(noun: str) -> str:
    """'1' before a noun: 'una ', "un'", 'uno ' or 'un '.
    shortcut: gender guessed from the ending (-a, -ione, -tà, -tù = feminine), wrong for 'notte', 'parte'; add exceptions as they show up."""
    w = noun.lower()
    if w in _NOT_NOUN: return 'uno '
    if w.endswith(('a', 'ione', 'tà', 'tù')) and w not in _MASC_A:
        return "un'" if w[0] in 'aeiouàèéìòù' else 'una '
    return 'uno ' if re.match(r's[^aeiouàèéìòù]|z|gn|ps|pn|x|y', w) else 'un '


def _date(day: str, month: str, yr: str | None) -> str:
    return ('primo' if int(day) == 1 else words(int(day))) + f' {month}' + (f' {words(int(yr))}' if yr else '')


def _numeric_date(d: str, m: str, y: str, whole: str) -> str:
    return _date(d, _MONTHS[int(m) - 1], y) if 1 <= int(d) <= 31 and 1 <= int(m) <= 12 else whole


def prepare(text: str) -> str:
    """Make Italian text safe for the speech model. No digit is left over."""
    text = _plain(text)
    text = re.sub(r'\b([\w-]+(?:\.[\w-]+)*)\.ch\b', lambda m: m[1].replace('.', ' punto ') + ' punto ci acca', text)
    for pattern, full in _ABBREV:
        text = re.sub(pattern, full, text, flags=re.I)

    # phone numbers, digit by digit in their groups: 0844 277 277, +41 58 277 77 77
    text = re.sub(r'(?<![\w.])(\+|0)(\d[\d \xa0]{7,}\d)\b',
                  lambda m: ('più ' if m[1] == '+' else '') + ', '.join(_digits(g) for g in m[0].lstrip('+').split()), text)

    # dates: 1.1.2027, 2027-01-01, 1° gennaio, 30 novembre 2026
    text = re.sub(r'\b(\d{4})-(\d\d)-(\d\d)\b', lambda m: _numeric_date(m[3], m[2], m[1], m[0]), text)
    text = re.sub(r'\b(\d{1,2})\.(\d{1,2})\.(\d{4})\b', lambda m: _numeric_date(m[1], m[2], m[3], m[0]), text)
    text = re.sub(rf'\b([12]?\d|3[01])(?:°|º)? ({_MONTH})\b(?: (\d{{4}})\b)?', lambda m: _date(m[1], m[2], m[3]) if int(m[1]) else m[0], text)
    # article sub-numbers are not ordinals: art. 64a LAMal, art. 38a e 39a -> articolo sessantaquattro a
    text = re.sub(r'\b(?i:articolo|capoverso) \d+[a-z]\b(?:(?:,| e| o) \d+[a-z]?\b)*',
                  lambda m: re.sub(r'(?<=\d)(?=[a-z])', ' ', m[0]), text)
    # ordinals: 2° pilastro, 3ª fattura, 3a fattura (but "pilastro 3a" is the pillar's name, read as written)
    text = re.sub(r"(?<![\w.,'’])(?<!pilastro )([1-9]\d{0,3})(?:([°º])|(ª)|([oa])(?= [^\W\d_]))(?!\w)",
                  lambda m: _ordinal(int(m[1]), bool(m[3]) or m[4] == 'a'), text)
    text = re.sub(_LEADING_ORDINAL, lambda m: _ordinal(int(m[1]), False).capitalize() + ' ', text)  # 3. pilastro

    text = re.sub(r"(?<=\d)\s+[-–]\s+(?=[\d'’.,]+\s*=)", ' meno ', text)  # 1000 - 300 = 700
    text = re.sub(r'(?<=\d)(\s?%)?\s*[-–]\s*(?=\d)', r'\1 a ', text)  # 300-2500, 10%-40%
    text = re.sub(r"(?<![\w.,'’])[-−–]\s?(?=\d)", ' meno ', text)
    text = re.sub(r'\b([01]?\d|2[0-3]):([0-5]\d)\b', lambda m: words(int(m[1])) + (f' e {words(int(m[2]))}' if int(m[2]) else ''), text)
    text = re.sub(r'\s?/\s?(anno|mese|settimana|giorno|persona)\b', lambda m: ' ' + _PER[m[1]], text)

    # amounts: CHF 1'234.50, CHF 300.–, Fr. 45, 370.50 franchi, 1.234,50 CHF
    cents = r"(?:[.,](\d{1,2})(?!['’]?\d)|\.[-–]{1,2})?"
    text = re.sub(rf'\b(?:CHF|Fr\.)\s*((?:{_NUM}){_DEC}) (milioni|miliardi)\b', lambda m: f'{_number(m[1])} {m[2]} di franchi', text)
    text = re.sub(rf'\b(?:CHF|SFr\.|Fr\.)\s*({_NUM}){cents}', lambda m: _money(m[1], m[2]), text)
    text = re.sub(rf"(?<![\d.,'’])({_NUM}){cents}\s*(?:CHF|franchi\b|franco\b)", lambda m: _money(m[1], m[2]), text)
    text = re.sub(rf"(?<![\d.,'’])({_NUM})\.[-–]{{1,2}}", lambda m: _money(m[1], None), text)  # 300.– is always francs
    text = re.sub(r'\bCHF\b', 'franchi', text)

    text = re.sub(r'(?<=\d)\s*%', ' per cento', text)
    text = re.sub(r'(?<=\d)(?=[^\W\d_])', ' ', text)  # pilastro 3a -> tre a, not "trea"
    text = re.sub(r"(?<![\w.,'’])1 (?=([^\W\d_]{3,}))", lambda m: _one(m[1]), text)  # una franchigia, un anno, un'ora
    text = re.sub(rf'(?:{_NUM}){_DEC}', lambda m: _number(m[0]), text)
    for sym, word in (('&', 'e'), ('+', 'più'), ('=', 'uguale a'), ('§', 'paragrafo')):
        text = text.replace(sym, f' {word} ')
    return _tidy(text, RESPELL)
