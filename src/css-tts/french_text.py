"""French text -> text the voice can read: every number, date and amount as French words, the way Switzerland counts.

The model garbles digits in French ("CHF 1'000" came out as "CHF un blimp"), words it reads well.
"""
import re

from dialect_text import _LEADING_ORDINAL, _plain, _tidy

_ONES = 'zéro un deux trois quatre cinq six sept huit neuf dix onze douze treize quatorze quinze seize'.split()
_TENS = 'vingt trente quarante cinquante soixante septante quatre-vingt nonante'.split()  # 80 as in Geneva and Neuchâtel: "huitante" was heard as 8
_MONTHS = 'janvier février mars avril mai juin juillet août septembre octobre novembre décembre'.split()
_MONTH = '|'.join(_MONTHS)
_NUM = r"\d{1,3}(?:[' ]\d{3})+(?!\d)|\d{1,3}(?:\.\d{3})+(?!\d)|\d+"  # 1200, 1'200, 1 200, 1.200
_FEMININE = r'(?:semaine|année|journée|heure|minute|seconde|fois|personne|facture|franchise|prime|consultation|séance|nuit)s?\b'
_LOWER = r'(?=\s*[a-zà-ÿ\d(,;])'  # the sentence goes on: the dot belongs to the abbreviation alone
_ABBREV = [(r'\b[Pp]\.\s?ex\.', 'par exemple'), (r"\b[Cc]\.?-à-d\.", "c'est-à-dire"), (rf'\betc\.{_LOWER}', 'et cetera'),
           (r'\betc\b', 'et cetera'), (r'\b[Ee]nv\.', 'environ'), (r'\by c\.', 'y compris'), (r'\b[Mm]ax\.', 'maximum'),
           (r'\b[Mm]in\.(?=\s*\d)', 'minimum'), (r'\b[Aa]rt\.(?=\s*\d)', 'article'), (r'\bal\.(?=\s*\d)', 'alinéa'),
           (r'\b(?:let|lit)\.(?=\s*[a-z]\b)', 'lettre'), (r'\b[Nn](?:°|º|o\.?)(?=\s*\d)', 'numéro '),
           (r'\bM\.(?=\s*[A-ZÀ-Ý])', 'Monsieur'), (r'\bMme\b', 'Madame'), (r'\bDr\.?(?=\s*[A-ZÀ-Ý])', 'Docteur')]
RESPELL: dict[str, str] = {'quote-part': 'quote part'}  # with the hyphen more often heard as "quoi de part", "coût de part" (5 of 12 takes, now 2)


