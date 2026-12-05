"""Builder for knowledge/cards/cards.json (build-time helper, not shipped). Card text is written here by hand (AI-drafted,
see ../README.md); quotes for CSS pages come from css_quotes.json, search questions and aliases from asks.json.

    python knowledge/cards/build/build_cards.py && python knowledge/cards/validate.py     # from the repo root
"""
import json
import sys
from pathlib import Path

ROOT = Path.cwd()
OUT = ROOT / "knowledge" / "cards" / "cards.json"
HERE = Path(__file__).resolve().parent
CSSQ = json.loads(Path(sys.argv[1] if len(sys.argv) > 1 else HERE / "css_quotes.json").read_text(encoding="utf-8"))

LR = "../../hackathon/partners/css/legal-rules.md"
LR_URL = "https://github.com/justmycode37/Hack-Apertus-CSS-Voice-Bot/blob/main/hackathon/partners/css/legal-rules.md"
KVG = ("sources/kvg.txt", "https://www.fedlex.admin.ch/eli/cc/1995/1328_1328_1328/de", "KVG, Fassung 1.7.2026")
KVV = ("sources/kvv.txt", "https://www.fedlex.admin.ch/eli/cc/1995/3867_3867_3867/de", "KVV, Fassung 22.10.2026")
KLV = ("sources/klv.txt", "https://www.fedlex.admin.ch/eli/cc/1995/4964_4964_4964/de", "KLV, Fassung 1.8.2026")
UVV = ("sources/uvv.txt", "https://www.fedlex.admin.ch/eli/cc/1983/38_38_38/de", "UVV, Fassung 1.1.2026")
ATSG = ("sources/atsg.txt", "https://www.fedlex.admin.ch/eli/cc/2002/510/de", "ATSG, Fassung 1.1.2024")
AS294 = ("sources/as-2026-294.txt", "https://www.fedlex.admin.ch/eli/oc/2026/294/de", "AS 2026 294")
BAGK = ("sources/bag-kostenbeteiligung.txt", "https://www.bag.admin.ch/de/krankenversicherung-kostenbeteiligung-fuer-in-der-schweiz-wohnhafte-versicherte", "BAG, abgerufen 4.12.2026")
BAGW = ("sources/bag-wahlfranchisen.txt", "https://www.bag.admin.ch/de/krankenversicherung-wahlfranchisen", "BAG, abgerufen 4.12.2026")
BAGF = ("sources/bag-franchise-anpassung.txt", "https://www.bag.admin.ch/de/kvg-aenderung-anpassung-der-franchise", "BAG, abgerufen 4.12.2026")
BAGM = ("sources/bag-mm-mutterschaft-2027.txt", "https://www.bag.admin.ch/de/newnsb/s9YnGAWYCA0X", "BAG Medienmitteilung 25.11.2026")
BAGI = ("sources/bag-impfungen.txt", "https://www.bag.admin.ch/de/prophylaktische-impfungen", "BAG, abgerufen 4.12.2026")
CHCH = ("sources/chch-praemien.txt", "https://www.ch.ch/de/pramien-krankenkasse", "ch.ch, abgerufen 4.12.2026")
PRIM = ("sources/priminfo.txt", "https://www.priminfo.admin.ch/de/praemien", "priminfo.admin.ch, abgerufen 4.12.2026")
DD = ("../../hackathon/partners/css/data_description.md", "https://github.com/HackApertus/basel-css/blob/main/data/data_description.md", "CSS-Testset (Challenge), 2026")


def S(src, quote, cites=None):
    f, url, label = src
    d = {"file": f, "url": url, "label": label, "quote": quote}
    if cites:
        d["cites"] = cites
    return d


def css(topic, *needles):
    """A source from the verified CSS quote list: the entry of `topic` whose quotes contain every needle."""
    for e in CSSQ:
        if e["topic"] != topic:
            continue
        for q in e["quotes"]:
            if all(n in q for n in needles):
                return {"file": "../" + e["file"].replace("knowledge/", "", 1), "url": e["url"],
                        "label": "CSS" + (f", Stand {e['date']}" if e.get("date") else ", abgerufen 4.12.2026"),
                        "quote": q}
    raise KeyError(f"no CSS quote for {topic} with {needles}")


cards = []


def card(**k):
    k.setdefault("kind", "rule")
    k.setdefault("pinned", False)
    k.setdefault("limits", "")
    k.setdefault("owns", [])
    k.setdefault("amounts", [])
    k.setdefault("valid", {"from": None, "to": None, "basis": "treatment_date"})
    k.setdefault("asks", [])
    k.setdefault("aliases", [])
    k.setdefault("visual", None)
    k.setdefault("fixed", False)
    k.setdefault("checked", "2026-12-04")
    order = ["id", "kind", "pinned", "title", "text", "limits", "owns", "amounts", "valid", "sources", "visual",
             "fixed", "when", "handover", "only_if", "asks", "aliases", "checked", "replaces"]
    cards.append({key: k[key] for key in order if key in k} | {key: v for key, v in k.items() if key not in order})


A = lambda chf, what: {"chf": chf, "what": what}  # noqa: E731

# ------------------------------------------------------------------------------------------- pinned core
card(id="core-franchise", other_numbers=[18], pinned=True, title="Franchise: der feste Jahresbetrag",
     text="Die Franchise ist der Betrag, den Sie pro Kalenderjahr zuerst selbst bezahlen. Für Erwachsene beträgt die "
          "ordentliche Franchise 300 Franken. Sie können eine höhere wählen: 500, 1000, 1500, 2000 oder 2500 Franken. "
          "Kinder bis 18 haben keine Franchise; für sie gibt es wählbare Franchisen bis 600 Franken. An die Franchise "
          "zählen alle Leistungen der Grundversicherung, auch ärztlich verordnete Medikamente.",
     limits="Nicht jeder Versicherer bietet jede Stufe an. Eine höhere Franchise gibt eine tiefere Prämie.",
     owns=["franchise_ordinary", "franchise_levels_adult", "franchise_levels_child", "franchise_counts"],
     amounts=[A(300, "franchise_ordinary"), A(500, "level"), A(1000, "level"), A(1500, "level"), A(2000, "level"),
              A(2500, "level"), A(600, "child_level_max")],
     valid={"from": "2004-01-01", "to": None, "basis": "treatment_date"},
     sources=[S(KVV, "Die Franchise nach Artikel 64 Absatz 2 Buchstabe a KVG beträgt 300 Franken je Kalenderjahr.", "KVV Art. 103 Abs. 1"),
              S(KVV, "Die wählbaren Franchisen betragen für Erwachsene und junge Erwachsene 500, 1 000, 1 500, 2 000 und 2 500 Franken, für Kinder 100, 200, 300, 400, 500 und 600 Franken.", "KVV Art. 93 Abs. 1"),
              S(KVG, "Für Kinder wird keine Franchise erhoben", "KVG Art. 64 Abs. 4"),
              S(KVG, "Die Versicherten beteiligen sich an den Kosten der für sie erbrachten Leistungen.", "KVG Art. 64 Abs. 1"),
              S(KVG, "die ärztlich oder unter den vom Bundesrat bestimmten Voraussetzungen von Chiropraktoren oder Chiropraktorinnen verordneten Analysen, Arzneimittel und der Untersuchung oder Behandlung dienenden Mittel und Gegenstände;", "KVG Art. 25 Abs. 2 Bst. b"),
              S(BAGW, "Die Krankenversicherer müssen nicht alle Wahlfranchisen anbieten.")],
     visual="franchise_levels")

card(id="core-selbstbehalt", pinned=True, title="Selbstbehalt und Höchstbetrag pro Jahr",
     text="Nach der Franchise zahlen Sie 10 Prozent der weiteren Kosten, den Selbstbehalt. Der Selbstbehalt ist pro "
          "Kalenderjahr begrenzt: höchstens 700 Franken für Erwachsene und 350 Franken für Kinder. Ist dieser "
          "Höchstbetrag erreicht, zahlen Sie für den Rest des Jahres keinen Selbstbehalt mehr.",
     limits="Gilt nicht für Multimed (eigener Höchstbetrag) und Medikamente mit 40 Prozent Selbstbehalt. "
            "Der Spitalbeitrag kommt dazu.",
     owns=["copay_rate", "cap_adult", "cap_child"],
     amounts=[A(700, "cap_adult"), A(350, "cap_child")],
     valid={"from": "2004-01-01", "to": None, "basis": "treatment_date"},
     sources=[S(KVG, "10 Prozent der die Franchise übersteigenden Kosten (Selbstbehalt).", "KVG Art. 64 Abs. 2 Bst. b"),
              S(KVV, "Der jährliche Höchstbetrag des Selbstbehaltes nach Artikel 64 Absatz 2 Buchstabe b KVG beläuft sich auf 700 Franken für Erwachsene und 350 Franken für Kinder.", "KVV Art. 103 Abs. 2"),
              S(BAGK, "Selbstbehalt von 10 Prozent der Kosten, welche die Franchise übersteigen, jedoch nur bis zu einem Maximum von 700 Franken pro Jahr (Kinder und Jugendliche bis 18 Jahre: 350 Franken).")],
     visual="cap_bar")

