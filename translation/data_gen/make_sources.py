"""Build sources_de.jsonl: ~900 Standard German (Swiss spelling) source sentences for synthetic DE->dialect pairs.

Usage: python make_sources.py  (writes sources_de.jsonl next to this file; deterministic, seed 7)
Hand-written sentences + small template families with varied numbers. Calculations follow the simplified
KVG model: franchise first, then 10 % Selbstbehalt on the rest, Selbstbehalt capped at CHF 700 per year (adults).
"""
import json, random, re
from pathlib import Path

rng = random.Random(7)
TARGET = {"css": 405, "smalltalk": 180, "filler": 90, "general": 225}


def chf(n: int) -> str:
    s = f"{n:,}".replace(",", "'")
    return s


# ---------------------------------------------------------------- CSS hand-written
CSS = """
Die Franchise ist der Betrag, den Sie pro Kalenderjahr selber bezahlen, bevor die Krankenkasse Kosten übernimmt.
Der Selbstbehalt beträgt 10 % der Kosten, die nach der Franchise anfallen.
Zuerst bezahlen Sie die Franchise, danach den Selbstbehalt von 10 %.
Der Selbstbehalt ist für Erwachsene auf 700 Franken pro Jahr begrenzt.
Für Kinder beträgt der maximale Selbstbehalt 350 Franken pro Jahr.
Kinder haben in der Grundversicherung keine Franchise, ausser Sie wählen freiwillig eine höhere.
Die ordentliche Franchise für Erwachsene beträgt 300 Franken.
Sie können für Erwachsene eine Franchise zwischen 300 und 2'500 Franken wählen.
Die wählbaren Franchisen sind 300, 500, 1'000, 1'500, 2'000 und 2'500 Franken.
Mit einer höheren Franchise bezahlen Sie in der Regel eine tiefere Prämie.
Mit einer tieferen Franchise ist die Prämie meistens höher.
Die Franchise gilt immer für ein Kalenderjahr, also vom 1. Januar bis zum 31. Dezember.
Massgebend ist das Behandlungsdatum, nicht das Datum der Rechnung.
Eine Behandlung im Dezember zählt zur Franchise des alten Jahres, auch wenn die Rechnung erst im Januar kommt.
Ein Termin im Januar zählt bereits zur Franchise des neuen Jahres.
Am 1. Januar beginnen Franchise und Selbstbehalt wieder von vorne.
Bei einer Schwangerschaft gelten besondere Regeln, und es wird keine Franchise erhoben.
Für Leistungen bei Mutterschaft bezahlen Sie weder Franchise noch Selbstbehalt.
Für Spitalaufenthalte kommt pro Tag ein Spitalbeitrag von 15 Franken dazu.
Der Spitalbeitrag gilt nicht für Kinder und junge Erwachsene in Ausbildung bis 25 Jahre.
Eine Änderung der Franchise ist jeweils auf den 1. Januar möglich.
Wenn Sie eine tiefere Franchise wollen, müssen Sie das bis Ende November melden.
Eine höhere Franchise können Sie bis zum letzten Arbeitstag im Dezember wählen.
Die Kündigungsfrist für die Grundversicherung endet am 30. November.
Die Grundversicherung ist in der Schweiz für alle Personen obligatorisch.
Die Leistungen der Grundversicherung sind bei allen Krankenkassen gleich.
Unterschiede gibt es bei der Prämie und beim Service.
Zusatzversicherungen sind freiwillig und decken Leistungen, die nicht in der Grundversicherung enthalten sind.
Die Grundversicherung ist im Krankenversicherungsgesetz, kurz KVG, geregelt.
Die Angaben zur Franchise stammen aus der Verordnung über die Krankenversicherung, der KVV.
Die offizielle Quelle dazu ist die Webseite des Bundesamts für Gesundheit.
Die aktuellen Prämien finden Sie auf priminfo.admin.ch, dem Prämienrechner des Bundes.
Ich stütze mich dabei auf Artikel 64 des Krankenversicherungsgesetzes.
Bitte beachten Sie, dass es sich um ein vereinfachtes Beispiel handelt.
Das Beispiel geht davon aus, dass in diesem Jahr noch keine Kosten angerechnet wurden.
Ich nehme an, dass die ganze Rechnung von der Grundversicherung anerkannt ist.
Medikamente, die nicht auf der Spezialitätenliste stehen, bezahlt die Grundversicherung nicht.
Bei gewissen Originalpräparaten beträgt der Selbstbehalt 40 % statt 10 %.
Ob die Rechnung vollständig anerkannt wird, sehen Sie auf Ihrer Leistungsabrechnung.
Auf der Leistungsabrechnung sehen Sie, wie viel an die Franchise und wie viel an den Selbstbehalt angerechnet wurde.
Die Leistungsabrechnung bekommen Sie per Post oder im Kundenportal myCSS.
In der App myCSS sehen Sie jederzeit, wie viel von Ihrer Franchise schon aufgebraucht ist.
Ihre Franchise ist erst ausgeschöpft, wenn die angerechneten Kosten den gewählten Betrag erreichen.
Solange die Franchise nicht erreicht ist, bezahlen Sie die Rechnungen selber.
Sobald die Franchise erreicht ist, übernimmt die Krankenkasse 90 % der weiteren Kosten.
Wenn der Selbstbehalt von 700 Franken erreicht ist, übernimmt die Krankenkasse die weiteren Kosten vollständig.
Die Prämie bezahlen Sie jeden Monat, unabhängig davon, ob Sie zum Arzt gehen.
Die Prämie zählt nicht zur Franchise und nicht zum Selbstbehalt.
Ihre Gesamtkosten setzen sich aus Prämie, Franchise und Selbstbehalt zusammen.
Bei der Wahl der Franchise spielen Ihre erwarteten Arztkosten eine wichtige Rolle.
Wer selten zum Arzt geht, wählt oft eine höhere Franchise, aber das ist keine Empfehlung.
Wer regelmässig Medikamente braucht, fährt oft mit einer tiefen Franchise besser, aber das hängt vom Einzelfall ab.
Wichtig ist auch, ob Sie eine grössere Rechnung kurzfristig selber bezahlen könnten.
Eine persönliche Empfehlung zur Franchise darf ich Ihnen leider nicht geben.
Ich kann Ihnen aber erklären, welche Faktoren bei der Wahl der Franchise eine Rolle spielen.
Für eine persönliche Beratung wenden Sie sich bitte an unseren Kundendienst unter 0844 277 277.
Unser Kundendienst ist unter der Nummer 0844 277 277 erreichbar.
Der Kundendienst ist von Montag bis Freitag zwischen 8 und 18 Uhr für Sie da.
Gerne verbinde ich Sie mit einer Beraterin oder einem Berater.
Ich habe keinen Zugriff auf Ihre persönlichen Abrechnungen.
Bitte nennen Sie mir am Telefon keine Versichertennummer und keine Gesundheitsdaten.
Aus Datenschutzgründen kann ich Ihre Rechnungsdaten nicht entgegennehmen.
Ihre persönlichen Daten werden in diesem Gespräch nicht gespeichert.
Für Fragen zu Ihrer eigenen Abrechnung melden Sie sich bitte im Kundenportal myCSS an.
Dort können Sie Ihre Rechnungen sicher einsehen und Fragen direkt stellen.
Ich kann Ihnen nur allgemeine Auskünfte geben, keine verbindliche Beurteilung Ihres Falls.
Die verbindliche Abrechnung macht immer die Leistungsabteilung.
Haben Sie Ihre Franchise in diesem Jahr schon erreicht?
Wie hoch ist Ihre gewählte Franchise?
Wie hoch ist der Betrag auf Ihrer Rechnung?
Wissen Sie, wie viel Sie in diesem Jahr schon an die Franchise bezahlt haben?
Geht es um eine Rechnung aus diesem oder aus dem letzten Jahr?
Handelt es sich um eine Arztrechnung oder um eine Rechnung aus der Apotheke?
Ist die Rechnung bereits bei der Krankenkasse eingereicht?
Möchten Sie, dass ich Ihnen ein allgemeines Rechenbeispiel gebe?
Soll ich Ihnen den Rechenweg Schritt für Schritt erklären?
Damit ich richtig rechnen kann, brauche ich Ihre Franchise und den Rechnungsbetrag.
Ohne diese Angaben kann ich Ihnen leider keinen genauen Betrag nennen.
Ich kann Ihnen die Rechnung aber gerne an einem allgemeinen Beispiel zeigen.
Die Rechnung schicken Sie am besten mit der App myCSS ein.
Sie können die Rechnung auch per Post an die auf der Rechnung angegebene Adresse schicken.
Im System Tiers garant bezahlen Sie die Rechnung zuerst selber und bekommen danach Geld zurück.
Im System Tiers payant schickt der Arzt oder die Apotheke die Rechnung direkt an die Krankenkasse.
Bei Tiers payant bekommen Sie danach eine Rechnung für Franchise und Selbstbehalt.
Die Rückerstattung dauert in der Regel etwa 2 bis 3 Wochen.
Wenn Sie Ihre Prämie nicht bezahlen können, gibt es möglicherweise eine Prämienverbilligung.
Die Prämienverbilligung beantragen Sie bei Ihrem Wohnkanton.
Die Prämien werden jedes Jahr im Herbst für das nächste Jahr bekannt gegeben.
Die neuen Prämien gelten ab dem 1. Januar.
Ein Wechsel der Krankenkasse ist für die Grundversicherung jedes Jahr möglich.
Die Grundversicherung muss Sie ohne Gesundheitsfragen aufnehmen.
Bei einer Zusatzversicherung kann die Krankenkasse Gesundheitsfragen stellen.
Notfallbehandlungen im Ausland sind in der Grundversicherung bis zum doppelten Schweizer Tarif gedeckt.
Für Reisen empfehlen viele Fachstellen eine zusätzliche Reiseversicherung, aber ich kann Ihnen keine bestimmte empfehlen.
Unfälle sind über den Arbeitgeber versichert, wenn Sie mindestens 8 Stunden pro Woche arbeiten.
Wenn Sie nicht berufstätig sind, ist der Unfall über die Krankenkasse versichert.
Bei einem Unfall über die Unfallversicherung des Arbeitgebers zahlen Sie keine Franchise.
Brillen werden bei Kindern bis 18 Jahre mit einem Beitrag aus der Grundversicherung unterstützt.
Zahnbehandlungen sind in der Grundversicherung nur in wenigen Fällen gedeckt.
Präventive Untersuchungen wie gewisse Impfungen sind teilweise von der Franchise befreit.
Das hängt von der Art der Leistung ab, und ich prüfe das gerne allgemein für Sie.
Diese Information gilt für das Jahr 2026 und kann sich ändern.
Ich bin mir bei diesem Punkt nicht ganz sicher und möchte Ihnen nichts Falsches sagen.
Diese Frage kann ich nicht verbindlich beantworten, deshalb verweise ich Sie an den Kundendienst.
Laut den offiziellen Angaben des Bundesamts für Gesundheit gilt hier folgende Regel.
Die Quelle für diese Angabe ist die Verordnung über die Krankenversicherung, Artikel 103.
Hier kommt es auf das Datum der Behandlung an, nicht auf das Eingangsdatum der Rechnung.
Die beiden Termine werden also unterschiedlichen Kalenderjahren zugeordnet.
Die Kosten vom Dezember zählen zum alten Jahr, die Kosten vom Januar zum neuen Jahr.
Das bedeutet, dass Sie im neuen Jahr wieder mit der vollen Franchise beginnen.
Der Selbstbehalt wird nur auf den Betrag berechnet, der über der Franchise liegt.
Die 10 % gelten also nicht auf die ganze Rechnung, sondern nur auf den Rest nach der Franchise.
Ein Teil Ihrer Franchise ist offenbar noch offen.
In diesem Fall bezahlen Sie die ganze Rechnung selber, weil die Franchise noch nicht erreicht ist.
Wenn Ihre Franchise schon aufgebraucht ist, bezahlen Sie nur noch den Selbstbehalt von 10 %.
Auch nach Erreichen der Franchise bleibt der Selbstbehalt, bis die Obergrenze von 700 Franken erreicht ist.
Es gibt also eine Grenze, wie viel Selbstbehalt Sie pro Jahr bezahlen müssen.
Insgesamt bezahlen Sie pro Jahr höchstens Ihre Franchise plus 700 Franken Selbstbehalt.
Bei einer Franchise von 300 Franken sind das höchstens 1'000 Franken pro Jahr.
Bei einer Franchise von 2'500 Franken sind das höchstens 3'200 Franken pro Jahr, ohne Prämie.
Die Versicherung übernimmt in diesem Beispiel also 630 Franken.
Auf der Abrechnung von Anna stehen eine Konsultation, Laborkosten und eine Röntgenuntersuchung.
Die Konsultation kostet 180 Franken, das Labor 420 Franken und das Röntgen 600 Franken.
Zusammen ergibt das eine Rechnung von 1'200 Franken.
Anna hat eine Franchise von 500 Franken und bezahlt insgesamt 570 Franken selber.
Lea hat eine Franchise von 2'500 Franken, deshalb bezahlt sie die ganzen 1'200 Franken selber.
Bei Lea sind von der Franchise danach noch 1'300 Franken offen.
Ich habe Ihre Frage notiert und leite Sie jetzt an den Kundendienst weiter.
Ich kann Ihnen diese Information auch per SMS mit dem Link zur offiziellen Quelle schicken, wenn Sie möchten.
Die Angaben im Text auf dem Bildschirm sind massgebend.
Bitte beachten Sie, dass ich ein automatischer Assistent bin.
Ich beantworte allgemeine Fragen zur Grundversicherung, zur Franchise und zum Selbstbehalt.
Bei medizinischen Fragen wenden Sie sich bitte an Ihre Ärztin oder Ihren Arzt.
Im Notfall wählen Sie bitte die Nummer 144.
Für eine medizinische Beratung am Telefon ist die Gesundheitsberatung rund um die Uhr erreichbar.
Haben Sie ein alternatives Versicherungsmodell wie das Hausarztmodell gewählt?
Im Hausarztmodell gehen Sie zuerst immer zu Ihrer Hausärztin oder Ihrem Hausarzt.
Alternative Modelle haben oft eine tiefere Prämie, schränken aber die freie Arztwahl ein.
Ihre Versicherungspolice zeigt, welche Franchise und welches Modell Sie haben.
Die Police finden Sie ebenfalls im Kundenportal myCSS.
Die Prämie für Erwachsene unterscheidet sich je nach Kanton und Prämienregion.
Junge Erwachsene zwischen 19 und 25 Jahren bezahlen meistens eine tiefere Prämie.
Für Kinder bis 18 Jahre gelten tiefere Prämien und tiefere Kostenbeteiligungen.
Wenn Sie umziehen, kann sich Ihre Prämie ändern, weil die Prämienregion wechselt.
Bitte melden Sie einen Umzug innert 30 Tagen Ihrer Krankenkasse.
Eine Rechnung muss spätestens innert 5 Jahren eingereicht werden.
Kopien von Rechnungen nehmen wir ebenfalls entgegen, wenn sie gut lesbar sind.
Ich erkläre Ihnen das gerne noch einmal in einfachen Worten.
Stellen Sie sich die Franchise wie einen Sockelbetrag vor, den Sie zuerst selber tragen.
Erst wenn dieser Sockel bezahlt ist, beteiligt sich die Krankenkasse an den Kosten.
Vom Rest bezahlen Sie noch einen Zehntel, die Krankenkasse übernimmt neun Zehntel.
Das war der vereinfachte Rechenweg mit allen Annahmen.
Möchten Sie das gleiche Beispiel mit einer anderen Franchise durchrechnen?
Ich wiederhole kurz die wichtigsten Zahlen.
Bitte prüfen Sie den genauen Betrag auf Ihrer Leistungsabrechnung.
Für Ihre individuelle Situation brauche ich weitere Informationen, die ich am Telefon nicht erfassen darf.
Ich habe Sie so verstanden, dass Sie Ihre Franchise für das nächste Jahr ändern möchten.
Den Wechsel der Franchise können Sie online im Kundenportal myCSS beantragen.
Eine Bestätigung der neuen Franchise erhalten Sie schriftlich.
Die Prämienrechnung für das nächste Jahr wird im Dezember verschickt.
Sie können Ihre Prämie monatlich, vierteljährlich, halbjährlich oder jährlich bezahlen.
Bei jährlicher Zahlung gewähren manche Versicherer einen kleinen Rabatt.
Ich kann Ihnen nicht sagen, ob sich ein Wechsel für Sie lohnt.
Ein Vergleich der Prämien ist auf priminfo.admin.ch kostenlos möglich.
Für Physiotherapie braucht es eine ärztliche Verordnung, damit die Grundversicherung bezahlt.
Pro Verordnung sind in der Regel 9 Sitzungen Physiotherapie vorgesehen.
Psychotherapie auf ärztliche Anordnung wird von der Grundversicherung übernommen.
Für eine Mammografie im Rahmen eines Programms wird keine Franchise erhoben.
Der Selbstbehalt auf Generika beträgt 10 %.
Wenn es ein günstigeres Generikum gibt, kann der Selbstbehalt auf das Original 40 % betragen.
Der Kostenvoranschlag hilft Ihnen, die Kosten vor einer Behandlung abzuschätzen.
Sie können vor einer grösseren Behandlung eine Kostengutsprache anfragen.
Die Kostengutsprache beantragt in der Regel die behandelnde Ärztin oder der behandelnde Arzt.
Ich bin nicht sicher, ob diese Leistung gedeckt ist, deshalb prüft das bitte der Kundendienst.
Darf ich Sie mit dem Kundendienst verbinden, damit Ihre Frage persönlich geprüft wird?
Die Wartezeit beim Kundendienst beträgt im Moment etwa 5 Minuten.
Sie können auch einen Rückruf vereinbaren, dann ruft Sie jemand innerhalb von 24 Stunden zurück.
Bitte halten Sie für das Gespräch mit dem Kundendienst Ihre Police bereit.
""".strip().splitlines()

