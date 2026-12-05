"""Standard German -> a Swiss German dialect for the voice. Stand-in until the team's fine-tuned translator (translation/) has weights:
Apertus translates each sentence with the most similar pairs from translation/data_gen as examples.
What differs per dialect is in dialects/<code>.json. Check them all: python dialect.py"""
import json
import math
import re
from collections import Counter
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[1] / "translation" / "data_gen"
CODES = tuple(sorted(p.stem for p in (HERE / "dialects").glob("*.json")))
# css-tts voice per dialect (css-tts/voices/<name>): its accent is copied, so Bern needs a Bernese speaker.
# Other dialects send no voice and get the service's default (css-lu): Basel and Zurich too speak with the Lucerne accent until
# they have a speaker of their own (css-tts/README.md, "Basel and Zurich voices"). A service without the voice answers 404: callers retry without it.
VOICE = {"be": "css-be"}
NEG_DE = re.compile(r"\b(nicht|nichts|kein\w*|nie|niemals|niemand\w*|ohne|weder)\b", re.I)
LESS = re.compile(r"\b(w[eäi]n[ie]g\w*|minder\w*)", re.I)  # weniger, wäniger, minder


@lru_cache(None)
def spec(d: str) -> dict:
    """name, place and hint for the prompt; neg: its words for 'not'; leftovers: Standard German words the small model often
    leaves in -> the dialect spelling; phrases: fixed sentences that must not depend on a model; numbers: its number words."""
    if d not in CODES:
        raise ValueError(f"unknown dialect {d!r}; use one of {CODES}")
    return json.loads((HERE / "dialects" / f"{d}.json").read_text(encoding="utf-8"))


def system(d: str) -> str:
    s = spec(d)
    return (f"Übersetze ins {s['name']}e, so wie man es in {s['place']} spricht. Gleicher Inhalt, gleiche Anrede (du oder Sie), "
            f"nichts weglassen, nichts dazu. Zahlen bleiben Ziffern. Antworte nur mit der Übersetzung. {s['hint']}").strip()


def swap_leftovers(out: str, d: str) -> str:
    left = spec(d)["leftovers"]

    def swap(m: re.Match) -> str:
        # a capital inside a sentence is a noun: "Bei" there is a leg, not "bei"
        starts = not out[:m.start()].rstrip() or out[:m.start()].rstrip()[-1] in ".!?:"
        new = left.get(m[0]) or (left.get(m[0].lower()) if starts else None)
        return m[0] if not new else new[0].upper() + new[1:] if m[0][0].isupper() else new
    return re.sub(r"[A-Za-zÄÖÜäöü]+", swap, out)