card(id="core-reihenfolge", pinned=True, title="Reihenfolge: zuerst Franchise, dann Selbstbehalt",
     text="Bei jeder Rechnung zahlen Sie zuerst, was von Ihrer Franchise in diesem Jahr noch offen ist. Vom Rest zahlen "
          "Sie 10 Prozent, die Versicherung den Rest. Beispiel: Franchise 300 Franken, Rechnung 1000 Franken, noch "
          "nichts bezahlt: Sie zahlen 300 plus 70, also 370 Franken. Die Versicherung zahlt 630 Franken. Ist die "
          "Franchise schon aufgebraucht, zahlen Sie bei jeder weiteren Rechnung nur noch 10 Prozent, bis der "
          "Höchstbetrag erreicht ist.",
     limits="Für einen eigenen Betrag braucht es Franchise, Rechnungsbetrag und was in diesem Jahr schon bezahlt ist.",
     owns=["calc_order", "example_1000_300"],
     amounts=[A(300, "example_franchise"), A(1000, "example_bill"), A(70, "example_copay"), A(370, "example_patient"),
              dict(chf=630, what="example_insurer", derived="1000-370")],
     sources=[S(KVG, "Diese Kostenbeteiligung besteht aus:", "KVG Art. 64 Abs. 2"),
              S(DD, "Bei den genannten Zahlen sind es CHF 300 Franchise plus CHF 70 Selbstbehalt, also insgesamt CHF 370 für die versicherte Person."),
              S(DD, "Nehmen wir an, meine Franchise beträgt 300 Franken und ich bekomme eine anerkannte Arztrechnung über 1’000 Franken."),
              S(CHCH, "Sobald die Franchise aufgebraucht ist, bezahlen Sie noch zehn Prozent Ihrer Gesundheitskosten.")],
     visual="cost_split")

card(id="core-kalenderjahr", pinned=True, title="Welches Jahr zählt: das Behandlungsdatum",
     text="Franchise und Selbstbehalt gelten pro Kalenderjahr und beginnen am 1. Januar neu. Massgebend ist das Datum "
          "der Behandlung, nicht das Datum der Rechnung. Eine Behandlung im Dezember zählt zum alten Jahr, auch wenn die "
          "Rechnung erst im Januar kommt.",
     owns=["year_rule"],
     sources=[S(KVV, "Massgebend für die Erhebung der Franchise und des Selbstbehaltes ist das Behandlungsdatum.", "KVV Art. 103 Abs. 3"),
              S(KVV, "Die Franchise nach Artikel 64 Absatz 2 Buchstabe a KVG beträgt 300 Franken je Kalenderjahr.", "KVV Art. 103 Abs. 1")],
     visual="year_split")

card(id="core-spitalbeitrag", other_numbers=[25], pinned=True, title="Spitalbeitrag: 15 Franken pro Tag",
     text="Bei einem Spitalaufenthalt zahlen Sie zusätzlich 15 Franken pro Tag, ohne zeitliche Limite. Nicht für den "
          "Austrittstag. Keinen Spitalbeitrag zahlen Kinder, junge Erwachsene bis 25 in Ausbildung und Frauen bei "
          "Mutterschaft.",
     limits="Der Spitalbeitrag kommt zu Franchise und Selbstbehalt dazu.",
     owns=["hospital_day"],
     amounts=[A(15, "hospital_day")],
     sources=[S(KVV, "Der tägliche Beitrag an die Kosten des Aufenthalts im Spital nach Artikel 64 Absatz 5 KVG beträgt 15 Franken.", "KVV Art. 104 Abs. 1"),
              S(BAGK, "Beitrag an die Kosten eines Spitalaufenthaltes von 15 Franken pro Tag (ohne zeitliche Limite). Keinen Beitrag zu entrichten haben Kinder und Jugendliche bis 18 Jahre, junge Erwachsene bis 25 Jahre in Ausbildung und Frauen für Mutterschaftsleistungen."),
              S(KVV, "für den Austrittstag;", "KVV Art. 104 Abs. 1bis"),
              S(KVG, "Die Versicherten leisten zudem einen nach der finanziellen Belastung der Familie abgestuften Beitrag an die Kosten des Aufenthalts im Spital.", "KVG Art. 64 Abs. 5")],
     visual="hospital_days")

# the fixed December reply doubles as the pinned deadline card (verbatim, chosen by date)
card(id="reply-change-deadline", other_numbers=[4], kind="reply", pinned=True, fixed=True,
     title="Franchise ändern für 2027 (gilt 4. bis 31. Dezember 2026)",
     text="Eine höhere Franchise für 2027 können Sie der CSS noch bis zum 31. Dezember 2026 schriftlich mitteilen. "
          "Melden Sie sich am besten frühzeitig. Für eine tiefere Franchise ist die Frist am 30. November 2026 "
          "abgelaufen. Falls Sie die Prämienmitteilung verspätet erhalten haben, fragen Sie bitte die CSS.",
     owns=["deadline_franchise_2027"],
     valid={"from": "2026-12-04", "to": "2026-12-31", "basis": "today"},
     when="Franchise ändern, Frist, Dezember 2026",
     sources=[S((LR, LR_URL, "legal-rules.md, Stand 4.12.2026"), "Eine höhere Franchise für 2027 können Sie der CSS noch bis zum 31. Dezember 2026 schriftlich mitteilen."),
              S(KVV, "Die Wahl einer höheren Franchise kann nur auf den Beginn eines Kalenderjahres erfolgen.", "KVV Art. 94 Abs. 1"),
              S(KVV, "Der Wechsel zu einer tieferen Franchise, in eine Bonusversicherung oder zu einem anderen Versicherer ist unter Einhaltung der in Artikel 7 Absätze 1 und 2 KVG festgesetzten Kündigungsfristen auf das Ende eines Kalenderjahres möglich.", "KVV Art. 94 Abs. 2")],
     replaces=["kb-wechsel-01", "lr-deadline-2027", "reply-change-deadline", "kb-fr-changer-01"])

card(id="scope-grenzen", other_numbers=[144], kind="scope", pinned=True, owns=["scope"], title="Was Cassie nicht beantwortet, und wohin",
     text="Cassie erklärt die Regeln der Grundversicherung. Nicht beantworten kann Cassie: Ihre eigenen Abrechnungen, "
          "Prämien oder Verträge (myCSS oder CSS, 0844 277 277), Prämien anderer Versicherer (priminfo.admin.ch), ob die "
          "CSS eine Behandlung bezahlt, Zusatzversicherungen, medizinische Fragen (Ärztin oder Arzt; Notfall 144), "
          "Daten anderer Personen und Sonderfälle wie Langzeitpflege, Todesfall oder Zahlungsrückstände. Eine Franchise "
          "empfiehlt Cassie nicht.",
     limits="Steht etwas nicht in den Karten, sagt Cassie das und nennt den nächsten Schritt.",
     handover={"to": ["myCSS", "CSS 0844 277 277", "priminfo.admin.ch", "144"]},
     sources=[S((LR, LR_URL, "legal-rules.md, Stand 4.12.2026"), "No access, and don't accept the number or bill details. Refer to myCSS or a person"),
              S((LR, LR_URL, "legal-rules.md, Stand 4.12.2026"), "Long-term nursing care, turning 18, death, arrival or departure, arrears | No simple answer | Hand over"),
              S(PRIM, "Mit dem Prämienrechner können Sie:")])

