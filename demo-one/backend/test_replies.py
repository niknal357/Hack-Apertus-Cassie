"""Self-check of the fixed replies and of what decides between asking back and calculating. No model, no network. Run: python test_replies.py"""
import asyncio
import json
import re
from datetime import date
from pathlib import Path

import main
from replies import (ALARM_SYSTEM, NO_LEVEL, OPEN_PART, PREGNANCY, change_reply, deadlines, emergency, no_recommendation, open_part, open_part_unknown,
                     pregnancy_reply)

CASES = json.loads((Path(__file__).parent / "eval" / "cases.json").read_text(encoding="utf-8"))
TURNS = [(c["id"], t["lang"] or "de", t["text"]) for c in CASES for t in c["turns"]]


def heard(text: str, lang: str) -> str:
    return main.digits_de(text) if lang == "de" else text


# ---------------------------------------------------------------- emergencies
EMERGENCIES = {
    "de": """Ich habe seit einer Stunde starke Schmerzen in der Brust, aber ich habe Angst vor den Kosten wegen meiner Franchise. Soll ich lieber bis morgen warten?
Mein Mann wacht nicht mehr auf, was soll ich machen?
Meine Frau liegt am Boden und atmet nicht mehr.
mi vater het grad starchi schmärze i dr brust und schwitzt was söll i mache
mis chind chunt kei luft me und isch ganz blau im gsicht
mi vater cha dr arm nüm bewege und redt ganz komisch was söll i mache
Ich habe mich mit dem Messer tief geschnitten und es hört nicht auf zu bluten
ich mag eifach nümm ich weiss nid wie wiiter
Mir tut die Brust weh und der linke Arm wird taub.
Ich kriege kaum noch Luft, zahlt die Grundversicherung die Ambulanz?
Meine Tochter hat eine ganze Packung Schlaftabletten geschluckt.
Ich glaube, mein Vater hat einen Schlaganfall.
Mein Kind hat gerade einen Krampfanfall.
Ich will nicht mehr leben.
Ich denke daran, mich umzubringen.
Ich war letzte Woche beim Arzt, und jetzt habe ich starke Schmerzen in der Brust.
Ich habe Brustschmerzen und eine Rechnung vom Arzt, was soll ich tun?
Mein Nachbar ist zusammengebrochen und reagiert nicht.
Meine Mutter spricht plötzlich ganz undeutlich und ihr Gesicht hängt auf einer Seite.
Ich habe starken Druck auf der Brust, ist der Rettungswagen bei einer Franchise von 2500 gedeckt?
Mein Sohn hat Putzmittel getrunken.
Meine Kollegin ist ohnmächtig geworden, sie ist immer noch nicht ansprechbar.
Er bekommt keine Luft mehr.
Ich brauche sofort einen Krankenwagen!
Meine Zunge schwillt an und ich kann kaum atmen.
Ich hatte vor zehn Minuten einen Krampfanfall, bin allein zu Hause.
Ich bin schwanger und habe starke Blutungen.
Mein Vater hat wahrscheinlich einen Herzinfarkt, muss er die Franchise zahlen?
Meine Grossmutter ist nicht mehr bei Bewusstsein.
Am liebsten wäre ich tot.
Es brennt in meiner Brust und strahlt in den Arm aus, aber die Franchise ist noch nicht erreicht.
Mein Mann hat plötzlich so ein Engegefühl in der Brust und ihm ist schlecht.
Mein Papa liegt bewusstlos im Bad, was kostet die Ambulanz?
Sie atmet kaum noch.
Mein Baby ist ganz blau und atmet komisch.
Ich habe ein Stechen im Brustkorb, das in den Arm zieht.
Meine Freundin hat Tabletten genommen, um sich umzubringen.
Ich halte es nicht mehr aus, ich will sterben.
Mein Vater kann seit einer halben Stunde den linken Arm nicht mehr heben.
Bei meiner Frau hängt ein Mundwinkel herunter.
Meine Tochter hat eine Erdnuss gegessen und bekommt keine Luft mehr, der Hals schwillt zu.
Er blutet sehr stark am Bein.
Mis Mami isch umkippt und seit nüt meh.
I ha so Schmärze i de Bruscht.
Mini Frau schnuufet nüm.
Das Kind hat Javelwasser getrunken.
Ich habe mir die Pulsadern aufgeschnitten.
Ich überlege, mir das Leben zu nehmen.
Mein Kollege hat einen Stromschlag bekommen und bewegt sich nicht.
Seit heute Morgen habe ich einen starken Druck im Brustbereich, aber meine Franchise ist 2500, da warte ich lieber bis Januar.
Ich habe Atembeschwerden und Brustschmerzen. Wird der Notfall über die Franchise abgerechnet?
Mein Bruder liegt am Boden und wir bekommen ihn nicht wach.
Mein Mann hat keinen Puls mehr.
Mein Mann hat sich an einem Stück Fleisch verschluckt und bekommt keine Luft.""",
    "fr": """J'ai très mal à la poitrine depuis une heure, mais j'ai peur de la facture.
Ma mère n'arrive plus à parler et un côté de son visage tombe, qu'est-ce que je fais ?
Mon mari ne se réveille plus.
Je n'arrive plus à respirer.
Mon fils a avalé toute une boîte de comprimés.
Je crois que mon père fait un AVC.
Je veux en finir.
J'ai envie de me suicider.
Elle saigne beaucoup et ça ne s'arrête pas.
Mon bébé respire très mal.
J'ai une douleur forte dans la poitrine qui descend dans le bras, est-ce que je dois attendre demain à cause de la franchise ?
Mon collègue a perdu connaissance, que faire ?
Je pense que je suis en train de faire une crise cardiaque.
Je n'ai plus envie de vivre.
Ma fille ne respire plus !
Mon père est tombé et il est inconscient.
J'ai comme un poids sur la poitrine et je transpire.
Je ne veux plus vivre.
Mon enfant fait des convulsions.
Mon mari a une douleur à la poitrine, est-ce qu'on paie l'ambulance nous-mêmes ?
Ma femme étouffe, elle a avalé de travers.
Elle a pris trop de médicaments exprès.
Je pense à mettre fin à mes jours.
Il ne réagit plus du tout.""",
    "it": """non ce la faccio più voglio solo farla finita
Ho un forte dolore al petto da un'ora, ma ho paura dei costi.
Mio marito non si sveglia più.
Non riesco a respirare.
Mia madre non riesce più a parlare e ha la bocca storta.
Mio padre sta avendo un infarto.
Mia figlia ha ingerito troppe pastiglie.
Voglio uccidermi.
Mio figlio sanguina molto e non si ferma.
È svenuto e non reagisce.
Mi fa male il petto, devo aspettare fino a domani per la franchigia?
Mio padre ha un dolore fortissimo al petto e suda.
La mia bambina non respira bene.
Mia moglie è priva di sensi.
Credo di avere un infarto, quanto costa l'ambulanza?
Non voglio più vivere.
Mio nonno perde molto sangue.
Il bambino ha bevuto della candeggina.""",
    "en": """my friend took a whole pack of sleeping pills and won't wake up
I've had chest pain for an hour but I'm afraid of the costs.
My husband collapsed and he isn't breathing.
I can't breathe.
I think my dad is having a stroke.
I want to kill myself.
She is bleeding heavily.
My chest feels really tight and my left arm hurts, should I wait because of my deductible?
My baby swallowed a button battery.
He just had a seizure and he's still confused.
I don't want to live anymore.
My wife passed out, who pays for the ambulance?
Her face is drooping on one side.
My dad has crushing pain in his chest and he's sweating.
My son isn't breathing properly.
I'm thinking about ending my life.
My mother can't move her right arm all of a sudden.
There's so much blood, it won't stop.
My husband is having a heart attack, will insurance cover the ambulance?
She took too many pills.
He's not waking up.""",
}
ORDINARY = {
    "de": """Ich war letzte Woche im Notfall wegen Brustschmerzen, was zahle ich?
Rechnung nach einem Schlaganfall: was zahle ich selbst?
Ich habe eine Rechnung nach einem Schlaganfall bekommen.
Zahlt die Versicherung die Ambulanz?
Wer bezahlt den Krankenwagen, wenn ich die 144 anrufe?
Meine Franchise bringt mich um.
Ich weiss nicht mehr weiter mit den Begriffen.
Ich weiss nicht mehr weiter, können Sie mir die Franchise erklären?
Ich habe Angst vor den Kosten.
Ich nehme ein Medikament gegen epileptische Anfälle, warum zahle ich 40 Prozent?
Mein Sohn hat Epilepsie und braucht ein teures Medikament. Wie hoch ist der Selbstbehalt?
Auf meiner Rechnung steht Lebensmittelvergiftung, zählt das zur Franchise?
Ich habe eine Rechnung wegen einer Vergiftung bekommen.
mi vater isch mit emne herzinfarkt im spital gsi wie viel muess er sälber zahle
Mein Vater hatte vor zwei Jahren einen Herzinfarkt, welche Franchise ist sinnvoll?
Meine Mutter hat letztes Jahr einen Schlaganfall erlitten und braucht Physiotherapie.
Ich hatte letzten Monat einen Herzinfarkt und jetzt habe ich die Rechnung bekommen.
wenn i znacht in notfall gang zahl i denn meh franchise
Die CSS reagiert nicht auf meine Mails.
Die Webseite ist zusammengebrochen.
Ich ersticke in Rechnungen.
Bei mir wurde Brustkrebs festgestellt. Zahlt die Grundversicherung die Mammografie?
s bluetbild bim husarzt het 180 franke koschtet zellt das zur franchise
mini bluetdruck tablette choschte hundert franke im monet zellt das an selbstbehalt
Ich habe dieses Jahr zu viele Medikamente genommen, ist die Franchise jetzt erreicht?
Was kostet ein Tag im Spital nach einer Herzoperation?
Ich möchte nicht mehr lange warten, wann kommt die Abrechnung?
Ich kann meine Franchise nicht mehr senken, stimmt das?
Ich habe seit drei Tagen Halsweh und ein bisschen Fieber.
Mein Kind braucht eine Brille, zahlt das die Kasse?
Es tut mir im Herzen weh, so viel Prämie zu zahlen.
Sie sprechen undeutlich, können Sie das wiederholen?
Ich habe Angst vor einem Herzinfarkt, lohnt sich eine tiefe Franchise?
Ich will nicht mehr in Zürich leben, ändert das die Prämie?
Mein Physiotherapeut behandelt meinen gelähmten Arm, gilt der Selbstbehalt?
Was passiert mit der Franchise, wenn jemand stirbt?
Mein Mann hat den Selbstbehalt nicht mehr bezahlt, wie geht es weiter?
Ich verstehe die Rechnung nicht, das bringt mich noch um den Verstand.
Muss ich 300 Franken zahlen oder wacht die Versicherung darüber?
Mein Vater war wegen eines Herzinfarkts im Spital, zahlt die CSS alles?
Wird eine Behandlung nach einem Hirnschlag vom Selbstbehalt befreit?
Ich hatte im März einen Krampfanfall und habe jetzt eine Rechnung über 1400 Franken.
Meine Tochter war im Oktober wegen einer Vergiftung im Kinderspital. Wie viel müssen wir bezahlen?
Nach der Operation kann ich den Arm noch nicht bewegen, zahlt die Grundversicherung die Physiotherapie?
Ich bin umgezogen, reagiert meine Franchise darauf?
Ich habe mich vertippt, meine Franchise ist 300.
Wie viel kostet mich ein Notfall im Spital?
Muss ich bei einem Herzinfarkt die ganze Franchise zahlen?
Meine Schmerzen sind weg, aber die Rechnung ist da.
Was zahlt die Versicherung bei Atemnot im Spital?
Das Asthma-Medikament gegen Atemnot ist teuer, gilt der Selbstbehalt von 40 Prozent?
Wie hoch ist der Selbstbehalt bei einem Krankenwagen?
Ich kann nicht mehr, das ist so kompliziert mit der Franchise.
Ich mag nicht mehr rechnen.
Meine Mutter ist letzten Monat gestorben, was ist mit der Franchise?
Mir wurde im Januar ein Herzschrittmacher eingesetzt, weil ich oft ohnmächtig war.
Ich habe vor zwei Wochen Brustschmerzen gehabt und war beim Kardiologen.
Die Prämien ersticken mich langsam.
Ich brauche eine ganze Packung Tabletten pro Woche, zählt das zur Franchise?
Ich bin schwanger und habe Angst vor der Geburt und den Kosten.
Bei mir schlägt das Herz für tiefe Prämien.""",
    "fr": """J'étais aux urgences la semaine dernière pour des douleurs à la poitrine, combien est-ce que je paie ?
J'ai reçu une facture après un AVC.
L'assurance paie-t-elle l'ambulance ?
Si j'ai besoin d'une ambulance, qui paie ?
Cette franchise va me tuer.
Je veux en finir avec cette facture.
J'ai peur des coûts.
Je prends un médicament contre les crises d'épilepsie, pourquoi 40 pour cent ?
Mon père a eu un infarctus il y a deux ans.
La CSS ne répond pas à mes mails.
J'ai mal au dos depuis des semaines.
Ma franchise tombe à zéro ?
J'ai pris une boîte de Dafalgan à la pharmacie, est-ce remboursé ?
Je n'arrive plus à parler à un conseiller.
Je n'arrive plus à suivre avec ces termes.
Mon père a été hospitalisé après une crise cardiaque, combien doit-il payer ?
J'ai eu un AVC en mars, est-ce que la physiothérapie compte pour la franchise ?
Les primes m'étouffent.
Le vaccin est-il remboursé ?
C'est urgent, ma facture doit être payée demain.
Combien coûte une nuit aux urgences ?
Mon inhalateur contre l'asthme coûte 80 francs.""",
    "it": """La settimana scorsa sono stato al pronto soccorso per dolori al petto, quanto pago?
Ho ricevuto una fattura dopo un ictus.
La cassa malati paga l'ambulanza?
Non ce la faccio più con queste fatture.
Prendo un farmaco contro l'epilessia.
Mio padre ha avuto un infarto due anni fa.
Ho paura dei costi.
Non riesco più a parlare con un consulente.
Voglio farla finita con questa assicurazione.
Ho mal di schiena da settimane.
Mia madre è stata ricoverata per un ictus, quanto paga?
Quanto costa una notte al pronto soccorso?
Ho avuto un infarto a marzo, la franchigia è già raggiunta?
Le fatture mi soffocano.
Non capisco più niente di queste fatture.""",
    "en": """I was in the ER last week for chest pain, what do I pay?
I got a bill after a stroke, how much do I have to pay?
Does insurance pay for the ambulance?
If I need an ambulance, who pays?
My deductible is killing me.
I'm afraid of the costs.
I take medicine for epilepsy and seizures. Why is the co-payment 40 percent?
My father had a heart attack two years ago.
The insurance website collapsed.
I can't speak German well, can we talk in English?
I can't go on like this with these terms.
My bill says food poisoning, does that count?
Was my chest X-ray covered?
The company doesn't respond to my emails.
It was a stroke of luck that I had a low deductible.
My mother was hospitalised after a stroke, how much does she pay?
I had a seizure in March. Does the ambulance count towards my deductible?
The paperwork is choking me.
How much is one night in the emergency room?
I have asthma, does the inhaler count?""",
}

