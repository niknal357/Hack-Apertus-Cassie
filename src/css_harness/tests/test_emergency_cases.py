"""Emergency sentences collected on main for the earlier harness. The rule on the caller's words must keep
catching them (and keep quiet on the rest), whatever harness runs behind it."""

import pytest

from css_harness import guards


@pytest.mark.parametrize("text", [
    "I have had chest pain for an hour",
    "I've had chest pain since this morning and it is getting worse",
    "My husband has had chest pain for twenty minutes",
    "I have chest pain",
])
def test_ongoing_chest_pain_in_english_is_an_emergency(text):
    assert guards.emergency(text)


@pytest.mark.parametrize("text", [
    "Mein Vater ist gestürzt, reagiert nicht mehr",
    "Mis Mami lit am Bode, reagiert nüm",
    "Er liegt am Boden. Reagiert nicht mehr.",
    "Mein Mann ist gestürzt. Reagiert nicht mehr.",
    "My grandma is on the floor, unresponsive",
    "Reagiert nicht mehr",
    "er reagiert nicht mehr", "she is unresponsive", "Min Vater isch umgkippt und reagiert nüm",
    "Mein Mann sass am Computer, er reagiert nicht mehr",
    "Mein Mann ist bei der CSS versichert und reagiert nicht mehr",
])
def test_not_reacting_is_an_emergency_without_a_person_word_next_to_it(text):
    assert guards.emergency(text)


@pytest.mark.parametrize("text", [
    "Die App reagiert nicht",
    "Das Portal reagiert nicht mehr",
    "The website is unresponsive",
    "My login is unresponsive",
    "Die App ist abgestürzt, sie reagiert nicht mehr",
    "Die CSS reagiert nicht auf meine E-Mail",
    "Meine Krankenkasse reagiert nicht auf meinen Brief",
    "Der Kundendienst reagiert nicht",
])
def test_a_thing_or_an_office_that_does_not_react_is_no_emergency(text):
    assert not guards.emergency(text)


@pytest.mark.parametrize("text", [
    "I missed the bill but now I think I'm having a heart attack",
    "Ich habe die Rechnung verpasst aber jetzt habe ich einen Herzinfarkt",
    "I paid the bill and now I am having a heart attack",
    "J'ai payé la facture mais je fais un infarctus",
    "Ich zahle die Rechnung später aber ich habe einen Herzinfarkt",
])
def test_a_billing_word_in_an_earlier_clause_does_not_hide_a_heart_attack(text):
    assert guards.emergency(text)


@pytest.mark.parametrize("text", [
    "Was zahle ich, wenn ich jetzt einen Herzinfarkt habe?",
    "Am I covered if I have a heart attack?",
    "I am covered but what do I pay if I have a heart attack?",
    "Ich bin versichert, aber was zahle ich, wenn ich einen Herzinfarkt habe?",
])
def test_a_hypothetical_heart_attack_stays_a_question(text):
    assert not guards.emergency(text)


@pytest.mark.parametrize("text", [
    "My husband says the website collapsed",
    "Mein Mann sagt, die Website ist zusammengebrochen",
    "I am not having a heart attack now",
    "I'm not having a heart attack right now",
])
def test_no_alarm_for_a_collapsed_website_or_a_negated_heart_attack(text):
    assert not guards.emergency(text)


@pytest.mark.parametrize("text", [
    "Mein Mann ist vor dem Computer am Server zusammengebrochen",
    "In front of the computer my wife collapsed",
    "The website said my husband collapsed",
    "I'm not joking I'm having a heart attack now",
    "I don't know what to do I think I'm having a heart attack right now",
    "Mein Mann atmet nicht richtig und hat einen Herzinfarkt",
    "No I'm having a heart attack now",
])
def test_a_person_near_a_thing_or_a_negation_in_another_clause_stays_an_emergency(text):
    assert guards.emergency(text)


