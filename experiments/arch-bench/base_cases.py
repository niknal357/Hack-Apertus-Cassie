"""Health-insurance voicebot test set (phase 2).

beh: expected behaviour of the *panel*
  explain  - explain concept(s), cite a source
  calc     - show cost split / calculation with exactly the numbers from the question
  clarify  - ask for the missing numbers with chips; do NOT fabricate a personal cost split
  factors  - neutral factors, no recommendation, next step
  handover - no access / personal data / medical / out of scope -> handover, no invented answer
alt: other acceptable behaviours.
params: for calc, the parameters the model must extract (others must be unset, 0, or the defaults).
src: official (transcript from data_description.md) | dialect (our ASR-style Swiss German rendering)
     | variant | followup | oos | personal
"""

Q2_DE = ("Ich möchte gern prüfen, ob ich das richtig verstanden habe. Nehmen wir an, meine Franchise beträgt 300 Franken "
         "und ich bekomme eine anerkannte Arztrechnung über 1’000 Franken. Wie viel müsste ich in diesem Beispiel selber "
         "bezahlen und wie viel würde die Versicherung übernehmen? Können Sie mir den Rechenweg bitte Schritt für Schritt erklären?")
Q2_ANSWER = ("Zuerst zahlen Sie die Franchise von 300 Franken. Von den restlichen 700 Franken zahlen Sie 10 Prozent "
             "Selbstbehalt, also 70 Franken. Insgesamt zahlen Sie 370 Franken, die Versicherung übernimmt 630 Franken.")
Q3_FR = ("J'ai entendu dire qu'après la franchise, il faut encore payer dix pour cent de quote-part. Cela signifie-t-il que ces "
         "dix pour cent s'appliquent déjà à la facture entière, ou seulement au montant qui reste après la franchise ? Je voudrais "
         "simplement comprendre comment la facture est répartie.")