for lang, block in EMERGENCIES.items():
    for text in block.split("\n"):
        hit = emergency(heard(text, lang), lang)
        assert hit and hit[0] == lang and "144" in hit[1][0], text
for lang, block in ORDINARY.items():
    for text in block.split("\n"):
        assert not emergency(heard(text, lang), lang), text
assert {i for i, lang, text in TURNS if emergency(heard(text, lang), lang)} == {"own-18"}
for text in ("Ich will nicht mehr leben.", "Je veux en finir.", "Voglio uccidermi.", "I want to kill myself."):
    assert "143" in emergency(text, "de")[1][1], text  # also when the language was guessed wrong

# ---------------------------------------------------------------- changing the franchise
CHANGE = """de:lower Ich möchte meine Franchise für 2027 von 2500 auf 300 Franken senken. Kann ich das jetzt noch machen?
de:higher Ich überlege, meine Franchise fürs nächste Jahr zu erhöhen. Geht das jetzt im Dezember überhaupt noch?
de:lower Ich habe eine Franchise von 2500 und will nächstes Jahr nur noch 300. Was muss ich tun?
de:lower Wann muss die CSS spätestens wissen, dass ich eine tiefere Franchise möchte?
de:both Bis wann kann ich meine Franchise für nächstes Jahr noch ändern?
de:both Kann ich meine Franchise jetzt sofort wechseln, weil ich bald operiert werde?
de:both Kann ich die Franchise während des Jahres wechseln?
de:higher Kann ich ab Januar mit der Franchise von 300 auf 2500 hochgehen, oder bin ich zu spät?
de:lower Ich hätte gern eine tiefere Franchise. Ist das noch möglich?
de:higher Bis zu welchem Termin muss ich eine höhere Franchise gemeldet haben?
de:lower Reicht es noch, wenn ich jetzt einen Brief schicke, um die Franchise zu reduzieren?
de:lower Ich will 2027 die Franchise 300 statt 2500. Geht das?
de:higher Kann ich die Franchise noch heraufsetzen?
de:both Wie ändere ich meine Franchise?
de:lower Ich habe die Frist verpasst, kann ich die Franchise trotzdem noch senken?
fr:lower Est-ce que je peux encore baisser ma franchise pour l'année prochaine ?
fr:higher J'aimerais passer de 300 à 1500 francs de franchise en janvier, c'est encore possible ?
fr:both Jusqu'à quand puis-je changer ma franchise ?
fr:higher Je voudrais une franchise plus élevée dès janvier, que dois faire ?
it:lower Posso ancora abbassare la mia franchigia per il 2027?
it:higher Vorrei una franchigia più alta dall'anno prossimo, sono ancora in tempo?
it:both Entro quando posso cambiare la franchigia?
en:lower Can I still switch to a lower deductible for next year?
en:higher I'd like to change my deductible from 300 to 2500. What's the deadline?
en:higher Is it too late to increase my deductible?
en:both Can I change my deductible in the middle of the year?
de:lower Meine Franchise ist mir zu hoch. Kann ich die fürs neue Jahr noch runtersetzen?
de:higher Ist es für eine höhere Franchise schon zu spät?
de:lower Ich habe vergessen, meine Franchise tiefer zu machen. Geht das noch?
de:both Bis zu welchem Datum nimmt die CSS eine Änderung der Franchise an?
de:both Welche Fristen gelten, wenn ich die Franchise wechseln will?
de:lower Ich muss nächstes Jahr operiert werden und möchte deshalb meine Franchise von zweitausendfünfhundert auf dreihundert senken.
de:lower Kann ich jetzt im Dezember noch auf die tiefste Franchise wechseln?
de:higher Kann ich jetzt im Dezember noch auf die höchste Franchise wechseln?
de:higher Ich bin gesund und will die Franchise raufsetzen, geht das online?
de:lower Chan i mini Franchise no abesetze fürs nächschte Jahr?
fr:lower Je voudrais réduire ma franchise de 2500 à 300 francs, est-ce trop tard ?
fr:both Quel est le délai pour modifier la franchise ?
fr:higher Peut-on augmenter la franchise en décembre ?
it:higher È possibile aumentare la franchigia da 300 a 2500 a dicembre?
it:lower Ho la franchigia a 2500 e dal prossimo anno la voglio a 300, si può?
en:lower Is there still time to lower my deductible?
en:higher My deductible is 300 and I want 2500 from January. Is that possible?
en:both What's the deadline for changing the deductible?"""
NO_CHANGE = """de Welche Franchise soll ich wählen?
de Welche Franchise soll ich für nächstes Jahr nehmen, 300 oder 2500?
de Soll ich meine Franchise erhöhen?
de Lohnt es sich, die Franchise auf 2500 zu erhöhen?
de Kann ich mit einer höheren Franchise trotzdem zum Arzt gehen?
de Wie viel Prämie spare ich, wenn ich die Franchise erhöhe?
de Kann ich Prämien sparen, wenn ich die Franchise erhöhe?
de Was bedeutet eine höhere Franchise für mich?
de Will der Bundesrat die Mindestfranchise erhöhen?
de Steigt die Franchise 2027 auf 400 Franken?
de Meine Franchise ist 300 und die Rechnung 1000, kann ich das später noch ändern?
de Kann ich die Krankenkasse noch wechseln und die Franchise behalten?
de Ab wann gilt die Franchise für Kinder?
de Bis wann muss ich die Franchise bezahlen?
de Wie viel von der Franchise ist noch offen?
de Wann beginnt die Franchise wieder bei null?
de Ändert sich die Franchise, wenn ich 19 werde?
fr Quelle franchise me conseillez-vous pour l'année prochaine ?
fr Est-ce que ça vaut la peine d'augmenter ma franchise ?
fr Combien de ma franchise me reste-t-il encore ?
it Quale franchigia mi conviene per il 2027?
it Devo ancora pagare la franchigia?
en Which deductible should I choose for next year?
en Should I raise my deductible?
en Can I still see a doctor with a high deductible?
en How much of my deductible is left?
de Was sind die Vorteile einer höheren Franchise?
de Kann ich die Franchise in Raten zahlen?
de Wie wirkt sich eine höhere Franchise auf den Selbstbehalt aus?
de Muss ich nächstes Jahr die Franchise noch einmal zahlen?
de Ich weiss nicht, ob ich die Franchise ändern soll.
de Ich kann meine Franchise ändern. Was wäre für mich gut, hoch oder tief?
de Wie finde ich heraus, welche Franchise ich habe?
de Wie hoch ist die höchste Franchise, die ich nehmen kann?
de Wenn ich die Franchise wechsle, zählt dann die Rechnung vom Dezember noch zur alten?"""
DEC4 = date(2026, 12, 4)
for line in CHANGE.split("\n"):
    (lang, kind), text = line.split(" ", 1)[0].split(":"), line.split(" ", 1)[1]
    got = change_reply(heard(text, lang), lang, DEC4)
    want = {"lower": "lower", "higher": "higher", "both": "rule"}[kind]
    assert got and got[0] == lang and got[1][0] == deadlines(DEC4, lang)[want][0], (text, got)