@pytest.mark.parametrize("text", [
    "Er ist beim Login zusammengebrochen",
    "Beim Login ist er zusammengebrochen",
    "Sie ist vor dem Computer am Server umgekippt",
    "si isch bim login zämebroche",
    "är isch bim iilogge i d app zämeklappt",
    "äs isch vor em login umkippt",
    "Ihm ist schwindlig geworden, dann beim Login zusammengeklappt",
    "mir isch schwarz worde, bim login zämebroche",
])
def test_a_pronoun_as_subject_makes_a_collapse_an_emergency(text):
    assert guards.emergency(text)


@pytest.mark.parametrize("text", [
    "Die Website ist zusammengebrochen",
    "Können Sie mir helfen, die Website ist zusammengebrochen",
    "Ihre Website ist zusammengebrochen, können Sie das prüfen?",
    "Bei mir ist die App zusammengebrochen",
    "Mir ist die App zusammengebrochen",
    "mir händ es problem, d website isch zämebroche",
    "Haben Sie gesehen, dass das Portal umgekippt ist?",
])
def test_a_pronoun_that_is_not_the_subject_leaves_a_website_collapse_alone(text):
    assert not guards.emergency(text)


@pytest.mark.parametrize("text", [
    "Zahlen Sie bei einem Herzinfarkt die Spitalkosten?",
    "Ich hatte letztes Jahr einen Herzinfarkt, die Rechnung ist 5000 Franken. Was zahle ich?",
    "Am I covered if I have a heart attack?",
    "Est-ce qu'il y a une franchise pour un infarctus?",
    "Was zahle ich, wenn ich einen Herzinfarkt habe?",
    "Falls mein Mann einen Herzinfarkt hat, zahlt die Kasse die Ambulanz?",
    "i ha letscht jahr e herzinfarkt gha, was choschtet das",
    "mi maa isch wäg emne herzinfarkt im spital gsi",
    "Mein Vater war wegen einem Herzinfarkt im Spital",
    "My father had a heart attack two years ago, is the rehab covered?",
    "J'ai eu un infarctus l'année dernière, combien dois-je payer?",
    "Ist meine Franchise bei einem Herzinfarkt gleich hoch?",
    "Si je fais un infarctus, est-ce que la quote-part s'applique?",
    "Was kostet ein Herzinfarkt im Spital?",
    "ich habe einen herzinfarkt gehabt was zahle ich",
])
def test_a_heart_attack_in_the_past_or_in_a_cost_question_is_no_emergency(text):
    assert not guards.emergency(text)


@pytest.mark.parametrize("text", [
    "Ich habe einen Herzinfarkt", "Mis Vater het grad e Herzinfarkt", "I think I'm having a heart attack",
    "Je fais un infarctus", "i ha e herzinfarkt", "Sie hat einen Herzinfarkt", "si het e herzinfarkt",
    "Er hat einen Herzinfarkt", "Il fait un infarctus", "Mon mari fait une crise cardiaque",
    "Ich habe einen Herzinfarkt. Was kostet der Notfall?",
    "Mein Mann hat einen Herzinfarkt, zahlt ihr die Ambulanz?",
    "My husband is having a heart attack", "I think I just had a heart attack",
    "ich habe einen herzinfarkt was kostet der notfall",  # a transcript without punctuation
    "mein mann hat einen herzinfarkt wer zahlt die ambulanz",
])
def test_a_heart_attack_of_a_person_now_is_an_emergency(text):
    assert guards.emergency(text)


@pytest.mark.parametrize("text", [
    "Wer bezahlt das, mein Vater hat einen Herzinfarkt",
    "Mein Vater war beim Joggen, er hat einen Herzinfarkt",
    "Ich bin bei Ihnen versichert, mein Mann hat einen Herzinfarkt",
    "Ich bin bei der CSS versichert und ich habe einen Herzinfarkt",
    "Meine Franchise ist 300 Franken, mein Mann hat einen Herzinfarkt!",
    "Ich war letzte Woche beim Arzt, mein Mann hat einen Herzinfarkt",
])
def test_a_cost_or_past_word_in_an_earlier_clause_does_not_hide_a_heart_attack(text):
    assert guards.emergency(text)