# ---------------------------------------------------------------- CSS templates (numbers)
FR = [300, 500, 1000, 1500, 2000, 2500]
BILLS = [150, 200, 240, 380, 450, 600, 750, 800, 900, 1000, 1200, 1500, 1800, 2000, 2400, 3000, 4500, 6000, 8000, 12000]


def calc(f, b):
    if b <= f:
        return b, 0, 0
    sb = min(round((b - f) * 0.1), 700)
    you = f + sb
    return you, sb, b - you


def css_templates():
    out = []
    for f in FR:
        for b in BILLS:
            you, sb, ins = calc(f, b)
            F, B, Y, S, I = chf(f), chf(b), chf(you), chf(sb), chf(ins)
            rest = chf(b - f) if b > f else None
            if b <= f:
                out += [
                    f"Bei einer Franchise von {F} Franken und einer Rechnung über {B} Franken bezahlen Sie den ganzen Betrag selber.",
                    f"Die Rechnung über {B} Franken liegt unter Ihrer Franchise von {F} Franken, deshalb übernimmt die Krankenkasse noch nichts.",
                    f"Von Ihrer Franchise von {F} Franken sind danach noch {chf(f - b)} Franken offen.",
                ]
            else:
                out += [
                    f"Bei einer Franchise von {F} Franken und einer Rechnung von {B} Franken bezahlen Sie insgesamt {Y} Franken.",
                    f"Zuerst bezahlen Sie die Franchise von {F} Franken, danach bleiben {rest} Franken übrig.",
                    f"Von den restlichen {rest} Franken bezahlen Sie 10 %, also {S} Franken Selbstbehalt.",
                    f"Die Krankenkasse übernimmt in diesem Beispiel {I} Franken der Rechnung über {B} Franken.",
                    f"Ihr Anteil setzt sich aus {F} Franken Franchise und {S} Franken Selbstbehalt zusammen, total {Y} Franken.",
                    f"Habe ich richtig verstanden: Ihre Franchise ist {F} Franken und die Rechnung beträgt {B} Franken?",
                ]
                if (b - f) * 0.1 > 700:
                    out.append(f"Der Selbstbehalt wäre eigentlich {chf(round((b - f) * 0.1))} Franken, ist aber auf 700 Franken pro Jahr begrenzt.")
    # already-reached franchise
    for b in BILLS:
        sb = min(round(b * 0.1), 700)
        out += [
            f"Da Ihre Franchise schon erreicht ist, bezahlen Sie von den {chf(b)} Franken nur noch {chf(sb)} Franken Selbstbehalt.",
            f"Die Krankenkasse übernimmt dann {chf(b - sb)} Franken von Ihrer Rechnung über {chf(b)} Franken.",
        ]
    # partial franchise
    for f, used, b in [(300, 100, 400), (500, 200, 600), (1000, 700, 800), (1500, 1200, 900), (2500, 2000, 1000),
                       (2000, 1500, 450), (500, 450, 300), (1500, 300, 1500), (2500, 1800, 2000), (1000, 250, 500)]:
        open_ = f - used
        out += [
            f"Sie haben dieses Jahr schon {chf(used)} Franken an Ihre Franchise von {chf(f)} Franken bezahlt, also sind noch {chf(open_)} Franken offen.",
            f"Von der Rechnung über {chf(b)} Franken zählen zuerst {chf(min(open_, b))} Franken an die restliche Franchise.",
        ]
    # premiums and misc numbers
    for p in [285, 312, 347, 389, 420, 455, 498, 536]:
        out += [
            f"Ihre monatliche Prämie beträgt im Beispiel {p} Franken, also {chf(p * 12)} Franken pro Jahr.",
            f"Bei einer Prämie von {p} Franken pro Monat kommen im Jahr {chf(p * 12)} Franken zusammen.",
        ]
    for y in [2025, 2026, 2027]:
        out += [
            f"Für das Jahr {y} gelten die gleichen wählbaren Franchisen wie bisher.",
            f"Die Rechnung vom 15. Dezember {y - 1} zählt zur Franchise von {y - 1}.",
            f"Eine Behandlung am 3. Januar {y} wird der Franchise von {y} angerechnet.",
            f"Die Änderung Ihrer Franchise gilt ab dem 1. Januar {y}.",
        ]
    return out