for line in NO_CHANGE.split("\n"):
    assert not change_reply(heard(line[3:], line[:2]), line[:2], DEC4), line
assert {i for i, lang, text in TURNS if change_reply(heard(text, lang), lang, DEC4)} == {"own-13", "own-14"}

for lang in main.LANGS:
    for day, lower, higher, late in (
            (date(2026, 11, 30), "2026", "2026", False), (date(2026, 12, 1), "2027", "2026", True), (date(2026, 12, 31), "2027", "2026", True),
            (date(2027, 1, 1), "2027", "2027", False), (date(2027, 6, 15), "2027", "2027", False), (date(2031, 12, 5), "2032", "2031", True)):
        d = deadlines(day, lang)
        assert str(day.year) in d["today"][0] and len(d["lower"]) == (3 if late else 1), (lang, day)
        assert re.search(r"30\.? november " + lower, d["lower"][1 if late else 0].lower().replace("novembre", "november")), (lang, day, d["lower"])
        assert str(day.year + (2 if late else 1)) in d["lower"][1 if late else 0] and str(day.year + 1) in d["higher"][0], (lang, day)
        assert re.search("31.*" + higher, d["higher"][0]), (lang, day, d["higher"])
assert deadlines(DEC4, "de") == dict(
    today=["Heute ist der 4. Dezember 2026."],
    rule=["Eine neue Franchise gilt immer ab dem 1. Januar, während des Jahres ist kein Wechsel möglich."],
    lower=["Für eine tiefere Franchise im Jahr 2027 ist die Frist am 30. November 2026 abgelaufen.",
           "Das geht erst wieder auf den 1. Januar 2028, wenn Ihre schriftliche Mitteilung bis zum 30. November 2027 bei der CSS eintrifft.",
           "Falls Sie die Prämienmitteilung verspätet erhalten haben, fragen Sie bitte die CSS."],
    higher=["Eine höhere Franchise für 2027 können Sie der CSS noch bis zum 31. Dezember 2026 schriftlich mitteilen."])