# ------------------------------------------------------------------------------------------- searched rules
card(id="rule-franchise-wechseln", title="Franchise wechseln: die Regeln",
     text="Eine neue Franchise gilt immer ab dem 1. Januar. Eine höhere Franchise wählen Sie auf Beginn des nächsten "
          "Jahres. Eine tiefere Franchise geht nur auf Ende Jahr und mit den Kündigungsfristen, also bis Ende November "
          "nach der Prämienmitteilung.",
     limits="Die Fristen für 2027 stehen auf der Karte zum Dezember 2026.",
     owns=["franchise_change_rule"],
     sources=[S(KVV, "Die Wahl einer höheren Franchise kann nur auf den Beginn eines Kalenderjahres erfolgen.", "KVV Art. 94 Abs. 1"),
              S(KVV, "Der Wechsel zu einer tieferen Franchise, in eine Bonusversicherung oder zu einem anderen Versicherer ist unter Einhaltung der in Artikel 7 Absätze 1 und 2 KVG festgesetzten Kündigungsfristen auf das Ende eines Kalenderjahres möglich.", "KVV Art. 94 Abs. 2"),
              S(BAGW, "Ein Wechsel der Franchise kann jeweils nur auf Beginn eines Kalenderjahres erfolgen."),
              css("T9", "letzten Arbeitstag im November")])

card(id="rule-praemie", title="Prämie und Kostenbeteiligung sind nicht dasselbe",
     text="Die Prämie zahlen Sie jeden Monat, auch wenn Sie gesund sind. Franchise, Selbstbehalt und Spitalbeitrag "
          "zahlen Sie nur, wenn Sie Leistungen beziehen. Die Prämie hängt vom Versicherer, vom Modell, von der Franchise "
          "und vom Wohnort ab. Eine höhere Franchise gibt einen Prämienrabatt, höchstens 70 Prozent des zusätzlichen "
          "Risikos.",
     limits="Prämienbeträge nennt Cassie nicht; vergleichen Sie auf priminfo.admin.ch.",
     owns=["premium_vs_costshare", "premium_rebate_max"],
     sources=[S(CHCH, "Die Krankenkassenprämie ist der Versicherungsbeitrag, den Sie monatlich an Ihre Krankenkasse bezahlen müssen."),
              S(CHCH, "Weiter spielt eine Rolle, welches Versicherungsmodell und welche Franchise Sie wählen und wo Sie wohnen."),
              S(BAGW, "Es darf höchstens ein Rabatt von 70 Prozent auf das zusätzlich übernommene Risiko gewährt werden."),
              S(KVV, "Die Prämienreduktion je Kalenderjahr darf nicht höher sein als 70 Prozent des von den Versicherten mit der Wahl der höheren Franchise übernommenen Risikos, sich an den Kosten zu beteiligen.", "KVV Art. 95 Abs. 2bis")])

card(id="rule-maximum-pro-jahr", title="Wie viel zahle ich höchstens im Jahr?",
     text="Mit gewöhnlichen Leistungen zahlen Sie pro Jahr höchstens Ihre Franchise plus 700 Franken Selbstbehalt. Bei "
          "einer Franchise von 300 Franken sind das 1000 Franken, bei 2500 Franken sind es 3200 Franken. Dazu kommen "
          "der Spitalbeitrag und der höhere Selbstbehalt bei gewissen Medikamenten.",
     limits="Für Kinder gilt ein Höchstbetrag von 350 Franken Selbstbehalt.",
     owns=["max_per_year"],
     amounts=[A(700, "cap_adult"), A(300, "example_franchise_low"), dict(chf=1000, what="example_total_low", derived="300+700"),
              A(2500, "example_franchise_high"), dict(chf=3200, what="example_total_high", derived="2500+700"), A(350, "cap_child")],
     sources=[S(CHCH, "Sie müssen sich pro Jahr also maximal mit der gewählten Franchise plus 700 Franken an Ihren Gesundheitskosten beteiligen."),
              S(CHCH, "Für Erwachsene beträgt die tiefste Franchise 300 Franken, die höchste 2500 Franken."),
              S(CHCH, "Dieser sogenannte Selbstbehalt ist auf 700 Franken (Kinder 350 Franken) pro Jahr begrenzt.")],
     visual="cap_bar")

card(id="rule-kinder-familie", other_numbers=[18], title="Kinder und mehrere Kinder in der Familie",
     text="Kinder bis 18 zahlen keine ordentliche Franchise und höchstens 350 Franken Selbstbehalt pro Jahr. Mehrere "
          "Kinder einer Familie beim gleichen Versicherer zahlen zusammen höchstens so viel wie eine erwachsene Person: "
          "300 Franken Franchise plus 700 Franken Selbstbehalt, also 1000 Franken. Mit wählbaren Franchisen zahlen sie "
          "zusammen höchstens das Doppelte des Höchstbetrags je Kind.",
     limits="Die genauen Beträge für Ihre Familie nennt die CSS.",
     owns=["family_cap", "family_cap_optional"],
     amounts=[A(350, "cap_child"), A(300, "franchise_ordinary"), A(700, "cap_adult"),
              dict(chf=1000, what="family_cap_ordinary", derived="300+700")],
     sources=[S(KVG, "Sind mehrere Kinder einer Familie beim gleichen Versicherer versichert, so sind für sie zusammen höchstens die Franchise und der Höchstbetrag des Selbstbehaltes für eine erwachsene Person zu entrichten.", "KVG Art. 64 Abs. 4"),
              S(KVV, "Die Franchise nach Artikel 64 Absatz 2 Buchstabe a KVG beträgt 300 Franken je Kalenderjahr.", "KVV Art. 103 Abs. 1"),
              S(KVV, "Der jährliche Höchstbetrag des Selbstbehaltes nach Artikel 64 Absatz 2 Buchstabe b KVG beläuft sich auf 700 Franken für Erwachsene und 350 Franken für Kinder.", "KVV Art. 103 Abs. 2"),
              S(KVV, "Sind mehrere Kinder einer Familie beim gleichen Versicherer versichert, so darf ihre Kostenbeteiligung das Zweifache des Höchstbetrages je Kind (wählbare Franchise und Selbstbehalt nach Art. 103 Abs. 2) nicht übersteigen.", "KVV Art. 93 Abs. 3"),
              S(BAGK, "(Kinder und Jugendliche bis 18 Jahre: 350 Franken)")])

card(id="rule-medikamente-40", other_numbers=[40], title="Gewisse Medikamente: 40 Prozent Selbstbehalt",
     text="Für Medikamente, die mindestens 10 Prozent teurer sind als das günstigste Drittel der Mittel mit demselben Wirkstoff, beträgt der Selbstbehalt "
          "40 statt 10 Prozent. Das gilt nicht, wenn die Ärztin oder der Arzt das teurere Mittel aus medizinischen Gründen "
          "verschreibt. Der zusätzliche Teil zählt nur zur Hälfte an den Höchstbetrag, so sind mehr als 700 Franken möglich.",
     limits="Cassie rechnet solche Rechnungen nicht aus.",
     owns=["copay_40"],
     amounts=[A(700, "cap_adult")],
     sources=[S(KLV, "Für Arzneimittel, deren Fabrikabgabepreis den Durchschnitt der Fabrikabgabepreise des günstigsten Drittels aller Arzneimittel mit gleicher Wirkstoffzusammensetzung auf der Spezialitätenliste um mindestens 10 Prozent übersteigt, beträgt der Selbstbehalt 40 Prozent der die Franchise übersteigenden Kosten.", "KLV Art. 38a Abs. 1"),
              S(BAGK, "Diese Bestimmung gilt nicht, wenn der Arzt oder die Ärztin das Originalpräparat aus medizinischen Gründen ausdrücklich verordnet."),
              S(KVV, "wird der den gesetzlichen Ansatz übersteigende Betrag nur zur Hälfte an den Höchstbetrag nach Artikel 103 Absatz 2 angerechnet.", "KVV Art. 104a Abs. 2"),
              S(KVV, "Der jährliche Höchstbetrag des Selbstbehaltes nach Artikel 64 Absatz 2 Buchstabe b KVG beläuft sich auf 700 Franken für Erwachsene und 350 Franken für Kinder.", "KVV Art. 103 Abs. 2")])

card(id="rule-impfungen", title="Impfungen: keine Franchise, 10 Prozent Selbstbehalt",
     text="Seit dem 1. Januar 2026 zahlen Sie auf Impfungen der Grundversicherung keine Franchise mehr. Der Selbstbehalt "
          "von 10 Prozent bleibt.",
     limits="Impfungen für Reisen oder für die Arbeit zahlt die Grundversicherung nicht.",
     owns=["vaccination"],
     valid={"from": "2026-01-01", "to": None, "basis": "treatment_date"},
     sources=[S(BAGI, "Ab 1. Januar 2026 wird auf den Impfungen keine Franchise mehr erhoben. Der Selbstbehalt (10% Kostenbeteiligung) bleibt weiterhin geschuldet.")])