def words(n: int) -> str:
    """370 -> 'trois cent septante', 1291 -> 'mille deux cent nonante et un'"""
    if n < 17: return _ONES[n]
    if n < 20: return f'dix-{_ONES[n - 10]}'
    if n == 80: return 'quatre-vingts'
    if n < 100: return _TENS[n // 10 - 2] + (' et un' if n % 10 == 1 and n != 81 else f'-{_ONES[n % 10]}' if n % 10 else '')
    for size, name in ((10**9, 'milliard'), (10**6, 'million'), (1000, 'mille'), (100, 'cent')):
        if n >= size:
            k, rest = divmod(n, size)
            head = '' if k == 1 and size <= 1000 else words(k) + ' '
            if size == 1000: head = re.sub(r'(cent|vingt)s $', r'\1 ', head)  # deux cent mille, quatre-vingt mille
            plural = 's' if k > 1 and size != 1000 and (size > 1000 or not rest) else ''  # deux cents, deux cent dix
            return head + name + plural + (f' {words(rest)}' if rest else '')


def ordinal(n: int) -> str:
    if n == 1: return 'premier'
    w = re.sub('(cent|vingt)s$', r'\1', words(n))
    return (w[:-1] + 'v' if w.endswith('neuf') else w + 'u' if w.endswith('cinq') else w.removesuffix('e')) + 'ième'


def _digits(s: str) -> str:
    return ' '.join(_ONES[int(c)] for c in s if c.isdecimal())


def _number(num: str, amount: bool = False) -> str:
    """"1'200", '12,5', '007' -> words"""
    grouped = amount or bool(re.match(r"\d{1,3}(?:[.' ]\d{3})+(?!\d)", num))
    if re.fullmatch(r'\d{1,3}(?:\.\d{3})+', num): num = num.replace('.', '')
    whole, _, dec = re.sub(r"[' ]", '', num).replace(',', '.').partition('.')
    out = _digits(whole) if len(whole) > (12 if grouped else 6) or (len(whole) > 1 and whole[0] == '0') else words(int(whole))
    return out + (f' virgule {_digits(dec)}' if dec else '')


def _money(num: str, cents: str | None) -> str:
    c = int((cents or '0').ljust(2, '0'))
    n = _number(num, True)
    out = n + (' de' if re.search(r'(?:million|milliard)s?$', n) else '') + (' franc' if n in ('zéro', 'un') else ' francs')
    return out + (f' et {words(c)} centime' + ('' if c == 1 else 's') if c else '')


def _date(d: str, month: str, y: str | None, whole: str) -> str:
    if not 1 <= int(d) <= 31 or (month.isdecimal() and not 1 <= int(month) <= 12): return whole
    return f"{'premier' if int(d) == 1 else words(int(d))} {_MONTHS[int(month) - 1] if month.isdecimal() else month}" + (f' {words(int(y))}' if y else '')


def _time(h: str, m: str | None) -> str:
    n = int(h)
    return words(n) + ('e' if n % 10 == 1 and n != 11 else '') + (' heure' if n < 2 else ' heures') + (f' {words(int(m))}' if m and int(m) else '')


def prepare(text: str) -> str:
    """Make French text safe for the speech model. No digit is left over."""
    text = re.sub('[\xa0  ]', ' ', text).replace('’', "'")
    text = re.sub(r'[«»“”„"]', ' ', _plain(text))  # a closing quote after the dot would open the next sentence
    text = re.sub(r'\bbag(?=\.admin\.ch)', 'B, A, G', text)
    text = re.sub(r'\b([\w-]+(?:\.[\w-]+)*)\.ch\b', lambda m: m[1].replace('.', ' point ') + ' point C H', text)
    for pattern, full in _ABBREV:
        text = re.sub(pattern, full, text)

    # phone numbers, digit by digit in their groups: 0844 277 277, +41 58 277 77 77. 144 stays "cent quarante-quatre", as people say it
    text = re.sub(r'(?<![\w.,\'])(\+|0)(\d[\d ]{7,}\d)\b',
                  lambda m: ('plus ' if m[1] == '+' else '') + ', '.join(_digits(g) for g in m[0].lstrip('+').split()), text)

    # dates: 31 décembre 2026, 1er janvier, 30.11.2026, 2026-11-30
    text = re.sub(r'\b(\d{4})-(\d\d)-(\d\d)\b', lambda m: _date(m[3], m[2], m[1], m[0]), text)
    text = re.sub(r'\b(\d{1,2})\.(\d{1,2})\.(\d{4})\b', lambda m: _date(m[1], m[2], m[3], m[0]), text)
    text = re.sub(rf'\b(\d{{1,2}})(?:er|\.)? ({_MONTH})\b(?: (\d{{4}})\b)?', lambda m: _date(m[1], m[2], m[3], m[0]), text)
    text = re.sub(r'\b1(?:re|ère)\b', 'première', text)
    text = re.sub(r'\b(\d{1,3})(?:er|e|ème|ième)\b', lambda m: ordinal(int(m[1])), text)
    text = re.sub(_LEADING_ORDINAL, lambda m: ordinal(int(m[1])).capitalize() + ' ', text)  # 3. pilier

    text = re.sub(r"(?<=\d)\s+[-–]\s+(?=[\d'.,]+\s*=)", ' moins ', text)  # 1000 - 300 = 700
    text = re.sub(r'(?<=\d)(\s?%|\s?h)?\s*[-–]\s*(?=\d)', r'\1 à ', text)  # 300-2500, 10%-40%, 8h-18h
    text = re.sub(r"(?<![\w.,'])[-−–]\s?(?=\d)", ' moins ', text)
    text = re.sub(r'\b([01]?\d|2[0-3])(?: ?h ?|:)([0-5]\d)\b', lambda m: _time(m[1], m[2]), text)
    text = re.sub(r'\b([01]?\d|2[0-4]) ?h\b', lambda m: _time(m[1], None), text)
    text = re.sub(r'\s?/\s?(an|année|mois|semaine|jour|personne)\b', r' par \1', text)

    # amounts: CHF 1'200.50, CHF 300.-, 1 275,50 francs, 480 francs 35, 370 fr.
    cents = r'(?:[.,](\d{1,2})(?!\d)|\.[-–]{1,2})?'
    text = re.sub(rf'\b(?:CHF|S?[Ff]r\.) ?((?:{_NUM})(?:[.,]\d+)?) (millions?|milliards?)\b', lambda m: f'{_number(m[1])} {m[2]} de francs', text)
    text = re.sub(rf'\b(?:CHF|S?[Ff]r\.) ?({_NUM}){cents}', lambda m: _money(m[1], m[2]), text)
    text = re.sub(rf"\b({_NUM}) francs? (\d\d)\b(?!\s*(?:%|pour cent)|['.,]?\d)", lambda m: _money(m[1], m[2]), text)
    text = re.sub(rf"(?<![\d.,'])({_NUM}){cents} ?(?:CHF\b|francs?\b|[Ff]r\.{_LOWER}|[Ff]r\b)", lambda m: _money(m[1], m[2]), text)
    text = re.sub(r'\bCHF\b', 'francs', text)

    text = re.sub(r'(?<=\d) (?=LAMal\b)', ' de la ', text)  # "alinéa deux LAMal" was heard as "alinéa de LAMal"
    text = re.sub(r'(?<=\d)\s*%', ' pour cent', text)
    text = re.sub(rf'\b({_NUM})(?= {_FEMININE})', lambda m: re.sub(r'\bun$', 'une', _number(m[1])), text)  # une semaine
    text = re.sub(r'(?<=\d)([a-z])\b', r' \1', text)  # article 104a
    text = re.sub(rf'(?:{_NUM})(?:[.,]\d+)?', lambda m: _number(m[0]), text)
    for sym, word in (('&', 'et'), ('+', 'plus'), ('=', 'égale'), ('§', 'paragraphe')):
        text = text.replace(sym, f' {word} ')
    return _tidy(text, RESPELL)