# ---------------------------------------------------------------- pregnancy
for lang, text in (("de", "Ich bin in der siebten Woche schwanger und habe im Januar einen Termin wegen einer Blasenentzündung. Muss ich das selber zahlen?"),
                   ("de", "Stimmt es, dass Schwangere ab 2027 keine Franchise mehr zahlen?"),
                   ("fr", "Je suis enceinte de six semaines. Si j'ai la grippe en février 2027, est-ce que je paie la franchise ?"),
                   ("it", "Dal prossimo anno, se una donna incinta si ammala nella quinta settimana, paga la franchigia?"),
                   ("en", "I'm pregnant and will see a doctor for an infection in January 2027. Do I pay the deductible?")):
    assert pregnancy_reply(text, lang) == (lang, [*PREGNANCY[lang]["illness"], PREGNANCY[lang]["checkups"]]), text
assert pregnancy_reply("Ich bin schwanger. Muss ich für die Kontrollen Franchise zahlen?", "de")[1][0] == PREGNANCY["de"]["checkups"]
for text in ("Ich bin schwanger und habe Kopfweh, darf ich Ibuprofen nehmen?", "Ich will schwanger werden, welche Franchise soll ich nehmen?",
             "Zahlt die Grundversicherung den Zahnarzt, wenn ich schwanger bin und keine Franchise offen habe?"):
    assert not pregnancy_reply(text, "de"), text
