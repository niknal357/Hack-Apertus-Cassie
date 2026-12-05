"""Self-check of the spoken calculations, no model needed. All numbers are made up. Run: ./.venv/Scripts/python test_calc_speech.py"""
import asyncio
import itertools
import json
import re

import main
from calc_speech import MONEY, calc_sentences, compare_sentences, money, year_so_far

LANGS = ("de", "fr", "it", "en")


def speak(bill, franchise, used=None, copay=None, child=False, lang="de", **kw) -> str:
    c = main.calculate(bill, franchise or 0, used or 0, copay or 0, child)
    return " ".join(calc_sentences(c, dict(franchise=franchise, franchise_used=used, copay_used=copay), lang, **kw))


# ---- every branch says the right things (bill, franchise, used, co-payment paid, child)
BRANCHES = [
    ((1200, 500), ["Ich nehme an", "Sie zahlen zuerst die Franchise von 500 Franken", "70 Franken", "Versicherung 630 Franken", "insgesamt 570 Franken"]),
    ((1200, 500, 0), ["noch nichts von der Franchise verbraucht", "insgesamt 570 Franken"]),
    ((200, 300), ["unter der Franchise von 300 Franken", "die ganzen 200 Franken selbst", "zahlt davon nichts"]),
    ((1000, 2500, 1200), ["sind dieses Jahr schon 1200 Franken verbraucht", "die ganzen 1000 Franken selbst", "zahlt davon nichts"]),
    ((1300, 2500, 1200), ["genau erreicht", "die ganzen 1300 Franken selbst", "zahlt davon nichts"]),
    ((1000, 1000, 600), ["schon 600 Franken verbraucht", "die restliche Franchise von 400 Franken", "60 Franken", "540 Franken", "460 Franken"]),
    ((500, 300, 300), ["Franchise von 300 Franken ist schon aufgebraucht", "Ich nehme an, dass dieses Jahr noch kein Selbstbehalt", "450 Franken", "insgesamt 50 Franken"]),
    ((500, 300, 300, 100), ["schon 100 Franken bezahlt", "also 50 Franken", "450 Franken"]),
    ((200, None, None, 695), ["Die Franchise ist schon aufgebraucht", "höchstens 700 Franken im Jahr. Davon sind schon 695 Franken bezahlt",
                              "nur noch 5 Franken", "195 Franken", "insgesamt 5 Franken"]),
    ((200, 300, 300, 700), ["Höchstbetrag von 700 Franken", "schon erreicht", "die ganzen 200 Franken", "Sie zahlen nichts mehr"]),
    ((12000, 2500), ["höchstens 700 Franken im Jahr, und diese Grenze ist hier erreicht", "8800 Franken", "insgesamt 3200 Franken"]),
    ((4000, 0, 0, 0, True), ["Die Franchise beträgt 0 Franken", "höchstens 350 Franken im Jahr für ein Kind", "3650 Franken", "insgesamt 350 Franken"]),
]
for args, parts in BRANCHES:
    out = speak(*args)
    assert all(p in out for p in parts), (args, parts, out)
for args in ((1200, 500, 0), (1000, 1000, 600), (500, 300, 300, 100), (200, None, None, 695), (4000, 0, 0, 0, True)):
    assert "nehme an" not in speak(*args), args  # the customer said how much is used
assert "Lea zahlt deshalb die ganzen 1200 Franken" in speak(1200, 2500, 0, 0, lea=True) and "Sie" not in speak(1200, 2500, 0, 0, lea=True)
assert "Bildschirm" in speak(1200, 500, on_screen=True) and "Bildschirm" not in speak(1200, 500)
assert speak(1200, 500, lang="xx") == speak(1200, 500)

assert [money(12.5, x) for x in LANGS] == ["12 Franken 50", "12 francs 50", "12 franchi 50", "12 francs 50"]
assert (money(1, "de"), money(1, "fr"), money(0.5, "it"), money(1234, "en")) == ("1 Franken", "1 franc", "50 centesimi", "1234 francs")

