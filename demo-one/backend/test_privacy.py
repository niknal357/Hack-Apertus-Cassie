"""Self-check of the privacy filter, no model needed. All numbers are made up. Run: ./.venv/Scripts/python test_privacy.py"""
import asyncio
import json
import re

import main
from privacy import NOTICE, redact


def heard(text: str, after: bool = False) -> str:
    return redact(main.digits_de(text), "de", after)[0]


GONE = [
    "Meine AHV-Nummer ist 756.1234.5678.97.", "756 1234 5678 97", "7561234567897", "AHV 756.12", "Mini Nummere isch 756 12 34",
    "sieben fünf sechs, eins zwei drei vier, fünf sechs sieben acht, neun sieben",
    "siebenhundertsechsundfünfzig, zwölf vierunddreissig sechsundfünfzig achtundsiebzig",
    "756, äh, 1234, dann 5678, 97", "Meine Versichertennummer ist 12 34 56", "Kundennummer: 12, 34, 56, 78", "Versichertennummer 123.456.789",
    "Die Policennummer lautet 4711", "Rufen Sie mich an: 079 123 45 67", "+41 79 123 45 67", "Karte 80756012340000000001",
    "eins zwei drei vier fünf sechs sieben acht", "Meine Adresse ist lea.muster@example.ch", "Mon numéro d'assuré est le 12 34 56",
    "sept cinq six, un deux trois quatre, cinq six sept huit, neuf sept", "My insurance number is seven five six one two three four",
]
for t in GONE:
    out = heard(t)
    assert "entfernt]" in out and not re.search(r"\d|@", out), (t, out)

KEPT = [
    "Meine Franchise ist 300 und die Rechnung 1'000 Franken.", "300 500 1000 1500 2000 2500", "300, 500, 1000, 1500, 2000 und 2500",
    "Ich hatte Rechnungen von 180, 420, 600 und 75 Franken", "Rechnungen über 80, 120, 45, 230", "Die Rechnung ist 756 Franken", "756.50 Franken",
    "Von 756, 10 Prozent?", "Termin am 12.12.2026, Rechnung am 08.01.2027", "am 12.12.2026", "Vergleich 2025/2026", "von 2025, 2026 und 2027",
    "Ohne Versichertennummer: Franchise 2500, Rechnung 1234", "Die Nummer habe ich nicht, aber die Rechnung ist 1234", "1 000 francs et 2 500 francs",
    "Die Rechnung beträgt 1234.50, davon 99.90 Labor", "Rufen Sie 144 an?", "Frage Nummer 3",
    "J'ai une facture de 200 francs et un rendez-vous", "Ich könnte Ihnen meine Versichertennummer vorlesen.", "zwölftausend Franken",
]
for t in KEPT:
    assert heard(t) == main.digits_de(t), (t, heard(t))

assert heard("Meine Franchise ist 300, die Rechnung 1000, AHV 756.1234.5678.97, was zahle ich?") == \
    "Meine Franchise ist 300, die Rechnung 1000, AHV [Angabe entfernt], was zahle ich?"
# a pause in the middle of a number: the rest arrives as the next turn, but a plain amount is an answer
assert "entfernt]" in heard("56 78 97", after=True) and "entfernt]" in heard("dann 5678, 97.", after=True)
for t in ("300", "1000", "300 Franken", "Meine Franchise ist 1234"):
    assert heard(t, after=True) == t
assert heard("AHV siebenhundertsechsundfünfzig zwölf vierunddreißig neunundsieben.") == "AHV [Angabe entfernt]."  # heard by Whisper
assert heard("56 78 97") == "56 78 97"


# Whole turns through the real Session: the number reaches no model, no message to the phone and not the history.
class Phone:
    def __init__(self): self.sent = []
    async def send_text(self, s): self.sent.append(s)


async def turns() -> None:
    prompts = []

    async def llm(mode, tier, system, messages, max_tokens=400):
        prompts.append(json.dumps([system, messages], ensure_ascii=False))
        yield '{"action": "calculate", "bill": 1000, "franchise": 300}' if "You route" in system else "Sie zahlen 370 Franken."

    async def no_voice(text, lang="", d="be"): return None
    main.llm_stream, main.tts = llm, no_voice
    phone = Phone()
    s = main.Session(phone)
    await s.run_turn(1, "Franchise 300, Rechnung 1000, AHV sieben fünf sechs, eins zwei drei vier. Was zahle ich?", None, "")
    await s.run_turn(2, "5678 97", None, "")
    await s.run_turn(3, "Danke, und bei einer Rechnung von 2000 Franken?", None, "")
    everything = "\n".join([*prompts, *phone.sent, json.dumps(s.history, ensure_ascii=False)])
    for secret in ("7 5 6", "eins 2 3 4", "5678"):
        assert secret not in everything, secret
    said = [m["text"] for m in map(json.loads, phone.sent) if m["type"] == "say" and m["layer"] == "fast"]
    assert said[:2] == [NOTICE["de"][1]] * 2 and said[2] != NOTICE["de"][1], said
    assert any(m["type"] == "ui" for m in map(json.loads, phone.sent)), "the question itself is still answered"


asyncio.run(turns())
print("privacy filter: ok")