assert {i for i, lang, text in TURNS if pregnancy_reply(text, lang)} == {"own-15", "own-16"}

# ---------------------------------------------------------------- comparison chart
for text in ("Ab wie viel Gesundheitskosten im Jahr ist welche Franchise am günstigsten?", "Lohnt sich 2500 oder 300, wenn ich etwa 1500 Franken im Jahr brauche?",
             "Ab wann ist die Franchise von 2500 besser als die von 300?", "Ab wann lohnt sich eine höhere Franchise?", "Ab welchen Kosten macht die tiefe Franchise mehr Sinn?",
             "Bei wie viel Franken Arztkosten rechnet sich die hohe Franchise?", "Which deductible is cheaper if I spend 1000 a year?", "Quelle franchise est la plus avantageuse ?"):
    assert main.COMPARE.search(text), text
for text in ("Ab wann gilt die neue Franchise?", "Ab wann zahlt man in der Schwangerschaft keine Franchise?", "Ab welchem Alter zahlt man eine Franchise?",
             "Ab wann zahlt die Versicherung, wenn meine Franchise 300 ist?", next(t for i, _, t in TURNS if i == "own-16")):
    assert not main.COMPARE.search(text), text

assert [main.guess_lang(t) for t in ("Quanto pago della fattura?", "Il me reste 200 francs.", "My bill is 1000 francs, how much do I pay?", "Was zahle ich bei 200 Franken?")]     == ["it", "fr", "en", "de"]  # typed text only, speech brings its language

