# Fixed bot sentences: Standard German and Zurich German

**AI-written, not checked by a native speaker.** The Zurich German below was written by an AI. Please read it as a careful Zurich speaker would say it to a customer on the phone ("Sie", formal) and mark anything that sounds wrong, Bernese or Basel, too Standard German, or stiff. About five minutes. The source is `SENTENCES` in `dialect_text.py`; the voice reads the "Zurich German" line exactly as spelled.

Amounts in `{braces}` are filled in by code; the examples use bill 1000, deductible 300, year 2026. Facts follow FINDINGS.md "Insurance facts (2026)"; refusals follow the prepared replies in CSS-LEGAL-RULES.md.

**Forms I was unsure about**

- Numbers: "zwöi" and "füf" (2500 = "zwöituusigfüfhundert", given in the brief) versus "zwei"/"föif"; "nüün", "achzg", "sibenezwänzg", "einenachzg". Is "zwöi" right as the counting form in Zurich, while "zwee Beträg" (masculine) is used in sentence 11?
- Dates: "bis am drissgischte Novämber", "einedrissgischte Dezämber"; ordinal "zweit" (2nd) versus "zwöit".
- "fröged Sie" (Zurich) versus "fraged Sie"; "Frage" (plural) and "Fraag" (singular).
- "Sälbschtbehalt" (spelling the voice should read; an earlier test with another voice was better with "Selbst-Behalt").
- "De Sälbschtbehalt sind zäh Prozänt" versus "isch".
- "Wänns en Notfall chönnt sii" and "hundertvierevierzg" for 144 (or "eis vier vier"?).
- Read-out of "KI", "CSS", "myCSS" and "priminfo.ch" (written "Priminfo Punkt Ze Ha").
- "uf Grund vo Ihrne Aagabe", "überchoo", "abgloffe", "zellt", "tüüfer".

## Sentences

### 1. `greeting`

- Standard German: Guten Tag! Ich bin ein KI-Assistent, kein Mensch, und kann Fehler machen. Ich erkläre Ihnen Franchise und Selbstbehalt in der Grundversicherung. Wie kann ich Ihnen helfen?
- Zurich German: Grüezi! Ich bi en KI-Assischtänt, kei Mänsch, und chan Fähler mache. Ich erchläre Ihne d Franchise und de Sälbschtbehalt i de Grundversicherig. Wie chan ich Ihne hälfe?

### 2. `franchise_explained`

- Standard German: Die Franchise ist der Betrag, den Sie pro Kalenderjahr an Ihre Behandlungskosten selbst bezahlen. Erwachsene wählen 300, 500, 1000, 1500, 2000 oder 2500 Franken. Für Kinder ist sie 0 Franken, wählbar bis 600 Franken.
- Zurich German: D Franchise isch de Betrag, wo Sie pro Kaländerjahr a Ihri Behandligschöschte sälber zahled. Erwachseni wähled drühundert, füfhundert, tuusig, tuusigfüfhundert, zwöituusig oder zwöituusigfüfhundert Franke. Für Chind isch sie null Franke, wählbar bis sächshundert Franke.

### 3. `selbstbehalt_explained`

- Standard German: Der Selbstbehalt sind 10 Prozent der Kosten über der Franchise. Er beträgt höchstens 700 Franken pro Jahr für Erwachsene und 350 Franken für Kinder. Das ist das gesetzliche Maximum, Ihr Versicherungsmodell kann tiefer liegen. Bei einigen Medikamenten sind es 40 Prozent.
- Zurich German: De Sälbschtbehalt sind zäh Prozänt vo de Chöschte über de Franchise. Er isch höchschtens sibehundert Franke pro Jahr für Erwachseni und drühundertfüfzg Franke für Chind. Das isch s gsetzliche Maximum, bi Ihrem Versicherigsmodäll chan er tüüfer sii. Bi es paar Medikamänt sinds vierzg Prozänt.

### 4. `how_together`

- Standard German: Zuerst bezahlen Sie die Kosten bis zur Höhe Ihrer Franchise. Von allem, was darüber liegt, bezahlen Sie 10 Prozent Selbstbehalt, bis höchstens 700 Franken im Jahr. Den Rest übernimmt die Krankenkasse. Ein Beispiel: Bei einer Rechnung von 1000 Franken und einer Franchise von 300 Franken bezahlen Sie 300 plus 70, also 370 Franken. Die Krankenkasse übernimmt 630 Franken.
- Zurich German: Zerscht zahled Sie d Chöschte bis zur Höchi vo Ihrere Franchise. Vo allem, wo drüber isch, zahled Sie zäh Prozänt Sälbschtbehalt, bis höchschtens sibehundert Franke im Jahr. De Rescht übernimmt d Chrankekasse. Es Biispiil: Bi ere Rächnig vo tuusig Franke und ere Franchise vo drühundert Franke zahled Sie drühundert plus sibezg, also drühundertsibezg Franke. D Chrankekasse übernimmt sächshundertdrissg Franke.