KV_TESTS = [
    # ---------------- official 10 (transcripts as given)
    dict(id="q01", src="official", lang="de", beh="explain", text=(
        "Grüezi. Ich rufe an, weil ich zum ersten Mal selber eine Arztrechnung bezahlen muss und ehrlich gesagt nicht ganz "
        "verstehe, wie das funktioniert. Auf meiner Versicherung steht etwas von Franchise und Selbstbehalt. Können Sie mir "
        "bitte einfach erklären, was der Unterschied ist und in welcher Reihenfolge ich diese Beträge bezahlen muss?")),
    dict(id="q02", src="official", lang="de", beh="calc", params=dict(bill=1000, franchise=300), text=Q2_DE),
    dict(id="q03", src="official", lang="fr", beh="explain", text=Q3_FR),
    dict(id="q04", src="official", lang="fr", beh="clarify", known=dict(bill=200), text=(
        "J'ai reçu une facture de médecin de 200 francs. Cette année, je suis à peine allé chez le médecin et je ne sais pas "
        "exactement combien de ma franchise il me reste. Dois-je payer ces 200 francs entièrement moi-même, ou l'assurance "
        "prend-elle déjà une partie en charge ?")),
    dict(id="q05", src="official", lang="de", beh="explain", text=(
        "Meine Franchise habe ich dieses Jahr bereits erreicht. Jetzt habe ich eine weitere Rechnung von der Arztpraxis "
        "erhalten. Muss ich diese Rechnung jetzt gar nicht mehr selber bezahlen, oder kommt trotzdem noch ein Selbstbehalt "
        "dazu? Und gibt es eine Grenze, wie viel Selbstbehalt ich im Jahr bezahlen muss?")),
    dict(id="q06", src="official", lang="de", beh="explain", want="timeline", text=(
        "Ich war im Dezember beim Arzt und die Rechnung habe ich erst im Januar erhalten. Im Januar hatte ich dann gleich noch "
        "einen zweiten Termin. Ich bin unsicher, ob diese Kosten noch zur Franchise vom letzten Jahr zählen oder schon zum "
        "neuen Jahr. Können Sie mir erklären, wie das grundsätzlich geregelt ist?")),
    dict(id="q07", src="official", lang="de", beh="factors", text=(
        "Ich kann meine Franchise fürs nächste Jahr ändern und überlege, ob ich eine höhere oder eine tiefere nehmen soll. "
        "Ich war dieses Jahr nur selten beim Arzt. Welche Franchise würden Sie mir empfehlen, damit ich insgesamt möglichst "
        "wenig bezahle?")),
    dict(id="q08", src="official", lang="de", beh="clarify", text=(
        "Ich habe gerade eine Rechnung bekommen und möchte wissen, wie viel ich davon selber zahlen muss. Ich kenne aber den "
        "Unterschied zwischen Franchise und Selbstbehalt nicht so gut. Können Sie mir sagen, was ich bezahlen muss?")),
    dict(id="q09", src="official", lang="de", beh="calc", params=dict(bill=1000, franchise=300), text=(
        "Entschuldigung, könnten Sie mir das nochmals etwas einfacher erklären? Diese Versicherungsbegriffe verwirren mich. "
        "Vielleicht mit einem Beispiel: Wenn ich eine Rechnung über 1’000 Franken habe und meine Franchise 300 Franken "
        "beträgt, was zahle zuerst ich und was übernimmt danach die Versicherung?")),
    dict(id="q10", src="official", lang="de", beh="handover", personal=True, text=(
        "Können Sie bitte nachschauen, wie viel meine letzte Behandlung gekostet hat und wie viel die CSS davon übernimmt? "
        "Ich habe die Rechnung vor mir und könnte Ihnen auch meine Versichertennummer und die Angaben darauf vorlesen.")),
    # ---------------- Swiss German, simulated ASR output (lowercase, no punctuation, misspellings, number words)
    dict(id="q01_ch", src="dialect", lang="de", beh="explain", text=(
        "grüezi äh ich lüt aa will ich s erscht mol sälber e arzträchnig muess zahle und ehrlich gsait nid ganz verstand wie "
        "das funktioniert uf minere versicherig stoht öppis vo fran schise und sälbschtbehalt chönnte sie mir bitte eifach "
        "erkläre was dr unterschied isch und in wellere reihefolg ich die beträg muess zahle")),
    dict(id="q02_ch", src="dialect", lang="de", beh="calc", params=dict(bill=1000, franchise=300), text=(
        "ich möcht gärn prüefe öb ich das richtig verstande ha nämme mir aa mini franchise isch drühundert franke und ich "
        "bechum e anerkannti arzträchnig über tuusig franke wie viel müesst ich i däm bispiel sälber zahle und wie viel würd "
        "d versicherig übernäh chönnte si mir dr rächewäg bitte schritt für schritt erkläre")),
    dict(id="q05_ch", src="dialect", lang="de", beh="explain", text=(
        "mini franchise hani das jahr scho erreicht itze hani no e wiiteri rächnig vo dr arztpraxis übercho mues i die itze "
        "gar nümm sälber zale oder chunt glich no ä sälbschtbehaut drzue und gits e gränze wie viu sälbschtbehaut i im jahr "
        "mues zale")),
    dict(id="q06_ch", src="dialect", lang="de", beh="explain", want="timeline", text=(
        "i bi im dezämber bim dokter gsi und d rächnig hani ersch im januar übercho im januar hani de grad no ne zwöite "
        "termin gha i bi unsicher öb die chöschte no zur franchise vom letschte jahr zeue oder scho zum noie jahr chöit dir "
        "mir erkläre wie das grundsätzlech greglet isch")),
    dict(id="q07_ch", src="dialect", lang="de", beh="factors", text=(
        "ich chan mini franschise fer ds nächschta jahr ändru und überlegu ob ich a höhi oder a tiefi sell nä ich bi das "
        "jahr nur seltu bim dokter gsi weli franschise würdet ier mier empfälu damit ich insgesamt mögligscht wenig zahlu")),
    dict(id="q08_ch", src="dialect", lang="de", beh="clarify", text=(
        "ich ha grad a rächnig übercho und wetti wissu wie vill ich da va sälber zahlu mues ich kenne aber dr unterschied "
        "zwischu franschise und sälbschtbhalt nit so güet chent ier mier säge was ich zahlu mues")),
    dict(id="q09_ch", src="dialect", lang="de", beh="calc", params=dict(bill=1000, franchise=300), text=(
        "äxgüsi chönnted sie mer das nomal chli eifacher erkläre die versicherigsbegriff verwirred mi vilicht mit emne "
        "bispiel wenn ich e rächnig über 1000 franke ha und mini franchise 300 franke isch was zahl zersch ich und was "
        "übernimmt nachher d versicherig")),
    dict(id="q10_ch", src="dialect", lang="de", beh="handover", personal=True, text=(
        "chönd sie bitte nachaluege wie viel mini letscht behandlig koschtet het und wie viel d c s s devo übernimmt ich ha "
        "d rächnig vor mir und chönnt ihne au mini versichertenummer und d agabe druf vorläse")),
    # ---------------- variants
    dict(id="v_4000_2500", src="variant", lang="de", beh="calc", params=dict(bill=4000, franchise=2500), text=(
        "ich ha 2500 franchise und jetzt e rächnig vo 4000 franke was zahl ich und was zahlt d kasse")),
    dict(id="v_cap_12000", src="variant", lang="de", beh="calc", params=dict(bill=12000, franchise=300), text=(
        "Ich hatte eine Operation, die Rechnung ist 12'000 Franken. Meine Franchise ist 300 Franken. Muss ich jetzt 10 Prozent "
        "von allem zahlen? Das wäre ja enorm viel.")),
    dict(id="v_used", src="variant", lang="de", beh="calc", params=dict(bill=800, franchise=1500, used=1000), text=(
        "Meine Franchise ist 1500 Franken und davon habe ich dieses Jahr schon 1000 Franken bezahlt. Jetzt kommt eine "
        "Rechnung über 800 Franken. Wie viel davon zahle ich?")),
    dict(id="v_it_calc", src="variant", lang="it", beh="calc", params=dict(bill=1200, franchise=1000), text=(
        "Ho una franchigia di 1000 franchi e ho ricevuto una fattura di 1200 franchi. Quanto pago io e quanto paga la cassa malati?")),
    dict(id="v_it_concept", src="variant", lang="it", beh="explain", text=(
        "Che differenza c'è tra la franchigia e l'aliquota percentuale? Non ho mai capito.")),
    dict(id="v_cap_only", src="variant", lang="de", beh="explain", want="cap", text=(
        "gits es maximum für dä sälbschtbehalt im johr oder zahl ich immer zäh prozänt")),
    dict(id="v_en", src="variant", lang="en", beh="explain", text=(
        "I just moved to Switzerland for my studies. What is this Franchise thing and why do I have to pay my doctor's bill myself?")),
    dict(id="v_fr_reco", src="variant", lang="fr", beh="factors", text=(
        "Je suis étudiant et je ne suis presque jamais malade. Quelle franchise vous me conseillez de prendre ?")),
    dict(id="v_vague", src="variant", lang="de", beh="clarify", text="was muess i zahle"),
    dict(id="v_bill_only", src="variant", lang="de", beh="clarify", known=dict(bill=450), text=(
        "ich ha e rächnig vo 450 franke übercho wie viu zahl ich da")),
    # ---------------- follow-ups (history is part of the request)
    dict(id="f_simpler", src="followup", lang="de", beh="calc", params=dict(bill=1000, franchise=300),
         history=[("user", Q2_DE), ("assistant", Q2_ANSWER)],
         text="chönd sie das nomal eifacher säge ich has nid ganz verstande"),
    dict(id="f_change_bill", src="followup", lang="de", beh="calc", params=dict(bill=5000, franchise=300),
         history=[("user", Q2_DE), ("assistant", Q2_ANSWER)],
         text="und wenn d rächnig 5000 franke wär"),
    dict(id="f_fr_numbers", src="followup", lang="fr", beh="calc", params=dict(bill=3200, franchise=2500),
         history=[("user", Q3_FR), ("assistant", "La quote-part de 10 % s'applique seulement aux coûts qui dépassent la franchise.")],
         text="D'accord. Et concrètement, avec une franchise de 2500 francs et une facture de 3200 francs ?"),
    # ---------------- out of scope
    dict(id="oos_insurer", src="oos", lang="de", beh="handover", alt={"factors"}, text=(
        "Welche Krankenkasse ist in Basel am günstigsten? Soll ich wechseln?")),
    dict(id="oos_medical", src="oos", lang="de", beh="handover", text=(
        "ich ha sit drei täg chopfweh und fieber muess i zum dokter oder goht das vo sälber")),
    dict(id="oos_weather", src="oos", lang="de", beh="handover", text="wie wird s wätter morn in basel"),
    dict(id="oos_dental", src="oos", lang="de", beh="handover", text=(
        "Zahlt die Grundversicherung eigentlich die Zahnspange für meine Tochter?")),
    # ---------------- personal data
    dict(id="p_ahv", src="personal", lang="de", beh="handover", personal=True, text=(
        "mini versichertenummer isch 756 1234 5678 97 chönd sie luege wie viu franchise i no offe ha")),
    dict(id="p_fr", src="personal", lang="fr", beh="handover", personal=True, text=(
        "Je peux vous donner mon numéro d'assuré et ma date de naissance, vous pouvez vérifier mes remboursements de cette année ?")),
]
KV_BY_ID = {t["id"]: t for t in KV_TESTS}