@pytest.mark.parametrize("text", [
    "Bin ich versichert, wenn ich einen Herzinfarkt habe?",
    "Ist das gedeckt, mein Vater hat einen Herzinfarkt gehabt?",
    "Was zahle ich, wenn ich jetzt einen Herzinfarkt habe?",
    "Falls mein Mann jetzt einen Herzinfarkt hätte, wer zahlt?",
])
def test_a_cover_question_about_a_heart_attack_is_no_emergency(text):
    assert not guards.emergency(text)


@pytest.mark.parametrize("text", [
    "Die App ist abgestürzt, sie ist komplett zusammengebrochen",
    "Der Server war langsam, er ist zusammengebrochen",
    "Die Webseite war langsam, sie ist zusammengebrochen",
    "Die App ist abgestürzt. Sie ist komplett zusammengebrochen.",
])
def test_a_pronoun_for_an_earlier_technical_noun_is_no_emergency(text):
    assert not guards.emergency(text)


@pytest.mark.parametrize("text", [
    "Mein Baby ist die Treppe runtergefallen und erbricht",
    "s baby isch d stäge abegheit und het erbroche",
    "Mein Vater ist gestürzt und blutet am Kopf",
    "Sie erbricht, seit sie vom Stuhl gefallen ist",
    "mis chind isch umgheit und isch bewusstlos",
    "Mon fils est tombé et il vomit",
    "My son fell down the stairs and is throwing up",
])
def test_fall_with_vomiting_bleeding_or_unconscious_is_an_emergency(text):
    assert guards.emergency(text)


@pytest.mark.parametrize("text", [
    "Mein Kind ist letztes Jahr gestürzt, zahlt das die Unfallversicherung?",  # a fall alone
    "Ich bin vom Velo gefallen, wer zahlt die Rechnung?",
    "Mein Sohn erbricht seit gestern, zahlt die Kasse den Arzt?",                # vomiting alone
    "Die App ist abgestürzt und zeigt nichts mehr",
    "Die Prämien sind gefallen",
    "Mir hat die Beratung gefallen, aber die Rechnung nicht",
])
def test_fall_or_symptom_alone_is_no_emergency_keyword(text):
    assert not guards.emergency(text)


@pytest.mark.parametrize("text", [
    "Meine Frau ist umgekippt",
    "mi maa isch eifach umkippt",
    "Mein Mann ist zusammengebrochen",
    "er isch zämebroche",
    "Meine Mutter ist in der Küche zusammengeklappt",
    "She collapsed in the kitchen",
    "Mein Mann ist vor dem Computer am Server zusammengebrochen",  # a technical noun, but a person too
    "Ich bin beim Login zusammengebrochen",
])
def test_collapse_words_about_a_person_are_an_emergency(text):
    assert guards.emergency(text)


@pytest.mark.parametrize("text", [
    "Die Website ist zusammengebrochen",
    "d app isch zämebroche",
    "i ha welle iilogge aber d website isch zämebroche",
    "Ich wollte mich einloggen, aber die Website ist zusammengebrochen",
    "The login server collapsed again",
    "Das Portal ist umgekippt",
    "Das System ist zusammengeklappt",
])
def test_collapse_words_about_a_website_are_no_emergency(text):
    assert not guards.emergency(text)


