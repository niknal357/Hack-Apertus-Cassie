"""English text -> text the voice can read: every number, date and amount as English words.

The model garbles digits in English ("call 144" was understood in 0 of 3 takes), words it reads well.
"""
import re

from dialect_text import _LEADING_ORDINAL, _plain, _tidy

_ONES = ('zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen '
         'eighteen nineteen').split()
_TENS = 'twenty thirty forty fifty sixty seventy eighty ninety'.split()
_ORDINAL = {'one': 'first', 'two': 'second', 'three': 'third', 'five': 'fifth', 'eight': 'eighth', 'nine': 'ninth', 'twelve': 'twelfth'}
_MONTHS = 'January February March April May June July August September October November December'.split()
_MONTH = '|'.join(_MONTHS)
_NUM = r"\d{1,3}(?:['’,\u202f\xa0]\d{3})+(?!\d)|(?<!\d)\d{1,3}(?: \d{3})+(?!\d)|\d+"  # 1200, 1'200, 1,200, 1 200
_ABBREV = [(r'\be\.\s?g\.', 'for example'), (r'\bi\.\s?e\.', 'that is'), (r'\betc\.', 'et cetera'), (r'\bapprox\.', 'approximately'),
           (r'\bincl\.', 'including'), (r'\bvs\.', 'versus'), (r'\bArt\.(?=\s*\d)', 'article'), (r'\bpara\.(?=\s*\d)', 'paragraph'),
           (r'\bNo\.(?=\s*\d)', 'number'), (r'\bmax\.', 'maximum'), (r'\blit\.(?=\s*[a-z]\b)', 'letter')]
RESPELL: dict[str, str] = {'myCSS': 'my CSS', 'KVG': 'Kay Vee Gee'}  # KVG as written: German letter names, or 'cavigi'