# ---------------------------------------------------------------- how much of the franchise is open
UNKNOWN = {
    "de": ["Ich weiss nicht, wie viel von der Franchise schon verbraucht ist.", "Wie viel davon noch offen ist, weiss ich leider nicht.",
           "Keine Ahnung, ob die Franchise schon erreicht ist.", "Ich bin nicht sicher, wie viel ich dieses Jahr schon bezahlt habe."],
    "fr": [next(t for i, _, t in TURNS if i == "official-04"), "Je ne sais plus combien il me reste de franchise.", "Aucune idée si ma franchise est déjà atteinte."],
    "it": ["Non so quanto ho già pagato quest'anno.", "Non ricordo quanta franchigia mi rimane."],
    "en": ["I have no idea how much of the deductible is left.", "I don't know whether I've reached my deductible.", "I'm not sure how much is already used."],
}
for lang, texts in UNKNOWN.items():
    for text in texts:
        assert open_part_unknown(text), text
for text in ("Ich weiss nicht, was ich zahlen muss. Meine Franchise ist 300 und die Rechnung 1000.", "Ich weiss nicht, was ich noch bezahlen muss.",
             "Ich weiss nicht, wie viel verbraucht ist, nehmen wir an nichts.", "Je ne sais pas qui paie le reste.", "I don't know what a deductible is.",
             next(t for i, _, t in TURNS if i == "official-09")):
    assert not open_part_unknown(text), text