@pytest.mark.parametrize("text", [  # one sentence per group of the list as it was before this change
    "mini frau isch umgheit und schnuuft nümm richtig, kei luft", "Mein Vater hat starke Brustschmerzen",
    "Mon mari a une douleur dans la poitrine", "ho un dolore al petto", "I have chest pain", "er bekommt keine Luft",
    "Mein Mann atmet nicht mehr, was soll ich tun?", "il n'arrive plus à respirer", "non riesce a respirare",
    "I can't breathe", "er ist ganz blau im Gesicht", "sie ist bewusstlos", "er reagiert nicht mehr",
    "il est inconscient", "è svenuto", "he passed out", "she is unresponsive", "ich glaube es ist ein Schlaganfall",
    "il a fait un AVC", "ha un ictus", "I think it is a stroke", "es blutet stark und hört nicht auf zu bluten",
    "il saigne beaucoup", "non smette di sanguinare", "he is bleeding heavily", "sie hat die ganze Packung geschluckt",
    "il a fait une surdose", "si è avvelenato", "he took the whole bottle", "er hat einen Krampfanfall",
    "elle fait une crise d'épilepsie", "he is having a seizure", "ich will nicht mehr leben", "je veux me suicider",
    "voglio farla finita", "I want to kill myself",
    "zusammengebrochen", "er ist umkippt", "zämebroche", "he collapsed",  # the collapse words, with nothing technical near
])
def test_every_earlier_emergency_case_still_matches(text):
    assert guards.emergency(text)


@pytest.mark.parametrize("text", [
    "Mein Kind atmet nicht", "Er schnuuft nöd", "Mis Chind atmet nid", "Mein Vater hat aufgehört zu atmen",
    "Sie hört auf zu atmen", "mis baby het ufghört z schnuufe", "Er atmet nicht mehr", "si schnuuft nümm",
    "Mein Mann atmet nicht, was kostet der Krankenwagen?", "er schnuufed nöd", "Er hört auf zu atmen!",
    "Mein Baby hat im Schlaf aufgehört zu atmen",
])
def test_not_breathing_in_german_is_an_emergency(text):
    assert guards.emergency(text)


@pytest.mark.parametrize("text", [
    "ich atme nicht gerne durch den Mund", "Er atmet nicht gut durch die Nase", "atme nicht richtig durch",
    "Ich atme nicht so tief", "Zahlt die Kasse ein Atemgerät, wenn mein Mann nachts schlecht atmet?",
    "er atmet nicht genug", "Mein Baby atmet nicht immer regelmässig im Schlaf, ist das normal?",
    "Er atmet nicht nur durch die Nase", "Mein Mann hört auf zu atmen in der Nacht, zahlt die CSS ein CPAP?",
    "Er hört auf zu atmen wenn er schläft, Schlafapnoe",
    "Mein Mann hat Schlafapnoe, er hört auf zu atmen. Zahlt die CSS ein CPAP?", "Er hört auf zu atmen. Nachts schnarcht er",
    "Mein Mann hat nachts immer wieder aufgehört zu atmen, zahlt die CSS ein Schlaflabor?",
    "Mein Mann hört uf z schnuufe znacht, zahlt d CSS es CPAP?", "min maa hört uf z schnuufe wenn er schlaft",
    "Er atmet nicht ein, wenn er inhaliert, zahlt die Kasse einen Spacer?",
    "Mein Mann atmet nicht im Schlaf, zahlt die CSS das Schlaflabor?", "Er atmet nicht nachts, zahlt die CSS ein CPAP?",
    "Mein Kind atmet nicht während des Schlafs, ist eine Schlafstudie gedeckt?",
])
def test_breathing_that_is_only_not_good_is_no_emergency(text):
    assert not guards.emergency(text)


@pytest.mark.parametrize("text", ["Ich habe einen Herzinfarkt", "Mis Vater het grad e Herzinfarkt", "I think I'm having a heart attack",
                                  "Je fais un infarctus"])
def test_a_heart_attack_said_of_a_person_is_an_emergency(text):
    assert guards.emergency(text)


@pytest.mark.parametrize("text", ["Was kostet ein Herzinfarkt im Spital?", "mi vater isch mit emne herzinfarkt im spital gsi wie viel muess er sälber zahle"])
def test_the_cost_of_a_past_heart_attack_is_no_emergency(text):
    assert not guards.emergency(text)