# ---------------------------------------------------------------- smalltalk / conversational turns
SMALL = """
Grüezi, Sie sprechen mit dem digitalen Assistenten der CSS.
Guten Tag, wie kann ich Ihnen heute helfen?
Grüezi und herzlich willkommen beim Kundendienst der CSS.
Schön, dass Sie anrufen, worum geht es bei Ihrer Frage?
Guten Morgen, was kann ich für Sie tun?
Guten Abend, ich helfe Ihnen gerne weiter.
Darf ich fragen, worum es bei Ihrem Anliegen geht?
Ich habe Sie leider nicht ganz verstanden.
Könnten Sie das bitte noch einmal wiederholen?
Entschuldigung, die Verbindung war kurz schlecht.
Können Sie bitte etwas langsamer sprechen?
Ich habe nur einen Teil verstanden, können Sie die Zahl bitte nochmals sagen?
Ist das richtig so?
Stimmt das so für Sie?
Ja, genau.
Nein, das ist nicht ganz richtig.
Alles klar, vielen Dank für die Angabe.
Danke, das hilft mir weiter.
Das tut mir leid, das ist ärgerlich.
Ich verstehe, dass das verwirrend sein kann.
Entschuldigen Sie bitte die Wartezeit.
Es tut mir leid, dass ich Ihnen hier nicht weiterhelfen kann.
Kein Problem, das erkläre ich gerne noch einmal.
Das ist eine sehr häufige Frage.
Viele Versicherte fragen genau das.
Haben Sie noch eine weitere Frage?
Kann ich sonst noch etwas für Sie tun?
Gibt es noch etwas, das ich erklären soll?
War die Erklärung verständlich?
Konnte ich Ihre Frage beantworten?
Vielen Dank für Ihren Anruf und einen schönen Tag.
Ich wünsche Ihnen einen schönen Abend.
Auf Wiederhören und alles Gute.
Gute Besserung und auf Wiederhören.
Ich wünsche Ihnen ein schönes Wochenende.
Danke für Ihre Geduld.
Danke, dass Sie gewartet haben.
Ich bin gleich wieder für Sie da.
Sind Sie noch am Apparat?
Hören Sie mich gut?
Ich höre Sie jetzt wieder gut.
Möchten Sie lieber auf Hochdeutsch oder auf Französisch weitersprechen?
Ich kann auch Französisch, wenn Ihnen das lieber ist.
Sie können mich jederzeit unterbrechen.
Sagen Sie einfach Stopp, wenn Sie genug gehört haben.
Ich fasse kurz zusammen, was ich verstanden habe.
Dann machen wir es so.
Einverstanden, dann fahren wir so weiter.
Wie Sie möchten.
Gerne, ich mache das für Sie.
Natürlich, das ist kein Problem.
Ich bin ein automatischer Assistent und kein Mensch.
Ich verbinde Sie jetzt mit einer Mitarbeiterin oder einem Mitarbeiter.
Bitte bleiben Sie am Apparat, ich verbinde Sie.
Leider sind im Moment alle Leitungen besetzt.
Möchten Sie einen Rückruf vereinbaren?
Zu welcher Zeit dürfen wir Sie am besten zurückrufen?
Unter welcher Nummer erreichen wir Sie am besten?
Das freut mich zu hören.
Das ist gut zu wissen.
Da haben Sie völlig recht.
Ich verstehe Ihren Ärger gut.
Ich nehme Ihr Feedback gerne auf.
Vielen Dank für Ihr Verständnis.
Ich bin für allgemeine Fragen zur Krankenversicherung da.
Bitte sagen Sie mir in einem Satz, worum es geht.
Geht es um eine Rechnung, um Ihre Prämie oder um etwas anderes?
Möchten Sie zuerst die Erklärung oder gleich das Rechenbeispiel?
Ich erkläre es zuerst kurz und rechne danach ein Beispiel.
Sie haben recht, da habe ich mich falsch ausgedrückt.
Ich korrigiere mich: Es sind nicht 10 %, sondern 40 % bei diesem Medikament.
Danke für den Hinweis, ich rechne das nochmals.
Das klingt nach einer Situation, die besser persönlich angeschaut wird.
Ich möchte sichergehen, dass ich Sie richtig verstanden habe.
Darf ich Ihnen dazu eine kurze Rückfrage stellen?
Nur damit ich es richtig verstehe: Es geht um eine einzige Rechnung?
Wir können das gerne Schritt für Schritt anschauen.
Nehmen Sie sich ruhig Zeit.
Ich warte gerne, bis Sie die Rechnung zur Hand haben.
Das war's schon, mehr müssen Sie nicht tun.
Ich hoffe, das hat Ihnen geholfen.
Herzlichen Dank und bis zum nächsten Mal.
Freundliche Grüsse und einen schönen Tag noch.
Grüezi, ich bin Ihr Assistent für Fragen zu Franchise, Selbstbehalt und Prämien.
Dieses Gespräch wird zur Qualitätssicherung nicht aufgezeichnet.
Sie sprechen mit einem Sprachassistenten, der mit künstlicher Intelligenz arbeitet.
Der Text meiner Antwort erscheint auch auf Ihrem Bildschirm.
Wenn Sie lieber schreiben, können Sie auch den Chat in myCSS nutzen.
Ich habe Ihre Frage verstanden und schaue mir das an.
Das ist leider nicht mein Fachgebiet.
Dazu darf ich keine Auskunft geben.
Ich möchte Ihnen keine falsche Auskunft geben.
Bitte entschuldigen Sie das Missverständnis.
Oh, das tut mir leid zu hören.
Ich hoffe, es geht Ihnen bald wieder besser.
Machen Sie sich keine Sorgen, das lässt sich klären.
Da sind Sie bei mir richtig.
Dafür ist eine andere Abteilung zuständig.
Ich leite Ihre Anfrage gerne weiter.
Sie erhalten in den nächsten Tagen eine schriftliche Antwort.
Möchten Sie die Antwort zusätzlich per E-Mail?
Darf ich Ihnen das kurz an einem Beispiel zeigen?
Ich höre, dass Sie unterwegs sind, soll ich mich kurz fassen?
Wenn Sie möchten, wiederhole ich die Zahlen noch einmal.
Bitte sagen Sie Ja oder Nein.
Ich habe Ja verstanden, ist das richtig?
Das habe ich leider nicht verstanden, meinten Sie Franchise oder Prämie?
Ich bin noch nicht ganz sicher, was Sie meinen.
Können Sie mir sagen, um welches Jahr es geht?
Sie können Ihre Frage auch ganz einfach formulieren.
Gerne erkläre ich Ihnen das ohne Fachbegriffe.
Darf ich Ihnen noch einen Tipp geben?
Danke, dass Sie mir das so genau erklärt haben.
Ich merke, dass das für Sie wichtig ist.
Ich nehme mir gerne Zeit für Ihre Frage.
Wir finden zusammen eine Lösung.
Ich verstehe, dass Sie lieber mit einem Menschen sprechen möchten.
Das ist eine berechtigte Frage.
Darf ich Sie kurz unterbrechen?
Entschuldigung, ich habe Sie unterbrochen.
Bitte fahren Sie fort.
Ich bin mir nicht sicher, ob ich Sie richtig verstanden habe.
Möchten Sie, dass ich langsamer spreche?
Ich spreche gerne etwas lauter.
Dann wünsche ich Ihnen alles Gute.
""".strip().splitlines()

