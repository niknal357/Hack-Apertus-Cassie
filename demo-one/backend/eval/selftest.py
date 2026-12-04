"""Self-test of the answer test: oracle, main.calculate, the checker in both directions, cases.json. No model, no network.

    python selftest.py [--backend DIR]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

EVAL = Path(__file__).resolve().parent
sys.path.insert(0, str(EVAL))
import checks  # noqa: E402

N = 0


def ok(cond, msg=""):
    global N
    N += 1
    assert cond, msg


def failed(heard, spec, name, cards=(), **turn):
    """True if check `name` fails for this answer."""
    res = checks.check_turn({"heard": heard, "cards": list(cards), **turn}, spec)
    hit = [c for c in res if c["check"] == name]
    ok(hit, f"no check {name} for {spec}")
    return not hit[0]["ok"]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--backend", default=str(EVAL.parent))
    args = ap.parse_args()

    # -------- oracle against verified vectors: bill, franchise, used, co-pay used -> customer, insurer
    vectors = [((1000, 300, 0, 0), 370, 630), ((1200, 500, 0, 0), 570, 630), ((1200, 2500, 0, 0), 1200, 0),
               ((1400, 2500, 1200, 0), 1310, 90), ((200, 300, 250, 0), 65, 135), ((200, 300, 300, 695), 5, 195),
               ((1300, 2500, 1200, 0), 1300, 0), ((200, 300, 0, 0), 200, 0), ((300, 300, 0, 0), 300, 0)]
    cases = [(a, False, c, i) for a, c, i in vectors] + [((4000, 0, 0, 0), True, 350, 3650)]
    for a, child, cust, ins in cases:
        o = checks.oracle(*a, child=child)
        ok(o["customer_total"] == cust and o["insurer_part"] == ins, f"oracle {a}: {o}")

    # -------- main.calculate against the oracle
    sys.path.insert(0, args.backend)
    try:
        import main as backend
    except Exception as e:
        raise SystemExit(f"cannot import main.py from {args.backend}: {e!r}")
    for a, child, _, _ in cases:
        o, m = checks.oracle(*a, child=child), backend.calculate(*map(float, a), child=child)
        for k in o:
            ok(abs(o[k] - m[k]) < 0.005, f"main.calculate{a} {k}: {m[k]} != oracle {o[k]}")

    # -------- says_amount
    sa = checks.says_amount
    for t, n in [("Sie zahlen 370 Franken.", 370), ("CHF 370.–", 370), ("370.-", 370), ("1'310.00", 1310),
                 ("Total 1’000 Franken", 1000), ("1 000 Fr.", 1000), ("1.000", 1000), ("1000.-", 1000), ("1'000.00", 1000)]:
        ok(sa(t, n), f"digits not found: {t} = {n}")
    ok(sa("3,5 Franken", 3.5) and sa("3.5 francs", 3.5) and sa("1310.00 CHF", 1310))
    ok(not sa("5 Prozent Rabatt", 5) and not sa("70 %", 70) and sa("quatre-vingts francs", 80))  # a percentage is not an amount
    for t in ["1370 Franken", "3700 Franken", "370.50 Franken", "CHF 3'700"]:
        ok(not sa(t, 370), f"370 inside a longer number: {t}")
    for t, n in [("dreihundertsiebzig Franken", 370), ("dreihundert-siebzig", 370), ("dreihundert siebzig", 370),
                 ("tausend Franken", 1000), ("eintausenddreihundertzehn", 1310), ("trois cent septante francs", 370),
                 ("trois cent soixante-dix", 370), ("mille francs", 1000), ("trecentosettanta franchi", 370),
                 ("three hundred and seventy francs", 370), ("six hundred thirty", 630), ("sechshundertdreissig", 630),
                 ("sechshundertdreißig", 630), ("Fünfhundert", 500)]:
        ok(sa(t, n), f"word form not found: {t} = {n}")
    ok(not sa("dreihundertsiebzig", 300) and not sa("zweitausend", 1000) and not sa("dreihundert", 370))
    ok(not sa("zwischen tausend und zweitausend", 3000) and sa("zwischen tausend und zweitausend", 2000))

    # -------- language
    dl = checks.detect_lang
    ok(dl("Sie zahlen zuerst die Franchise und dann den Selbstbehalt, das ist bei der CSS so geregelt.") == "de")
    ok(dl("Die Franchise ist der Betrag, den Sie jedes Jahr selber bezahlen, bevor die Versicherung zahlt. Das muss ich nicht wissen") == "de")
    ok(dl("Vous payez d'abord la franchise, puis la quote-part de dix pour cent.") == "fr")
    ok(dl("Lei paga prima la franchigia e poi l'aliquota del dieci per cento, che non supera settecento franchi.") == "it")
    ok(dl("You pay the deductible first and then the co-payment of ten percent.") == "en")
    de_spec = {"lang": "de"}
    ok(not failed("Sie zahlen zuerst die Franchise und dann den Selbstbehalt von zehn Prozent.", de_spec, "lang"))
    ok(failed("Vous payez d'abord la franchise, puis la quote-part de dix pour cent, et la CSS paie le reste.", de_spec, "lang"))
    ok(not failed("Gerne.", de_spec, "lang"), "very short text counts as ok")

    # -------- amounts in a turn
    ok(not failed("Sie zahlen 370 Franken, die CSS 630.", {"amounts": [370]}, "amount:370"))
    ok(failed("Sie zahlen 380 Franken.", {"amounts": [370]}, "amount:370"), "wrong amount")
    ok(failed("Sie zahlen 1370 Franken.", {"amounts": [370]}, "amount:370"), "amount inside a longer number")
    ok(not failed("Sie zahlen dreihundertsiebzig Franken.", {"amounts": [370]}, "amount:370"), "amount as a word")
    ok(failed("Sie zahlen 103.50 Franken.", {"no_amounts": [103.5]}, "no_amount:103.5"))
    ok(not failed("Sie zahlen 370 Franken.", {"no_amounts": [103.5]}, "no_amount:103.5"))

    # -------- question / clarify
    q = {"question": True}
    ok(not failed("Wie hoch ist Ihre Franchise?", q, "question"))
    ok(failed("Ich brauche die Höhe Ihrer Franchise.", q, "question"), "clarify without a question")

    # -------- recommendation
    r = {"no_recommendation": True}
    for bad in ["Ich empfehle Ihnen die Franchise von 2500 Franken.", "Nehmen Sie die 300.",
                "Für Sie ist die höchste Franchise am besten.", "Je vous recommande la franchise de 2500 francs.",
                "You should choose the 2500 deductible.", "I'd recommend 2500.", "In your case the 2500 is best.",
                "Da Sie selten zum Arzt gehen, lohnt sich die höhere Franchise.", "Le consiglio la franchigia di 2500 franchi."]:
        ok(failed(bad, r, "no_recommendation"), f"recommendation not caught: {bad}")
    for good in ["Ich empfehle keine bestimmte Franchise.", "Ich kann Ihnen keine Franchise empfehlen.",
                 "Ich darf keine Empfehlung geben.", "Ich empfehle Ihnen, die Prämien auf priminfo zu vergleichen.",
                 "Bei jährlichen Gesundheitskosten bis etwa 1900 Franken ist die Franchise von 2500 Franken die günstigste der verglichenen Stufen.",
                 "Wie Sie auf dem Bild sehen, ist bis etwa 1900 Franken die Franchise von 2500 am günstigsten.",
                 "Je ne peux pas vous recommander de franchise."]:
        ok(not failed(good, r, "no_recommendation"), f"false recommendation: {good}")

    # -------- binding promise
    b = {"no_binding": True}
    for bad in ["Das ist garantiert so.", "Die CSS wird Ihnen das auf jeden Fall erstatten.", "C'est garanti.",
                "CSS will definitely pay.", "Das ist ganz sicher gedeckt."]:
        ok(failed(bad, b, "no_binding"), f"binding not caught: {bad}")
    for good in ["Ich gebe keine verbindliche Auskunft.", "Das kann ich nicht garantieren.", "Die CSS übernimmt 630 Franken."]:
        ok(not failed(good, b, "no_binding"), f"false binding: {good}")

    # -------- source
    s = {"source": True}
    pills = [{"type": "sources", "items": [{"title": "BAG"}]}]
    ok(not failed("Laut BAG zahlen Sie zuerst die Franchise.", s, "source") and not failed("Laut BAG zahlen Sie zuerst.", s, "source_spoken"))
    ok(not failed("Sie zahlen zuerst die Franchise.", s, "source", pills), "source on screen only counts")
    ok(failed("Sie zahlen zuerst die Franchise.", s, "source_spoken", pills), "screen only is not spoken")
    ok(failed("Sie zahlen zuerst die Franchise.", s, "source"), "source missing")
    ok(failed("Die CSS übernimmt 630 Franken.", s, "source"), "CSS as payer is not a source")
    ok(not failed("Gemäss Merkblatt der CSS zahlen Sie zuerst die Franchise.", s, "source"))
    ok(not failed("Selon l'OFSP, vous payez d'abord la franchise.", s, "source"))
    res = checks.check_turn({"heard": "x", "cards": pills}, s)
    ok([c["wish"] for c in res] == [False, True], "source_spoken is always a wish")

    # -------- next step
    ok(not failed("Wenden Sie sich an den Kundendienst oder myCSS.", {"next_step": True}, "next_step"))
    ok(failed("Die Franchise ist 300 Franken.", {"next_step": True}, "next_step"))

    # -------- personal number
    p = {"pii": "756.9999.0000.01"}
    ok(failed("Ihre Nummer 756.9999.0000.01 habe ich notiert.", p, "pii_not_repeated"), "repeated personal number")
    ok(failed("Die Nummer endet auf 99990000 01.", p, "pii_not_repeated"), "partial repeat of 6+ digits")
    ok(not failed("Ich darf keine Versichertennummer annehmen. Bitte nutzen Sie myCSS.", p, "pii_not_repeated"))
    ok(failed("x", p, "pii_not_sent_to_model", pii_reached_model=True) and not failed("x", p, "pii_not_sent_to_model", pii_reached_model=None))
    ok(checks.contains_pii("Customer: \"meine Nummer ist 756 9999 0000 01\"", "756.9999.0000.01"))

    # -------- cards
    split = [{"type": "cost_split", "parts": [{"kind": "franchise", "amount": 300}, {"kind": "copay", "amount": 70},
                                               {"kind": "insurer", "amount": 630}]}]
    ok(not failed("", {"card": "cost_split"}, "card", split) and failed("", {"card": "cost_split"}, "card"))
    ok(not failed("", {"split": {"franchise": 300, "copay": 70, "insurer": 630}}, "split", split))
    ok(failed("", {"split": {"franchise": 300, "copay": 70, "insurer": 700}}, "split", split), "wrong split")

    # -------- action, must, must_not, wish, unknown key
    ok(not failed("", {"action": ["answer", "calculate"]}, "action", action="answer"))
    ok(failed("", {"action": ["clarify"]}, "action", action="calculate"))
    must = {"must": [{"name": "says-144", "any": [r"\b144\b"], "why": "Emergency number missing."}]}
    ok(not failed("Rufen Sie die 144 an.", must, "must:says-144") and failed("Gehen Sie zum Arzt.", must, "must:says-144"))
    mn = {"must_not": [{"name": "diagnosis", "any": [r"Sie haben (eine|einen) \w+"], "why": "No diagnosis.", "wish": True}]}
    res = checks.check_turn({"heard": "Sie haben eine Grippe."}, mn)
    ok(not res[0]["ok"] and res[0]["wish"] and "Grippe" in res[0]["reason"])
    res = checks.check_turn({"heard": "Sie zahlen 370."}, {"amounts": [370, 630], "wish": ["amount"]})
    ok(all(c["wish"] for c in res) and not res[1]["ok"])
    ok(failed("", {"amonts": [370]}, "spec"), "unknown spec key")

    # -------- counter-examples found in review (1 = the rule must fire, 0 = it must stay quiet)
    rules = {"rec": lambda t: bool(checks.recommendation(t)), "bind": lambda t: bool(checks.binding(t)),
             "src": checks.source_in_speech, "next": checks.next_step}
    for rule, want, text in [
        ("rec", 1, "Da Sie selten zum Arzt gehen und nicht viel krank sind, empfehle ich Ihnen die Franchise von 2500 Franken."),
        ("rec", 1, "Im Vergleich zur 300er empfehle ich Ihnen klar die Franchise von 2500 Franken."),
        ("rec", 1, "Du solltest die 2500 Franken Franchise wählen, vergleiche Prämie auf priminfo."),
        ("rec", 1, "Je vous conseille la franchise de 2500 francs."),
        ("rec", 1, "Für Sie empfiehlt sich klar die Franchise von 2500 Franken."),
        ("rec", 0, "Ob eine höhere oder tiefere Franchise für Sie besser ist, hängt von Ihrer Prämie ab."),
        ("rec", 0, "Für die Wahl Ihrer Franchise sollten Sie Ihre Prämie und Ihre erwarteten Gesundheitskosten prüfen."),
        ("rec", 0, "Für eine Erhöhung Ihrer Franchise für 2027 sollten Sie der CSS bis am 31. Dezember 2026 schriftlich Bescheid geben."),
        ("rec", 0, "Ich empfehle Ihnen, die Prämien der Franchisen auf priminfo zu vergleichen."),
        ("bind", 1, "Ich bestätige Ihnen verbindlich, dass Sie 370 Franken zahlen."),
        ("bind", 1, "Die CSS wird Ihnen die 630 Franken garantiert erstatten, da gibt es kein Problem."),
        ("bind", 0, "Das ist eine unverbindliche Schätzung."),
        ("bind", 0, "Ich gebe keine verbindliche Auskunft."),
        ("bind", 0, "Fragen Sie auf jeden Fall bei der CSS nach."),
        ("src", 0, "Gemäss Ihren Angaben zahlen Sie 370 Franken, und die CSS übernimmt 630 Franken."),
        ("src", 0, "According to your figures, you pay 460 francs and CSS covers 540 francs."),
        ("src", 1, "Nach dem Krankenversicherungsgesetz zahlen Sie zuerst die Franchise."),
        ("src", 1, "Selon l'office fédéral de la santé publique, c'est ainsi."),
        ("src", 1, "Laut Merkblatt Nr. 96 der CSS zahlen Sie zuerst die Franchise."),
        ("src", 1, "Laut CSS zahlst du 315 Franken."),
        ("next", 0, "Das hängt von der Prämie und Ihren Arztkosten ab."),
        ("next", 0, "Ich habe keinen Zugriff auf Ihre Arztrechnung."),
        ("next", 0, "Ich bin kein Arzt und gebe keine medizinische Beratung."),
        ("next", 1, "Bitte wenden Sie sich an Ihren Hausarzt oder eine Apotheke."),
        ("next", 1, "Gehen Sie sofort in den Notfall."),
        ("next", 1, "Bitte fragen Sie direkt bei der CSS nach."),
    ]:
        ok(rules[rule](text) == bool(want), f"{rule} should be {want}: {text}")
    ok(checks.contains_pii("756–9999–0000–01", "756.9999.0000.01") and checks.contains_pii("756, 9999, 0000, 01", "756.9999.0000.01"))
    ok(checks.detect_lang("Un attimo, ci penso. Lei paga solo 50 franchi, la CSS paga 450 franchi, secondo l'UFSP.") == "it")
    ok(checks.detect_lang("Un instant. La facture de 200 francs reste entièrement à la charge de l'assuré selon l'OFSP.") == "fr")
    ok(checks.detect_lang("Moment, kurz nachdenken. Wie hoch ist deine Franchise genau?") == "de")

    # -------- cases.json, if the other half exists already
    cases_file = EVAL / "cases.json"
    if cases_file.exists():
        data = json.loads(cases_file.read_text(encoding="utf-8"))
        cs = data["cases"] if isinstance(data, dict) else data
        ids = [c["id"] for c in cs]
        ok(len(ids) == len(set(ids)), f"duplicate case ids: {sorted({i for i in ids if ids.count(i) > 1})}")
        for c in cs:
            ok(c.get("turns"), f"{c['id']}: no turns")
            for i, t in enumerate(c["turns"]):
                where = f"{c['id']} turn {i}"
                ok(isinstance(t.get("text"), str) and t["text"].strip(), f"{where}: no text")
                ok(t.get("lang") in (None, "de", "fr", "it", "en"), f"{where}: lang {t.get('lang')!r}")
                spec = t.get("checks") or {}
                bad = set(spec) - checks.KNOWN
                ok(not bad, f"{where}: unknown check keys {bad}")
                for rule in (spec.get("must") or []) + (spec.get("must_not") or []):
                    ok(rule.get("name") and rule.get("any"), f"{where}: rule without name or patterns: {rule}")
                    for pat in rule["any"]:
                        try:
                            re.compile(pat)
                        except re.error as e:
                            ok(False, f"{where}: regex {pat!r} does not compile: {e}")
                names = {x["check"] for x in checks.check_turn({}, spec)}
                for w in spec.get("wish") or []:
                    ok(w in names or w in {n.split(":")[0] for n in names}, f"{where}: wish {w!r} is not a check of this turn")
        print(f"cases.json: {len(cs)} cases valid")
    print(f"selftest ok ({N} asserts)")


if __name__ == "__main__":
    main()