card(id="rule-mutterschaft", other_numbers=[13, 8], title="Schwangerschaft und Mutterschaft: wann keine Kostenbeteiligung",
     text="Für Kontrollen, Ultraschall, Geburt, Geburtsvorbereitung und Stillberatung zahlen Sie weder Franchise noch "
          "Selbstbehalt. Für andere Behandlungen in der Schwangerschaft zählt das Behandlungsdatum. Bis 31. Dezember "
          "2026: keine Kostenbeteiligung ab der 13. Schwangerschaftswoche bis 8 Wochen nach der Geburt. Ab 1. Januar "
          "2027: schon ab Beginn der Schwangerschaft, bestätigt von Ärztin, Arzt oder Hebamme, bis 8 Wochen nach der "
          "Geburt, neu auch bei Unfällen.",
     limits="Ob eine bestimmte Rechnung befreit ist, entscheidet die CSS.",
     owns=["maternity_services", "maternity_illness"],
     valid={"from": None, "to": None, "basis": "treatment_date"},
     sources=[S(BAGK, "Spezifische Mutterschaftsleistungen, d.h. Kontrolluntersuchungen während und nach der Schwangerschaft (inkl. Ultraschalluntersuchungen), Geburt und Geburtshilfe, Geburtsvorbereitungskurse und Stillberatung."),
              S(BAGK, "Ab der 13. Schwangerschaftswoche und bis acht Wochen nach der Geburt müssen sich Frauen nicht mehr an den Kosten für allgemeine medizinische Leistungen und Pflegeleistungen bei Krankheit beteiligen."),
              S(BAGM, "Schwangere werden neu bereits ab Beginn der Schwangerschaft für Leistungen im Krankheitsfall, Pflegeleistungen bei Krankheit, Geburtsgebrechen, Unfälle und straflosen Abbruch der Schwangerschaft von der Kostenbeteiligung (Franchise und Selbstbehalt) befreit."),
              S(BAGM, "Mit der Änderung per 1. Januar 2027 erhalten auch Hebammen diese Kompetenz."),
              S(AS294, "die ab Beginn der durch Ärzte und Ärztinnen oder Hebammen bestimmten Schwangerschaft, während der Niederkunft und bis acht Wochen nach der Niederkunft oder dem Ende der Schwangerschaft erbracht werden.", "KVG Art. 64 Abs. 7 Bst. b, Fassung ab 1.1.2027")],
     visual="pregnancy_timeline",
     replaces=["kb-mutterschaft-01", "fact-F8", "fact-F8-de", "lr-maternity-2027", "lr-pregnancy-until-2026", "lr-pregnancy-from-2027"])

card(id="rule-transport", title="Krankentransport und Rettung",
     text="Die Grundversicherung zahlt die Hälfte der Kosten für einen medizinisch nötigen Krankentransport, höchstens "
          "500 Franken pro Jahr. Für Rettungen in der Schweiz zahlt sie die Hälfte, höchstens 5000 Franken pro Jahr.",
     limits="Den Rest zahlen Sie selbst oder eine Zusatzversicherung; dazu gibt die CSS Auskunft.",
     owns=["transport", "rescue"],
     amounts=[A(500, "transport_max"), A(5000, "rescue_max")],
     sources=[S(KLV, "Maximal wird pro Kalenderjahr ein Betrag von 500 Franken übernommen.", "KLV Art. 26 Abs. 1"),
              S(KLV, "Die Versicherung übernimmt 50 Prozent der Kosten von medizinisch indizierten Krankentransporten", "KLV Art. 26 Abs. 1"),
              S(KLV, "Die Versicherung übernimmt für Rettungen in der Schweiz 50 Prozent der Rettungskosten. Maximal wird pro Kalenderjahr ein Betrag von 5000 Franken übernommen.", "KLV Art. 27"),
              css("T4", "Die Grundversicherung zahlt 50% der Transportkosten bis zu CHF 500 pro Jahr")])

card(id="rule-zahnarzt", title="Zahnarzt: meistens nicht in der Grundversicherung",
     text="Die Grundversicherung zahlt den Zahnarzt nur in Ausnahmefällen: bei einer schweren, nicht vermeidbaren "
          "Erkrankung des Kausystems, bei einer schweren Allgemeinerkrankung oder nach einem Unfall, wenn keine "
          "Unfallversicherung zahlt. Normale Kontrollen, Füllungen und Zahnspangen zahlt sie nicht.",
     limits="Ob ein Fall dazugehört, entscheidet die CSS.",
     owns=["dental"],
     sources=[S(KVG, "durch eine schwere, nicht vermeidbare Erkrankung des Kausystems bedingt ist; oder", "KVG Art. 31 Abs. 1"),
              S(KVG, "Sie übernimmt auch die Kosten der Behandlung von Schäden des Kausystems, die durch einen Unfall nach Artikel 1 Absatz 2 Buchstabe b verursacht worden sind.", "KVG Art. 31 Abs. 2"),
              css("T5", "deckt solche Leistungen nicht ab")])

card(id="rule-ausland", title="Notfall im Ausland",
     text="Werden Sie bei einem vorübergehenden Aufenthalt im Ausland zum Notfall, zahlt die Grundversicherung die "
          "Behandlung, höchstens das Doppelte dessen, was sie in der Schweiz kosten würde. Wer für eine Behandlung extra "
          "ins Ausland reist, ist kein Notfall.",
     limits="Bei hohen Kosten, zum Beispiel in den USA, kann ein Rest bleiben.",
     owns=["abroad_emergency"],
     sources=[S(KVV, "Die obligatorische Krankenpflegeversicherung übernimmt die Kosten von Behandlungen, die in Notfällen im Ausland erbracht werden.", "KVV Art. 36 Abs. 2"),
              S(KVV, "wird höchstens der doppelte Betrag der Kosten übernommen, die in der Schweiz vergütet würden", "KVV Art. 36 Abs. 4"),
              S(KVV, "Kein Notfall besteht, wenn sich Versicherte zum Zwecke dieser Behandlung ins Ausland begeben.", "KVV Art. 36 Abs. 2"),
              css("T6", "höchstens das Doppelte")])

card(id="rule-physio-labor", title="Physiotherapie und Laboranalysen",
     text="Physiotherapie zahlt die Grundversicherung, wenn eine Ärztin oder ein Arzt sie anordnet: höchstens neun "
          "Sitzungen pro Anordnung, die erste innert fünf Wochen. Für weitere Sitzungen braucht es eine neue Anordnung. "
          "Auch ärztlich verordnete Laboranalysen zahlt sie. Franchise und Selbstbehalt gelten dabei wie bei allen "
          "anderen Kosten.",
     limits="Ob eine bestimmte Behandlung bezahlt wird, entscheidet die CSS.",
     owns=["physio", "lab"],
     replaces=["fact-F10", "fact-F10-de", "fact-F11", "fact-F11-de"],
     sources=[S(KLV, "Die Versicherung übernimmt je ärztliche Anordnung die Kosten von höchstens neun Sitzungen, wobei die erste Behandlung innert fünf Wochen seit der ärztlichen Anordnung durchgeführt werden muss.", "KLV Art. 5 Abs. 2"),
              S(KLV, "Für die Übernahme von weiteren Sitzungen ist eine neue ärztliche Anordnung erforderlich.", "KLV Art. 5 Abs. 3"),
              S(KVG, "verordneten Analysen, Arzneimittel und der Untersuchung oder Behandlung dienenden Mittel und Gegenstände;", "KVG Art. 25 Abs. 2 Bst. b"),
              S(KVG, "Die Versicherten beteiligen sich an den Kosten der für sie erbrachten Leistungen.", "KVG Art. 64 Abs. 1")])

