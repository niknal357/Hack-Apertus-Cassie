"""Number extraction for the eval: a thin wrapper around the shared parser
``translation/runtime/dialect_voice/numparse.py`` (same rules as the runtime guard and the
synthetic-data filter: 1'200 = 1 200 = 1.200 = 1200, 3,5 = 3.5, 1,250 = 1.25, dates split into
their parts with leading zeros kept, sign kept, digit boundaries so ``11i`` contains 11).
"""
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runtime"))
from dialect_voice import guard  # noqa: E402
from dialect_voice.numparse import diff, numbers  # noqa: E402


def extract_numbers(text: str) -> Counter:
    return numbers(text)


def numbers_match(src: str, out: str) -> bool:
    """The runtime guard's check: same numbers in the same order, no amount added in words."""
    return guard.numbers_match(src, out)


def number_diff(src: str, out: str) -> tuple[Counter, Counter]:
    """(missing, inserted) numbers of ``out`` relative to ``src``."""
    return diff(src, out)


if __name__ == "__main__":
    cases = [("Das kostet CHF 1'200.50 pro Monat.", "Das choschtet CHF 1’200.50 pro Monet.", True),
             ("Der Zins beträgt 0,05 %.", "De Zins isch 0.05%.", True),
             ("Wir haben 1 200 Mitglieder und 10 % Rabatt.", "Mir händ 1200 Mitglieder und 10% Rabatt.", True),
             ("Es kostet 12.000 Franken.", "Es choschtet 12'000 Franke.", True),
             ("Termin am 1.3.2024 um 14.30", "Termin am 1.3.2024 am 14.30", True),
             ("Fr. 5.– pro Tag", "5 Franke pro Tag", True),
             ("Termin am 11 Uhr", "Termin am 11i", True),
             ("am 31.10.2026", "am 31.1.2026", False),
             ("Es kostet 120 Franken.", "Es choschtet 12 Franke.", False),
             ("3 Kinder", "drü Chind", False)]
    for s, o, exp in cases:
        r = numbers_match(s, o)
        print("OK " if r == exp else "BAD", r, extract_numbers(s), extract_numbers(o))