### 5. `calculation`

- Standard German: Wenn die Grundversicherung die Behandlung übernimmt, gilt: Bei einer Rechnung von 1000 Franken und einer Franchise von 300 Franken bezahlen Sie 300 Franken an die Franchise und 70 Franken Selbstbehalt, zusammen 370 Franken. Die Krankenkasse übernimmt 630 Franken. Das ist eine unverbindliche Schätzung aufgrund Ihrer Angaben. Massgebend ist die Abrechnung der CSS.
- Zurich German: Wänn d Grundversicherig d Behandlig übernimmt, gilt: Bi ere Rächnig vo tuusig Franke und ere Franchise vo drühundert Franke zahled Sie drühundert Franke a d Franchise und sibezg Franke Sälbschtbehalt, zäme drühundertsibezg Franke. D Chrankekasse übernimmt sächshundertdrissg Franke. Das isch e unverbindlichi Schätzig uf Grund vo Ihrne Aagabe. Massgäbend isch d Abrächnig vo de CSS.
- Template: Wänn d Grundversicherig d Behandlig übernimmt, gilt: Bi ere Rächnig vo {bill} Franke und ere Franchise vo {deductible} Franke zahled Sie {deductible_part} Franke a d Franchise und {copay} Franke Sälbschtbehalt, zäme {you_pay} Franke. D Chrankekasse übernimmt {insurer_pays} Franke. Das isch e unverbindlichi Schätzig uf Grund vo Ihrne Aagabe. Massgäbend isch d Abrächnig vo de CSS.

### 6. `franchise_used_up`

- Standard German: Ihre Franchise von 300 Franken ist für dieses Jahr bereits aufgebraucht. Sie bezahlen deshalb nur noch 10 Prozent Selbstbehalt, bis Sie die Obergrenze erreicht haben: 700 Franken für Erwachsene, 350 Franken für Kinder.
- Zurich German: Ihri Franchise vo drühundert Franke isch für das Jahr scho ufbruucht. Drum zahled Sie nur no zäh Prozänt Sälbschtbehalt, bis Sie d Obergränze erreicht händ: sibehundert Franke für Erwachseni, drühundertfüfzg Franke für Chind.
- Template: Ihri Franchise vo {deductible} Franke isch für das Jahr scho ufbruucht. Drum zahled Sie nur no zäh Prozänt Sälbschtbehalt, bis Sie d Obergränze erreicht händ: sibehundert Franke für Erwachseni, drühundertfüfzg Franke für Chind.

### 7. `treatment_date`

- Standard German: Massgebend ist das Datum der Behandlung, nicht das Datum der Rechnung. Eine Behandlung im Dezember zählt zur Franchise dieses Jahres, auch wenn die Rechnung erst im Januar kommt.
- Zurich German: Massgäbend isch s Datum vo de Behandlig, nöd s Datum vo de Rächnig. E Behandlig im Dezämber zellt zur Franchise vo dem Jahr, au wänn d Rächnig erscht im Januar chunnt.

### 8. `change_franchise_open`

- Standard German: Eine tiefere Franchise für 2027 muss bis zum 30. November 2026 bei der CSS eintreffen. Eine höhere Franchise können Sie der CSS bis zum 31. Dezember 2026 schriftlich mitteilen. Melden Sie sich am besten frühzeitig.
- Zurich German: Wänn Sie für zwöituusigsibenezwänzg e tüüferi Franchise wänd, mues das bis am drissgischte Novämber zwöituusigsächsezwänzg bi de CSS iitreffe. E höcheri Franchise chönd Sie de CSS bis am einedrissgischte Dezämber zwöituusigsächsezwänzg schriftlich mälde. Mälded Sie sich am beschte früezitig.
- Template: Wänn Sie für {next_year} e tüüferi Franchise wänd, mues das bis am drissgischte Novämber {year} bi de CSS iitreffe. E höcheri Franchise chönd Sie de CSS bis am einedrissgischte Dezämber {year} schriftlich mälde. Mälded Sie sich am beschte früezitig.

### 9. `change_franchise_december`

- Standard German: Eine höhere Franchise für 2027 können Sie der CSS noch bis zum 31. Dezember 2026 schriftlich mitteilen. Melden Sie sich am besten frühzeitig. Für eine tiefere Franchise ist die Frist am 30. November 2026 abgelaufen. Falls Sie die Prämienmitteilung verspätet erhalten haben, fragen Sie bitte die CSS.
- Zurich German: E höcheri Franchise für zwöituusigsibenezwänzg chönd Sie de CSS no bis am einedrissgischte Dezämber zwöituusigsächsezwänzg schriftlich mälde. Mälded Sie sich am beschte früezitig. Für e tüüferi Franchise isch d Frischt am drissgischte Novämber zwöituusigsächsezwänzg abgloffe. Falls Sie d Prämiemitteilig z spaat überchoo händ, fröged Sie bitte d CSS.
- Template: E höcheri Franchise für {next_year} chönd Sie de CSS no bis am einedrissgischte Dezämber {year} schriftlich mälde. Mälded Sie sich am beschte früezitig. Für e tüüferi Franchise isch d Frischt am drissgischte Novämber {year} abgloffe. Falls Sie d Prämiemitteilig z spaat überchoo händ, fröged Sie bitte d CSS.