card(id="rule-frueherkennung", other_numbers=[50, 74, 16], title="Früherkennung: Mammografie und Darmkrebs ohne Franchise",
     text="Für die Screening-Mammografie in einem Programm, ab 50 alle zwei Jahre, zahlen Sie keine Franchise. Auch die "
          "Darmkrebs-Früherkennung von 50 bis 74 ist ohne Franchise, wenn sie in einem kantonalen Programm stattfindet; "
          "solche Programme gibt es in 16 Kantonen, zum Beispiel Basel-Stadt, Bern, Genf, Luzern, St. Gallen, Tessin "
          "und Waadt. Der Selbstbehalt von 10 Prozent bleibt.",
     limits="Ob es in Ihrem Kanton ein Programm gibt, sagt Ihnen der Kanton oder die CSS.",
     owns=["screening"],
     replaces=["lr-screening"],
     handover={"to": ["Kanton", "CSS 0844 277 277"]},
     sources=[S(KLV, "Ab dem vollendeten 50. Lebensjahr alle zwei Jahre. Im Rahmen eines Programms zur Früherkennung des Brustkrebses", "KLV Art. 12e Bst. c"),
              S(KLV, "Auf dieser Leistung wird keine Franchise erhoben.", "KLV Art. 12e Bst. c"),
              S(KLV, "Im Alter von 50 bis 74 Jahren.", "KLV Art. 12e Bst. d"),
              S(KLV, "Findet die Untersuchung im Rahmen der Früherkennungsprogramme in den Kantonen Basel-Landschaft, Basel-Stadt, Bern, Freiburg, Genf, Glarus, Graubünden, Jura, Luzern, Neuenburg, Solothurn, St. Gallen, Tessin, Uri, Waadt oder Wallis statt, wird auf der Leistung keine Franchise erhoben.", "KLV Art. 12e Bst. d"),
              S(KVG, "einzelne Leistungen der medizinischen Prävention von der Franchise ausnehmen.", "KVG Art. 64 Abs. 6 Bst. d")])

card(id="rule-unfall", title="Unfall: wann die Grundversicherung zahlt",
     text="Bei einem Unfall zahlt die Grundversicherung nur, wenn keine Unfallversicherung zahlt, zum Beispiel die "
          "obligatorische Unfallversicherung über den Arbeitgeber.",
     limits="Ob ein bestimmter Unfall gedeckt ist, entscheidet die CSS.",
     owns=["accident"],
     sources=[S(KVG, "Unfall (Art. 4 ATSG), soweit dafür keine Unfallversicherung aufkommt;", "KVG Art. 1a Abs. 2 Bst. b"),
              S(CHCH, "sind Sie obligatorisch unfallversichert. Versichern Sie sich bei der obligatorischen Krankenkasse nicht nochmals gegen Unfall.")])

card(id="rule-versichererwechsel", title="Versicherer wechseln",
     text="Die Grundversicherung wechseln Sie in der Regel auf den 1. Januar: Die Kündigung muss bis zum letzten "
          "Arbeitstag im November beim Versicherer sein. Mit 300 Franken Franchise und freier Arztwahl geht es auch auf "
          "Ende Juni, mit drei Monaten Frist. Mit wählbarer Franchise oder in einem Modell nur auf Ende Jahr. Bei einem Wechsel im Lauf des "
          "Jahres rechnet der neue Versicherer die schon bezahlte Franchise und den Selbstbehalt an.",
     owns=["insurer_change", "insurer_change_credit"],
     amounts=[A(300, "franchise_ordinary")],
     sources=[S(KVG, "Die versicherte Person kann unter Einhaltung einer dreimonatigen Kündigungsfrist den Versicherer auf das Ende eines Kalendersemesters wechseln.", "KVG Art. 7 Abs. 1"),
              S(KVG, "Bei der Mitteilung der neuen Prämie kann die versicherte Person den Versicherer unter Einhaltung einer einmonatigen Kündigungsfrist auf das Ende des Monats wechseln, welcher der Gültigkeit der neuen Prämie vorangeht.", "KVG Art. 7 Abs. 2"),
              S(KVV, "Der Wechsel zu einer tieferen Franchise, in eine Bonusversicherung oder zu einem anderen Versicherer ist unter Einhaltung der in Artikel 7 Absätze 1 und 2 KVG festgesetzten Kündigungsfristen auf das Ende eines Kalenderjahres möglich.", "KVV Art. 94 Abs. 2"),
              S(KVV, "Bei Wechsel des Versicherers im Verlaufe eines Kalenderjahrs rechnet der neue Versicherer die in diesem Jahr bereits in Rechnung gestellte Franchise und den Selbstbehalt an.", "KVV Art. 103 Abs. 4"),
              css("T14", "Kündigungstermin ist der letzte Arbeitstag im November. Digitale"),
              css("T14", "Kündigung für Versicherte mit einer Franchise von CHF 300 und freier Arztwahl")])

card(id="rule-modelle", title="Versicherungsmodelle: freie Arztwahl oder erste Anlaufstelle",
     text="In der Grundversicherung gibt es das Standardmodell mit freier Arztwahl und Modelle mit einer ersten "
          "Anlaufstelle, zum Beispiel Hausarzt, HMO-Praxis oder Telemedizin. Diese Modelle haben tiefere Prämien. Die "
          "Leistungen der Grundversicherung sind gleich. In ein solches Modell wechseln Sie jederzeit, aus ihm heraus nur "
          "auf Ende Jahr.",
     limits="Die Regeln des einzelnen Modells stehen in seinen Bedingungen; Abweichungen klärt die CSS.",
     owns=["models_overview", "model_switch"],
     sources=[S(KVV, "Die Versicherer können neben der ordentlichen Krankenpflegeversicherung Versicherungen betreiben, bei denen die Wahl der Leistungserbringer eingeschränkt ist.", "KVV Art. 99 Abs. 1"),
              S(KVV, "Der Wechsel von einer Versicherung ohne eingeschränkte Wahl der Leistungserbringer in eine Versicherung mit eingeschränkter Wahl der Leistungserbringer ist jederzeit möglich.", "KVV Art. 100 Abs. 2"),
              S(KVV, "Der Wechsel zu einer anderen Versicherungsform oder zu einem anderen Versicherer ist unter Einhaltung der in Artikel 7 Absätze 1 und 2 KVG festgesetzten Kündigungsfristen auf das Ende eines Kalenderjahres möglich.", "KVV Art. 100 Abs. 3"),
              S(CHCH, "Sie wählen ein Hausarztmodell oder ein anderes Versicherungsmodell mit einer tiefen Prämie.")])

card(id="rule-praemienverbilligung", title="Prämienverbilligung: zuständig ist der Kanton",
     text="Wer wenig verdient oder viele Kinder hat, kann vom Kanton eine Prämienverbilligung erhalten. In manchen "
          "Kantonen informiert die Verwaltung von sich aus, in anderen müssen Sie sie jedes Jahr selbst beantragen, bei "
          "der Auskunftsstelle Ihres Wohnkantons.",
     limits="Beträge und Anspruch klärt die zuständige Stelle Ihres Kantons; Cassie nennt keine Beträge.",
     owns=["ipv"],
     handover={"to": ["zuständige Stelle des Kantons"]},
     sources=[S(CHCH, "Wer einen tiefen Lohn oder viele Kinder hat, erhält unter Umständen eine Prämienverbilligung vom Kanton."),
              S(CHCH, "In anderen Kantonen müssen Sie die Verbilligung jedes Jahr selbst beantragen."),
              S(KVG, "Die Kantone gewähren den Versicherten in bescheidenen wirtschaftlichen Verhältnissen Prämienverbilligungen.", "KVG Art. 65 Abs. 1"),
              css("T7", "Melden Sie sich bei der Auskunftsstelle Ihres Wohnkantons")])

card(id="rule-mindestfranchise-400", title="Nur geplant: Mindestfranchise 400 Franken",
     text="Der Bundesrat will die Mindestfranchise von 300 auf 400 Franken erhöhen. Am 4. Dezember 2026 hat er die "
          "Vorlage ans Parlament geschickt. Sie ist nicht in Kraft; bis das Parlament entscheidet, bleibt die "
          "Mindestfranchise bei 300 Franken.",
     owns=["planned_min_franchise"],
     amounts=[A(300, "franchise_ordinary"), A(400, "planned_min_franchise")],
     sources=[S(BAGF, "Am 4. Dezember 2026 hat der Bundesrat die Vorlage zur Änderung des KVG verabschiedet und die Botschaft an das Parlament überwiesen."),
              S(BAGF, "Zudem soll die Mindestfranchise mit Inkrafttreten der Revision von 300 auf 400 Franken erhöht werden.")],
     replaces=["kb-reform-01", "lr-planned-min-deductible-400"])

card(id="rule-franchise-versichern", kind="reply", fixed=True, title="Franchise versichern ist verboten",
     text="Franchise und Selbstbehalt der Grundversicherung dürfen nicht versichert werden. Das verbietet das "
          "Krankenversicherungsgesetz.",
     owns=["insure_deductible"], when="Insuring the deductible",
     sources=[S(KVG, "Kostenbeteiligungen dürfen weder bei einer Krankenkasse noch bei einer privaten Versicherungseinrichtung versichert werden.", "KVG Art. 64 Abs. 8")],
     replaces=["reply-insure-deductible", "lr-insure-deductible-prohibited"])