def number_words(n: int, d: str) -> str:
    s = spec(d)["numbers"]
    if n < 20:
        return s["ones"][n]
    if n < 100:
        t, o = s["tens"][n // 10 - 2], n % 10
        return t if not o else s["compound"][o - 1] + (s["before_vowel"] if t[0] in "aäeioöuü" else "") + t  # einenachzg
    if n < 1000 or 1100 <= n < 2000:  # 1500 -> füfzähhundert, as css-tts says it: the voice's "tuusigfüfhundert" is misheard
        h, r = divmod(n, 100)
        return (s["ones"][h] if h > 1 else "") + s["hundred"] + (number_words(r, d) if r else "")
    th, r = divmod(n, 1000)
    return (number_words(th, d) if th > 1 else "") + s["thousand"] + (number_words(r, d) if r else "")


@lru_cache(None)
def voice_numbers(d: str) -> dict | None:
    """The dialect's number words for css-tts's "numbers" field, in the voice spelling (for_voice) that the words of
    spell_numbers get too. None for Zurich: css-tts's own words are Zurich's. Read only, it is shared."""
    # shortcut: respelled word by word, so css-tts says "sächste" and "sächstuusig" (6., CHF 6000.50) where for_voice on the
    # whole word gives "sähхste", "sähхstuusig"; settle which of the two is right in for_voice when it is heard.
    n = spec(d)["numbers"]
    return n and {k: [for_voice(w, d) for w in v] if isinstance(v, list) else for_voice(v, d) for k, v in n.items()}


# Whole numbers that stand alone (370 Franke, CHF 370, 1'000, 10 000) are spelled here; decimals, dates, ordinals, times, millions
# and "10 %" stay digits, and css-tts spells them with the dialect's words sent along as "numbers" (voice_numbers).
_WHOLE = re.compile(r"(?<![\w.,:'’])(?<!CHF )(?<!Fr\. )(\d{1,3}(?:['’]\d{3})+|\d{1,3}(?: \d{3})+(?!\d)|\d+)"
                    r"(?![\w:'’]|[.,]\d|\.\s?\w|\.[-–]|\s*%|\s*(?:Mio\b|Million))")
# css-tts reads these from the digits (300–2500 -> bis), so they must run before the digits become words here
_BEFORE_WORDS = [(re.compile(r"(?<=\d)\s+[-–]\s+(?=[\d'’.]+\s*=)"), " minus "),  # 1000 - 300 = 700
                 (re.compile(r"(?<=\d)%?\s*[-–]\s*(?=\d)"), " bis "),  # 300–2500, 10%-40%
                 (re.compile(r"\bArt\.(?=\s*\d)"), "Artikel"), (re.compile(r"\bAbs\.(?=\s*\d)"), "Absatz"),
                 (re.compile(r"\bNr\.(?=\s*\d)"), "Nummer"),
                 # whole amounts only: CHF 3700 -> 3700 Franke; CHF 12.50 stays for css-tts
                 (re.compile(r"\b(?:CHF|Fr\.)\s*(\d{1,3}(?:['’ ]\d{3})+|\d+)(?:\.[-–]{1,2})?(?![\d'’]|[.,]\d|\s*(?:Mio\b|Million))"),
                  r"\1 Franke")]
_YEAR = re.compile(r"(\b(?i:seit|Jahrgang|Jahr|Jahre|im|anno)\s+)(1[1-9]\d\d)\b(?!\s*(?:Franke|Franken|CHF|Fr\.|Rappe|%|Prozent))")


def spell_numbers(out: str, d: str) -> str:
    """Whole numbers as words of the dialect, for the voice; css-tts spells the other number forms with voice_numbers(d).
    Zurich has no table: css-tts's own number words are Zurich's."""
    if not spec(d)["numbers"]:
        return out

    for rule, new in _BEFORE_WORDS:
        out = rule.sub(new, out)
    out = _YEAR.sub(lambda m: m[1] + number_words(int(m[2]) // 100, d) + spec(d)["numbers"]["hundred"]
                    + (number_words(int(m[2]) % 100, d) if int(m[2]) % 100 else ""), out)  # seit 1996: nünzähhundert...

    def words(m: re.Match) -> str:
        digits = re.sub(r"\D", "", m[0])
        return m[0] if len(digits) > 5 or (digits[0] == "0" and len(digits) > 1) else number_words(int(digits), d)
    return _WHOLE.sub(words, out)


def _words(s: str) -> set[str]:
    return set(re.findall(r"[a-zäöüéèà]+", s.lower()))


def words_heard(said: str, heard: str) -> float:
    """Share of the sentence's words the speech-to-text wrote down. Numbers: read them in the table, it writes them as words."""
    said, heard = _words(said), _words(heard)
    return round(len(said & heard) / len(said), 2)


@lru_cache(None)
def _pairs(d: str) -> tuple[list[tuple[str, str]], list[set[str]], Counter]:
    rows = lambda pattern: (json.loads(line) for f in sorted(DATA.glob(pattern)) for line in f.read_text(encoding="utf-8").splitlines())
    de = {r["id"]: r["de"] for r in rows("sources*.jsonl")}
    pairs = list(dict.fromkeys((de[r["id"]], r["gsw"]) for r in rows(f"out/{d}*.jsonl") if r["id"] in de))
    words = [_words(a) for a, _ in pairs]
    return pairs, words, Counter(w for s in words for w in s)


def messages(text: str, d: str, k: int = 10) -> list[dict]:
    """The k most similar example pairs as a chat, then the sentence."""
    pairs, words, freq = _pairs(d)
    if not pairs:
        raise RuntimeError(f"no example pairs for {d} in {DATA}")
    query = _words(text)
    score = [sum(math.log(len(pairs) / (1 + freq[w])) for w in query & s) / math.sqrt(len(s) + 4) for s in words]
    best = sorted(range(len(pairs)), key=score.__getitem__)[-k:]
    chat = [m for i in best for m in ({"role": "user", "content": pairs[i][0]}, {"role": "assistant", "content": pairs[i][1]})]
    return [*chat, {"role": "user", "content": text}]


def _numbers(s: str) -> Counter:
    return Counter(re.findall(r"\d+(?:[.,]\d+)*", re.sub(r"(?<=\d)['’](?=\d)", "", s)))


def same_facts(de: str, out: str, d: str) -> bool:
    """No number changed, no 'not' lost or added, no 'less' turned into 'more', nothing left out or rambled on."""
    neg = re.compile(r"\b(" + "|".join(spec(d)["neg"]) + r")\b", re.I)
    nots, said = len(NEG_DE.findall(de)), len(neg.findall(out))
    return (_numbers(de) == _numbers(out) and (said >= nots if nots else not said) and bool(LESS.search(de)) <= bool(LESS.search(out))
            and "\n" not in out and 0.5 * len(de) < len(out) < 1.6 * len(de) + 15)


def check(d: str) -> None:
    """The dialect's file is complete and usable. Run at the start, so that a broken file never shows up in mid-answer."""
    s, zh = spec(d), spec("zh")
    assert s.keys() == zh.keys() and all(s[k] for k in ("name", "place", "neg", "leftovers")), d
    assert s["phrases"].keys() == zh["phrases"].keys() and all(s["phrases"].values()), d
    n = s["numbers"]
    assert not n or (len(n["ones"]), len(n["tens"]), len(n["compound"]), *map(bool, (n["hundred"], n["thousand"]))) == (20, 8, 9, True, True), d
    assert not n or isinstance(n["before_vowel"], str), d
    assert not re.search(r"\d", "".join(s["phrases"].values())) and "\n" not in json.dumps(s, ensure_ascii=False), d
    assert _pairs(d)[0] and same_facts("Das zahlt die CSS nicht.", f"Das zahlt d CSS {s['neg'][0]}.", d), d
    assert not same_facts("Das zahlt die CSS.", f"Das zahlt d CSS {s['neg'][0]}.", d), d
    swap_leftovers(spell_numbers("21, 87 und 2500 Franke", d), d)


# The voice reads dialect spelling by Standard German and English rules: "Chind" started with "sh", "ich" had the soft ch.
# These spellings are for the voice only, nobody sees them. Measured on css-tts takes (css-speech-test/ch-sound, 4 Dec):
# "Chind" starts with the back ch in 15 of 16 (5 before); ch after a front vowel is the back ch in about half (15% before).
# shortcut: ch after a consonant (Milch, durch) and the hard t at the end of "Chind" stay; respell them when a spelling is found.
_VOICE = [(re.compile(r"(?<![^\W\d_])Ch(?=[aeiouäöüyrl])"), "ch"),  # the token " Ch" belongs to English and French words
          (re.compile(r"\b([Dd])r\b(?!\.)"), r"\1er"),  # the article "vo dr CSS" was read as "Doktor CSS"; "Dr. Müller" stays one
          (re.compile(r"(?<=s)(?=ch[oö]scht)"), " "),  # Behandligschöschte: joined, the voice says a real "sch"
          (re.compile(r"(?:(?<=[ieäöüyIEÄÖÜY])|(?<=[eEäÄ]u))ch(?!s(?!ch|t))"), "hх")]  # х is Cyrillic; not "chs" = ks (sächs), but höchstens


# Bern only, measured with the speech-to-text (5 Dec, 3 voices x 5 takes x 7 words): säuber, mäude, Gäut were understood in 84 of
# 105 as "äou", and in 103 with the l, as it is also said in the city (sälber). Any other "äu" (schnäu) is said as "äou".
# "Ching" is said "tsching" in every spelling tried, so the voice says "Chind".
# shortcut: say "Ching" when a voice can; the screen already shows it.
# "Öich" stays as written: respelled "Öihх" the voice breaks the word in two (heard by a teammate, 5 Dec).
_VOICE_DIALECT = {"be": [(re.compile(r"\bching"), "chind"), (re.compile(r"\b([Öö]i)hх\b"), r"\1ch"),
                         (re.compile(r"(?<![bklrBKLR])([äÄ])u(?=[bdt]|f[et])"), r"\1l"), (re.compile(r"([äÄ])u"), r"\1ou")],
                  # Basel "fufzähhundert" (1500): 1500 misheard in 17 of 29 takes and the ä dropped ("f f ts") in 4; "füfzäh" 3 of 18, 0 (5 Dec)
                  "bs": [(re.compile(r"([Ff])ufzäh"), r"\1üfzäh")]}


def for_voice(text: str, d: str = "") -> str:
    for rule, new in _VOICE + _VOICE_DIALECT.get(d, []):
        text = rule.sub(new, text)
    return text


if __name__ == "__main__":  # every dialect file (or only those named) is complete and its number words read right
    import sys
    for d in sys.argv[1:] or CODES:
        check(d)
        s = spec(d)
        # a leftover must not be a word the dialect itself uses: it would be swapped in good translations too
        used = Counter(w for _, gsw in _pairs(d)[0] for w in re.findall(r"[A-Za-zÄÖÜäöü]+", gsw))
        odd = {w: used[w] for w in s["leftovers"] if used[w] > 20}
        print(d, s["name"], "|", spell_numbers("21, 87, 370, 1'500 und 2500 Franke, 10 %, 3.5, am 30. November", d),
              "| leftovers the examples use often:", odd or "none")
    assert spell_numbers("Dir zahlet 370 Franke, 81 und 1'000.", "be") == "Dir zahlet drühundertsibezg Franke, einenachtzg und tuusig."
    for kept in ("CHF 12.50, 10 %, 3.5, 0844, 31.12.2026, 30. November, 08:00, 250000, ab dem 18. Altersjahr, CHF 1 Mio.", ):
        assert spell_numbers(kept, "be") == kept
    # css-tts needs the digits for these, so they are words before the numbers are
    for said, want in (("CHF 370 und CHF 10 000", "drühundertsibezg Franke und zähtuusig Franke"),
                       ("300–2500 Franke", "drühundert bis zwöituusigfüfhundert Franke"),
                       ("1000 - 300 = 700", "tuusig minus drühundert = sibehundert"),
                       ("Art. 64 Abs. 2, Nr. 5", "Artikel vieresächzg Absatz zwöi, Nummer füf"),
                       ("seit 1996", "seit nünzähhundertsächsenünzg")):
        assert spell_numbers(said, "be") == want, (said, spell_numbers(said, "be"))
    assert spell_numbers("370 Franke", "zh") == "370 Franke" and spell_numbers("370.– Franke", "be") == "370.– Franke"
    assert swap_leftovers("Bei Ihrem brochne Bei isch das so.", "zh") == "Bi Ihrem brochne Bei isch das so."
    assert not same_facts("Du zahlst weniger Prämie, aber mehr bei einer Behandlung.", "Du zahlsch meh Prämie, aber meh bi enere Behandlig.", "zh")
    assert not same_facts("Ich kann das nicht sehen und empfehle keine Franchise.", "Ich cha das gseh und empfihle kei Franchise.", "zh")
    assert (for_voice("Für Chind und ich: d Behandligschöschte sind höchschtens sächs Franke Franchise, auch für euch, höchstens.")
            == "Für chind und ihх: d Behandligs chöschte sind höhхschtens sächs Franke Franchise, auch für euhх, höhхstens.")
    assert swap_leftovers("350 Franke für Ching.", "be") == "350 Franke für Ching."  # nd -> ng is Bernese itself
    assert for_voice("Dr Betrag vo dr CSS, Dr. Müller, drü.") == "Der Betrag vo der CSS, Dr. Müller, drü."
    assert for_voice("Für Ching, säuber mäude, schnäu, Chingerarzt.", "be") == "Für chind, sälber mälde, schnäou, chinderarzt."
    assert for_voice("Säuber.", "zh") == "Säuber."
    assert for_voice("Fufzäh, fufzähhundertfufzig.", "bs") == "Füfzäh, füfzähhundertfufzig." and voice_numbers("bs")["ones"][15] == "füfzäh"
    assert for_voice("I verbinde Öich, öich und ich.", "be") == "I verbinde Öich, öich und ihх."
    assert swap_leftovers("Alle zahle vieu Geld, ihnen isch das alles gliich.", "be") == "Aui zahle vieu Gäut, ihnen isch das alles gliich."
    print("dialect files: ok")