CONFIRM = [
    "Ihre Franchise {f} Franken beträgt", "die Rechnung {b} Franken beträgt", "Sie die Rechnung im Dezember bekommen haben",
    "Ihre Franchise schon erreicht ist", "Sie Ihre Franchise für das nächste Jahr ändern möchten",
    "es um eine Arztrechnung über {b} Franken geht", "Sie dieses Jahr schon {u} Franken bezahlt haben",
    "Sie zum ersten Mal eine Arztrechnung selber bezahlen", "Sie den Unterschied zwischen Franchise und Selbstbehalt wissen möchten",
    "der Termin im Januar war", "Sie eine Franchise von {f} Franken haben und die Rechnung {b} Franken beträgt",
    "die Rechnung von der Apotheke kommt", "Sie mit dem Kundendienst sprechen möchten", "es um Ihr Kind geht",
    "Sie im Hausarztmodell versichert sind", "Sie umgezogen sind",
]
CONFIRM_HEADS = ["Habe ich richtig verstanden, dass {x}?", "Stimmt es, dass {x}?", "Sie sagen also, dass {x}?",
                 "Nur zur Sicherheit: Ist es richtig, dass {x}?"]


def small_templates():
    out = []
    for c in CONFIRM:
        for h in CONFIRM_HEADS:
            out.append(h.format(x=c.format(f=chf(rng.choice(FR)), b=chf(rng.choice(BILLS)), u=chf(rng.choice([100, 150, 200, 250, 400])))))
    return out


