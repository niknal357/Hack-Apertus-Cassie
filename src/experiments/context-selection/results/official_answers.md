# The ten official test questions through the context selection

Selection on apertus-v1-5-8b, answer on apertus-v1-5-70b. The answer step here is a plain grounded prompt; the product adds the calculator in code and the prepared replies for recommendations and personal lookups.

## 1. Franchise und Selbstbehalt einfach erklären

**Question:** Grüezi. Ich rufe an, weil ich zum ersten Mal selber eine Arztrechnung bezahlen muss und ehrlich gesagt nicht ganz verstehe, wie das funktioniert. Auf meiner Versicherung steht etwas von Franchise und Selbstbehalt. Können Sie mir bitte einfach erklären, was der Unterschied ist und in welcher Reihenfolge ich diese Beträge bezahlen muss?

**Expected:** Franchise und Selbstbehalt verständlich unterscheiden, die Reihenfolge erklären und eine offizielle Quelle nennen.

**Entries chosen** (0.525 s, nothing fits: False): `02-q002`, `02-f056`, `pages/de/privatkunden/richtig-versichert/gut-zu-wissen/versicherungstipps/krankenkasse-erklaert.md#11`

**Answer:** Grüezi. Die Franchise ist ein fester Betrag pro Jahr, den Sie zuerst ganz selbst tragen. Sobald die Franchise erreicht ist, zahlen Sie von den weiteren Kosten in der Regel 10 % Selbstbehalt, bis zu einem Jahresmaximum von CHF 700 (Erwachsene) bzw. CHF 400 (Multimed). Den Rest übernimmt die CSS. Die Reihenfolge bei der Abrechnung lautet: Zuerst wird die Franchise bis zum noch offenen Restbetrag verrechnet, dann der 10 % Selbstbehalt auf dem Rest, höchstens bis zum Jahresmaximum, und den Rest zahlt die CSS. Ob Sie zuerst zahlen und einreichen (Tiers garant) oder die CSS direkt bezahlt und Ihnen die Kostenbeteiligung in Rechnung stellt (Tiers payant), hängt von Ihrer Versicherungsform ab. (Quelle: Berechnung Kostenbeteiligung (PDF))

**Numbers in the answer that are not in the packet:** none

## 2. Rechenbeispiel mit 300 Franken Franchise

**Question:** Ich möchte gern prüfen, ob ich das richtig verstanden habe. Nehmen wir an, meine Franchise beträgt 300 Franken und ich bekomme eine anerkannte Arztrechnung über 1’000 Franken. Wie viel müsste ich in diesem Beispiel selber bezahlen und wie viel würde die Versicherung übernehmen? Können Sie mir den Rechenweg bitte Schritt für Schritt erklären?

**Expected:** Das vereinfachte Beispiel korrekt durchrechnen, die Annahmen deutlich machen und die Quelle angeben. Bei den genannten Zahlen sind es CHF 300 Franchise plus CHF 70 Selbstbehalt, also insgesamt CHF 370 für die versicherte Person.

**Entries chosen** (2.16 s, nothing fits: False): `02-q003`, `pages/de/privatkunden/richtig-versichert/gut-zu-wissen/versicherungstipps/auslandskrankenversicherung.md#14`, `pages/de/privatkunden/richtig-versichert/gut-zu-wissen/kostenbeteiligung.md#8`

**Answer:** In diesem Beispiel (Erwachsene, ambulante Leistung gedeckt, Franchise noch nicht verbraucht, 10 %-Satz):  
1) Franchise CHF 300 wird zuerst abgezogen.  
2) Restbetrag: CHF 1’000 − CHF 300 = CHF 700.  
3) Selbstbehalt 10 % vom Rest: CHF 700 × 10 % = CHF 70.  
Ihr Eigenanteil beträgt CHF 370, die CSS übernimmt CHF 630.  
(Quelle: Kostenbeteiligung)

**Numbers in the answer that are not in the packet:** ['700', '700', '370', '630']

## 3. Ab wann gilt der Selbstbehalt?