# ---- no sentence holds a number that is not in the calculation, in any language
n = 0
for bill, franchise, used, copay, child, lea in itertools.product(
        (0.5, 1, 75.25, 200, 300, 1300, 2500, 4000.4, 12000), (None, 0, 100, 300, 500, 2500), (None, 0, 100, 250.5, 300, 1200, 2500),
        (None, 0, 5, 349.7, 350, 695, 700, 800), (False, True), (False, True)):
    c = main.calculate(bill, franchise or 0, used or 0, copay or 0, child)
    assert abs(c["franchise_part"] + c["copay_part"] + c["insurer_part"] - bill) < 0.005, c
    for lang in LANGS:
        s = calc_sentences(c, dict(franchise=franchise, franchise_used=used, copay_used=copay), lang, lea)
        text, rest = " ".join(s), " ".join(s)
        for amount in sorted({money(v, lang) for v in c.values()}, key=len, reverse=True):
            rest = re.sub(rf"(?<!\d){amount}(?! ?\d)", "", rest)
        assert set(re.findall(r"\d+", rest)) <= {"0", "10"}, (lang, rest, c)
        assert 3 <= len(s) <= 5 and not re.search(r"[{}%]|CHF|\d['’.,]\d", text), text
        assert len(rest.split()) <= 80, rest  # the words without the amounts
        assert money(c["customer_total"], lang) in text or not c["customer_total"], (text, c)
        assert money(c["insurer_part"], lang) in text or not c["insurer_part"], (text, c)
        n += 1


# ---- the amounts a customer said
for said, want in [("1,000 francs, 1.000, 1'000, 1’000", {1000}), ("1 000 francs et 2\u00a0500 ou 2\u202f500, 12 000", {1000, 2500, 12000}), ("12,50 oder 99.90", {12.5, 99.9}),
                   ("1'234.50 und 1.000,50", {1234.5, 1000.5}), ("300 500 1000 1500 2000 2500", {300, 500, 1000, 1500, 2000, 2500}), ("300, 500, 1000.", {300, 500, 1000}),
                   ("Rechnung 1400. 300 Franchise", {1400, 300}), ("1'000'000", {1000000}), ("am 12.12.2026", {12.12, 2026})]:
    assert main.spoken_numbers(said) == want, (said, main.spoken_numbers(said))


# ---- what the customer said about the year so far
def plan(text, *before, **known) -> dict:
    return year_so_far(dict(dict(bill=200.0, franchise=None, franchise_used=None, copay_used=None), **known), [*before, text])


OWN_05 = "Meine Franchise ist dieses Jahr schon aufgebraucht, und laut Abrechnung habe ich auch schon 695 Franken Selbstbehalt bezahlt. Jetzt kommt eine Rechnung über 200 Franken."
for wrong in (dict(), dict(franchise_used=695.0), dict(franchise=0.0), dict(copay_used=695.0)):  # whatever the planner makes of it
    p = plan(OWN_05, **wrong)
    assert p["used_up"] and p["franchise"] is None and p["copay_used"] == 695, (wrong, p)
for t in ("Ich habe meine Franchise schon erreicht, Rechnung 200.", "Was zahle ich bei 200 Franken, wenn meine Franchise aufgebraucht ist?",
          "Ma franchise est déjà épuisée, j'ai une facture de 200 francs.", "J'ai déjà atteint ma franchise.", "La mia franchigia è già stata raggiunta.",
          "Ho già raggiunto la mia franchigia.", "I've already met my deductible and got a bill for 200 francs.", "My deductible is used up."):
    assert plan(t)["used_up"], t
for t in ("Ich weiss nicht, ob meine Franchise aufgebraucht ist. Die Rechnung ist 200.", "Meine Franchise ist noch nicht aufgebraucht, Rechnung 200.",
          "Ist meine Franchise schon erreicht? Ich habe eine Rechnung über 200.", "Meine Franchise ist fast aufgebraucht.", "Von meiner Franchise sind 100 Franken verbraucht.",
          "Wann ist die Franchise erreicht?", "Je ne sais pas si ma franchise est atteinte, facture de 200 francs.", "Non so se la franchigia è raggiunta.",
          "I don't know if my deductible is used up.", "I haven't met my deductible yet.", "Wie viel von der Franchise ist verbraucht?"):
    assert not plan(t)["used_up"], t
