"""Does Apertus pick the right label and copy the right figures? Live test of the real prompt, 63 turns.

    uv run python -m css_harness.evals.labels            # prints a summary and every miss

A turn counts when the label is right and, for @RECHNEN, every figure equals what the caller said ('?' when not
said). None of these turns is among the examples in the prompt.
"""

from __future__ import annotations

import asyncio
import contextlib
import sys
import time

from css_deps import GatewayLLM

from .. import checker, prompt, sanitize
from ..knowledge import Knowledge

R, A, K, O = prompt.CALC, prompt.ANSWER, prompt.NO_SOURCE, prompt.OTHER
AFTER_FRANCHISE = ("Person: was ist die franchise\nCassie: Die Franchise ist der Betrag, den Sie pro Jahr zuerst selbst bezahlen.")
ASKED_BOTH = "Person: was muss ich zahlen\nCassie: Wie hoch ist die Rechnung, und wie hoch ist Ihre Franchise?"
ASKED_FR = "Person: ich habe eine rechnung von 900 franken\nCassie: Wie hoch ist Ihre Franchise?"
AFTER_CALC = ("Person: rechnung 1000 franchise 300 was zahle ich\nCassie: Von der Rechnung über 1000 Franken zahlen Sie "
              "370 Franken selbst, und die Versicherung übernimmt 630 Franken.")