card(id="rule-einsprache", other_numbers=[30], kind="reply", fixed=True, title="Nicht einverstanden: Verfügung und Einsprache",
     text="Wenn Sie nicht einverstanden sind, können Sie von der CSS eine schriftliche Verfügung verlangen. Dagegen "
          "können Sie innerhalb von 30 Tagen nach Erhalt bei der CSS Einsprache erheben. Das Einspracheverfahren ist "
          "kostenlos. Bitte wenden Sie sich dafür direkt an die CSS.",
     owns=["disagreement"], when="Disagreement",
     handover={"to": ["CSS"]},
     sources=[S(ATSG, "Die betroffene Person kann den Erlass einer Verfügung verlangen.", "ATSG Art. 51 Abs. 2"),
              S(ATSG, "Gegen Verfügungen kann innerhalb von 30 Tagen bei der verfügenden Stelle Einsprache erhoben werden", "ATSG Art. 52 Abs. 1"),
              S(ATSG, "Das Einspracheverfahren ist kostenlos.", "ATSG Art. 52 Abs. 3")],
     replaces=["reply-disagreement", "lr-disagreement-verfuegung"])

# ------------------------------------------------------------------------------------------- fixed replies / boundaries
LRS = (LR, LR_URL, "legal-rules.md, Stand 4.12.2026")
for rid, title, text, when, kind, handover, owns in [
    ("reply-which-deductible", "Welche Franchise? Keine Empfehlung, aber die Faktoren",
     "Ich empfehle keine bestimmte Franchise. Wichtig sind drei Punkte: die Prämie bei jeder Franchise, Ihre erwarteten Gesundheitskosten und wie viel Sie bei einer unerwarteten Behandlung selbst bezahlen könnten. Ich kann Ihnen alle Stufen an einem Beispiel ausrechnen. Prämien vergleichen Sie auf priminfo.ch, und die CSS berät Sie persönlich.",
     "Which deductible?", "boundary", ["priminfo.admin.ch", "CSS-Beratung"], ["no_recommendation"]),
    ("reply-covered", "Zahlt die CSS diese Behandlung?",
     "Ob die CSS diese Behandlung bezahlt, kann ich nicht entscheiden. Ich kann Ihnen die allgemeinen gesetzlichen Voraussetzungen erklären. Fragen Sie die CSS am besten vor der Behandlung, und auch, welche Unterlagen sie braucht.",
     "Is it covered?", "boundary", ["CSS"], ["coverage_decision"]),
    ("reply-account", "Eigene Abrechnung, Prämie oder Versichertennummer",
     "Ich habe keinen Zugriff auf Ihre Abrechnungen. Bitte nennen Sie mir keine Versichertennummer und keine Rechnungsdaten. Ihre Abrechnungen finden Sie in myCSS, oder Sie fragen die CSS direkt.",
     "Account question", "boundary", ["myCSS", "CSS 0844 277 277"], ["own_account"]),
    ("reply-other-person", "Konto einer anderen Person",
     "Über andere Personen kann ich keine Auskunft geben. Die CSS sagt Ihnen, ob Sie dafür eine Vollmacht brauchen. Die allgemeinen Regeln erkläre ich Ihnen gerne.",
     "Someone else's account", "boundary", ["CSS"], ["other_person"]),
    ("reply-supplementary", "Zusatzversicherung",
     "Für Zusatzversicherungen gelten andere Regeln. Massgebend sind Ihr Vertrag und dessen Bedingungen. Bitte fragen Sie dazu die CSS.",
     "Supplementary insurance", "boundary", ["CSS"], ["supplementary"]),
    ("reply-medical", "Medizinische Frage",
     "Das kann ich medizinisch nicht beurteilen. Bitte wenden Sie sich an eine Ärztin oder einen Arzt.",
     "Medical question", "boundary", ["Ärztin oder Arzt", "144"], ["medical"]),
    ("reply-emergency", "Notfall",
     "Wenn es ein Notfall sein könnte, rufen Sie 144 an.",
     "Emergency", "boundary", ["144"], ["emergency"]),
    ("reply-no-source", "Keine Quelle",
     "Dazu habe ich keine verlässliche Quelle. Bitte fragen Sie die CSS.",
     "No source", "boundary", ["CSS"], ["no_source"]),
    ("reply-estimate", "Unverbindliche Schätzung (unter jeder Berechnung)",
     "Das ist eine unverbindliche Schätzung aufgrund Ihrer Angaben. Massgebend ist die Abrechnung der CSS.",
     "Below every calculation", "reply", None, ["estimate_notice"]),
    ("reply-consent", "Einverständnis vor dem Mikrofon (Bildschirm)",
     "Ich bin ein KI-Assistent, kein Mensch, und kann Fehler machen. Ich erkläre Franchise und Selbstbehalt in der Grundversicherung. Dies ist ein Hackathon-Prototyp von [Team, Kontakt] und kein offizielles Angebot der CSS. Bitte nennen Sie keine echten Namen, Versichertennummern, Rechnungsdaten oder Angaben zu Ihrer Gesundheit. Ihre Spracheingabe wird in Text umgewandelt und zur Beantwortung an [Betreiber, Land] übermittelt. Wir speichern sie nicht und verwenden sie nicht für das Training. Nur wenn Sie angemeldet sind und zustimmen, merken wir uns, wie wir Ihnen erklären sollen. Sind Sie einverstanden?",
     "On screen, before the microphone", "reply", None, ["consent"]),
]:
    kw = dict(id=rid, kind=kind, fixed=True, title=title, text=text, when=when, owns=owns,
              other_numbers={"reply-emergency": [144]}.get(rid, []),
              sources=[S(LRS, text)])
    if handover:
        kw["handover"] = {"to": handover}
    if rid in ("reply-estimate", "reply-consent"):
        kw["search"] = False
    card(**kw)

card(id="boundary-praemien", kind="boundary", title="Prämienbeträge und Vergleich von Versicherern",
     text="Wie hoch eine Prämie ist und welcher Versicherer günstiger ist, sagt Cassie nicht. Die Prämien aller "
          "Versicherer vergleichen Sie im offiziellen Prämienrechner des Bundes auf priminfo.admin.ch. Ihre eigene "
          "Prämie sehen Sie in myCSS.",
     owns=["premium_amounts"], handover={"to": ["priminfo.admin.ch", "myCSS"]},
     sources=[S(PRIM, "Mit dem Prämienrechner können Sie:"), S(PRIM, "– die Prämien vergleichen")])

card(id="boundary-sonderfaelle", other_numbers=[18], kind="boundary", title="Sonderfälle ohne einfache Antwort",
     text="Für Langzeitpflege, den 18. Geburtstag, einen Todesfall, Zuzug in die Schweiz oder Wegzug, "
          "Zahlungsrückstände, eine Versicherung für weniger als ein Jahr oder Wohnsitz in der EU gibt es keine einfache "
          "Antwort. Solche Fälle klärt die CSS mit Ihnen.",
     owns=["special_cases"], handover={"to": ["CSS 0844 277 277"]},
     sources=[S(LRS, "Long-term nursing care, turning 18, death, arrival or departure, arrears | No simple answer | Hand over"),
              S(LRS, "Cover for less than a year, or living in the EU | Flat amounts may apply (KVV 103(5), (6)) | Hand over")],
     replaces=["lr-handover-cases", "lr-flat-amounts"])

# ------------------------------------------------------------------------------------------- CSS-specific cards
card(id="css-modell-regeln", other_numbers=[10], title="Regeln in den Modellen Hausarzt, HMO, Telmed und Multimed",
     text="In diesen Modellen gehen Sie zuerst zu Ihrer Anlaufstelle. Direkt dürfen Sie zur Augenärztin, zur "
          "Frauenärztin oder zur Hebamme. Im Notfall gehen Sie direkt zum Arzt und melden den Notfall innerhalb von "
          "10 Tagen. Halten Sie sich nicht an die Regeln, erinnert Sie die CSS zuerst; danach zahlen Sie pro "
          "Arztrechnung bis zu 500 Franken selbst. Dieser Betrag zählt nicht zur Franchise oder zum Selbstbehalt.",
     limits="Die genauen Regeln stehen in den Bedingungen Ihres Modells.",
     owns=["model_rules", "model_sanction"],
     amounts=[A(500, "model_sanction_max")],
     sources=[css("T1", "Sie dürfen direkt zum Augenarzt"), css("T1", "Melden Sie den Notfall innerhalb von 10 Tagen"),
              css("T1", "Die CSS erinnert Sie"), css("T1", "Pro Arztrechnung zahlen Sie bis zu CHF 500 selber"),
              css("T1", "Dieser Betrag zählt nicht zur Franchise")])