assert not plan("Meine Franchise ist erreicht. Kommt noch Selbstbehalt dazu?", bill=None)["used_up"]
assert plan("200 Franken", "Meine Franchise ist erreicht.")["used_up"]  # the bill follows after a question back
assert not plan("Und mit Franchise 2500?", "Meine Franchise ist erreicht.", franchise=2500.0)["used_up"]
assert plan("La franchigia di 300 franchi è già stata raggiunta e finora ho pagato circa 100 franchi di aliquota percentuale.", franchise=300.0)["copay_used"] == 100
assert plan("Meine Franchise von 1.000 Franken ist aufgebraucht", franchise=1000.0)["franchise_used"] == 1000
assert plan("Franchise 300, bisher 100 Franken Selbstbehalt bezahlt, Rechnung 200", franchise=300.0)["franchise_used"] == 300
for t, paid in (("J'ai déjà atteint ma franchise cette année et j'ai déjà payé 690 francs de quote-part, facture de 200 francs.", 690), ("I paid 320 francs of co-payment already", 320),
                ("Selbstbehalt habe ich dieses Jahr schon voll ausgeschöpft", 700), ("Franchise und Selbstbehalt sind beide aufgebraucht", 700),
                ("J'ai atteint le maximum de la quote-part", 700), ("Meine Franchise ist erreicht und ich habe noch keinen Selbstbehalt bezahlt", 0)):
    p = plan(t)
    assert p["used_up"] and p["copay_used"] == paid, (t, p)
for t in ("Muss ich noch Selbstbehalt zahlen wenn die Franchise erreicht ist", "Ich weiss nicht, ob mein Selbstbehalt ausgeschöpft ist", "Wann ist der Selbstbehalt erreicht?",
          "Stimmt es, dass ich 20 Franken Selbstbehalt zahle?"):
    assert plan(t)["copay_used"] is None, t
assert plan("Rechnung 200, was zahle ich?", franchise=0.0)["franchise"] is None and plan("Die Franchise ist 0", franchise=0.0)["franchise"] == 0
for t in ("ich hatte dieses Jahr noch keine Arztkosten", "Ich habe noch nichts bezahlt", "je n'ai encore rien payé cette année",
          "non ho ancora pagato nulla quest'anno", "I haven't paid anything this year", "I've had no medical costs"):
    assert plan(t, franchise=300.0)["franchise_used"] == 0, t
for t in ("Meine Franchise ist 300, die Rechnung 200", "Ich habe noch keine Ahnung"):
    assert plan(t, franchise=300.0, franchise_used=0.0)["franchise_used"] is None, t  # a zero only the planner "heard"


# ---- whole turns through the real Session: code speaks the result, the large model is not called
class Phone:
    def __init__(self): self.sent = []
    async def send_text(self, s): self.sent.append(json.loads(s))


async def turns(*script) -> tuple[list[str], list[str], list[dict]]:
    """script: (customer text, plan of the small model) -> spoken answers, model tiers used, messages to the phone"""
    tiers, plans = [], iter([p for _, p in script])

    async def llm(mode, tier, system, messages, max_tokens=400):
        tiers.append(tier)
        yield json.dumps(next(plans)) if "You route" in system else "Moment."

    async def no_voice(text, lang="", d="be"): return None
    main.llm_stream, main.tts = llm, no_voice
    phone, s, answers = Phone(), None, []
    s = main.Session(phone)
    for i, (text, _) in enumerate(script, 1):
        await s.run_turn(i, text, None, "")
        answers.append(" ".join(m["text"] for m in phone.sent if m["type"] == "say" and m["layer"] == "deep" and m["turn"] == i))
    assert not [m for m in phone.sent if m["type"] == "error"], phone.sent
    return answers, tiers, phone.sent