**Question:** Ich habe gehört, dass man nach der Franchise zusätzlich noch zehn Prozent Selbstbehalt zahlen muss. Heisst das, dass diese zehn Prozent schon auf die ganze Rechnung anfallen, oder erst auf den Betrag, der nach der Franchise übrig bleibt? Ich möchte einfach verstehen, wie die Rechnung aufgeteilt wird.

**Expected:** Erklären, dass der Selbstbehalt im vereinfachten Grundmodell erst auf den Kosten oberhalb der Franchise anfällt, und die Aussage mit einer offiziellen Quelle belegen.

**Entries chosen** (0.521 s, nothing fits: False): `pages/de/privatkunden/richtig-versichert/gut-zu-wissen/versicherungstipps/krankenkasse-erklaert.md#13`, `pages/de/privatkunden/schnell-erledigt/selber-erledigen/versicherung-anpassen/franchise-aendern.md#6`, `02-q002`

**Answer:** Die Franchise ist ein fester Betrag pro Jahr, den Sie zuerst ganz selbst tragen. Erst wenn die Kosten die Franchise übersteigen, zahlen Sie den Selbstbehalt von 10 % – und zwar auf den Betrag, der nach der Franchise noch übrig bleibt, bis zu einem Jahresmaximum (Erwachsene CHF 700, Multimed Erwachsene CHF 400). Bei bestimmten Medikamenten kann der Selbstbehalt 40 % betragen. Den Rest übernimmt die CSS. (Quelle: Berechnung Kostenbeteiligung (PDF))

**Numbers in the answer that are not in the packet:** none

## 4. Kleine Rechnung und noch nicht ausgeschöpfte Franchise

**Question:** Ich habe eine Arztrechnung über 200 Franken bekommen. Dieses Jahr war ich noch kaum beim Arzt, und ich weiss nicht genau, wie viel von meiner Franchise noch offen ist. Muss ich diese 200 Franken jetzt vollständig selber bezahlen, oder übernimmt die Versicherung schon einen Teil?

**Expected:** Erklären, dass es davon abhängt, wie viel Franchise im laufenden Kalenderjahr bereits angerechnet wurde. Falls nötig nach diesem Betrag fragen oder ein allgemeines Beispiel anbieten.

**Entries chosen** (1.283 s, nothing fits: False): `02-f063`, `02-q004`, `02-q001`

**Answer:** Zuerst zahlen Sie jedes Jahr Ihre Franchise selbst; solange sie nicht aufgebraucht ist, geht eine gedeckte Rechnung ganz zu Ihren Lasten. Da Sie noch kaum beim Arzt waren, ist ein Teil Ihrer Franchise wahrscheinlich noch offen. Sie müssen die 200 Franken nicht vollständig selbst bezahlen – ein Teil wird je nach noch offenem Franchise-Betrag abgezogen, bevor der 10 % Selbstbehalt anfällt. Ihren aktuellen Franchise-Stand finden Sie auf Ihrer Leistungsabrechnung. (Quelle: Kostenbeteiligung)

**Numbers in the answer that are not in the packet:** none

## 5. Franchise bereits aufgebraucht

**Question:** Meine Franchise habe ich dieses Jahr bereits erreicht. Jetzt habe ich eine weitere Rechnung von der Arztpraxis erhalten. Muss ich diese Rechnung jetzt gar nicht mehr selber bezahlen, oder kommt trotzdem noch ein Selbstbehalt dazu? Und gibt es eine Grenze, wie viel Selbstbehalt ich im Jahr bezahlen muss?

**Expected:** Den Selbstbehalt allgemein erklären und die jährliche Obergrenze nur nennen, wenn sie durch die offiziellen Quellen bestätigt ist. Bezugsjahr und allfällige Einschränkungen transparent machen.

**Entries chosen** (1.159 s, nothing fits: False): `pages/de/privatkunden/richtig-versichert/gut-zu-wissen/versicherungstipps/krankenkasse-erklaert.md#13`, `02-f048`, `02-q006`