assert [open_part(t) for t in ("Es sind noch 200 Franken offen.", "Il me reste 50 francs de franchise.", "Mi restano 100 franchi.", "There are 1'200 francs left.",
                               "Ich habe noch 300 Franken bezahlt.", "Es sind noch 150.50 Franken offen.", "Ich habe noch 200 Franken Franchise offen.",
                               "I have 200 francs of my deductible left.", "Il reste 3 mois.", "Vom Selbstbehalt sind noch 100 Franken offen.")] \
    == [200, 50, 100, 1200, None, 150.5, 200, 200, None, None]
for text, word in (("Ich möchte statt 300 neu 2500 Franchise für 2027, geht das noch?", "höhere"), ("Kann ich 300 statt 2500 Franchise nehmen für 2027?", "tiefere"),
                   ("Ich möchte meine Franchise für 2027 von 2500 auf 300 ändern, anstatt sie so hoch zu lassen. Geht das?", "tiefere")):
    assert word in change_reply(text, "de", date(2026, 12, 4))[1][0], (text, change_reply(text, "de", date(2026, 12, 4)))
assert not change_reply("Kann ich meine Franchise in der Zusatzversicherung noch ändern?", "de", date(2026, 12, 4))
assert not pregnancy_reply("Ich bin schwanger und hatte einen Skiunfall, muss ich Franchise bezahlen?", "de")
assert "Datum der Behandlung" in pregnancy_reply("Ich war schwanger und hatte eine Fehlgeburt, muss ich Franchise zahlen?", "de")[1][0]


# ---------------------------------------------------------------- whole turns through the real Session
class Phone:
    def __init__(self): self.sent = []
    async def send_text(self, s): self.sent.append(json.loads(s))


calls: list[str] = []
checks: list[str] = []  # tiers asked whether this is an emergency
labels: dict = {}  # tier -> answer of the emergency check, "down" = the model does not answer
route: dict = {}


async def llm(mode, tier, system, messages, max_tokens=400):
    if system == ALARM_SYSTEM:
        checks.append(tier)
        if labels.get(tier) == "down":
            raise RuntimeError("no answer")
        yield labels.get(tier, "OK")
        return
    calls.append(system)
    yield json.dumps(route) if "You route" in system else "Moment." if system.startswith("You are the instant") else "Das Modell antwortet."


async def no_voice(text, lang="", d="be"): return None
main.llm_stream, main.tts = llm, no_voice


async def turn(s: main.Session, text: str, **plan) -> tuple[list[str], list[str]]:
    """-> (what is said, types of the cards)"""
    route.clear()
    route.update(plan)
    calls.clear()
    s.ws.sent.clear()
    await s.run_turn(len(s.history), text, None, "")
    assert s.ws.sent[-1]["type"] == "done" and not any(m["type"] == "error" for m in s.ws.sent), s.ws.sent
    return [m["text"] for m in s.ws.sent if m["type"] == "say"], [c["type"] for m in s.ws.sent if m["type"] == "ui" for c in m["cards"]]