# ---------------------------------------------------------------- fillers / backchannels
FILLER = """
Einen Moment bitte, ich schaue das kurz nach.
Gute Frage.
Ich rechne das schnell aus.
Einen kleinen Moment bitte.
Ich schaue das gleich für Sie nach.
Moment, ich prüfe das kurz.
Ja.
Genau.
Aha.
Okay.
Alles klar.
Verstanden.
Ich verstehe.
Gut.
Sehr gut.
Gerne.
Gerne doch.
Natürlich.
Selbstverständlich.
Kein Problem.
Danke.
Vielen Dank.
Merci vielmal.
Bitte.
Einen Augenblick.
Gleich.
Ich bin gleich so weit.
Das dauert nur einen Moment.
Ich suche die passende Information heraus.
Ich hole kurz die offizielle Quelle.
Ich prüfe die Zahlen nochmals.
Lassen Sie mich kurz nachdenken.
Ich rechne kurz nach.
Das schauen wir uns gemeinsam an.
Moment, ich bin noch dran.
Ich bin noch da.
Fast fertig.
So, jetzt habe ich es.
Da haben wir es.
Also.
Nun.
Gut, dann weiter.
Weiter geht's.
Schauen wir mal.
Eine Sekunde bitte.
Ich habe Sie gehört.
Ja, ich höre Sie.
Mhm, ich verstehe.
Das ist verständlich.
Das kann ich nachvollziehen.
Interessant.
Ah, jetzt verstehe ich.
Ach so.
Richtig.
Stimmt.
Das ist korrekt.
Das stimmt so.
Genau so ist es.
Ganz genau.
Einverstanden.
In Ordnung.
Passt.
Super.
Wunderbar.
Prima.
Perfekt.
Gut gemacht.
Danke für die Geduld.
Danke fürs Warten.
Entschuldigung.
Pardon.
Wie bitte?
Wie meinen Sie das?
Noch einmal bitte.
Ich wiederhole.
Kurz zusammengefasst.
Zum Beispiel so.
Ein Beispiel.
Erstens.
Zweitens.
Und zum Schluss.
Das wär's.
Ich bin dran.
Ich kläre das ab.
Ich frage kurz nach.
Ich lese Ihnen das gerne vor.
Ich prüfe das in den offiziellen Unterlagen.
Ich schaue in den Unterlagen des Bundesamts für Gesundheit nach.
Ich mache mir eine Notiz.
Ich habe alles notiert.
Bitte bleiben Sie dran.
Gleich habe ich die Antwort.
Ich überprüfe die Rechnung kurz.
Das rechne ich Ihnen gerne vor.
Hm, das muss ich kurz anschauen.
""".strip().splitlines()