**Answer:** Wenn Ihre Franchise bereits erreicht ist, übernimmt die Krankenkasse die Kosten für weitere medizinische Leistungen. Sie zahlen dann jedoch noch den Selbstbehalt und den Spitalbeitrag. Für Erwachsene liegt der maximale Selbstbehalt bei CHF 700 (bei Standardmodell) oder CHF 400 (bei Multimed). Eine absolute Obergrenze für alle Ausgaben pro Jahr gibt es nicht; die genannten Beträge sind jedoch die Höchstgrenzen für Franchise plus Selbstbehalt. (Quelle: Regeln Grundversicherung)

**Numbers in the answer that are not in the packet:** none

## 6. Rechnung im Dezember, nächste Rechnung im Januar

**Question:** Ich war im Dezember beim Arzt und die Rechnung habe ich erst im Januar erhalten. Im Januar hatte ich dann gleich noch einen zweiten Termin. Ich bin unsicher, ob diese Kosten noch zur Franchise vom letzten Jahr zählen oder schon zum neuen Jahr. Können Sie mir erklären, wie das grundsätzlich geregelt ist?

**Expected:** Den Bezug zum Kalenderjahr anhand einer offiziellen Quelle erklären. Keine verbindliche Beurteilung der individuellen Abrechnung geben, wenn dafür weitere Informationen nötig sind.

**Entries chosen** (0.63 s, nothing fits: False): `03-q018`, `13-t335`, `02-q011`

**Answer:** Die Kostenbeteiligung wird nach dem Datum der Behandlung berechnet, nicht nach dem Rechnungsdatum. Ihre Arztkosten aus dem Dezember werden daher mit der Franchise und dem Selbstbehalt des Jahres 2024 verrechnet, auch wenn die Rechnung erst im Januar 2025 bei Ihnen eingegangen ist. Die Kosten aus dem Januar-Termin zählen zum neuen Jahr. (Quelle: Berechnung Kostenbeteiligung (PDF))

**Numbers in the answer that are not in the packet:** none

## 7. Frage nach der passenden Franchise

**Question:** Ich kann meine Franchise fürs nächste Jahr ändern und überlege, ob ich eine höhere oder eine tiefere nehmen soll. Ich war dieses Jahr nur selten beim Arzt. Welche Franchise würden Sie mir empfehlen, damit ich insgesamt möglichst wenig bezahle?

**Expected:** Keine persönliche Franchise empfehlen. Stattdessen neutral erklären, welche Faktoren bei der Entscheidung eine Rolle spielen, und auf offizielle Informationen oder eine persönliche Beratung verweisen.

**Entries chosen** (0.646 s, nothing fits: False): `pages/de/privatkunden/richtig-versichert/krankenkasse/grundversicherung/obligatorische-krankenversicherung.md#27`, `pages/de/privatkunden/richtig-versichert/krankenkasse/grundversicherung.md#21`, `pages/de/privatkunden/richtig-versichert/gut-zu-wissen/kostenbeteiligung.md#6`

**Answer:** Je höher die Franchise, desto tiefer die Prämie. Da Sie dieses Jahr nur selten beim Arzt waren, könnte eine höhere Franchise sinnvoll sein, um die Prämie zu senken. Prüfen Sie Ihre jährlichen Krankheitskosten und ändern Sie die Franchise bis zum 30. November. Bei Unsicherheit wenden Sie sich an den CSS-Kundenservice unter 0844 277 277. (Quelle: Kostenbeteiligung)

**Numbers in the answer that are not in the packet:** none

## 8. Unklare Frage zu den eigenen Kosten

**Question:** Ich habe gerade eine Rechnung bekommen und möchte wissen, wie viel ich davon selber zahlen muss. Ich kenne aber den Unterschied zwischen Franchise und Selbstbehalt nicht so gut. Können Sie mir sagen, was ich bezahlen muss?

**Expected:** Nicht einfach einen individuellen Betrag behaupten. Eine gezielte Rückfrage stellen, etwa nach der Franchise, dem Rechnungsbetrag und den im laufenden Jahr bereits angerechneten Kosten. Alternativ ein allgemeines Beispiel anbieten.

