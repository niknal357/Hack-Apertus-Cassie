import pytest

from css_contract import SourceCard
from css_harness import calc, checker, guards, plan, reader, sanitize
from css_harness.calc import fmt, split


@pytest.mark.parametrize("args,patient,insurer", [
    # hackathon/ideation/css/synthesis.md, "Verified test vectors": bill, franchise, used, copay used
    ((1000, 300, 0, 0), "370", "630"),
    ((1200, 500, 0, 0), "570", "630"),
    ((1200, 2500, 0, 0), "1200", "0"),
    ((1400, 2500, 1200, 0), "1310", "90"),
    ((200, 300, 250, 0), "65", "135"),
    ((200, 300, 300, 695), "5", "195"),
    ((1300, 2500, 1200, 0), "1300", "0"),
    ((12000, 300, 0, 0), "1000", "11000"),  # cap
    ((99.95, 0, 0, 0), "10", "89.95"),  # rounding: 9.995 -> 10.00
])
def test_calc_vectors(args, patient, insurer):
    s = split(*args)
    assert (fmt(s.patient), fmt(s.insurer)) == (patient, insurer)
    assert s.patient + s.insurer == s.bill


def test_calc_child_and_hospital():
    assert fmt(split(10000, 0, child=True).patient) == "350"
    s = split(5000, 300, hospital_days=3)
    assert fmt(s.hospital) == "45" and fmt(s.patient) == "815" and s.patient + s.insurer == s.bill


@pytest.mark.parametrize("text,want", [
    ("mini franchise isch drühundert franke und d rächnig tuusig", "mini franchise isch 300 franke und d rächnig 1000"),
    ("zweitausendfünfhundert Franken", "2500 Franken"),
    ("zwei tausend fünf hundert", "2500"),
    ("deux mille cinq cents francs et une facture de mille deux cents", "2500 francs et une facture de 1200"),
    ("quatre-vingt-dix francs", "90 francs"),
    ("one thousand two hundred francs", "1200 francs"),
    ("eine Rechnung über 1'000 Franken und 1 200 CHF", "eine Rechnung über 1000 Franken und 1200 CHF"),
    ("ich habe eine Frage und ein Problem", "ich habe eine Frage und ein Problem"),
    ("zehn Prozent, dreiundzwanzig Franken, 65.50", "10 Prozent, 23 Franken, 65.50"),
    ("füfhundert franke, zwöituusig", "500 franke, 2000"),
    ("Franchisen 300 500 1000 1500 2000 2500", "Franchisen 300 500 1000 1500 2000 2500"),
    ("im Jahr 2026 und 2027 je 1200 Franken", "im Jahr 2026 und 2027 je 1200 Franken"),
])
def test_numbers_survive(text, want):
    c = sanitize.clean(text)
    assert c.text == want and not c.had_id


@pytest.mark.parametrize("text,secret", [
    ("meine Versichertennummer ist 123 456 789", "456"),
    ("AHV 756.1234.5678.97 danke", "1234"),
    ("sieben fünf sechs eins zwei drei vier fünf sechs sieben acht neun sieben", "1 2 3"),
    ("IBAN CH93 0076 2011 6238 5295 7", "0076"),
    ("mail an hans.muster@example.ch", "muster"),
    ("079 123 45 67 ist mein natel", "123"),
    ("geboren am 12.03.1990", "1990"),
    ("ma carte d'assuré numéro 80756 01234 56789 01234", "01234"),
])
def test_ids_removed(text, secret):
    c = sanitize.clean(text)
    assert c.had_id and secret not in c.text and sanitize.MARK in c.text