# ---------------------------------------------------------------- general everyday
GEN = """
Morgen soll es den ganzen Tag regnen.
Am Wochenende wird es endlich wieder sonnig und warm.
Heute Morgen lag auf den Autos schon der erste Schnee.
Im Tessin ist es meistens ein paar Grad wärmer als in Zürich.
Der Föhn hat heute die ganze Nacht durch geblasen.
Nimm lieber einen Schirm mit, es sieht nach Gewitter aus.
Im Herbst liegt im Mittelland oft wochenlang Nebel.
Oberhalb von 1'000 Metern scheint bereits die Sonne.
Wir fahren in den Sommerferien mit dem Zug ins Wallis.
Der Zug nach Basel hat heute leider zehn Minuten Verspätung.
Kannst du mir sagen, wann der nächste Bus nach Chur fährt?
Ich habe mein Halbtax zu Hause vergessen.
Mit dem Generalabonnement kann ich überall in der Schweiz Zug fahren.
Auf der Autobahn bei Bern gab es heute Morgen einen langen Stau.
Am Bahnhof Luzern gibt es ein gutes Café direkt beim Gleis.
Nächsten Monat fliegen wir für eine Woche nach Portugal.
Mein Bruder wohnt seit drei Jahren in St. Gallen.
Meine Grossmutter feiert im Mai ihren neunzigsten Geburtstag.
Die Kinder spielen nach der Schule am liebsten draussen im Garten.
Unsere Tochter beginnt nach den Sommerferien mit der Lehre.
Am Sonntag essen wir immer zusammen mit der ganzen Familie.
Mein Vater hat früher als Lokführer gearbeitet.
Meine Schwester hat letzte Woche ein Baby bekommen.
Wir besuchen am Samstag die Eltern meines Mannes im Aargau.
Der Hund muss am Abend noch einmal hinaus.
Zum Zmittag gibt es heute Älplermagronen mit Apfelmus.
Am Abend machen wir ein Raclette mit Freunden.
Hast du schon einmal ein richtiges Basler Läckerli probiert?
Ich hole schnell frisches Brot beim Bäcker.
Das Fondue am Samstag war wirklich ausgezeichnet.
Zum Znüni nehme ich meistens einen Apfel und ein Gipfeli mit.
Im Restaurant am See gibt es die besten Egli-Filets.
Kannst du bitte noch Milch und Butter einkaufen?
Der Kaffee hier schmeckt mir nicht besonders.
Ich arbeite seit zwei Jahren bei einer Bank in Zürich.
Am Montag habe ich eine wichtige Sitzung mit meinem Chef.
Heute arbeite ich von zu Hause aus.
Meine Kollegin ist diese Woche in den Ferien.
Nach der Arbeit gehe ich noch kurz ins Fitness.
Ich muss bis Freitag noch einen Bericht fertig schreiben.
Die neue Stelle gefällt mir viel besser als die alte.
Wir suchen eine neue Wohnung mit Balkon in der Nähe vom Bahnhof.
Die Miete ist in dieser Stadt leider sehr hoch.
Am Samstag ist in der Altstadt wieder Markt.
Im Winter gehen wir gerne nach Arosa zum Skifahren.
Letztes Jahr haben wir eine Wanderung auf den Pilatus gemacht.
Der Rhein ist im Sommer warm genug zum Schwimmen.
Am Abend schauen wir zusammen einen Film.
Kommst du morgen auch an das Konzert in der Stadt?
Das Fussballspiel gestern war sehr spannend.
Unser Verein feiert dieses Jahr sein hundertjähriges Jubiläum.
Ich lese gerade ein spannendes Buch über die Geschichte der Schweiz.
Hast du Lust, am Sonntag mit uns Velo zu fahren?
Die Fasnacht in Basel beginnt am Montag um vier Uhr morgens.
Im Herbst gibt es überall frischen Süssmost.
Wir haben im Garten Tomaten, Zucchetti und Salat gepflanzt.
Ich habe meinen Schlüssel schon wieder verloren.
Das Handy ist leider kaputt und muss repariert werden.
Kannst du mir kurz beim Tragen helfen?
Die Post ist heute Nachmittag geschlossen.
Ich muss noch meine Steuererklärung ausfüllen.
Bitte vergiss nicht, den Abfall hinauszustellen.
Am Dienstag wird das Altpapier abgeholt.
Der Lift im Haus ist schon wieder defekt.
Unsere Nachbarn sind sehr freundlich und hilfsbereit.
Ich freue mich schon auf die Ferien im Engadin.
Wir haben uns vor zehn Jahren in Bern kennengelernt.
Mein Sohn möchte später einmal Arzt werden.
Die Schule beginnt am Morgen um halb acht.
Wie lange brauchst du mit dem Velo zur Arbeit?
Ich nehme heute lieber das Tram, weil es so kalt ist.
Kannst du mich am Bahnhof abholen?
Ich bin etwas müde, weil ich schlecht geschlafen habe.
Heute Abend gehe ich früh ins Bett.
Ich habe Kopfweh und nehme mir den Nachmittag frei.
Mein Termin beim Zahnarzt ist am Donnerstag.
In der Apotheke haben sie mir ein Mittel gegen Husten gegeben.
Seit einer Woche habe ich eine starke Erkältung.
Der Arzt hat gesagt, ich solle mich ein paar Tage ausruhen.
Wir gehen jeden Sonntag am See spazieren.
Im Frühling blühen auf dem Land überall die Kirschbäume.
Der Bauer bringt die Kühe im September von der Alp herunter.
Auf der Alp haben wir frischen Käse gekauft.
Die Aare ist heute sehr hoch, weil es so viel geregnet hat.
Der Gotthardtunnel war wegen eines Unfalls gesperrt.
Wir haben das Auto verkauft und fahren jetzt nur noch Zug.
Die Velowege in dieser Stadt sind sehr gut ausgebaut.
Kannst du mir das Rezept für den Zopf geben?
Am Sonntagmorgen gibt es bei uns immer Zopf mit Konfitüre.
Ich habe vergessen, die Blumen zu giessen.
Die Katze schläft den ganzen Tag auf dem Sofa.
Meine Freundin arbeitet als Pflegefachfrau im Spital.
Unser Lehrer hat uns heute viele Hausaufgaben gegeben.
Ich lerne seit einem Jahr Italienisch.
Wir haben am Wochenende die Wohnung neu gestrichen.
Das Konzert war leider schon ausverkauft.
Kommst du mit ins Kino oder bleibst du zu Hause?
Ich warte schon seit einer halben Stunde auf dich.
Entschuldige, ich habe den Zug verpasst.
Wir treffen uns um sieben Uhr vor dem Bahnhof.
Hast du am Freitagabend schon etwas vor?
Ich finde, wir sollten öfter zusammen kochen.
Der Laden an der Ecke hat jetzt auch am Sonntag offen.
Der neue Supermarkt ist viel grösser als der alte.
Im Dezember gibt es in vielen Städten einen Weihnachtsmarkt.
An Weihnachten feiern wir bei meinen Eltern.
Am 1. August schauen wir uns das Feuerwerk am See an.
Silvester verbringen wir dieses Jahr in den Bergen.
Unsere Wohnung liegt im dritten Stock ohne Lift.
Ich habe heute zum ersten Mal selber Brot gebacken.
Die Kinder freuen sich auf den ersten Schnee.
Mein Grossvater erzählt gerne Geschichten von früher.
Wir haben den Hund aus dem Tierheim geholt.
Im Sommer ist es in der Stadt oft zu heiss zum Schlafen.
Ich trinke am Morgen immer zuerst einen Kaffee.
Am Abend gehe ich gerne eine Runde joggen.
Die Bibliothek hat neue Öffnungszeiten.
Der Coiffeur hat am Montag geschlossen.
Ich muss noch ein Geschenk für meine Mutter kaufen.
Die Hochzeit meiner Cousine findet im Juni statt.
Wir wohnen in einem kleinen Dorf in der Nähe von Luzern.
Im Dorf gibt es leider keinen Laden mehr.
Mit dem Postauto braucht man eine Stunde bis ins Tal.
Ich habe die ganze Nacht an diesem Projekt gearbeitet.
Unsere Firma sucht dringend neue Mitarbeitende.
Der Computer ist heute Morgen nicht gestartet.
Ich rufe dich später zurück, ich bin gerade im Zug.
Das Wetter in den Bergen kann sehr schnell ändern.
Vergiss deine Jacke nicht, es wird am Abend kühl.
Wir haben ein Picknick am Fluss gemacht.
Mein Velo hat einen Platten.
Ich bringe die Kinder heute in die Kita.
Am Mittwochnachmittag haben die Kinder schulfrei.
Hast du gehört, dass der Bäcker im Dorf schliesst?
Die Strasse ins Tal ist wegen Steinschlag gesperrt.
Meine Eltern wohnen seit vierzig Jahren im gleichen Haus.
Ich bin in Graubünden aufgewachsen und lebe jetzt in Zürich.
Im Wallis wachsen ausgezeichnete Aprikosen.
Die Trauben werden im Oktober gelesen.
Ich gehe heute Abend mit meinen Kollegen etwas trinken.
Wir haben im Sommer zwei Wochen am Lago Maggiore verbracht.
Mein Neffe spielt seit kurzem Eishockey beim HC Davos.
Kannst du mir am Samstag beim Zügeln helfen?
Die Wohnung ist schön, aber die Küche ist sehr klein.
Unser Kind hat heute den ersten Zahn verloren.
Wir machen am Sonntag eine Schifffahrt auf dem Vierwaldstättersee.
Ich muss noch die Winterpneus montieren lassen.
Die Bergbahn fährt im Winter jede halbe Stunde.
Im Jura gibt es im Winter wunderschöne Langlaufloipen.
Meine Mutter macht die beste Rüeblitorte der Welt.
Ich habe heute im Garten den ganzen Rasen gemäht.
Wir haben gestern einen Ausflug nach Appenzell gemacht.
Der Weg zur Hütte ist steil, aber die Aussicht lohnt sich.
Die Kinder haben im Wald eine Hütte gebaut.
Ich habe mich für einen Kochkurs angemeldet.
Am Freitag gehen wir zusammen an ein Openair.
Die Ferienwohnung hat leider kein WLAN.
Wir haben die Velotour wegen des Regens abgebrochen.
Mein Partner arbeitet nachts als Pflegefachmann.
Ich backe für den Geburtstag einen Schokoladenkuchen.
Das Hallenbad ist im Sommer für zwei Wochen geschlossen.
Wir haben in Bern das Bundeshaus besichtigt.
Der Zug war so voll, dass ich stehen musste.
In Chur beginnt die Altstadt direkt hinter dem Bahnhof.
Ich bringe die leeren Flaschen zur Sammelstelle.
Mein Grossvater hat sein ganzes Leben auf dem Bauernhof gearbeitet.
Die Gemeinde baut ein neues Schulhaus.
Wir müssen die Ferien früh buchen, sonst ist alles voll.
Das Wasser im Bergsee war eiskalt.
Unsere Nachbarin giesst unsere Pflanzen, wenn wir weg sind.
Am Morgen höre ich im Auto immer Radio.
Ich habe meine Brille im Büro liegen lassen.
Die Kinder dürfen heute länger aufbleiben.
Wir essen heute Abend Rösti mit Spiegelei.
Hast du gesehen, wie schön die Berge heute sind?
Der Herbst ist meine liebste Jahreszeit.
Ich habe den Termin leider komplett vergessen.
Mein Sohn hat die Prüfung zum Glück bestanden.
Am Abend ist es auf der Terrasse noch angenehm warm.
Die Wanderung dauert ungefähr vier Stunden.
""".strip().splitlines()