# (utterance, allowed labels, figures for @RECHNEN, history)
CASES: list[tuple[str, tuple[str, ...], dict[str, str] | None, str]] = [
    ("ich habe eine arztrechnung von 450 franken bekommen und meine franchise ist 500 was muss ich zahlen", (R,), {"rechnung": "450", "franchise": "500"}, ""),
    ("rechnung 2300 franchise 1500 davon hab ich 800 schon bezahlt", (R,), {"rechnung": "2300", "franchise": "1500", "bezahlt": "800"}, ""),
    ("was zahle ich von einer rechnung über 180 franken", (R,), {"rechnung": "180"}, ""),
    ("die physiotherapie kostet 960 franken ich habe die franchise 300 wie viel bleibt an mir hängen", (R,), {"rechnung": "960", "franchise": "300"}, ""),
    ("bei einer franchise von 2500 und einer spitalrechnung von 12000 was zahle ich selber", (R,), {"rechnung": "12000", "franchise": "2500"}, ""),
    ("ich hab franchise 1000 nein 1500 und eine rechnung von 700", (R,), {"rechnung": "700", "franchise": "1500"}, ""),
    ("rechnung von 1250.50 und franchise 300 wie viel muss ich bezahlen", (R,), {"rechnung": "1250.50", "franchise": "300"}, ""),
    ("wie viel übernimmt die krankenkasse wenn die rechnung 5000 ist und ich 2000 franchise habe die ist schon aufgebraucht", (R,), {"rechnung": "5000", "franchise": "2000", "bezahlt": "alles"}, ""),
    ("combien je paie pour une facture de 1200 francs avec une franchise de 500", (R,), {"rechnung": "1200", "franchise": "500"}, ""),
    ("how much do i pay on a 900 franc bill with a 300 deductible", (R,), {"rechnung": "900", "franchise": "300"}, ""),
    ("ho una fattura di 600 franchi e una franchigia di 300 quanto pago", (R,), {"rechnung": "600", "franchise": "300"}, ""),
    ("mini rächnig isch 340 franke und d franchise 300 was mues i zahle", (R,), {"rechnung": "340", "franchise": "300"}, ""),
    ("ich musste zum hausarzt das hat 220 gekostet was zahle ich davon", (R,), {"rechnung": "220"}, ""),
    ("letzte woche kam eine rechnung vom labor über 95 franken muss ich die ganz zahlen meine franchise ist 2500 und ich habe erst 100 gebraucht", (R,), {"rechnung": "95", "franchise": "2500", "bezahlt": "100"}, ""),
    ("kannst du mir ausrechnen was ich bei 3000 franken rechnung zahle", (R,), {"rechnung": "3000"}, ""),
    ("meine tochter war beim kinderarzt die rechnung ist 150 was muss ich zahlen", (R,), {"rechnung": "150"}, ""),
    ("ich war 4 tage im spital die rechnung ist 8000 franchise 300 was kostet mich das", (R,), {"rechnung": "8000", "franchise": "300"}, ""),
    ("die rechnung ist 700 und die franchise 500", (R,), {"rechnung": "700", "franchise": "500"}, ASKED_BOTH),
    ("ich glaube 2000", (R,), {"franchise": "2000"}, ASKED_FR),
    ("und wenn dann noch eine rechnung von 500 kommt", (R,), {"rechnung": "500"}, AFTER_CALC),
    ("ich möchte wissen wie viel ich selber zahlen muss wenn der arzt 130 franken verlangt", (R,), {"rechnung": "130"}, ""),
    ("rechnung 1800 franken franchise 300 die habe ich ganz bezahlt und selbstbehalt hab ich dieses jahr schon 650 bezahlt", (R,), {"rechnung": "1800", "franchise": "300", "bezahlt": "alles", "selbstbehalt": "650"}, ""),
    ("wie viel muss ich bezahlen", (A, R), {}, ""),
    ("von 2000 franken rechnung wie viel zahlt die css bei franchise 1000", (R,), {"rechnung": "2000", "franchise": "1000"}, ""),
    ("ich habe 1500 franchise und dieses jahr noch nichts gebraucht jetzt kommt eine rechnung über 2600", (R,), {"rechnung": "2600", "franchise": "1500"}, ""),
    ("was bedeutet selbstbehalt", (A,), None, ""),
    ("wie hoch ist der maximale selbstbehalt pro jahr", (A,), None, ""),
    ("gilt die franchise pro jahr oder pro rechnung", (A,), None, ""),
    ("ich war im dezember beim arzt und die rechnung kommt im januar welches jahr zählt", (A,), None, ""),
    ("bis wann kann ich meine franchise ändern", (A,), None, ""),
    ("muss mein kind auch franchise zahlen", (A,), None, ""),
    ("was kostet ein tag im spital extra", (A,), None, ""),
    ("kann ich die franchise versichern", (A,), None, ""),
    ("was ist das hausarztmodell", (A,), None, ""),
    ("qu'est-ce que la quote-part", (A,), None, ""),
    ("what is a deductible", (A,), None, ""),
    ("lohnt sich eine hohe franchise für mich", (A,), None, ""),
    ("zählt die franchise auch bei schwangerschaft", (A,), None, ""),
    ("muss ich bei impfungen die franchise zahlen", (A,), None, ""),
    ("ich habe meine franchise von 2500 schon aufgebraucht zahle ich jetzt gar nichts mehr", (A,), None, ""),
    ("wo sehe ich meine abrechnungen", (A, K), None, ""),
    ("ja bitte erklären sie das nochmal einfacher", (A,), None, "Person: was ist ein selbstbehalt\nCassie: Der Selbstbehalt ist Ihr Anteil von 10 Prozent an den Kosten nach der Franchise."),
    ("wie viel prämie zahle ich nächstes jahr in bern", (A, K), None, ""),
    ("wie viel kostet die halbprivat zusatzversicherung", (A, K), None, ""),
    ("zahlt die css meine zahnspange", (A, K), None, ""),
    ("wie wird das wetter morgen", (O,), None, ""),
    ("kannst du mir ein rezept für rösti geben", (O,), None, ""),
    ("wer hat die letzte fussball wm gewonnen", (O,), None, ""),
    ("wie kündige ich mein handyabo", (O,), None, ""),
    ("wie hoch ist der steuerfuss in zürich", (O,), None, ""),
    ("ich habe dieses jahr schon 400 franken selbstbehalt bezahlt und die franchise von 500 ist weg was zahle ich von 2000 franken", (R,),
     {"rechnung": "2000", "franchise": "500", "bezahlt": "alles", "selbstbehalt": "400"}, ""),
    ("und wie viel zahlt dann die versicherung", (A,), None, AFTER_CALC),
    ("was bleibt nach dieser rechnung von meiner franchise noch offen", (A, R), None, AFTER_CALC),
    # a request that could mean two things gets a question back; a short question with a clear topic does not
    ("und wenn die rechnung 2400 wäre", (R,), {"rechnung": "2400"}, AFTER_CALC),
    ("und mit der franchise 1500", (R,), {"franchise": "1500"}, AFTER_CALC),
    ("was kostet mich eigentlich ein arztbesuch", (A,), None, ""),
    ("ich möchte etwas ändern", (A,), None, ""),
    ("wie ist das eigentlich bei mir", (A,), None, ""),
    ("geht das auch rückwirkend", (A,), None, ""),
    ("ich habe da ein problem mit der css", (A, K), None, ""),
    ("was ist denn jetzt besser", (A,), None, ""),
    ("und im spital", (A,), None, AFTER_FRANCHISE),
    ("und für kinder wie ist das", (A,), None, AFTER_FRANCHISE),
    ("selbstbehalt was ist das", (A,), None, ""),
    ("bis wann kann ich die franchise ändern", (A,), None, ""),
    ("gilt das pro jahr", (A,), None, AFTER_FRANCHISE),
]
KEYS = ("rechnung", "franchise", "bezahlt", "selbstbehalt")