async def sessions() -> None:
    said, tiers, sent = await turns(("Meine Franchise ist 500, die Rechnung 1200. Was zahle ich?", dict(action="calculate", bill=1200, franchise=500)))
    assert said == [speak(1200, 500)] and set(tiers) == {"fast"}, (said, tiers)
    assert [c["type"] for m in sent if m["type"] == "ui" for c in m["cards"]] == ["cost_split", "progress", "sources"]
    # Each source is named with the page it can be read on, so that the screen can link to it.
    src = [c for m in sent if m["type"] == "ui" for c in m["cards"] if c["type"] == "sources"][0]
    assert src["items"] and all(i["url"].startswith("https://") for i in src["items"]), src
    pills = main.source_pills(["kb-franchise-01", "kb-franchise-03", "kb-franchise-02", "nope", 7], "de")
    assert pills["items"] == [dict(title="BAG", url=main.BY_ID["kb-franchise-01"]["url"]),
                              dict(title="CSS", url=main.BY_ID["kb-franchise-03"]["url"])], pills
    assert main.source_pills([], "de") is None and main.source_pills(["nope"], "de") is None

    said, tiers, sent = await turns((OWN_05, dict(action="clarify", bill=200, franchise_used=695)))
    assert "insgesamt 5 Franken" in said[0] and "195 Franken" in said[0] and "deep" not in tiers, said

    said, tiers, _ = await turns(
        ("Können Sie mir die Musterrechnung erklären? Wie viel zahlt Lea?", dict(action="answer")),
        ("Und wenn Lea danach im gleichen Jahr noch eine Rechnung über 1400 Franken bekommt?", dict(action="calculate", bill=1400, franchise=2500)),
        ("Und wenn Lea eine Franchise von 300 hätte, was zahlt sie?", dict(action="calculate", bill=1400, franchise=300)))
    assert "Lea zahlt deshalb die ganzen 1200 Franken selbst" in said[0], said[0]
    assert "schon 1200 Franken verbraucht" in said[1] and "Versicherung 90 Franken, und Lea zahlt insgesamt 1310 Franken" in said[1], said[1]
    assert "Lea zahlt insgesamt 390 Franken" in said[2] and "deep" not in tiers, said[2]

    for text in ("Ich bin Leandra, was zahle ich von der Rechnung?", "Ich heisse Lea. Was ist der Unterschied zwischen Franchise und Selbstbehalt?"):
        said, tiers, sent = await turns((text, dict(action="answer")))
        assert "1200" not in said[0] and "deep" in tiers, (text, said)

    # the comparison: "am günstigsten" belongs to the high franchise at low costs, and no large model retells it
    said, tiers, sent = await turns(("Lohnt sich 2500 oder 300, wenn ich wenig zum Arzt gehe?", dict(action="compare", levels=[2500, 300])))
    assert "bis etwa 2010 Franken im Jahr ist die Franchise von 2500 am günstigsten, darüber die von 300." in said[0] and "deep" not in tiers, said
    assert "line_chart" in [c["type"] for m in sent if m["type"] == "ui" for c in m["cards"]]

    said, tiers, _ = await turns(("Mir bleiben von der Franchise noch 50 Franken offen, die Rechnung ist 200.", dict(action="clarify", bill=200, franchise=50)))
    assert "restliche Franchise von 50 Franken" in said[0] and "insgesamt 65 Franken" in said[0] and "noch nichts" not in said[0], said


for lang in ("de", "fr", "it", "en"):
    for levels, saving in ((None, None), ([300, 2500], 1500), ([500, 1000, 2500], 900), ([300, 2500], 3000)):
        c = main.compare_franchises(levels, saving)
        text = " ".join(compare_sentences(c, lang))
        allowed = {*c["levels"], *c["break_even_yearly_health_costs"], c["levels"][-1] + 700}
        assert {int(x) for x in re.findall(r"\d+", text)} <= allowed and "{" not in text, text

# 10 % in whole Rappen, half up, as css_harness/calc.py (float rounding said 93.45 and 34.52)
assert main.calculate(1234.55, 300)["copay_part"] == 93.46 and main.calculate(845.25, 500)["copay_part"] == 34.53

asyncio.run(sessions())
print(f"spoken calculations: ok ({n} texts)")