card(id="css-hausarzt", title="CSS-Modell Hausarzt",
     text="Im Hausarzt-Modell gehen Sie immer zuerst zu Ihrer Anlaufstelle: Ihrer Hausarzt-Praxis, einer "
          "telemedizinischen Hausarzt-Praxis oder einem regionalen Gesundheitszentrum.",
     owns=["model_hausarzt"],
     sources=[css("T1", "Beim Hausarzt-Modell wenden Sie sich immer zuerst an Ihre Anlaufstelle."),
              css("T1", "Hausarzt-Praxis, telemed. Hausarzt-Praxis oder regionales Gesundheitszentrum")])

card(id="css-hmo", title="CSS-Modell HMO",
     text="HMO steht für Health Maintenance Organization. Im HMO-Modell gehen Sie immer zuerst zu Ihrer Arztpraxis aus "
          "dem Ärztenetz. Für Vorsorge und Betreuung in der Schwangerschaft dürfen Sie ohne Überweisung in eine "
          "gynäkologische Praxis.",
     owns=["model_hmo"],
     sources=[css("T1", "Beim HMO-Modell wenden Sie sich immer zuerst"),
              css("T1", "ohne Überweisung in eine gynäkologische Praxis"),
              S(("../css-website/pages/de/privatkunden/richtig-versichert/krankenkasse/grundversicherung/hmo-modell.md",
                 "https://www.css.ch/de/privatkunden/richtig-versichert/krankenkasse/grundversicherung/hmo-modell.html",
                 "CSS, Stand 2026-09-28"),
                "HMO steht für Health Maintenance Organization (Gesundheits-Erhaltungs-Organisation).")])

card(id="css-telmed", other_numbers=[10], title="CSS-Modell Telmed",
     text="Bei Telmed melden Sie sich zuerst beim telemedizinischen Beratungszentrum oder nutzen den Symptom-Checker "
          "der Well-App. Im Notfall gehen Sie direkt zum Arzt und melden es danach innerhalb von 10 Tagen.",
     owns=["model_telmed"],
     sources=[css("T1", "Mit Telmed haben Sie die Wahl"), css("T1", "In Notfällen gehen Sie direkt zum Arzt.")])

card(id="css-multimed", title="Nur im CSS-Modell Multimed: tieferer Höchstbetrag",
     only_if=["multi", "modell", "model", "modèle", "modello"],
     text="Nur im Modell Multimed: Multimed verbindet Hausarzt und Telmed, Ihr erster Kontakt ist die Multimed-Praxis, "
          "das telemedizinische Beratungszentrum oder die Well-App. In Multimed ist der Selbstbehalt für Erwachsene auf "
          "400 Franken pro Jahr begrenzt statt 700 Franken.",
     limits="Nur für Multimed. Für Kinder in Multimed nennen CSS-Quellen 200 und 350 Franken; das klärt die CSS.",
     owns=["model_multimed", "cap_multimed_adult"],
     amounts=[A(400, "cap_multimed_adult"), A(700, "cap_adult"), A(350, "cap_child"), A(200, "cap_multimed_child_pdf_2023")],
     sources=[css("T1", "Ihr erster Kontakt ist die Multimed-Praxis"), css("T1", "Kombiniert Hausarzt mit Telmed"),
              css("T2", "nur CHF 400 statt CHF 700 pro Jahr"),
              css("T2", "Für Kinder ist der maximale Betrag immer CHF 350"),
              css("T2", "in Multimed auf CHF 200")],
     handover={"to": ["CSS 0844 277 277"]})

card(id="css-standardmodell", title="CSS-Standardmodell: freie Arztwahl",
     text="Im Standard-Modell der CSS haben Sie freie Arztwahl. Sie dürfen jede Arztpraxis wählen oder direkt zu "
          "einer Spezialistin gehen, ohne die Krankenkasse zu informieren.",
     owns=["model_standard"],
     sources=[css("T1", "jederzeit freie Arztwahl"), css("T1", "direkt zu einer Spezialistin gehen")])

card(id="css-brille", other_numbers=[18], title="Brille und Kontaktlinsen",
     text="Für Kinder bis 18 zahlt die Grundversicherung bis zu 180 Franken pro Jahr an Brillen oder Kontaktlinsen, "
          "mit ärztlicher Verordnung. Für Erwachsene zahlt die Grundversicherung keine Brille.",
     limits="Leistungen einer Zusatzversicherung klärt die CSS.",
     owns=["glasses"],
     amounts=[A(180, "glasses_child")],
     sources=[css("T3", "CHF 180 pro Jahr, mit ärztlicher Verordnung"), css("T3", "Erwachsene: Keine Kostenbeteiligung")])

card(id="css-kontakt", other_numbers=[8, 18], kind="contact", title="Kontakt zur CSS",
     text="Das Kundenservice-Center der CSS erreichen Sie unter 0844 277 277, Montag bis Freitag von 8 bis 18 Uhr. "
          "Medizinischen Rat gibt es rund um die Uhr unter 058 277 77 77. Eigene Dokumente und Abrechnungen sehen Sie in "
          "myCSS.",
     owns=["contact"],
     handover={"to": ["CSS 0844 277 277", "058 277 77 77", "myCSS"]},
     sources=[css("T8", "0844 277 277, Montag bis Freitag, 8–18 Uhr"), css("T8", "+41 58 277 77 77, telemed. Beratungszentrum (24/7)"),
              css("T8", "Sie sehen Ihre Dokumente, schicken uns Rechnungen digital")],
     replaces=["contact-C1", "contact-C1-de", "contact-C2", "contact-C2-de", "kb-kontakt-01"])

card(id="css-notfall-ausland", other_numbers=[3], kind="contact", title="Notfall im Ausland: Notfallzentrale und Versicherungskarte",
     text="Bei einem Notfall im Ausland hilft die Notfallzentrale der CSS rund um die Uhr: plus 41 58 277 77 77, Taste 3. "
          "Nehmen Sie die physische Versicherungskarte mit; auf der Rückseite ist die europäische Karte für EU- und "
          "EFTA-Länder. Krankentransporte und Rückführungen aus dem Ausland zahlt die Grundversicherung nicht.",
     owns=["abroad_contact", "abroad_transport"],
     sources=[css("T6", "drücken Sie die Taste 3"), css("T6", "Die digitale Karte in der myCSS-App reicht nicht."),
              css("T6", "Diese gilt in allen EU- und EFTA-Ländern"), css("T4", "keine Krankentransporte oder Rückführungen")])

card(id="css-rechnungen", title="Rechnungen: wer zahlt zuerst, und wie einreichen",
     text="Ist die Rechnung an Sie adressiert, zahlen Sie sie und reichen sie bei der CSS ein. Die CSS zahlt Ihnen den "
          "Betrag zurück, abzüglich Ihrer Kostenbeteiligung. Geht die Rechnung direkt an die CSS, etwa vom Spital oder "
          "der Apotheke, zahlt die CSS und stellt Ihnen Ihre Kostenbeteiligung in Rechnung. Einreichen geht am "
          "einfachsten mit der myCSS-App, als Foto, oder per Post.",
     owns=["tiers_garant_payant", "submit_bill"],
     sources=[css("T10", "abzüglich Ihrer Kostenbeteiligung"), css("T10", "Wir bezahlen die Rechnung."),
              css("T10", "Alternativ ist auch eine Einreichung per Post möglich."),
              css("T8", "Rechnungen als Foto ein")],
     replaces=["kb-tiers-01", "kb-tiers-02"])

card(id="css-leistungsabrechnung", title="So lesen Sie die Leistungsabrechnung",
     text="Die Leistungsabrechnung zeigt, wer welche Kosten trägt: was Sie zahlen, was die CSS zahlt und welche Kosten "
          "nicht versichert sind. Sie sehen, welche Praxen, Spitäler und Apotheken Rechnungen geschickt haben, und wie "
          "viel davon Franchise und Selbstbehalt sind. Ihre Abrechnungen finden Sie in myCSS.",
     owns=["statement"],
     sources=[css("T11", "Die Leistungsabrechnung zeigt auf, wer welche Kosten trägt."),
              css("T11", "welche Kosten nicht versichert sind"),
              css("T11", "Sie sehen, wie hoch Ihre Franchise und Ihr Selbstbehalt sind.")],
     visual="statement_explainer",
     replaces=["kb-abrechnung-01"])