def figures_ok(got: dict[str, str], want: dict[str, str], history_numbers: set[str]) -> bool:
    for k in KEYS:
        g, w = got.get(k, "?").replace("'", ""), want.get(k, "?")
        if k == "bezahlt" and w == "alles" and g == want.get("franchise"):
            continue  # "the whole Franchise" as its amount is the same thing
        if w == "?" and k in ("rechnung", "franchise") and g != "?" and g in history_numbers:
            continue  # carried over from an earlier turn: the ledger holds the same figure
        if k in ("bezahlt", "selbstbehalt") and w == "?" and g in ("0", "nichts"):
            continue  # code only accepts a 0 when the caller said "nothing yet"
        if g != w:
            return False
    return True


async def one(llm: GatewayLLM, kb: Knowledge, case: tuple, sem: asyncio.Semaphore) -> dict:
    raw, labels, want, history = case
    q = sanitize.clean(raw).text
    msgs = prompt.build(kb.lookup(q), question=q, lang="de", history=history, profile=None, prefs={}, today="5. Dezember 2026")
    async with sem:
        t0, text, t_label = time.perf_counter(), "", None
        stream = llm.stream("deep", msgs, temperature=0, max_tokens=120)
        async with contextlib.aclosing(stream) as st:
            async for delta in st:
                text += delta
                if "\n" in text.lstrip():
                    t_label = t_label or time.perf_counter() - t0
                    if text.lstrip().startswith(R) or len(text) > 200:
                        break
    line = text.lstrip().split("\n", 1)[0]
    lab = prompt.parse_label(line)
    label_ok = lab.kind in labels and (lab.given or A in labels)  # no label line is read as an answer
    ok = label_ok and (want is None or lab.kind != R or figures_ok(lab.fields, want, checker.numbers(history)))
    return {"q": raw, "ok": ok, "label_ok": label_ok, "line": line, "want": want, "t_label": t_label,
            "is_calc": R in labels}


async def main() -> None:
    llm, kb, sem = GatewayLLM(), Knowledge("2026-12-05"), asyncio.Semaphore(4)
    res = await asyncio.gather(*(one(llm, kb, c, sem) for c in CASES))
    calc = [r for r in res if r["is_calc"]]
    ts = sorted(r["t_label"] for r in res if r["t_label"])
    print(f"turns right: {sum(r['ok'] for r in res)}/{len(res)}   labels right: {sum(r['label_ok'] for r in res)}/{len(res)}   "
          f"calculation turns with every figure right: {sum(r['ok'] for r in calc)}/{len(calc)}")
    if ts:
        print(f"time to the label line (4 calls at once): median {ts[len(ts) // 2]:.2f} s, slowest {ts[-1]:.2f} s")
    for r in res:
        if not r["ok"]:
            print(f"  MISS {r['q'][:70]!r}\n       got {r['line'][:110]!r}  want {r['want']}")
    await llm.aclose()


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    asyncio.run(main())