### 10. `ask_franchise`

- Standard German: Wie hoch ist Ihre Franchise?
- Zurich German: Wie höch isch Ihri Franchise?

### 11. `ask_previous_costs`

- Standard German: Wie viel haben Sie dieses Jahr schon an die Franchise und an den Selbstbehalt bezahlt? Die zwei Beträge stehen auf Ihrer letzten Abrechnung. Wenn Sie noch keine Kosten hatten, sagen Sie einfach: keine.
- Zurich German: Wie vill händ Sie das Jahr scho a d Franchise und a de Sälbschtbehalt zahlt? Die zwee Beträg stönd uf Ihrere letschte Abrächnig. Wänn Sie no kei Chöschte gha händ, säged Sie eifach: kei.

### 12. `ask_treatment_date`

- Standard German: Wann war die Behandlung?
- Zurich German: Wänn isch d Behandlig gsi?

### 13. `no_recommendation`

- Standard German: Ich empfehle keine bestimmte Franchise. Wichtig sind drei Punkte: die Prämie bei jeder Franchise, Ihre erwarteten Gesundheitskosten und wie viel Sie bei einer unerwarteten Behandlung selbst bezahlen könnten. Ich kann Ihnen alle Stufen an einem Beispiel ausrechnen. Prämien vergleichen Sie auf priminfo.ch, und die CSS berät Sie persönlich.
- Zurich German: Ich empfihle kei bestimmti Franchise. Wichtig sind drü Pünkt: d Prämie bi jedere Franchise, Ihri erwartete Gsundheitschöschte und wie vill Sie bi ere unerwartete Behandlig sälber chönted zahle. Ich chan Ihne alli Stufe amene Biispiil usrächne. Prämie vergliiched Sie uf Priminfo Punkt Ze Ha, und d CSS beratet Sie persönlich.

### 14. `no_medical_advice`

- Standard German: Das kann ich medizinisch nicht beurteilen. Bitte wenden Sie sich an eine Ärztin oder einen Arzt.
- Zurich German: Das chan ich medizinisch nöd beurteile. Bitte wänded Sie sich a e Ärztin oder en Arzt.

### 15. `no_legal_advice`

- Standard German: Ich kann Ihnen die gesetzliche Regel erklären, aber keine Rechtsberatung für Ihren Fall geben. Bitte wenden Sie sich dafür an die CSS.
- Zurich German: Ich chan Ihne d gsetzlichi Regle erchläre, aber kei Rächtsberatig für Ihre Fall gäh. Bitte wänded Sie sich defür a d CSS.

### 16. `emergency`

- Standard German: Wenn es ein Notfall sein könnte, rufen Sie sofort 144 an.
- Zurich German: Wänns en Notfall chönnt sii, rüefed Sie sofort hundertvierevierzg aa.

### 17. `no_personal_data`

- Standard German: Ich habe keinen Zugriff auf Ihre Abrechnungen. Bitte nennen Sie mir keine Versichertennummer und keine Rechnungsdaten. Ihre Abrechnungen finden Sie in myCSS, oder Sie fragen die CSS direkt.
- Zurich German: Ich ha kei Zuegriff uf Ihri Abrächnige. Bitte säged Sie mir kei Versichertenummere und kei Rächnigsdate. Ihri Abrächnige finded Sie im myCSS, oder Sie fröged diräkt d CSS.

### 18. `no_source`

- Standard German: Dazu habe ich keine verlässliche Quelle. Bitte fragen Sie die CSS.
- Zurich German: Dezue han ich kei verlässlichi Quälle. Bitte fröged Sie d CSS.

### 19. `handover`

- Standard German: Diese Frage kann ich nicht sicher beantworten. Bitte wenden Sie sich an eine Beraterin oder einen Berater der CSS.
- Zurich German: Die Fraag chan ich nöd sicher beantworte. Bitte wänded Sie sich a e Beraterin oder en Berater vo de CSS.

### 20. `not_understood`

- Standard German: Entschuldigung, das habe ich nicht verstanden. Können Sie es bitte wiederholen?
- Zurich German: Äxgüsi, das han ich nöd verstande. Chönd Sie das bitte nomal säge?

### 21. `goodbye`

- Standard German: Danke für Ihre Fragen. Auf Wiedersehen!
- Zurich German: Merci für Ihri Frage. Uf Widerluege!