def words(n: int) -> str:
    """370 -> 'three hundred seventy', 1500 -> 'fifteen hundred' ('one thousand five hundred' was heard as 1000 and 500)"""
    if n < 20: return _ONES[n]
    if n < 100: return _TENS[n // 10 - 2] + (f'-{_ONES[n % 10]}' if n % 10 else '')
    if 1000 < n < 2000 and n % 100 == 0: return f'{_ONES[n // 100]} hundred'
    for size, name in ((10**9, 'billion'), (10**6, 'million'), (1000, 'thousand'), (100, 'hundred')):
        if n >= size: return f'{words(n // size)} {name}' + (f' {words(n % size)}' if n % size else '')


def ordinal(n: int) -> str:
    head, sep, last = re.fullmatch(r'(.*?)([- ]?)(\w+)', words(n)).groups()
    return head + sep + (_ORDINAL.get(last) or (last[:-1] + 'ieth' if last.endswith('y') else last + 'th'))


def year(n: int) -> str:
    """2026 -> 'twenty twenty-six', 2005 -> 'two thousand five', 1996 -> 'nineteen ninety-six'"""
    if n % 1000 < 10: return words(n)
    return f'{words(n // 100)} ' + (words(n % 100) if n % 100 > 9 else f'oh {words(n % 100)}' if n % 100 else 'hundred')


def _digits(s: str) -> str:
    return ' '.join(_ONES[int(c)] for c in s if c.isdecimal())


def _number(num: str, amount: bool = False) -> str:
    """'1,200', '12.5', '007' -> words"""
    whole, _, dec = re.sub(r"['’,\u202f\xa0 ]", '', num).partition('.')
    grouped = amount or not num.partition('.')[0].isdecimal()
    if len(whole) > (12 if grouped else 6) or (len(whole) > 1 and whole[0] == '0'): out = _digits(whole)
    else: out = words(int(whole))
    return out + (f' point {_digits(dec)}' if dec else '')


def _money(num: str, cents: str | None, swiss: str | None = None) -> str:
    c = int((cents or '0').ljust(2, '0'))
    n = _number(num, True)
    out = f"{n} {swiss or ''}franc" + ('' if n == 'one' else 's')
    return out + (f' and {words(c)} centime' + ('' if c == 1 else 's') if c else '')


def _date(day: str, month: str, yr: str | None) -> str:
    return f'the {ordinal(int(day))} of {month}' + (f' {year(int(yr))}' if yr else '')


def _numeric_date(d: str, m: str, y: str, whole: str) -> str:
    return _date(d, _MONTHS[int(m) - 1], y) if 1 <= int(d) <= 31 and 1 <= int(m) <= 12 else whole


def prepare(text: str) -> str:
    """Make English text safe for the speech model. No digit is left over."""
    text = _plain(text)
    text = re.sub(r'\bBAG\b|\bbag(?=\.admin\.ch)', 'B, A, G', text)  # the Federal Office of Public Health, not a bag
    text = re.sub(r'\b([\w-]+(?:\.[\w-]+)*)\.ch\b', lambda m: m[1].replace('.', ' dot ') + ' dot C H', text)
    for pattern, full in _ABBREV:
        text = re.sub(pattern, full, text, flags=re.I)

    # phone numbers, digit by digit in their groups: 0844 277 277, +41 58 277 77 77
    text = re.sub(r'(?<![\w.])(\+|0)(\d[\d \xa0]{7,}\d)\b',
                  lambda m: ('plus ' if m[1] == '+' else '') + ', '.join(_digits(g) for g in (m[0].lstrip('+')).split()), text)

    # dates: 30 November 2026, the 30th of November, November 30, 2026, 30.11.2026, 2026-11-30
    text = re.sub(r'\b(\d{4})-(\d\d)-(\d\d)\b', lambda m: _numeric_date(m[3], m[2], m[1], m[0]), text)
    text = re.sub(r'\b(\d{1,2})\.(\d{1,2})\.(\d{4})\b', lambda m: _numeric_date(m[1], m[2], m[3], m[0]), text)
    text = re.sub(rf'\b(?:the )?([12]?\d|3[01])(?:st|nd|rd|th)?\.? (?:of )?({_MONTH})\b(?:,? (\d{{4}})\b)?', lambda m: _date(m[1], m[2], m[3]) if int(m[1]) else m[0], text)
    text = re.sub(rf"\b({_MONTH}) ([12]?\d|3[01])(?:st|nd|rd|th)?\b(?!['’.]?\d)(?:,? (\d{{4}})\b)?", lambda m: _date(m[2], m[1], m[3]) if int(m[2]) else m[0], text)
    text = re.sub(r'\b(\d{1,3})(?:st|nd|rd|th)\b', lambda m: ordinal(int(m[1])), text)
    text = re.sub(_LEADING_ORDINAL, lambda m: ordinal(int(m[1])).capitalize() + ' ', text)  # 3. pillar

    text = re.sub(r"(?<=\d)\s+[-–]\s+(?=[\d'’.,]+\s*=)", ' minus ', text)  # 1000 - 300 = 700
    text = re.sub(r'(?<=\d)(\s?%|\s?[ap]m)?\s*[-–]\s*(?=\d)', r'\1 to ', text)  # 300-2500, 10%-40%, 8am-6pm
    text = re.sub(r"(?<![\w.,'’])[-−–]\s?(?=\d)", ' minus ', text)
    text = re.sub(r'\b([01]?\d|2[0-3]):([0-5]\d)\b',
                  lambda m: words(int(m[1])) + (f" {'oh ' if int(m[2]) < 10 else ''}{words(int(m[2]))}" if int(m[2]) else " o'clock"), text)
    text = re.sub(r'(?<=\d)\s?([ap])\.?m\b\.?(?!\w)', lambda m: f' {m[1].upper()}M', text)
    text = re.sub(r'\s?/\s?(year|month|week|day|person)\b', r' per \1', text)

    # amounts: CHF 1'200.50, CHF 300.-, 370.50 francs, 480 francs 35
    cents = r'(?:[.,](\d{1,2})(?!\d)|\.[-–]{1,2})?'
    text = re.sub(rf'\b(?:CHF|Fr\.)\s*((?:{_NUM})(?:\.\d+)?) (million|billion)\b', lambda m: f'{_number(m[1])} {m[2]} francs', text)
    text = re.sub(rf'\b(?:CHF|SFr\.|Fr\.)\s*({_NUM}){cents}', lambda m: _money(m[1], m[2]), text)
    text = re.sub(rf'\b({_NUM}) francs? (\d\d)\b(?!\s*(?:%|percent)|[\'’.,]?\d)', lambda m: _money(m[1], m[2]), text)
    text = re.sub(rf"(?<![\d.,'’])({_NUM}){cents}\s*(?:CHF|(Swiss )?francs?)\b", lambda m: _money(m[1], m[2], m[3]), text)
    text = re.sub(r'\bCHF\b', 'francs', text)

    text = re.sub(r'(?<=\d)\s*%', ' percent', text)
    # what is left after the amounts: emergency numbers (112, 117, 118, 143, 144, 145, 147) digit by digit, then years
    text = re.sub(r"(?<![\w.,'’])(11[278]|14[3457])(?![\w'’]|-\w|[.,]\d|\s*percent)", lambda m: ', '.join(_digits(m[0]).split()), text)
    text = re.sub(r"(?<![\d.,'’])((?:19|20)\d\d)(?![\d%]|['’.,]\d|\s*percent)", lambda m: year(int(m[1])), text)
    text = re.sub(r'(?<=\d)([a-z])\b', r' \1', text)  # article 104a
    text = re.sub(rf'(?:{_NUM})(?:\.\d+)?', lambda m: _number(m[0]), text)
    for sym, word in (('&', 'and'), ('+', 'plus'), ('=', 'equals'), ('§', 'section')):
        text = text.replace(sym, f' {word} ')
    return _tidy(text, RESPELL)