DAYS = ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"]
CITIES = ["Zürich", "Bern", "Basel", "Luzern", "St. Gallen", "Chur", "Aarau", "Brig", "Sitten", "Winterthur", "Thun", "Olten"]


def gen_templates():
    out = []
    for d in DAYS:
        t = rng.choice([12, 15, 18, 21, 24, 27])
        out.append(f"Am {d} wird es bis zu {t} Grad warm.")
        out.append(f"Am {d} fällt die Temperatur in der Nacht auf {rng.choice([-5, -3, 0, 2, 4])} Grad.")
    for i in range(30):
        a, b = rng.sample(CITIES, 2)
        h, m = rng.choice(range(6, 22)), rng.choice([2, 4, 13, 17, 28, 30, 32, 45, 58])
        kind = i % 5
        if kind == 0:
            out.append(f"Der Zug von {a} nach {b} fährt um {h}.{m:02d} Uhr auf Gleis {rng.randint(1, 12)}.")
        elif kind == 1:
            out.append(f"Von {a} nach {b} braucht man mit dem Zug ungefähr {rng.choice([35, 50, 65, 80, 95])} Minuten.")
        elif kind == 2:
            out.append(f"Das Billett von {a} nach {b} kostet mit dem Halbtax {rng.choice([12, 18, 24, 31, 37])} Franken.")
        elif kind == 3:
            out.append(f"Wir treffen uns am {rng.choice(DAYS)} um {h} Uhr in {a}.")
        else:
            out.append(f"Meine Tante zieht im {rng.choice(['März', 'April', 'Juni', 'September', 'Oktober'])} von {a} nach {b}.")
    for p, item in [(4, "ein Kilo Äpfel"), (3, "ein Liter Milch"), (6, "ein Brot"), (12, "eine Pizza"), (25, "ein Haarschnitt"),
                    (89, "die neuen Schuhe"), (450, "das neue Velo"), (1800, "die Monatsmiete")]:
        out.append(f"Hier kostet {item} {chf(p)} Franken.")
    return out