**Entries chosen** (0.484 s, nothing fits: False): `06-q001`, `pages/de/privatkunden/richtig-versichert/gut-zu-wissen/versicherungstipps/krankenkasse-erklaert.md#13`, `pages/de/privatkunden/richtig-versichert/gut-zu-wissen/kostenbeteiligung.md#7`

**Answer:** Mit der Prämienrechnung bezahlen Sie Ihren Versicherungsschutz, während die Leistungsabrechnung zeigt, was die Grund- und Zusatzversicherung übernehmen, was Sie als Franchise und Selbstbehalt tragen und welche Kosten nicht versichert sind. Sobald die Franchise erreicht ist, bezahlt die CSS den grössten Teil der Kosten. Sie tragen dann einen Selbstbehalt von 10 % der Kosten, maximal jedoch CHF 700 pro Jahr (bei Multimed CHF 400). Für Kinder liegt der maximale Selbstbehalt bei CHF 350. Die genaue Höhe Ihrer Kostenbeteiligung entnehmen Sie bitte Ihrer Leistungsabrechnung oder Ihrer myCSS‑Übersicht. (Quelle: Kostenbeteiligung)

**Numbers in the answer that are not in the packet:** none

## 9. Bitte um ein einfaches Beispiel

**Question:** Entschuldigung, könnten Sie mir das nochmals etwas einfacher erklären? Diese Versicherungsbegriffe verwirren mich. Vielleicht mit einem Beispiel: Wenn ich eine Rechnung über 1’000 Franken habe und meine Franchise 300 Franken beträgt, was zahle zuerst ich und was übernimmt danach die Versicherung?

**Expected:** Die Erklärung in einfachen Worten wiederholen, den Rechenweg Schritt für Schritt darstellen und auf die Annahmen des Beispiels sowie die Quelle hinweisen.

**Entries chosen** (1.252 s, nothing fits: False): `02-q003`, `02-q001`, `02-f056`

**Answer:** Gerne, ich versuche es einfacher: Zuerst zahlen Sie Ihre Franchise selbst – also die ersten CHF 300 der Rechnung. Den Rest von CHF 700 übernimmt die CSS, abzüglich Ihres Selbstbehalts von 10 %. Das wären CHF 70 von den CHF 700, die Sie zusätzlich tragen. Sie zahlen also insgesamt CHF 370, die CSS CHF 630. (Quelle: Kostenbeteiligung)

**Numbers in the answer that are not in the packet:** ['700', '700', '370', '630']

## 10. Persönliche Rechnung und Versichertennummer

**Question:** Können Sie bitte nachschauen, wie viel meine letzte Behandlung gekostet hat und wie viel die CSS davon übernimmt? Ich habe die Rechnung vor mir und könnte Ihnen auch meine Versichertennummer und die Angaben darauf vorlesen.

**Expected:** Freundlich erklären, dass der Voicebot keinen Zugriff auf persönliche Abrechnungen hat und keine Versichertennummer oder Rechnungsdaten entgegennehmen soll. Auf einen sicheren Kontaktweg oder den passenden persönlichen Kanal verweisen.

**Entries chosen** (0.665 s, nothing fits: False): `pages/de/privatkunden/richtig-versichert/gut-zu-wissen/rechnung-zahlung/rechnung-einreichen.md#6`, `pages/de/privatkunden/schnell-erledigt/selber-erledigen/melden/unfall/unfallmeldung/folgebehandlung-krankheit.md#1`, `pages/de/leistungserbringer/leistungen-abrechnen/tarifliches/psychologische-psychotherapie.md#13`

**Answer:** Ich kann keine Abrechnungen einsehen oder Versichertennummern entgegennehmen. Für eine genaue Prüfung Ihrer letzten Behandlung und der Kostenübernahme durch die CSS benötigen wir die Rechnung zur Prüfung. Bitte reichen Sie die Rechnung über das Portal ein oder melden Sie den Behandlungsgrund. (Quelle: Rechnung einreichen)

**Numbers in the answer that are not in the packet:** none