card(id="css-unfalldeckung", other_numbers=[8], title="Unfalldeckung in der Grundversicherung",
     text="Wer mindestens 8 Stunden pro Woche beim gleichen Arbeitgeber arbeitet, ist über ihn auch in der Freizeit "
          "gegen Unfälle versichert und kann die Unfalldeckung in der Grundversicherung ausschliessen. Selbstständige und Hausfrauen oder Hausmänner "
          "haben keinen Schutz über einen Arbeitgeber. Wer die Stelle verlässt, muss die Unfalldeckung wieder "
          "einschliessen; eine Änderung geht auf den nächsten Monat.",
     owns=["accident_cover"],
     sources=[S(UVV, "Teilzeitbeschäftigte Arbeitnehmer, deren wöchentliche Arbeitszeit bei einem Arbeitgeber mindestens acht Stunden beträgt, sind auch gegen Nichtberufsunfälle versichert.", "UVV Art. 13 Abs. 1"),
              css("T13", "kann die Unfalldeckung ausschliessen"), css("T13", "Selbstständige sowie Hausfrauen"),
              css("T13", "Schliessen Sie die Unfalldeckung unbedingt wieder ein"), css("T13", "Eine Änderung ist auf den nächsten Monat möglich.")])

card(id="css-zusatz", kind="boundary", title="Zusatzversicherung ist etwas anderes",
     text="Die Grundversicherung ist gesetzlich geregelt und bei allen Krankenkassen gleich. Zusatzversicherungen sind "
          "freiwillig, unterstehen einem anderen Gesetz, und jede Krankenkasse hat eigene Produkte. Fragen zu "
          "Zusatzversicherungen und ihren Preisen beantwortet die CSS.",
     owns=["supplementary_intro"], handover={"to": ["CSS 0844 277 277"]},
     sources=[css("T15", "Sie untersteht dem Krankenversicherungsgesetz"), css("T15", "Zusatzversicherungen sind freiwillig")])

# synthetic sample bills (the challenge's minimum scope)
SB = "../sample_bills.json"
card(id="beispiel-anna", kind="example", title="Beispielabrechnung Anna (synthetisch): Franchise 500, Rechnung 1200",
     text="Synthetisches Beispiel: Anna hat 500 Franken Franchise und eine Rechnung über 1200 Franken. Sie zahlt die "
          "500 Franken Franchise und 10 Prozent der restlichen 700 Franken, also 70 Franken Selbstbehalt. Zusammen "
          "570 Franken. Die Versicherung zahlt 630 Franken.",
     owns=["example_anna"],
     amounts=[A(500, "example_franchise"), A(1200, "example_bill"), dict(chf=700, what="example_rest", derived="1200-500"),
              A(70, "example_copay"), A(570, "example_patient"), A(630, "example_insurer")],
     sources=[{"file": SB + "#bill-v1-anna.raw", "url": "hackathon/partners/css/synthetic_leistungsabrechnung.pdf",
               "label": "Synthetische Beispielabrechnung (Challenge)", "quote": "Ihr Anteil in dieser Abrechnung: CHF 570.00 (Franchise CHF 500.00 + Selbstbehalt CHF 70.00)"},
              {"file": SB + "#bill-v1-anna.raw", "url": "hackathon/partners/css/synthetic_leistungsabrechnung.pdf",
               "label": "Synthetische Beispielabrechnung (Challenge)", "quote": "Total 1'200.00 500.00 70.00 630.00"}],
     visual="cost_split", replaces=["bill-v1-anna"])

card(id="beispiel-lea", kind="example", title="Beispielabrechnung Lea (synthetisch): Franchise 2500, Rechnung 1200",
     text="Synthetisches Beispiel: Lea hat 2500 Franken Franchise und eine Rechnung über 1200 Franken. Die ganze "
          "Rechnung fällt in die Franchise, Lea zahlt also 1200 Franken selbst, die Versicherung nichts. Von der "
          "Franchise sind danach noch 1300 Franken offen; erst dann beginnt der Selbstbehalt von 10 Prozent.",
     owns=["example_lea"],
     amounts=[A(2500, "example_franchise"), A(1200, "example_bill"), A(1300, "example_franchise_open")],
     sources=[{"file": SB + "#bill-v2-lea.raw", "url": "hackathon/partners/css/synthetic_leistungsabrechnung_v2.pdf",
               "label": "Synthetische Beispielabrechnung (Challenge)", "quote": "Ihr Anteil in dieser Abrechnung: CHF 1'200.00 (vollständig Franchise)"},
              {"file": SB + "#bill-v2-lea.raw", "url": "hackathon/partners/css/synthetic_leistungsabrechnung_v2.pdf",
               "label": "Synthetische Beispielabrechnung (Challenge)", "quote": "Franchise im Kalenderjahr 2026: CHF 1'200.00 von CHF 2'500.00 ausgeschöpft, CHF 1'300.00 offen"}],
     visual="cost_split", replaces=["bill-v2-lea"])

EXTRA_REPLACES = {
 "core-franchise": [
  "fact-F1",
  "fact-F1-de",
  "kb-franchise-01",
  "kb-franchise-02",
  "kb-franchise-03"
 ],
 "core-selbstbehalt": [
  "fact-F2",
  "fact-F2-de",
  "fact-F3",
  "fact-F3-de",
  "kb-selbstbehalt-01"
 ],
 "core-reihenfolge": [
  "fact-F4",
  "fact-F4-de",
  "kb-reihenfolge-01",
  "kb-reihenfolge-02",
  "lr-calc-rule",
  "kb-fr-franchise-01",
  "kb-fr-ordre-01"
 ],
 "core-kalenderjahr": [
  "fact-F5",
  "fact-F5-de",
  "kb-jahr-01",
  "kb-jahr-02"
 ],
 "core-spitalbeitrag": [
  "fact-F6",
  "fact-F6-de",
  "kb-spitalbeitrag-01",
  "lr-hospital-15",
  "kb-fr-hopital-01"
 ],
 "rule-medikamente-40": [
  "fact-F7",
  "fact-F7-de",
  "kb-medikamente-01",
  "lr-medicines-40"
 ],
 "css-zusatz": [
  "fact-F9",
  "fact-F9-de",
  "lr-supplementary"
 ],
 "rule-zahnarzt": [
  "fact-F12",
  "fact-F12-de"
 ],
 "rule-ausland": [
  "fact-F13",
  "fact-F13-de"
 ],
 "rule-praemie": [
  "fact-F14",
  "fact-F14-de",
  "kb-praemie-01",
  "kb-praemie-02",
  "kb-fr-primes-01"
 ],
 "rule-modelle": [
  "fact-F15",
  "fact-F15-de",
  "lr-managed-care"
 ],
 "reply-emergency": [
  "contact-C3",
  "contact-C3-de",
  "reply-emergency"
 ],
 "boundary-praemien": [
  "contact-C4",
  "contact-C4-de",
  "kb-wahl-02"
 ],
 "css-multimed": [
  "kb-sondermodelle-01"
 ],
 "reply-which-deductible": [
  "kb-wahl-01",
  "reply-which-deductible"
 ],
 "rule-impfungen": [
  "lr-vaccinations"
 ],
 "rule-kinder-familie": [
  "lr-family-max"
 ],
 "rule-unfall": [
  "lr-accident"
 ],
 "rule-versichererwechsel": [
  "lr-insurer-change"
 ],
 "reply-consent": [
  "reply-consent"
 ],
 "reply-estimate": [
  "reply-estimate"
 ],
 "reply-covered": [
  "reply-covered"
 ],
 "reply-account": [
  "reply-account"
 ],
 "reply-other-person": [
  "reply-other-person"
 ],
 "reply-supplementary": [
  "reply-supplementary"
 ],
 "reply-medical": [
  "reply-medical"
 ],
 "reply-no-source": [
  "reply-no-source"
 ]
}
for c in cards:
    for old in EXTRA_REPLACES.get(c["id"], []):
        c.setdefault("replaces", [])
        if old not in c["replaces"]:
            c["replaces"].append(old)
ASKS = json.loads(Path(sys.argv[2] if len(sys.argv) > 2 else HERE / "asks.json").read_text(encoding="utf-8"))
for c in cards:
    if c["id"] in ASKS:
        c["asks"], c["aliases"] = ASKS[c["id"]]["asks"], ASKS[c["id"]]["aliases"]
Path(OUT).parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps({"_about": "see README.md", "cards": cards}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print(len(cards), "cards")