def test_emergency_keywords():
    assert guards.emergency("mini frau isch umgheit und schnuuft nümm richtig, kei luft")
    assert guards.emergency("Mon mari a une douleur dans la poitrine")
    assert guards.emergency("I can't breathe")
    assert not guards.emergency("Ich habe eine Rechnung vom Notfall bekommen, was zahle ich?")
    assert guards.emergency("Ich habe einen Herzinfarkt")
    assert guards.emergency("Mein Mann ist zusammengebrochen")
    assert guards.emergency("Ich war letzte Woche beim Arzt, und jetzt habe ich Brustschmerzen")
    assert not guards.emergency("Die Website ist zusammengebrochen")
    assert not guards.emergency("Was kostet eine Rechnung für Brustschmerzen?")
    assert not guards.emergency("Mein Vater hatte einen Schlaganfall vor zwei Jahren, was zahlt die Kasse?")
    assert guards.emergency("I think my husband had a stroke")
    assert guards.emergency("Ich habe seit letzter Woche Brustschmerzen")
    assert guards.emergency("I want to kill myself after getting this bill")
    assert guards.emergency("I received the bill and my husband collapsed")
    assert guards.emergency("Ich glaube, ich kriege einen Herzinfarkt")
    assert not guards.emergency("I clicked the link and the website collapsed")
    assert not guards.emergency("Ich habe keinen Herzinfarkt")
    assert guards.emergency("Mein Mann ist plötzlich zusammengebrochen")
    assert guards.emergency("Mein Mann liegt am Boden und reagiert nicht mehr!")
    assert guards.emergency("My wife collapsed in front of the computer")
    assert not guards.emergency("I clicked the link and the CSS website collapsed")
    assert guards.emergency("Ich han en Herzinfarkt") and not guards.emergency("I am not having a heart attack")
    assert not guards.emergency("Ich habe ein erhöhtes Herzinfarktrisiko")
    assert not guards.emergency("Vor ca. zwei Jahren hatte mein Vater einen Schlaganfall, was zahlt die Kasse?")
    assert not guards.emergency("Was kostet e Rechnig für Brustschmerzen?")
    assert guards.emergency("I was working on the CSS website when my wife collapsed")
    assert guards.emergency("I was reading the bill when my wife collapsed")
    assert guards.emergency("I'm having another heart attack")
    assert guards.emergency("Ich habe grad Brustschmerzen beim Lesen der Rechnig")
    assert not guards.emergency("Ich habe gerade eine Rechnung für Brustschmerzen bekommen")
    assert not guards.emergency("Ich habe ein erhöhtes Herzinfarkt-Risiko")
    assert guards.emergency("Min Vater isch umgkippt und reagiert nüm") and guards.emergency("My wife fell and is unresponsive")
    assert not guards.emergency("I ha kä Herzinfarkt")
    assert guards.emergency("Ich erleide gerade einen Herzinfarkt") and guards.emergency("I chrieg en Herzinfarkt")
    assert guards.emergency("I'm having a heart attack")
    assert not guards.emergency("Ich habe Angst vor einem Herzinfarkt")
    assert not guards.emergency("Er hat Medikamente gegen Herzinfarkt")
    assert not guards.emergency("Vor etwa zwei Jahren hatte mein Vater einen Schlaganfall, was zahlt die Kasse?")
    assert not guards.emergency("Was kostet eine Rächnung für Brustschmerzen?")
    assert not guards.emergency("mi vater isch mit emne herzinfarkt im spital gsi wie viel muess er sälber zahle")


def test_backchannel():
    for t in ("mhm", "ja", "ja genau", "ok", "d'accord", "I see"):
        assert guards.backchannel(t), t
    for t in ("ja aber was ist mit der Franchise", "nein", "wie bitte", "300 Franken"):
        assert not guards.backchannel(t), t


def test_reader_drops_invented_figures():
    r = reader.from_json({"lang": "de", "intent": "calc", "bill": 1000, "franchise": 300}, {1000.0})
    assert r.bill == 1000 and r.franchise is None  # 300 was never said
    assert reader.first_json('noise {"a": 1} {"b": 2}') == {"a": 1}
    assert reader.first_json('{"lang":"de","intent":"calc"' + "}") == {"lang": "de", "intent": "calc"}


def test_amounts_and_checks():
    assert checker.amounts("Zusammen zahlen Sie 370 Franken, und die Versicherung übernimmt 630 Franken.") == ("370", "630")
    assert checker.amounts("Sie können 300, 500, 1000 oder 2500 Franken wählen.") == ("300", "500", "1000", "2500")
    assert checker.amounts("Vous payez 10 pour cent, soit 65.50 francs.") == ("65.50",)
    ok = checker.check_sentence("Sie zahlen 370 Franken.", "de", {"370"}, wrong_language=guards.wrong_language)
    assert all(ok.values())
    assert not checker.check_sentence("Sie zahlen 380 Franken.", "de", {"370"})["numbers"]
    assert not checker.check_sentence("Ich empfehle Ihnen die Franchise von 2500 Franken.", "de", {"2500"})["no_recommendation"]
    assert checker.check_sentence("Ich empfehle keine bestimmte Franchise.", "de", set())["no_recommendation"]
    assert not checker.check_sentence("You pay the deductible first and then the insurer pays the rest of it.", "de", set(),
                                      wrong_language=guards.wrong_language)["language"]


def test_split_sentences_keeps_dates():
    t = "Eine höhere Franchise können Sie bis zum 31. Dezember 2026 schriftlich mitteilen. Melden Sie sich früh."
    assert len(checker.split_sentences(t)) == 2


@pytest.mark.parametrize("card_lang,lang,want", [
    ("de", "de", "Die Quelle dazu ist: Franchise ändern."),
    ("de", "en", "The source for this is: bag.admin.ch."),  # no German title in an English sentence
    ("en", "en", "The source for this is: Franchise ändern."),
])
def test_source_line_names_the_site_when_the_title_is_in_another_language(card_lang, lang, want):
    card = SourceCard("x", "Franchise ändern.", "", "https://www.bag.admin.ch/de/x", lang=card_lang)
    assert plan._source_line(card, lang).text == want