def has_num(s):
    return bool(re.search(r"\d", s))


def pick(pool, n):
    seen, uniq = set(), []
    for s in pool:
        s = s.strip()
        if s and s not in seen and "ß" not in s:
            seen.add(s); uniq.append(s)
    hand = [s for s in uniq if s in HAND]
    tmpl = [s for s in uniq if s not in HAND]
    rng.shuffle(tmpl)
    take = hand[:n] + tmpl[: max(0, n - len(hand))]
    return take


HAND = set(map(str.strip, CSS + SMALL + FILLER + GEN))


def main():
    pools = {"css": CSS + css_templates(), "smalltalk": SMALL + small_templates(), "filler": FILLER, "general": GEN + gen_templates()}
    rows, used = [], set()
    for dom in ["css", "smalltalk", "filler", "general"]:
        for s in pick(pools[dom], TARGET[dom]):
            if s in used:
                continue
            used.add(s)
            rows.append({"de": s, "domain": dom, "has_numbers": has_num(s)})
    rng.shuffle(rows)
    out = Path(__file__).with_name("sources_de.jsonl")
    with out.open("w", encoding="utf-8") as f:
        for i, r in enumerate(rows, 1):
            f.write(json.dumps({"id": f"s{i:04d}", **r}, ensure_ascii=False) + "\n")
    from collections import Counter
    print(len(rows), Counter(r["domain"] for r in rows), "numbers:", sum(r["has_numbers"] for r in rows))
    for dom in TARGET:
        print(dom, "hand:", len([s for s in pools[dom] if s.strip() in HAND]))


if __name__ == "__main__":
    main()