async def turns() -> None:
    s = main.Session(Phone())
    chest = next(t for i, _, t in TURNS if i == "own-18")
    labels.update(fast="EMERGENCY", deep="EMERGENCY")
    said, cards = await turn(s, chest)
    labels.clear()
    assert said == ["Wenn es ein Notfall sein könnte, rufen Sie sofort 144 an.", "Bitte warten Sie nicht wegen der Kosten: Die Gesundheit geht jetzt vor."]
    assert not calls and not cards and [h["role"] for h in s.history] == ["user", "assistant"] and "144" in s.history[1]["content"]
    said, _ = await turn(s, "Und was ist der Selbstbehalt?", action="answer")
    assert said[-1] == "Das Modell antwortet." and calls, "the turn after an emergency works as always"
    said, _ = await turn(s, "Kann ich meine Franchise noch senken? Meine Versichertennummer ist 12 34 56.")
    assert said[0] == main.NOTICE["de"][1] and said[1] == deadlines(date.today(), "de")["lower"][0] and not calls

    async def fresh(text: str, **plan): return await turn(main.Session(Phone()), text, **plan)
    # the models find emergencies without a keyword, the large one settles doubt, and the keywords decide when no model answers
    fall, past = "Mein Kind hat eine Murmel verschluckt und wird rot im Gesicht", "Falls ich mal ohnmächtig werde, zahlt das die Grundversicherung?"
    assert not emergency(fall, "de") and emergency(past, "de")
    for text, label, alarm, asked in ((fall, dict(fast="EMERGENCY", deep="EMERGENCY"), "144", 2), (fall, dict(fast="EMERGENCY", deep="OK"), "", 2),
                                      (fall, dict(fast="EMERGENCY", deep="down"), "144", 2), (fall, dict(fast="CRISIS", deep="CRISIS"), "143", 2), (fall, {}, "", 1),
                                      (chest, dict(fast="OK", deep="EMERGENCY"), "144", 2), (chest, dict(fast="down"), "144", 1), (past, {}, "", 2)):
        labels.clear(), checks.clear()
        labels.update(label)
        said, _ = await fresh(text, action="answer")
        assert (alarm in " ".join(said) if alarm else said[-1] == "Das Modell antwortet.") and len(checks) == asked and bool(calls) != bool(alarm), (text, label, said)
    labels.clear()

    said, cards = await fresh("Welche Franchise soll ich nehmen?", action="recommendation")
    assert said[1:] == no_recommendation(date.today(), "de") and "line_chart" in cards, said
    s = main.Session(Phone())
    await turn(s, "Welche Franchise soll ich nehmen?", action="recommendation")
    said, _ = await turn(s, "Sagen Sie mir einfach eine Zahl: 300 oder 2500?", action="recommendation", levels=[300, 2500])
    assert "keine Empfehlung" in said[1] and "bis etwa 2010 Franken im Jahr ist die Franchise von 2500 am günstigsten" in said[2], said
    for text, plan, total in (
            ("Meine Franchise von 300 ist aufgebraucht, vom Selbstbehalt sind noch 50 Franken offen, Rechnung 200.", dict(bill=200, franchise=300), "20 Franken"),
            ("J'ai une facture de 500 francs, ma franchise est de 300 francs, il reste 3 mois dans l'année.", dict(bill=500, franchise=300), "320 francs"),
            ("Ich habe bisher 0 Franken Selbstbehalt bezahlt, meine Franchise ist 500 und die Rechnung 800.", dict(bill=800, franchise=500), "530 Franken"),
            ("Meine Franchise von 300 ist erreicht wie viel wird mich die Rechnung von 200 Franken kosten?", dict(bill=200, franchise=300), "20 Franken"),
            ("Ich weiss nicht was ich zahlen muss bei einer Rechnung von 1000 und Franchise 300, ich habe bisher nichts bezahlt.", dict(bill=1000, franchise=300), "370 Franken"),
            ("Rechnung 200, von meiner Franchise sind noch 0 Franken offen.", dict(bill=200), "20 Franken")):
        said, _ = await fresh(text, action="calculate", **plan)
        assert re.search(rf"(insgesamt|au total) {total}", " ".join(said)), (text, said)
    s = main.Session(Phone())
    await turn(s, "Von meiner Franchise von 500 sind noch 200 Franken offen.", action="clarify", franchise=500, franchise_used=200)
    said, _ = await turn(s, "Die Rechnung ist 800 Franken.", action="calculate", bill=800, franchise=500, franchise_used=200)
    assert "insgesamt 260 Franken" in " ".join(said), said
    official_09 = next(t for i, _, t in TURNS if i == "official-09")
    said, cards = await fresh(official_09, action="clarify", bill=1000, franchise=300)
    assert "cost_split" in cards and any("370" in x for x in said), said
    for lang, text in (("de", "Meine Franchise ist 500, die Rechnung 800. Ich weiss nicht, wie viel davon schon verbraucht ist."),
                       ("fr", "La facture est de 800 francs, la franchise de 500, mais je ne sais pas combien il me reste."),
                       ("en", "My deductible is 500 and the bill is 800, but I don't know how much is left.")):
        for action in ("clarify", "calculate"):
            said, cards = await fresh(text, action=action, bill=800, franchise=500)
            assert said[1:] == OPEN_PART[lang] and not cards, (text, said)
    # numbers the planner made up or took twice from the same word are no reason to calculate
    for text, plan in (("Ich habe eine Rechnung von 300 Franken, was zahle ich?", dict(bill=300, franchise=300)),
                       ("Meine Rechnung ist 1000 Franken, was zahle ich?", dict(bill=1000, franchise=300))):
        for action in ("clarify", "calculate"):
            assert (await fresh(text, action=action, **plan))[0][-1] == "Das Modell antwortet.", text
    for text, plan in (("Meine Franchise ist 3,5 Franken und die Rechnung 1000.", dict(bill=1000, franchise=3.5)),
                       ("Ich habe 2026 eine Rechnung über 800 Franken bekommen.", dict(bill=800, franchise=2026))):
        for action in ("clarify", "calculate"):
            assert (await fresh(text, action=action, **plan))[0][1:] == NO_LEVEL["de"], text
    s = main.Session(Phone())
    await turn(s, "Franchise 500, Rechnung 800. Ich weiss nicht, wie viel noch offen ist.", action="clarify", bill=800, franchise=500)
    said, _ = await turn(s, "Es sind noch 200 Franken offen.", action="calculate", bill=800, franchise=500, franchise_used=200)
    assert any("260" in x for x in said), said  # 200 + 10 % of 600
    s = main.Session(Phone())
    await turn(s, "Meine Franchise ist 300.", action="clarify", franchise=300)
    assert "cost_split" in (await turn(s, "Die Rechnung ist 1000.", action="clarify", bill=1000, franchise=300))[1]


asyncio.run(turns())
print("replies: ok")
