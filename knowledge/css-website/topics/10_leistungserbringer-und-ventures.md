# Leistungserbringer, SwissHealth Ventures und Kampagnen (CSS Coin & File Transfer)

> Stand: css.ch, abgerufen am 4.12.2026. Grundlage: 75 Seiten, 1 PDF (18 weitere verlinkte PDFs lokal nicht vorhanden). Erstellt von DeepSeek.

## Kurzüberblick

Der Bereich «Leistungserbringer» auf css.ch erklärt Ärztinnen, Spitälern, Therapeutinnen, Apotheken, Labors, Pflegeheimen und Spitex, wie sie Leistungen mit der CSS abrechnen, Kostengutsprachen einholen, Daten elektronisch via EDI austauschen und Partner der CSS werden können. Für Kundinnen und Kunden sind diese Seiten vor allem dann hilfreich, wenn sie verstehen wollen, warum eine Rechnung abgewiesen oder nur teilweise vergütet wurde (z. B. Höchstpreise nach Tarif 590, fehlende Anerkennung, Umstellung von TARMED auf TARDOC/Ambulante Pauschalen ab 2026, Dentotar vs. SSO-Tarif 96 bei Zahnschäden), wann es eine Kostengutsprache braucht oder wie die psychologische Psychotherapie über Grund- oder Zusatzversicherung läuft.

Der Bereich «SwissHealth Ventures» beschreibt die 2020 gegründete Corporate-Venture-Capital-Gesellschaft der CSS Gruppe (100 Mio. CHF aus Überschüssen der Zusatzversicherung) samt Investment-Fokus und 17 Portfolio-Beteiligungen, von denen einzelne direkt in CSS-Angebote eingeflossen sind (z. B. OnlineDoctor als «Online Haut-Check», Humanoo als Basis für active365). Zusätzlich deckt dieser Digest die beiden Kampagnen-Seiten «CSS Coin» (30% Rabatt-App für Zusatzversicherte) und «CSS File Transfer» (digitaler Dokumentenversand für Behörden und Ämter) ab.

---

## Fakten

### Abrechnungssysteme und elektronischer Datenaustausch (EDI)

- **Grundprinzip EDI:** Mit EDI («Electronic Data Interchange») übermitteln Leistungserbringer (Ärzte, Spitäler, Labors, Apotheken, Pflegeheime, Spitex) Dokumente wie Leistungsrechnungen, Kostengutsprachen, Bedarfsmeldungen/Pflegeeinstufungen, Mahnungen, Stornos und Rückweisungen digital an die CSS ([Daten sicher austauschen](https://www.css.ch/de/leistungserbringer/austausch.html), [Elektronischer Datenaustausch](https://www.css.ch/de/leistungserbringer/austausch/datenaustausch/elektronischer-datenaustausch.html), [Häufige Fragen EDI](https://www.css.ch/de/leistungserbringer/austausch/antworten-kontakt/faq.html)).
- **Abrechnungssystem (Tiers payant):** Die CSS unterstützt die elektronische Abrechnung im System **Tiers payant** (direkte Abrechnung zwischen Leistungserbringer und CSS) ([Häufige Fragen EDI](https://www.css.ch/de/leistungserbringer/austausch/antworten-kontakt/faq.html)). Papierrechnungen im Tiers payant gehen an: CSS, Kundenservice-Center, Postfach 2550, 6002 Luzern ([Leistungserbringer: Fragen Sie uns](https://www.css.ch/de/leistungserbringer/partnerschaft/kontakt.html)).
- **Identifikation der versicherten Person:** Auf jeder Rechnung muss mindestens eine der folgenden drei eindeutigen Nummern stehen: **CSS-Kundennummer**, **AHV-Nummer** oder **Versichertenkarten-Nummer** ([Häufige Fragen EDI](https://www.css.ch/de/leistungserbringer/austausch/antworten-kontakt/faq.html)).
- **GLN (Global Location Number):** Identifiziert Sender, Empfänger, Intermediär und Kostenträger beim Datenaustausch ([Onboarding](https://www.css.ch/de/leistungserbringer/austausch/datenaustausch/anbindung.html)):
  - **Produktive GLN CSS:** `7601003001082` ([Onboarding](https://www.css.ch/de/leistungserbringer/austausch/datenaustausch/anbindung.html)).
  - **Test-GLN CSS:** `2099988870314` ([Onboarding](https://www.css.ch/de/leistungserbringer/austausch/datenaustausch/anbindung.html), [Häufige Fragen EDI](https://www.css.ch/de/leistungserbringer/austausch/antworten-kontakt/faq.html)).
- **Intermediäre & Onboarding:** Voraussetzung für die EDI-Anbindung sind die Software-Konfiguration durch den Softwarepartner, der Anschluss an **MediData** oder **medidoc**, eine gültige GLN, ein gültiger Tarif sowie eine Testübermittlung (ca. 5 Testrechnungen im Test-Modus an die Test-GLN `2099988870314` mit zeitnaher Meldung an `projekte.edi@css.ch`) ([Onboarding](https://www.css.ch/de/leistungserbringer/austausch/datenaustausch/anbindung.html), [Häufige Fragen EDI](https://www.css.ch/de/leistungserbringer/austausch/antworten-kontakt/faq.html)).
- **Unterstützte XML-Standards (Forum Datenaustausch, Stand lastmod 14.10.2026):** Die CSS akzeptiert ausschliesslich Standards ab Version 4.5. Ältere Versionen sowie alternative Standards wie **eKarus/Ship** und **eCH.ch** werden nicht unterstützt ([Standards beim Datenaustausch](https://www.css.ch/de/leistungserbringer/austausch/datenaustausch/standards.html), [Häufige Fragen EDI](https://www.css.ch/de/leistungserbringer/austausch/antworten-kontakt/faq.html)).

| Dokumenttyp | Akzeptierter Standard | Gültigkeit / Fristen | Quelle |
|---|---|---|---|
| Leistungsrechnung, Mahnung, Storno | `generalInvoice XML 4.5` | **End of Life: 30.06.2027** (danach keine neuen Rechnungen mehr; Stornos/Mahnungen nur noch für ursprünglich in XML 4.5 eingereichte Rechnungen) | [Standards beim Datenaustausch](https://www.css.ch/de/leistungserbringer/austausch/datenaustausch/standards.html), [Häufige Fragen EDI](https://www.css.ch/de/leistungserbringer/austausch/antworten-kontakt/faq.html) |
| Leistungsrechnung, Mahnung, Storno | `generalInvoice XML 5.0` | Gültig ab **01.01.2026** | [Standards beim Datenaustausch](https://www.css.ch/de/leistungserbringer/austausch/datenaustausch/standards.html) |
| Kostengutsprache | `generalCredit XML 4.5` | Aktiv (Einsatzbereiche: Spital VVG & OKP, Pflegeheim; weitere in Entwicklung) | [Standards beim Datenaustausch](https://www.css.ch/de/leistungserbringer/austausch/datenaustausch/standards.html), [Häufige Fragen EDI](https://www.css.ch/de/leistungserbringer/austausch/antworten-kontakt/faq.html) |
| Bedarfsmeldung (Pflegeeinstufung) | `careCredit XML 4.5` | Aktiv (Pflegeheim; weitere in Entwicklung) | [Standards beim Datenaustausch](https://www.css.ch/de/leistungserbringer/austausch/datenaustausch/standards.html), [Häufige Fragen EDI](https://www.css.ch/de/leistungserbringer/austausch/antworten-kontakt/faq.html) |

- **Datensicherheit & Kosten:** Der Transport über Intermediäre ist durch **ISO-27001- und VDSZ-Zertifizierung** abgesichert und erfolgt über das Internet mit **SSL-Verschlüsselung** (wie beim Online-Banking). Der Standard des Forum Datenaustausch ist kostenlos; Kosten können bei Softwarepartnern und Intermediären anfallen. Für die Forum-Standards (Kostengutsprache/Bedarfsmeldung) werden dieselben Systeme wie für digitale Rechnungen verwendet; es braucht keine neuen Systeme ([Häufige Fragen EDI](https://www.css.ch/de/leistungserbringer/austausch/antworten-kontakt/faq.html)).
- **Tariftypliste & Leitfaden:** Anerkannte Tarifstrukturen führt das Forum Datenaustausch auf seiner Tariftypliste; der Leitfaden ist auf der Website der SASIS abrufbar ([Häufige Fragen EDI](https://www.css.ch/de/leistungserbringer/austausch/antworten-kontakt/faq.html)).

---

### Gesamttarifsystem für ambulante ärztliche Leistungen (TARDOC und Ambulante Pauschalen)

- **Umstellung ab 2026:** Am **30. April 2025** genehmigte der Bundesrat das neue Gesamttarifsystem für ambulante ärztliche Leistungen. Seit dem **1. Januar 2026** ersetzt es die rund 20 Jahre unveränderte Tarifstruktur **TARMED** ([Gesamttarifsystem für ambulante Leistungen](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/tarifliches/gesamttarifsystem.html)).
- **Aufbau & Weiterentwicklung:** Das System besteht aus dem Einzelleistungstarif **TARDOC** und den **Ambulanten Pauschalen** unter einem übergeordneten Tarifstrukturvertrag. Die **Organisation für ambulante Arzttarife (OAAT)** koordiniert die jährliche Aktualisierung; genehmigte Anpassungen treten jeweils am **1. Januar** in Kraft ([Gesamttarifsystem für ambulante Leistungen](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/tarifliches/gesamttarifsystem.html)).
- **Vertragsbeitritt:** Ärztinnen, Ärzte, Einrichtungen und Spitäler müssen dem Tarifstrukturvertrag beitreten, um über TARDOC oder Ambulante Pauschalen abzurechnen (Auskunft bei **FMH** und **H+**) ([Gesamttarifsystem für ambulante Leistungen](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/tarifliches/gesamttarifsystem.html)).
- **Übergangsfristen und Kombinationsverbot:**
  - **Behandlungen ab 01.01.2026:** TARMED ist per **31.12.2025** beendet und ungültig; entsprechende Rechnungen weist die CSS zurück. Innerhalb derselben ambulanten Behandlung darf nur nach TARDOC **oder** nach Ambulanten Pauschalen abgerechnet werden – eine Kombination ist ausgeschlossen. Die Gruppierungs- bzw. Sitzungsnummer bei Ambulanten Pauschalen muss gemäss **XML 5.0** eindeutig und datumsübergreifend sein; separate TARDOC-Leistungen brauchen eine andere Sitzungsnummer ([Gesamttarifsystem für ambulante Leistungen](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/tarifliches/gesamttarifsystem.html)).
  - **Behandlungen vor 2026:** Müssen weiterhin nach TARMED abgerechnet werden und können bis spätestens **31.12.2030** eingereicht werden; danach bestehen keine Ansprüche mehr ([Gesamttarifsystem für ambulante Leistungen](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/tarifliches/gesamttarifsystem.html)).
- **Prüfkriterien der CSS (häufige Rückweisungsgründe):** Die CSS prüft u. a. Mengen- und Zeitlimiten (rollierend nach Genereller Interpretation **GI-15** in Vergangenheit und Zukunft; pro Sitzung bzw. pro Zeiteinheit und Leistungserbringer im ambulanten Setting; Überschreitungen werden nicht vergütet), Kumulationsverbote, Doppelzahlungen, korrekte Preise, Zuständigkeit von **UVG/IVG** oder Nichtpflichtleistungen, korrekte Übermittlung von Diagnose und Fachbereich sowie vollständige Angaben zu Zusatzpositionen, Körperseite und Bezugsziffer ([Gesamttarifsystem für ambulante Leistungen](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/tarifliches/gesamttarifsystem.html)).
- **Gründe für erneute Rückweisung nach Korrektur:** Nur eine von mehreren beanstandeten Positionen angepasst, unvollständige Korrektur, weitere formale Fehler (z. B. falsche Tarifziffer, fehlende Angaben) oder automatische systembedingte Rückweisung. Bei jeder Rückweisung werden die betroffenen Positionen, eingeflossene Rechnungen und ein Rückweisungscode angegeben ([Gesamttarifsystem für ambulante Leistungen](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/tarifliches/gesamttarifsystem.html)).
- **Technische Pflichtangaben im XML 5.0:**
  - **Fachbereich:** Pflicht für Einrichtungen ambulanter ärztlicher Krankenpflege (Art. 35 Abs. 2 lit. n KVG) und Spitäler (Art. 35 Abs. 2 lit. h KVG) über XML-Attribut `section_code` auf Positionsebene (Reglement in OAAT Anhang B) ([Gesamttarifsystem für ambulante Leistungen](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/tarifliches/gesamttarifsystem.html)).
  - **Diagnosen:** Für TARDOC auf Sitzungsebene mittels **Tessinercode** oder **ICD-10-GM**; für Ambulante Pauschalen mittels **ICD-10-GM** (Referenzversion publiziert vom BfArM). Übermittlung im XML-Attribut `invoice: xtra_service` (`token` + `value`) ([Gesamttarifsystem für ambulante Leistungen](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/tarifliches/gesamttarifsystem.html)).
  - **Körperseite:** Wo vom Tarif verlangt, Angabe rechts, links oder beidseits im Attribut `body_location` ([Gesamttarifsystem für ambulante Leistungen](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/tarifliches/gesamttarifsystem.html)).
  - **4 TARDOC-Leistungstypen & Bezugsziffer (`ref_code`):** Hauptleistungen (eigenständig), Zuschlagsleistungen «+» (zwingend mit Bezugsziffer zu Hauptleistung), Freie Zuschlagsleistungen «(+)» (mit Bezugsziffer zur Hauptleistung), Referenzleistungen (zwingend Hauptleistung als Bezugsziffer) ([Gesamttarifsystem für ambulante Leistungen](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/tarifliches/gesamttarifsystem.html)).

---

### Komplementärtherapie: Anerkennung und Tarif 590

- **Verbindlichkeit des Tarifs 590:** Komplementärmedizinische Leistungen müssen verbindlich nach **Tarif 590** (einheitliche Benennung und Abrechnungsziffern) und nach aktuellem Rechnungsstandard abgerechnet werden. Änderungen können jeweils zu Beginn eines neuen Jahres erfolgen ([Komplementärtherapie Anerkennung und Vergütung](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/tarifliches/komplementaertherapeuten-tarif-590.html)).
- **CSS-Richtlinien der Komplementärmedizin:** Gültig seit **01.05.2020** (PDF lokal nicht vorhanden) ([Komplementärtherapie Anerkennung und Vergütung](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/tarifliches/komplementaertherapeuten-tarif-590.html)).
- **Neuanerkennung ab 01.01.2024 (reglementierte Berufsabschlüsse):** Seit dem **01.01.2024** anerkennt die CSS Therapeutinnen und Therapeuten nur noch neu, wenn sie über einen der folgenden abschliessend genannten Abschlüsse verfügen (massgebend ist die EMR-Methodenliste) ([Komplementärtherapie Anerkennung und Vergütung](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/tarifliches/komplementaertherapeuten-tarif-590.html), [Preis und zulässige Behandlungsdauer PDF](https://www.css.ch/content/dam/css/de/documents/leistungserbringer/alternativmedizin/stundenansatz-d.pdf)):
  - Eidg. Diplom (der OdA AM, KT oder Artecura)
  - Branchenzertifikat der OdA KT
  - Branchenzertifikat und EMR-Registrierung zu den Berufspraxisjahren der OdA Artecura
  - Zertifikat der OdA AM
  - Eidg. Fachausweis (Med. Masseur / FA SRK; inkl. EMR-Registrierung zum Berufspraxisjahr Med. Masseur vdms-asmm)
  - Bachelor- oder Master-Abschluss in Osteopathie
- **Ausnahme (Anerkennung ohne Abschluss):** Praktiziert eine Therapeutin eine anerkannte Methode, für die es noch keine Berufsentwicklung mit entsprechendem Abschluss gibt, gilt die Abschlusspflicht nicht ([Komplementärtherapie Anerkennung und Vergütung](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/tarifliches/komplementaertherapeuten-tarif-590.html)).
- **Übergangsfrist bis 31.12.2039:** Therapeutinnen und Therapeuten, die am **31.12.2023** bereits bei der CSS anerkannt waren und keinen der genannten Abschlüsse besitzen, bleiben bis am **31.12.2039** anerkannt, sofern ihre **EMR-Registrierung ununterbrochen aktiv** bleibt. Danach erlischt die Anerkennung ohne entsprechenden Abschluss ([Komplementärtherapie Anerkennung und Vergütung](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/tarifliches/komplementaertherapeuten-tarif-590.html)).
- **Osteopathie (Pflicht ab 01.02.2025):** Wer in der Schweiz als Osteopathin oder Osteopath in eigener fachlicher Verantwortung arbeitet, braucht spätestens ab **01.02.2025** eine **kantonale Berufsausübungsbewilligung** des jeweiligen Tätigkeitskantons. Fehlt diese, endet die CSS-Anerkennung automatisch ([Komplementärtherapie Anerkennung und Vergütung](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/tarifliches/komplementaertherapeuten-tarif-590.html)).
- **Höchstpreise pro 5 Minuten und Aufklärungspflicht:**
  - Jede Leistung wird in **5-Minuten-Schritten** (inkl. MWST) abgerechnet ([Preis und zulässige Behandlungsdauer PDF](https://www.css.ch/content/dam/css/de/documents/leistungserbringer/alternativmedizin/stundenansatz-d.pdf)).
  - Die Höchstpreise richten sich nach Ausbildung (mit vs. ohne reglementierten Berufsabschluss) und registrierter Methode und entsprechen dem Durchschnitt der Kosten vergleichbarer Leistungserbringer-Gruppen ([Preis und zulässige Behandlungsdauer PDF](https://www.css.ch/content/dam/css/de/documents/leistungserbringer/alternativmedizin/stundenansatz-d.pdf)).
  - Therapeutinnen und Therapeuten dürfen höhere eigene Tarife verrechnen, die CSS Versicherung AG vergütet jedoch maximal die aufgeführten Höchstpreise. Die Therapeutin bzw. der Therapeut hat eine **Aufklärungspflicht** gegenüber den Kundinnen und Kunden über anfallende Selbstkosten ([Komplementärtherapie Anerkennung und Vergütung](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/tarifliches/komplementaertherapeuten-tarif-590.html), [Preis und zulässige Behandlungsdauer PDF](https://www.css.ch/content/dam/css/de/documents/leistungserbringer/alternativmedizin/stundenansatz-d.pdf)).
  - Der Preis für **Tarifziffer 1200** (Anamnese, Untersuchung, Diagnostik, Befunderhebung) darf den 5-Minuten-Behandlungspreis nicht überschreiten ([Preis und zulässige Behandlungsdauer PDF](https://www.css.ch/content/dam/css/de/documents/leistungserbringer/alternativmedizin/stundenansatz-d.pdf)).
  - Rechnungsbeispiel auf css.ch: Tarif 590, Ziffer `1025` Bindegewebsmassage (4 × 5 Min. à CHF 10, TPW 1, MwSt 0 = CHF 40); Ziffer `1066` Lymphdrainage (12 × 5 Min. à CHF 10, TPW 1, MwSt 0 = CHF 120) ([Komplementärtherapie Anerkennung und Vergütung](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/tarifliches/komplementaertherapeuten-tarif-590.html)).

#### Vollständige Höchstpreis- und Zeitlimiten-Tabelle Tarif 590 (Quelle: [Preis und zulässige Behandlungsdauer PDF](https://www.css.ch/content/dam/css/de/documents/leistungserbringer/alternativmedizin/stundenansatz-d.pdf), abgerufen 4.12.2026, im PDF ohne Gültigkeitsdatum; Seite `komplementaertherapeuten-tarif-590.html` lastmod 12.06.2026)

| Methode & Abschluss-Status | Tarifziffer | EMR-Nr. | Max. Preis pro 5 Min. (inkl. MWST) | Zeitliche Limitation pro Behandlung |
|---|---|---|---|---|
| Akupressur Therapie – mit reglementiertem Berufsabschluss | 1003 | 417, 4171 | CHF 14.00 | 60 min |
| Akupressur Therapie – ohne reglementierten Berufsabschluss | 1003 | 3 | CHF 12.00 | 60 min |
| Akupunktur – mit reglementiertem Berufsabschluss | 1004 | 340, 3401, 341, 3411, 344, 3441 | CHF 14.50 | 60 min |
| Akupunktur – ohne reglementierten Berufsabschluss | 1004 | 4, 5 | CHF 12.50 | 60 min |
| Alexander-Technik – mit reglementiertem Berufsabschluss | 1006 | 400, 4001 | CHF 14.00 | 45 min |
| Alexander-Technik – ohne reglementierten Berufsabschluss | 1006 | 7 | CHF 12.00 | 45 min |
| Anmo / Tuina – mit reglementiertem Berufsabschluss | 1007 | 340, 3401, 342, 3421, 344, 3441 | CHF 14.50 | 60 min |
| Anmo / Tuina – ohne reglementierten Berufsabschluss | 1007 | 8, 9 | CHF 12.50 | 60 min |
| Antrophosophische Medizin [sic] – ohne reglementierten Berufsabschluss | 1008 | 10 | CHF 12.50 | 60 min |
| APM Therapie – mit reglementiertem Berufsabschluss | 1005 | 401, 4011 | CHF 14.00 | 60 min |
| APM Therapie – ohne reglementierten Berufsabschluss | 1005 | 6 | CHF 12.00 | 60 min |
| Aquatische Körperarbeit – mit reglementiertem Berufsabschluss | 1221 | 402, 4021 | CHF 14.00 | 60 min |
| Aromatherapie – ohne reglementierten Berufsabschluss | 1010 | 11 | CHF 11.00 | 120 min |
| Arzneimitteltherapie – mit reglementiertem Berufsabschluss | 1208 | 300, 3001, 320, 3201, 340, 3401, 343, 3431, 360, 3601 | CHF 14.00 | 60 min |
| Atemtherapie – mit reglementiertem Berufsabschluss | 1012 | 403, 4031 | CHF 14.00 | 60 min |
| Atemtherapie – ohne reglementierten Berufsabschluss | 1012 | 13 | CHF 12.00 | 60 min |
| Ausleitende Verfahren – mit reglementiertem Berufsabschluss | 1205 | 300, 3001, 340, 3401, 341, 3411, 342, 3421, 343, 3431, 344, 3441, 360, 3601 | CHF 14.00 | 60 min |
| Ausleitende Verfahren – ohne reglementierten Berufsabschluss | 1205 | 28, 170, 219 | CHF 12.00 | 60 min |
| Autogenes Training – ohne reglementierten Berufsabschluss | 1017 | 20 | CHF 14.00 | 60 min |
| Ayurvedatherapie – mit reglementiertem Berufsabschluss | 1215 | 404, 4041 | CHF 14.00 | 90 min |
| Ayurvedatherapie – mit reglementiertem Berufsabschluss | 1021 | 300, 3001 | CHF 13.50 | 90 min |
| Ayurvedatherapie – ohne reglementierten Berufsabschluss | 1021 | 27, 28, 57 | CHF 12.00 | 60 min |
| Ayurvedische Güsse – mit reglementiertem Berufsabschluss | 1209 | 300, 3001 | CHF 13.50 | 90 min |
| Ayurvedische Güsse – ohne reglementierten Berufsabschluss | 1209 | 28 | CHF 10.00 | 90 min |
| Bachblüten Therapie – ohne reglementierten Berufsabschluss | 1022 | 29 | CHF 12.00 | 60 min |
| Bewegungstherapie – mit reglementiertem Berufsabschluss | 1024 | 2311, 2312 | CHF 11.50 | 90 min |
| Bewegungstherapie – ohne reglementierten Berufsabschluss | 1024 | 32, 184 | CHF 10.50 | 90 min |
| Bewegungs- und Körpertherapie – mit reglementiertem Berufsabschluss | 1216 | 405, 4051 | CHF 14.00 | 90 min |
| Bewegungs- und Körpertherapie – ohne reglementierten Berufsabschluss | 1024 | 32 | CHF 12.00 | 90 min |
| Bindegewebsmassage – ohne reglementierten Berufsabschluss | 1025 | 34 | CHF 12.00 | 60 min |
| Biodynamik – mit reglementiertem Berufsabschluss | 1029 | 420, 4201 | CHF 14.00 | 90 min |
| Biofeedback – ohne reglementierten Berufsabschluss | 1026 | 37 | CHF 12.50 | 60 min |
| Bioresonanz – mit reglementiertem Berufsabschluss | 1027 | 56, 38 (mit 360/3601) | CHF 13.00 | 60 min |
| Bioresonanz – ohne reglementierten Berufsabschluss | 1027 | 38 | CHF 12.00 | 60 min |
| Blutegel pro Stück | 1255 | 44, 300, 3001, 340, 3401, 360, 3601 | CHF 25.00 | Stückpreis |
| Blutegeltherapie – mit reglementiertem Berufsabschluss | 1030 | 300, 3001, 360, 3601 | CHF 12.00 | 120 min |
| Blutegeltherapie – ohne reglementierten Berufsabschluss | 1030 | 44 | CHF 11.00 | 120 min |
| Brain Gym – ohne reglementierten Berufsabschluss | 1031 | 45 | CHF 10.00 | 60 min |
| Colon Hydro Therapie – ohne reglementierten Berufsabschluss | 1032 | 51 | CHF 13.50 | 60 min |
| Craniosacral Therapie – mit reglementiertem Berufsabschluss | 1034 | 407, 4071 | CHF 14.00 | 90 min |
| Craniosacral Therapie – ohne reglementierten Berufsabschluss | 1034 | 53 | CHF 12.00 | 90 min |
| Dorn Breuss Zusatz – mit reglementiertem Berufsabschluss | 1141 | 43 (zu 360, 3601) | CHF 13.50 | 60 min |
| Dorn Breuss Zusatz – mit reglementiertem Berufsabschluss | 1141 | 43 (zu 118, 1181) | CHF 11.50 | 60 min |
| Dramatherapie – mit reglementiertem Berufsabschluss | 1201 | 2321, 2322 | CHF 11.50 | 60 min |
| Dramatherapie – ohne reglementierten Berufsabschluss | 1201 | 58 | CHF 10.50 | 60 min |
| Elektrotherapie – mit reglementiertem Berufsabschluss | 1039 | 118, 1181 | CHF 12.00 | 60 min |
| Elektrotherapie – ohne reglementierten Berufsabschluss | 1039 | 66 | CHF 10.00 | 60 min |
| Ernährungstherapie – mit reglementiertem Berufsabschluss | 1206 | 300, 3001, 320, 3201, 340, 3401, 341, 3411, 342, 3421, 343, 3431, 344, 3441, 360, 3601 | CHF 14.00 | 60 min |
| Ernährungstherapie – ohne reglementierten Berufsabschluss | 1206 | 23, 24, 57, 68, 69, 218 | CHF 12.50 | 60 min |
| Etiopathie – ohne reglementierten Berufsabschluss | 1204 | 141 | CHF 14.50 | 45 min |
| Eutonie – mit reglementiertem Berufsabschluss | 1047 | 408, 4081 | CHF 14.00 | 90 min |
| Eutonie – ohne reglementierten Berufsabschluss | 1047 | 73 | CHF 12.00 | 90 min |
| Farbpunktur – ohne reglementierten Berufsabschluss | 1048 | 75 | CHF 11.00 | 30 min |
| Farbtherapie – ohne reglementierten Berufsabschluss | 1049 | 76 | CHF 11.00 | 30 min |
| Faszientherapie – mit reglementiertem Berufsabschluss | 1050 | 421, 4211 | CHF 14.00 | 60 min |
| Feldenkrais Therapie – mit reglementiertem Berufsabschluss | 1051 | 409, 4091 | CHF 14.00 | 60 min |
| Feldenkrais Therapie – ohne reglementierten Berufsabschluss | 1051 | 78 | CHF 12.00 | 60 min |
| Figurenspieltherapie – ohne reglementierten Berufsabschluss | 1091 | 158 | CHF 11.00 | 60 min |
| FOI – ohne reglementierten Berufsabschluss | 1214 | 84 | CHF 15.00 | 45 min |
| Fussreflexzonentherapie/massage – mit reglementiertem Berufsabschluss | 1052 | 118, 1181 | CHF 12.00 | 60 min |
| Fussreflexzonentherapie/massage – ohne reglementierten Berufsabschluss | 1052 | 81, 221 | CHF 10.00 | 60 min |
| Gestaltungstherapie – mit reglementiertem Berufsabschluss | 1131 | 2341, 2342 | CHF 11.50 | 120 min |
| Gestaltungstherapie – ohne reglementierten Berufsabschluss | 1131 | 148 | CHF 10.50 | 120 min |
| Heileurythmie – mit reglementiertem Berufsabschluss | 1055 | 410, 4101 | CHF 14.00 | 60 min |
| Heileurythmie – ohne reglementierten Berufsabschluss | 1055 | 89 | CHF 12.00 | 60 min |
| Homöopathie – mit reglementiertem Berufsabschluss | 1057 / 1127 | 320, 3201 | CHF 14.50 | 90 min |
| Homöopathie – ohne reglementierten Berufsabschluss | 1057 / 1127 | 91 | CHF 13.50 | 90 min |
| Hydrotherapie – mit reglementiertem Berufsabschluss | 1058 | 118, 1181 | CHF 14.00 | 30 min |
| Hydrotherapie – ohne reglementierten Berufsabschluss | 1058 | 220 | CHF 12.00 | 30 min |
| Intermediale Therapie – mit reglementiertem Berufsabschluss | 1132 | 2351, 2352 | CHF 11.50 | 90 min |
| Intermediale Therapie – ohne reglementierten Berufsabschluss | 1132 | 97 | CHF 10.50 | 90 min |
| Kinesiologie – mit reglementiertem Berufsabschluss | 1060 | 411, 4111 | CHF 14.00 | 90 min |
| Kinesiologie – ohne reglementierten Berufsabschluss | 1060 | 100 | CHF 12.00 | 90 min |
| Klassische Massage – mit reglementiertem Berufsabschluss | 1213 | 118, 1181, 360, 3601 | CHF 12.00 | 60 min |
| Klassische Massage – ohne reglementierten Berufsabschluss | 1062 | 102, 221 | CHF 10.00 | 60 min |
| Kunsttherapie – mit reglementiertem Berufsabschluss | 1217 | 231, 232, 233, 234, 235 | CHF 13.00 | 90 min |
| Lymphdrainage – mit reglementiertem Berufsabschluss | 1066 | 118, 1181 | CHF 12.00 | 90 min |
| Lymphdrainage – ohne reglementierten Berufsabschluss | 1066 | 111 | CHF 10.00 | 90 min |
| Maltherapie – mit reglementiertem Berufsabschluss | 1068 | 2341, 2342 | CHF 11.50 | 120 min |
| Maltherapie – ohne reglementierten Berufsabschluss | 1068 | 114, 115 | CHF 10.50 | 120 min |
| Mesotherapie – ohne reglementierten Berufsabschluss | 1069 | 120 | CHF 12.50 | 30 min |
| Musiktherapie – mit reglementiertem Berufsabschluss | 1072 | 2331, 2332 | CHF 11.50 | 30 min |
| Musiktherapie – ohne reglementierten Berufsabschluss | 1072 | 127, 128 | CHF 10.50 | 30 min |
| Muskelreflexzonenmassage – ohne reglementierten Berufsabschluss | 1073 | 221 | CHF 12.50 | 60 min |
| Ordnungstherapie – mit reglementiertem Berufsabschluss | 1212 | 300, 3001, 320, 3201, 340, 3401, 342, 3421, 343, 3431, 344, 3441, 360, 3601 | CHF 14.00 | 60 min |
| Organisch-rythmisches Bewegungsbild [sic] – ohne reglementierten Berufsabschluss | 1080 | 138 | CHF 13.00 | 70 min |
| Ortho-Bionomie – ohne reglementierten Berufsabschluss | 1081 | 139 | CHF 12.00 | 60 min |
| Osteopathie mit Bachelor in Ausbildung zum Master / ausländischer Abschluss im SRK-Anerkennungsverfahren | 1203 | 2231, 2232 | CHF 16.00 | 45 min |
| Osteopathie mit Master / Diplom GDK | 1203 | 223 | CHF 18.00 | 45 min |
| Osteopathie/Ethiopatie [sic] | 1203 | 141 | CHF 14.50 | 45 min |
| Ozontherapie – ausschliesslich ärztlich | 1084 | 142 | CHF 12.50 | 30 min |
| Pferdegestützte Therapie – ohne reglementierten Berufsabschluss | 1056 | 90 | CHF 12.50 | 90 min |
| Phytotherapie – ohne reglementierten Berufsabschluss | 1085 | 25, 26, 145, 146 | CHF 12.50 | 30 min |
| Polarity Therapie – mit reglementiertem Berufsabschluss | 1087 | 412, 4121 | CHF 14.00 | 60 min |
| Polarity Therapie – ohne reglementierten Berufsabschluss | 1087 | 149 | CHF 12.00 | 60 min |
| Psychomotorik – mit reglementiertem Berufsabschluss | 1089 | 152 | CHF 12.50 | 60 min |
| Rebalancing Therapie – mit reglementiertem Berufsabschluss | 1093 | 413, 4131 | CHF 14.00 | 90 min |
| Reflexzonentherapie – mit reglementiertem Berufsabschluss | 1134 | 360, 3601, 419, 4191 | CHF 14.00 | 60 min |
| Reflexzonentherapie – ohne reglementierten Berufsabschluss | 1134 | 163, 240, 221 | CHF 12.00 | 60 min |
| Rythmische Massage Therapie [sic] – mit reglementiertem Berufsabschluss | 1098 | 422, 4221 | CHF 14.00 | 60 min |
| Rythmische MassageTherapie [sic] – ohne reglementierten Berufsabschluss | 1098 | 213 | CHF 12.00 | 60 min |
| Sauerstoff Mehrschritt Therapie – ohne reglementierten Berufsabschluss | 1099 | 168 | CHF 12.50 | 120 min |
| Shiatsu – mit reglementiertem Berufsabschluss | 1100 | 415, 4151 | CHF 14.00 | 60 min |
| Shiatsu – ohne reglementierten Berufsabschluss | 1100 | 172 | CHF 12.00 | 60 min |
| Sophrologie – ohne reglementierten Berufsabschluss | 1102 | 174, 214 | CHF 12.50 | 60 min |
| Spiraldynamik – ohne reglementierten Berufsabschluss | 1210 | 500, 501 | CHF 12.50 | 50 min |
| Strukturelle Integration – mit reglementiertem Berufsabschluss | 1097 | 418, 4181 | CHF 14.00 | 60 min |
| Strukturelle Integration – ohne reglementierten Berufsabschluss | 1097 | 166 | CHF 12.00 | 60 min |
| Tanztherapie – mit reglementiertem Berufsabschluss | 1108 | 2311, 2312 | CHF 11.50 | 90 min |
| Tanztherapie – ohne reglementierten Berufsabschluss | 1108 | 184 | CHF 10.50 | 90 min |
| Therapeutische Sprachgestaltung – mit reglementiertem Berufsabschluss | 1202 | 2321, 2322 | CHF 11.50 | 60 min |
| Therapeutische Sprachgestaltung – ohne reglementierten Berufsabschluss | 1202 | 177 | CHF 10.50 | 60 min |
| Tomatis – ohne reglementierten Berufsabschluss | 1014 | 190 | CHF 10.00 | 90 min |
| Touch for Health – ohne reglementierten Berufsabschluss | 1115 | 191 | CHF 10.00 | 60 min |
| Trager Therapie – mit reglementiertem Berufsabschluss | 1117 | 423, 4231 | CHF 14.00 | 90 min |
| Trager Therapie – ohne reglementierten Berufsabschluss | 1117 | 192 | CHF 12.00 | 90 min |
| Wickel/Umschläge – mit reglementiertem Berufsabschluss | 1121 | 118, 1181 | CHF 12.00 | 90 min |
| Wickel/Umschläge – ohne reglementierten Berufsabschluss | 1121 | 204 | CHF 10.00 | 90 min |
| WS Basis Ausgleich – ohne reglementierten Berufsabschluss | 1122 | 206 | CHF 11.50 | 60 min |
| Yoga Therapie – mit reglementiertem Berufsabschluss | 1054 | 416, 4161 | CHF 14.00 | 60 min |
| Yoga Therapie – ohne reglementierten Berufsabschluss | 1054 | 88 | CHF 12.00 | 60 min |

---

### Physiotherapie (Tarif 312)

- **Einheitlicher Taxpunktwert:** Der kantonale Taxpunktwert für freischaffende Physiotherapeutinnen und -therapeuten ist einheitlich geregelt (seit 2016 gemäss Seitenbeschreibung; lastmod 26.06.2026) ([Tarif Physiotherapie](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/tarifliches/tarif-physiotherapeuten.html)).
- **Vertragsanschluss:** Um mit Versicherern abzurechnen, die diesen Verträgen angeschlossen sind, müssen Physiotherapeuten dem Vertrag mit **ASPI** oder **Physioswiss** beitreten. Ein Vertragsbeitritt ist unabhängig von einer Verbandsmitgliedschaft möglich ([Tarif Physiotherapie](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/tarifliches/tarif-physiotherapeuten.html)).
- **Abrechnungstarif:** Bei der Rechnungsstellung ist der **Tarif 312** zu verwenden ([Tarif Physiotherapie](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/tarifliches/tarif-physiotherapeuten.html)).

---

### Psychologische Psychotherapie (PPT)

- **Anordnungsmodell (OKP) seit 1. Juli 2022:** Psychologische Psychotherapeutinnen und -therapeuten können seit dem **1. Juli 2022** selbständig zulasten der Grundversicherung (OKP) tätig sein ([Psychologische Psychotherapie](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/tarifliches/psychologische-psychotherapie.html)).
- **Direkte Abrechnung (Tiers payant):** Bei kantonal provisorisch festgesetztem Tarif stellen Leistungserbringer ihre Leistungen direkt der CSS in Rechnung (elektronisch im XML-Standard gemäss Forum Datenaustausch, per E-Mail an `fax.scan.center@css.ch` oder per Post an CSS, Postfach 2550, 6002 Luzern). Die CSS prüft und bezahlt die Rechnung grundsätzlich innert **30 Tagen** (verlängert sich bei spezifischen Abklärungen) ([Psychologische Psychotherapie](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/tarifliches/psychologische-psychotherapie.html)).
- **Ärztliche Anordnung & Sitzungslimiten:** Die ärztliche Anordnung (vollständig ausgefülltes Formular «Anordnung psychologische Psychotherapie») ist bereits mit der ersten Rechnung einzureichen (CSS, Postfach 2550, 6002 Luzern oder `fax.scan.center@css.ch`). Pro ärztliche Anordnung übernimmt die Grundversicherung höchstens ([Psychologische Psychotherapie](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/tarifliches/psychologische-psychotherapie.html)):
  - **15 Abklärungs- und Therapiesitzungen**, oder
  - **10 Sitzungen** bei Krisenintervention oder Kurztherapie für Patientinnen und Patienten mit schweren Erkrankungen bei Neudiagnose oder in einer lebensbedrohlichen Situation.
  - Für eine weitere Anordnung ist ein Informationsaustausch zwischen anordnender ärztlicher und psychotherapeutischer Fachperson nötig ([Psychologische Psychotherapie](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/tarifliches/psychologische-psychotherapie.html)).
- **Fallbeurteilung ab der 30. Sitzung:** Wird die Therapie nach 30 Sitzungen fortgesetzt, muss das Formular «Antrag Fallbeurteilung» an den **Vertrauensärztlichen Dienst** (CSS, Postfach 2568, 6002 Luzern oder `avd.d@css.ch`) gesendet werden ([Psychologische Psychotherapie](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/tarifliches/psychologische-psychotherapie.html)).
- **Pflichtangaben auf der OKP-Rechnung:** Personalien & Versichertendaten der Klientin/des Klienten (Name, Vorname, Wohnadresse, Geschlecht, Geburtsdatum, Versicherten- und Sozialversicherungsnummer), ZSR-Nummer des Leistungserbringers, GLN-Nummer des verantwortlichen und des ausführenden Psychotherapeuten, ZSR- und GLN-Nummer des anordnenden Arztes, Behandlungszeitraum (von/bis), Behandlungsart (ambulant/stationär), Behandlungsgrund (Krankheit/Unfall/Schwangerschaft/Prävention/Geburtsgebrechen), ICD-10-Diagnosecode, Rechnungsnummer/-datum, Tarif, Positionsnummer, Positionstext, Anzahl, Taxpunkte, Taxpunktwert, Betrag, Datum der Leistung, Gesamtbetrag, Zahlungsinformationen (QR-Code Standard) ([Psychologische Psychotherapie](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/tarifliches/psychologische-psychotherapie.html)).
- **Personen in Weiterbildung:** Als Personen in Weiterbildung gelten: (1) Personen in akkreditierter Psychotherapie-Weiterbildung, (2) eidg. anerkannte Psychotherapeuten im dritten klinischen Jahr gemäss Art. 50c lit. b KVV, (3) Personen mit abgeschlossener postgradualer Weiterbildung ohne SIWF-Jahr gemäss Art. 50c lit. b KVV (gelten **2 Jahre** lang als in Weiterbildung). Vergütung erfolgt **unter Vorbehalt** (Patienten müssen informiert werden) und unter enger fachlicher Aufsicht. Ist eine OKP-anerkannte Fachperson bei der Sitzung anwesend, darf die Leistung nur **1×** verrechnet werden; die therapierende Person muss auf der Rechnung ersichtlich sein ([Psychologische Psychotherapie](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/tarifliches/psychologische-psychotherapie.html)).
- **Zusatzversicherung (VVG):**
  - **Kein Mischen von OKP und VVG:** Aufgrund des Tarifschutzes ist eine gemischte Vergütung aus Grund- und Zusatzversicherung nicht möglich. Eine CSS-Anerkennung in der Zusatzversicherung ist generell nur möglich, wenn in **keinem Kanton eine OKP-Zulassung** besteht ([Psychologische Psychotherapie](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/tarifliches/psychologische-psychotherapie.html)).
  - **ZSR-Pflicht ab 01.03.2025:** Seit dem **01.03.2025** ist eine **ZSR-Nummer für Psychotherapie VVG** (zu beantragen bei der SASIS AG) Voraussetzung ([Psychologische Psychotherapie](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/tarifliches/psychologische-psychotherapie.html)).
  - **Abrechnung (Tiers garant):** Rechnungen zulasten VVG werden immer an die Klientin / den Klienten gesendet; die versicherte Person prüft die Rechnung und reicht sie bei der CSS zur Rückerstattung ein. Pflichtangaben auf der VVG-Rechnung: Personalien/Versichertendaten des Klienten, Personalien des Leistungserbringers, Behandlung (von/bis), Behandlungsgrund, Rechnungsnummer/-datum, Bezeichnung/Betrag/Datum der Leistung, Gesamtbetrag ([Psychologische Psychotherapie](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/tarifliches/psychologische-psychotherapie.html)).

---

### Kostengutsprachen, Spezialitätenliste, Spezialleistungen und Zahnschäden

| Bereich | Kostengutsprache nötig? | Vorgaben, Tarife und Einreichungsweg | Quelle |
|---|---|---|---|
| **Kostengutsprache KVV Art. 71** (und Medikamente mit speziellen Bestimmungen) | **Ja** (vorgängig durch Ärztin/Arzt, Genehmigung abwarten) | Ermöglicht im begründeten Einzelfall Kostenübernahme ausserhalb des Standardkatalogs. Formular via vertrauensaerzte.ch an Vertrauensärztlichen Dienst (Tribschenstrasse 21, Postfach 2568, 6002 Luzern; HIN: `avd.d@css.ch`). | [Kostengutsprache KVV 71](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/formulare/kostengutsprache-kvv71.html) |
| **Befristete Arzneimittel (Spezialitätenliste / SL)** | **Ja** (maximal bis Befristungsdatum) | BAG kann Medikamente befristet in die SL aufnehmen (Art. 33 Abs. 3 KVG; definitiv erst bei erfüllten WZW-Kriterien). Bleibt die Limitation bei fixer oder erneut befristeter SL-Aufnahme unverändert, verlängert sich die Kostengutsprache automatisch (Bezug bei Arzt oder Apotheke möglich). Bei revidierter Zulassung / geänderter Limitation braucht es zwingend ein neues Gesuch. | [Befristete Arzneimittel](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/formulare/befristete-arzneimittel.html), [Pflege ambulant & stationär](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/prozesse-vorgehen/pflege-ambulant-stationaer.html) |
| **Dialyse** (Zentrums- & Heimdialyse) | **Nein** (seit 2018 Eigenabwicklung durch CSS) | Verordnungsformular Heimdialyse weiterhin nötig: an Lieferanten senden, Kopie an CSS, Abteilung Services LPDB, Postfach 2550, 6002 Luzern. Formular «Monatsabrechnung Infrastrukturkosten Heimdialyse» (PDF lokal fehlend). | [Dialyse](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/formulare/dialyse.html) |
| **Künstliche Ernährung** | **Nein** (seit 2018 Eigenabwicklung durch CSS) | Ausgefülltes CSS-Verordnungsformular direkt an den **Homecare Service** senden (PDF lokal fehlend). | [Künstliche Ernährung](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/formulare/kuenstliche-ernaehrung.html) |
| **Mechanische Heimventilation** | Formular erforderlich (seit 2018 Eigenabwicklung) | Kostenübernahme nach KVG und Anhängen. Bei Pflichtleistung Formular «Verordnung Heimventilation» an Vertrauensärztlichen Dienst (Postfach 2568, 6002 Luzern; HIN `avd.d@css.ch`) (PDF lokal fehlend). | [Mechanische Heimventilation](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/formulare/mechanische-heimventilation.html) |
| **Transplantation** | **Ja** (vorgängig bei geplanter Transplantation) | Seit 2018 Eigenabwicklung. Formular «Kostengutsprache Transplantation» an Vertrauensärztlichen Dienst (Postfach 2568, 6002 Luzern; HIN `avd.d@css.ch`). Bei **Lebendspender-Kosten** (z. B. Erwerbsausfall, Reisekosten): Formular «Erwerbsausfall Lebendspender» + Unterlagen an CSS, Leistungsprüfung Backoffice, Tribschenstrasse 21, 6002 Luzern (PDFs lokal fehlend). | [Transplantation](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/formulare/transplantation.html) |
| **Pflege ambulant & stationär** | Gemäss Merkblatt / Bedarfsmeldung | Administrativer Prüfprozess in zwei Merkblättern (PDFs lokal fehlend). Pflegeheime können Bedarfsmeldungen digital via `careCredit XML 4.5` senden. | [Pflege ambulant & stationär](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/prozesse-vorgehen/pflege-ambulant-stationaer.html), [Häufige Fragen EDI](https://www.css.ch/de/leistungserbringer/austausch/antworten-kontakt/faq.html) |
| **Zahnschaden / Zahnunfall** | Meldung & Kostenvoranschlag | Zahnarzt reicht Formular «Zahnschäden gemäss Grundversicherung» inkl. Kostenvoranschlag und Röntgenbildern online (Upload-Formular mit Kundennummer & Geburtsdatum, Google reCAPTCHA) oder per Post (CSS, Postfach 2550, 6002 Luzern) ein. **Gültiger Tarif:** SSO-Zahnarzttarif 96 mit **Taxpunktwert CHF 3.10**. **Dentotar ist für die Krankenkasse nicht gültig.** Patient muss den Unfallhergang zusätzlich separat melden («Unfall melden»). | [Zahnschaden-Meldung](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/prozesse-vorgehen/unfall-zahnschaden.html), [Zahnschaden melden](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/prozesse-vorgehen/unfall-zahnschaden/zahnschadenmeldung-upload.html) |

- **Gesetzliche Vorgaben zu Zahn- und Kieferbehandlungen (Grundversicherung):** Gemäss **Art. 31 KVG** i. V. m. **Art. 17–19 lit. b KLV** sind zahnärztliche Behandlungen grundsätzlich keine Pflichtleistung der Grundversicherung, ausser bei einer in der KLV abschliessend aufgeführten Grunderkrankung (bzw. bei versichertem Unfall). Gemäss **Art. 34 KVG** und Rechtsprechung zählen sämtliche Erkrankungen des Kauapparates, der Zähne, des Zahnhalteapparates sowie des **Kiefers** als zahnärztliche Behandlungen ([Zahnschaden-Meldung](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/prozesse-vorgehen/unfall-zahnschaden.html)).

---

### Qualität, VVG-Mehrleistungen und vernetzte Gesundheitsversorgung

- **Qualitätskooperationen (Kontakt: `qualitaet@css.ch`):** Die CSS prüft eigene Angebote/Services auf Nutzen (z. B. Lebensqualität, nachhaltige Verhaltensänderung) und kooperiert mit ([Qualität durch Dialog und Kooperationen](https://www.css.ch/de/leistungserbringer/partnerschaft/engagement/cooperations.html)):
  - **Swiss Sarcoma Network (SSN):** Interdisziplinäre Behandlungsmethoden für Patientinnen und Patienten mit Knochen- und Weichteiltumoren (CSS ist beigetreten).
  - **EQUAM-Stiftung:** Externe, unabhängige Qualitätsförderung, insbesondere bei Managed Care (CSS unterstützt Projekte in der Primärversorgung via Innovations-Gönnerschaft).
  - **VBHC Suisse:** Förderung von Value-Based-Health-Care-Initiativen zur Steigerung der Behandlungsqualität (Gönner-Vereinbarung der CSS).
- **Mehrleistungen VVG – 11 Grundsätze des SVV (von der FINMA anerkannt):** Die CSS hat alle akutsomatischen Spitalzusatzversicherungsverträge neu verhandelt und neue Verträge für ärztliche Mehrleistungen abgeschlossen. Für eine Abrechnung zulasten der Zusatzversicherung müssen Mehrleistungen eindeutig ausgewiesen sein und einen nachweisbaren quantitativen oder qualitativen Mehrwert gegenüber der OKP bieten. Die 11 Grundsätze ([Mehrleistungen VVG](https://www.css.ch/de/leistungserbringer/partnerschaft/engagement/mehrleistungen-vvg.html)):
  1. Vergleich mit OKP-Standards (inkl. Marktsicht wo nötig).
  2. Kategorisierung in drei Bereiche: klinische Leistungen, ärztliche Leistungen, Hotellerie/Komfort.
  3. Klare vertragliche Definition (erhebbar, bewertbar, nutzbar).
  4. Mehrleistungskatalog des Leistungserbringers zuhanden des einzelnen Versicherers als Basis für Bewertung, Abrechnung und Controlling.
  5. Vergütung ärztlicher Mehrleistungen auf Basis klarer Verträge (OKP-Leistung ist über stationäre/ambulante OKP-Tarife abgegolten).
  6. Bewertungskriterien werden durch die einzelnen Versicherer festgelegt.
  7. Fokus auf Patientennutzen (nicht ausschliesslich Mehrkosten).
  8. Klare Begründung bei Bewertungsunterschieden gleichwertiger Mehrleistungen.
  9. In der Regel paketbasierte Bewertung statt Einzelleistungen.
  10. Vergütung nur tatsächlich erbrachter Mehrleistungen/Pakete.
  11. Förderung von Innovationen mit Patientennutzen (z. B. «ambulant vor stationär»).
- **Vernetzte / integrierte Gesundheitsversorgung:** Um Versorgungsengpässe zu entschärfen und Qualität/Effizienz zu steigern, setzt die CSS auf vier Pfeiler: interdisziplinäre Vernetzung, Patientenzentrierung, Digitalisierung (z. B. elektronische Patientenakte, Plattform **Well**) und neue Anreizstrukturen. Beispiele sind **Gesundheitsnetzwerke**, **Well** und **Hospital at Home** ([Vernetzte Gesundheitsversorgung](https://www.css.ch/de/leistungserbringer/partnerschaft/engagement/vernetzte-gesundheitsversorgung.html)).

---

### Partner werden: Ärzte, Spitäler, Auslandkliniken und Patientendienstleistungen

- **Ärztenetzwerke & Multimed (Stand lastmod 21.04.2022):** Koordinierte Versorgung optimiert den Behandlungspfad (auch bei chronisch Kranken) und senkt Kosten, die als Prämienreduktionen an Versicherte weitergegeben werden. Fragen zur hausärztlichen Tätigkeit im Produkt **Multimed** richten Ärztinnen und Ärzte an das Multimed-Kontaktformular ([Ärzte](https://www.css.ch/de/leistungserbringer/partnerschaft/partner-werden/aerzte.html), [Kontaktformular Multimed](https://www.css.ch/de/leistungserbringer/partnerschaft/partner-werden/aerzte/kontakt-multimed.html)). *(Hinweis: Ein HMO-Modell wird auf `aerzte.html` nicht namentlich erwähnt.)*
- **Hausärzte / CSS-Hausarztliste (Stand lastmod 21.04.2022):**
  - Enthält überwiegend Grundversorger: **Allgemeine Innere Mediziner**, **praktische Ärzte** sowie **Kinder- und Jugendärzte** (laufend aktualisiert) ([Ärzte](https://www.css.ch/de/leistungserbringer/partnerschaft/partner-werden/aerzte.html)).
  - **Aufnahme:** Erfolgt automatisch über die Datenmeldung der **SASIS AG**, sobald eine aktive Registrierungsnummer vorliegt und überwiegend Grundversorgung ausgeübt wird. Institutionen wie Pflegeheime, Kliniken oder Spitäler können **nicht** auf die Hausarztliste; Voraussetzung ist eine eigene ZSR-Nummer oder die einer Gruppenpraxis ([Ärzte](https://www.css.ch/de/leistungserbringer/partnerschaft/partner-werden/aerzte.html)).
  - **Änderungen:** Adressänderungen sind direkt der **SASIS AG** zu melden (werden von CSS übernommen). Bei **Praxisaufgabe** ist das Hausarzt-Kontaktformular mit Grund und ggf. Nachfolger auszufüllen ([Ärzte](https://www.css.ch/de/leistungserbringer/partnerschaft/partner-werden/aerzte.html), [Kontaktformular Hausarzt](https://www.css.ch/de/leistungserbringer/partnerschaft/partner-werden/aerzte/kontakt-hausarzt.html)).
- **Zweitmeinungsarzt:** Die CSS koordiniert qualifizierte medizinische Zweitmeinungen. Dank digitalisierter Prozesse können Zweitmeinungsärzte alle Unterlagen schnell, kostenlos und datenschutzkonform einsehen ([Ärzte](https://www.css.ch/de/leistungserbringer/partnerschaft/partner-werden/aerzte.html)).
- **Spitäler & Rehabilitationskliniken:** Gemeinsame Koordination von Nachbehandlungen nach Spital- oder Reha-Aufenthalt. Vorteile für Partner: direkte Ansprechperson bei der CSS, kürzere Prüfzeiten für Reha-Gesuche bis hin zur **«stillschweigenden» Kostengutsprache**, vereinfachte Administration ([Rehabilitation & Partnerschaft](https://www.css.ch/de/leistungserbringer/partnerschaft/partner-werden/rehabilitation-und-partnerschaft.html)).
- **Auslandkliniken (Rehabilitation):** Die CSS kooperiert mit Rehabilitationskliniken im **süddeutschen Raum**, um Kapazitätsengpässe und lange Wartefristen in der Schweiz zu überbrücken. **Zusatzversicherte** Kundinnen und Kunden erhalten dadurch ein erweitertes Angebot im nahen Ausland zu einem konkurrenzfähigen Preis-Leistungs-Verhältnis ([Zusammenarbeit mit Auslandkliniken](https://www.css.ch/de/leistungserbringer/partnerschaft/partner-werden/auslandkliniken.html)).
- **Dienstleistungen für Patienten (für Leistungserbringer & Kooperationspartner):**
  - **Persönliche Patientenbegleitung:** Fachspezialistinnen und -spezialisten der CSS unterstützen Versicherte bei komplexen Situationen vor und nach dem Spitalaustritt (Heimkehr/Anschlusslösungen, Spitex und ambulante Therapien, Hilfsmittel und Finanzierung, Entlastung von Angehörigen). Bestehende Partnerschaften bestehen u. a. mit dem **Schweizer Paraplegiker-Zentrum Nottwil**, der **REHAB Basel**, der **Clienia Littenheid** und der **Clinica Hildebrand**. Kontakt für Leistungserbringer: `patientendienstleistungen@css.ch` ([Dienstleistungen für Ihre Patienten](https://www.css.ch/de/leistungserbringer/partnerschaft/partner-werden/patienten-dienstleistungen.html)).
  - **Gesundheitsangebote (Kooperationen):** Ergänzen die ärztliche Grundversorgung (ersetzen sie nicht), verbessern Compliance und entlasten durch Delegation. Aufnahmekriterien für Anbieter: marktreif (nicht nur Pilot), in der Schweiz und in mindestens einer Landessprache (DE/FR/IT) verfügbar, wissenschaftlich belegte Wirksamkeit, einfach zugänglich. **Ausgeschlossen:** Angebote, die bereits durch die Grundversicherung gedeckt oder für andere Versicherte kostenlos sind. CSS unterstützt bei Mitfinanzierung, Bekanntmachung und Imagesteigerung. Kontakt: `angebotsentwicklung@css.ch` ([Dienstleistungen für Ihre Patienten](https://www.css.ch/de/leistungserbringer/partnerschaft/partner-werden/patienten-dienstleistungen.html)).
  - **Gesundheitsheft (Kinder):** Zusammen mit Schweizer Kinderärzten entwickelt, herausgegeben von **pädiatrie schweiz** (Tipps zu Ernährung, Allergien, Unfallverhütung, Platz für Notizen bis zu Vorsorgeuntersuchungen). Die CSS unterstützt Produktion und Verteilung (1× jährlich in Spitälern, Kliniken, Kinderarztpraxen und durch Hebammen) ([Dienstleistungen für Ihre Patienten](https://www.css.ch/de/leistungserbringer/partnerschaft/partner-werden/patienten-dienstleistungen.html)).

---

### Veranstaltungen für Leistungserbringer

- **CSS Quality Award 2025:** Am **18. September 2025** am CSS-Hauptsitz in Luzern zum 4. Mal verliehen (4 Preisträger, 8 weitere Nominierte). Jury-Kriterien: Patientenzentriertheit, Zugänglichkeit, Wirksamkeit, Integriertheit, Effizienz; Sonderpreis Nachhaltigkeit: Nachhaltigkeit, Zukunftsfähigkeit, Innovation. Nächste Ausschreibung geplant im Jahr **2027** (Kontakt: `qualityaward@css.ch`) ([CSS Quality Award](https://www.css.ch/de/leistungserbringer/partnerschaft/veranstaltungen/2025-quality-award.html)):
  - **Preiskategorie «Optimales Versorgungsnetz»:** **Verein hospitales** (begleitet Spitäler beim Aufbau von Hospital-at-Home-Angeboten; Erfahrung u. a. Klinik Arlesheim und Kantonsspital Baselland).
  - **Preiskategorie «Exzellente Versorgung»:** **Interessengemeinschaft GLA:D® Schweiz** (evidenzbasierte Physiotherapie-Programme bei Knie-/Hüftarthrose und Rückenschmerzen mit nationalem Datenregister; in 6 Jahren bald 15'000 Teilnehmende in der Schweiz).
  - **Preiskategorie «Zukunftsprojekt»:** **Zentrum für Rehabilitation und Sportmedizin, Inselspital, Universitätsspital Bern** («hybrides kardiales Telerehabilitationsprogramm» bei Herz-Kreislauf-Erkrankungen mit Heimtrainings, Telefon- und Videokonsultationen).
  - **Sonderpreis «Nachhaltigkeit»:** **Luzerner Kantonsspital (LUKS)** (pflanzenbasierte Menülinie «Futura» in fünf Gastronomiebetrieben mit ausgewiesenem CO₂-Fussabdruck; 58% CO₂-Reduktion pro Portion).
- **5. CSS-Kongress 2024 («KI im Gesundheitswesen»):** Fand am **7. November 2024** auf dem Gurten in Bern mit rund 100 Teilnehmenden statt (Eröffnungsrede Philomena Colatrella; Referat Jörg Degen/Roche; Panel moderiert von Nicole Frank mit Dr. med. Werner Kübler, Dr. med. Katharina Gasser und Sanjay Singh). Schwerpunkte: Mehrwert durch Zusammenspiel von Mensch und KI, Skalierung von Pilotprojekten, Datenzugang, Regulierung/Datensicherheit/Verantwortung und direkter Einbezug von Kundinnen und Kunden ([5. CSS-Kongress: KI im Gesundheitswesen](https://www.css.ch/de/leistungserbringer/partnerschaft/veranstaltungen/2024-ki-im-gesundheitswesen.html)).

---

### Kontakte für Leistungserbringer (Übersicht)

| Anliegen / Zuständigkeit | Telefon / E-Mail / Adresse / Formular | Quelle |
|---|---|---|
| Allgemeine & fachliche Fragen Leistungserbringer | **0844 277 777** (Mo–Fr 8–18 Uhr) · [Kontaktformular Leistungserbringer](https://www.css.ch/de/leistungserbringer/partnerschaft/kontakt/kontaktformular.html) | [Leistungserbringer: Fragen Sie uns](https://www.css.ch/de/leistungserbringer/partnerschaft/kontakt.html), [Kontaktformular EDI](https://www.css.ch/de/leistungserbringer/austausch/antworten-kontakt/kontakt-edi.html) |
| EDI / Elektronischer Datenaustausch (nur technische Fragen) | **058 277 18 81** · [Kontaktformular EDI](https://www.css.ch/de/leistungserbringer/austausch/antworten-kontakt/kontakt-edi.html) · Testrechnungen melden: `projekte.edi@css.ch` | [Kontaktformular EDI](https://www.css.ch/de/leistungserbringer/austausch/antworten-kontakt/kontakt-edi.html), [Häufige Fragen EDI](https://www.css.ch/de/leistungserbringer/austausch/antworten-kontakt/faq.html) |
| Papierrechnungen Tiers payant | CSS, Kundenservice-Center, Postfach 2550, 6002 Luzern | [Leistungserbringer: Fragen Sie uns](https://www.css.ch/de/leistungserbringer/partnerschaft/kontakt.html) |
| Vertrauensärztlicher Dienst (KVV 71, Heimventilation, Transplantation, PPT Fallbeurteilung ab 30. Sitzung) | CSS, Vertrauensärztlicher Dienst, Tribschenstrasse 21, Postfach 2568, 6002 Luzern · HIN/E-Mail: `avd.d@css.ch` | [Kostengutsprache KVV 71](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/formulare/kostengutsprache-kvv71.html), [Psychologische Psychotherapie](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/tarifliches/psychologische-psychotherapie.html) |
| Psychologische Psychotherapie (OKP-Rechnungen & Anordnungen / allgemeine PPT-Fragen) | Post: CSS, Postfach 2550, 6002 Luzern · Scan-E-Mail: `fax.scan.center@css.ch` · Fragen: `info.psychotherapeuten@css.ch` | [Psychologische Psychotherapie](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/tarifliches/psychologische-psychotherapie.html) |
| Dialyse (Kopie Verordnungsformular Heimdialyse) | CSS, Abteilung Services LPDB, Postfach 2550, 6002 Luzern | [Dialyse](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/formulare/dialyse.html) |
| Transplantation (Erwerbsausfall Lebendspender) | CSS, Leistungsprüfung Backoffice, Tribschenstrasse 21, 6002 Luzern | [Transplantation](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/formulare/transplantation.html) |
| Zahnschaden-Meldung (Zahnarztpraxis) | [Online-Upload Zahnschaden](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/prozesse-vorgehen/unfall-zahnschaden/zahnschadenmeldung-upload.html) · Post: CSS, Postfach 2550, 6002 Luzern | [Zahnschaden-Meldung](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/prozesse-vorgehen/unfall-zahnschaden.html) |
| Tarif 590 / Komplementärmedizin | [Kontaktformular Komplementärmedizin](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/tarifliches/komplementaertherapeuten-tarif-590/kontakt.html) | [Komplementärtherapie Tarif 590](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/tarifliches/komplementaertherapeuten-tarif-590.html) |
| Tarif Physiotherapie (Tarif 312) | [Kontaktformular Physiotherapie](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/tarifliches/tarif-physiotherapeuten/kontakt.html) | [Tarif Physiotherapie](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/tarifliches/tarif-physiotherapeuten.html) |
| Hausarztliste / Multimed | [Kontaktformular Hausarztliste](https://www.css.ch/de/leistungserbringer/partnerschaft/partner-werden/aerzte/kontakt-hausarzt.html) · [Kontaktformular Multimed](https://www.css.ch/de/leistungserbringer/partnerschaft/partner-werden/aerzte/kontakt-multimed.html) | [Ärzte](https://www.css.ch/de/leistungserbringer/partnerschaft/partner-werden/aerzte.html) |
| Rehabilitation, Spitäler & Auslandkliniken | [Kontaktformular Rehabilitation](https://www.css.ch/de/leistungserbringer/partnerschaft/partner-werden/rehabilitation-und-partnerschaft/kontakt.html) | [Rehabilitation & Partnerschaft](https://www.css.ch/de/leistungserbringer/partnerschaft/partner-werden/rehabilitation-und-partnerschaft.html), [Auslandkliniken](https://www.css.ch/de/leistungserbringer/partnerschaft/partner-werden/auslandkliniken.html) |
| Qualität / Patientenbegleitung / Gesundheitsangebote / Quality Award | `qualitaet@css.ch` · `patientendienstleistungen@css.ch` · `angebotsentwicklung@css.ch` · `qualityaward@css.ch` | [Qualität](https://www.css.ch/de/leistungserbringer/partnerschaft/engagement/cooperations.html), [Patienten-Dienstleistungen](https://www.css.ch/de/leistungserbringer/partnerschaft/partner-werden/patienten-dienstleistungen.html), [Quality Award](https://www.css.ch/de/leistungserbringer/partnerschaft/veranstaltungen/2025-quality-award.html) |

---

### SwissHealth Ventures AG

- **Was SwissHealth Ventures ist:** Die **SwissHealth Ventures AG** ist ein Unternehmen der CSS Gruppe, wurde **2020** gegründet und investiert in Start-ups im Bereich Digital Health. Sie wird durch Mittel der CSS Gruppe finanziert – **100 Millionen Franken** stammen aus **Überschüssen aus dem Zusatzversicherungsgeschäft** – und arbeitet eng mit dem **CSS Institut** in Luzern zusammen ([Über uns – SwissHealth Ventures](https://www.css.ch/de/swisshealth-ventures/ueber-uns.html), [SwissHealth Ventures](https://www.css.ch/de/swisshealth-ventures.html)).
- **Was sie bietet:** Expertenwissen ohne Eingriff in die operative Arbeit, schlanke und agile Entscheidungsprozesse, starken Zugang zum Schweizer Gesundheitsmarkt sowie die Vertrauensbasis von rund **1,8 Millionen** Kundinnen und Kunden der CSS Gruppe ([Was wir bieten](https://www.css.ch/de/swisshealth-ventures/ueber-uns/bieten.html)).
- **Investment-Fokus & Rahmenbedingungen:**
  - **Volumen:** **CHF 0,5 bis 4 Millionen** pro Start-up (marktübliche Venture-Capital-Standards); Beteiligung meist **unter 20%** ([Unser Investment-Fokus](https://www.css.ch/de/swisshealth-ventures/investment-fokus.html)).
  - **Phase:** Wachstumsphase (**Series-A- und Series-B-Runden**); Gründung idealerweise mindestens 2–3 Jahre zurück, bereits Markteinführungen, zahlende Kunden und signifikantes Wachstum ([Unser Investment-Fokus](https://www.css.ch/de/swisshealth-ventures/investment-fokus.html)).
  - **Region:** Europäische Start-ups, deren Produkte und Leistungen für den Schweizer Gesundheitsmarkt relevant sind oder werden möchten ([Unser Investment-Fokus](https://www.css.ch/de/swisshealth-ventures/investment-fokus.html)).
  - **Vier Themenfelder:** (1) *Versichert sein* (digitale Krankenversicherung, Kommunikation/Marketing, Patient Rep. Outcomes, Unternehmensinfrastruktur, Digitalisierung/Effizienz), (2) *Gesund bleiben* (Fitness, Ernährung, Self-Tracking, mentale Gesundheit, unabhängiges Leben im Alter), (3) *Gesund werden* (Telemedizin, Online-Terminbuchungen, Früherkennung, Kommunikation mit Leistungserbringern), (4) *Mit Krankheit leben* (Chronicle Care [sic], Patientenüberwachung, Pflegekoordination, erweiterte Diagnose, spezifische Therapie) ([Unser Investment-Fokus](https://www.css.ch/de/swisshealth-ventures/investment-fokus.html)).
- **Team (Stand lastmod 02.11.2026) & Kontakt:** **Marc Dietrich** (Head of Corporate Venturing), **Markus Rommel** (Investment Principal), **Daniel Alzer** (Investment Manager). Kontakt: `shv@css.ch` oder Online-Formular [Get Funded](https://www.css.ch/de/swisshealth-ventures/investment-fokus/get-funded.html) ([Unser Team](https://www.css.ch/de/swisshealth-ventures/ueber-uns/team.html), [Über uns – SwissHealth Ventures](https://www.css.ch/de/swisshealth-ventures/ueber-uns.html)).

#### Portfolio-Unternehmen (17 Beteiligungen, Stand portfolio.html lastmod 25.09.2026)

| Unternehmen (Status) | Land · Gründung · Investment | Kurzbeschreibung (eine Zeile) & CSS-Bezug | Quelle |
|---|---|---|---|
| **Aepsy** | CH · 2020 · Sept. 2024 | End-to-End-Plattform zur Vermittlung passender psychologischer Betreuung (Fokus Selbstzahler-Bereich). | [Aepsy](https://www.css.ch/de/swisshealth-ventures/portfolio/aepsy.html) |
| **Calm/Storm** | AT · 2023 · 2025 | Wiener Frühphasen-VC-Fonds und Gründer-Netzwerk für digitale Lösungen zu Gesundheit und Wohlbefinden (u. a. Fruchtbarkeit, sexuelle/mentale Gesundheit, chronische Erkrankungen). | [Calm/Storm](https://www.css.ch/de/swisshealth-ventures/portfolio/calm-storm.html) |
| **DasLab** | DE · 2020 · 2023 (Pre-A) | Digitaler Zugang zu Labordiagnostik mit Probenentnahme zu Hause oder im Partnernetzwerk und digitaler Ergebnisübermittlung. | [DasLab](https://www.css.ch/de/swisshealth-ventures/portfolio/das-lab.html) |
| **deepc** | DE · 2019 · Juni 2024 (A2) | KI-Plattform zur Integration und Verwaltung radiologischer KI-Lösungen in medizinischen Arbeitsabläufen von Spitälern. | [deepc](https://www.css.ch/de/swisshealth-ventures/portfolio/deepc.html) |
| **Entyre** | DE · 2018 · 2023 (Series A) | Betreibt in der Schweiz die Spitex «Pflegewegweiser», stellt pflegende Angehörige an, entlohnt und schult sie. | [Entyre](https://www.css.ch/de/swisshealth-ventures/portfolio/entyre.html) |
| **Flow Neuroscience** | SE · 2015 · 2021 (Series A, Co-Lead) | Digitale, nicht-medikamentöse Depressionstherapie aus Gehirnstimulations-Headset und Verhaltenstherapie-App (zu Hause oder fachlich begleitet). | [Flow Neuroscience](https://www.css.ch/de/swisshealth-ventures/portfolio/flow-neuroscience.html) |
| **Heal Capital** | DE · 2023 · 2023 (Fonds II) | Europäischer Health-Tech-VC-Fonds (Früh- bis Wachstumsphase; erstes Fondsinvestment von SHV; 17 aktive Beteiligungen, 1 Exit per lastmod 03.07.2025). | [Heal Capital](https://www.css.ch/de/swisshealth-ventures/portfolio/heal-capital.html) |
| **Heartbeat Medical** | DE · 2014 · 2022 | Plattform, die Patient-Reported Outcomes (PROs) mit klinischen Daten für Spitäler, kantonale Qualitätssicherung und qualitätszentrierte Vergütungsmodelle verknüpft. | [Heartbeat Medical](https://www.css.ch/de/swisshealth-ventures/portfolio/heartbeat-medical.html) |
| **Hemi Health** | DK · 2023 · 2025 | Spezialisierte Kliniken und digitale Plattform (App/Video) zur Behandlung von Migräne, chronischen Kopfschmerzen, Gehirnerschütterungen und Schleudertraumata. | [Hemi Health](https://www.css.ch/de/swisshealth-ventures/portfolio/hemi.html) |
| **Humanoo** *(Exited)* | DE · 2015 · 2021 (Series B, Lead, 10 Mio. USD) | Plattform für digitales Gesundheitsmanagement (Fitness, Physio, Yoga, Achtsamkeit, Schlaf, Ernährung); **Basis der CSS-Belohnungs-App active365** (bis CHF 400/Jahr). | [Humanoo](https://www.css.ch/de/swisshealth-ventures/portfolio/humanoo.html) |
| **Inne** | DE · 2016 · 2026 | Speichelbasierter Progesteron-Zyklus-Tracker für hormonfreie Verhütung, Kinderwunsch sowie Begleitung in Perimenopause und Menopause. | [Inne](https://www.css.ch/de/swisshealth-ventures/portfolio/inne.html) |
| **Kranus Health** | DE · 2015 · 2023 (Series A, Co-Lead) | Digitale Therapien für Männergesundheit/Urologie, u. a. Apps «Kranus Edera» (erektile Dysfunktion) und «Kranus Lutera». | [Kranus Health](https://www.css.ch/de/swisshealth-ventures/portfolio/kranus.html) |
| **Lyfegen** | CH · 2018 · Nov. 2024 | Digitale Plattform für Simulation und Verwaltung von Medikamentenrabatt-Verträgen zwischen Pharma und Versicherern (39 zahlende Kunden, davon 8 Schweizer Krankenversicherer, Stand lastmod 15.01.2026). | [Lyfegen](https://www.css.ch/de/swisshealth-ventures/portfolio/lyfegen.html) |
| **Marta** | DE · 2020 · 2023 | Digitale Vermittlungs- und Verwaltungsplattform für Betreuungskräfte und Pflegebedürftige in Deutschland (Hygiene, Mobilität, Ernährung, Haushalt). | [Marta](https://www.css.ch/de/swisshealth-ventures/portfolio/marta.html) |
| **OnlineDoctor** *(Exited)* | CH · 2016 · 2020 (Series A, Lead, ~5,5 Mio. CHF) | Webbasierte Teledermatologie mit fachärztlicher Hautbeurteilung durch Schweizer Hautärzte innert 48 Stunden; **bei der CSS als «Online Haut-Check» verankert**. | [OnlineDoctor](https://www.css.ch/de/swisshealth-ventures/portfolio/online-doctor.html) |
| **Oska Health** | DE · 2022 · 2026 | Hybrides Therapiemodell (Arzttermine, Beratung, Video, Chat, App; zertifiziertes Medizinprodukt) für chronisch Kranke (Nierengesundheit, Diabetes, Bluthochdruck). | [Oska Health](https://www.css.ch/de/swisshealth-ventures/portfolio/oska.html) |
| **Pregnolia** | CH · 2016 · 2020 (Series A, 4,2 Mio. CHF) | ETH-Spin-off mit Gerät zur präzisen Messung des Gebärmutterhalses zur Einschätzung des Frühgeburtsrisikos. | [Pregnolia](https://www.css.ch/de/swisshealth-ventures/portfolio/pregnolia.html) |

---

### Kampagnen-Seiten: CSS Coin Onboarding und CSS File Transfer

- **CSS Coin (Onboarding-Seite, abgerufen 4.12.2026, lastmod leer):**
  - **Prinzip & Wert:** Mit der CSS Coin-App bezahlen Versicherte per QR-Code bei über **1'500 Partnern** in der Schweiz und sparen **30%**. **1 CSS Coin kostet CHF 0.70** und hat einen Wert von **CHF 1.00** (Differenz von der CSS Holding AG finanziert) ([CSS Coin nutzen](https://www.css.ch/de/kampagne/coin-onboarding.html)).
  - **Teilnahmebedingungen:** Mindestalter **16 Jahre**, Zusatzversicherung der CSS Versicherung AG (Kranken- oder Sachversicherung) mit mindestens **1 Jahr Laufzeit**, Smartphone ab **iOS 15** oder **Android 9.0** ([CSS Coin nutzen](https://www.css.ch/de/kampagne/coin-onboarding.html)).
  - **Pakete & jährliche Limiten:** Aufladepakete zu **50, 150 oder 250 Coins** (Zahlung mit Twint, Kreditkarte, PayPal, PFPay; Kauf in der App oder im Gesundheits-Shop enjoy365). Maximal **500 Coins pro Jahr** → bis zu **CHF 150 Ersparnis pro Jahr**. Mit Mitgliedschaft im **CSS Verein** zusätzlich **10% Rabatt** auf CSS Coins und im enjoy365 Shop → bis zu **CHF 200 Ersparnis pro Jahr** ([CSS Coin nutzen](https://www.css.ch/de/kampagne/coin-onboarding.html)).
  - **Gültigkeit, Rückerstattung & Login:** Coins sind persönlich, nicht übertragbar und nicht umtauschbar. Sie gelten ab Kauf bis **Ende des Folgejahres**; danach werden nicht eingelöste Coins automatisch zum Kaufbetrag auf das in der App hinterlegte IBAN-Konto zurückerstattet. Bereits gekaufte Coins bleiben bis Ablauf gültig. Für die CSS Coin-App ist ein separates Login (nicht myCSS; bestehendes enjoy365-Konto nutzbar) mit Kundennummer (auf Versicherungskarte), E-Mail und Smartphone nötig ([CSS Coin nutzen](https://www.css.ch/de/kampagne/coin-onboarding.html)).
  - **Betrieb & Kontakt:** enjoy365.ch und CSS Coin werden im Auftrag der CSS durch die **Health Service 365 AG** (Tochtergesellschaft der Nishcom AG) betrieben; die Rechnungsstellung erfolgt über die Health Service 365 AG. Support: `info@css-coin.ch`. Partner-Bewerbung über `https://css-coin.ch/partner` ([CSS Coin nutzen](https://www.css.ch/de/kampagne/coin-onboarding.html)).
- **CSS File Transfer (Stand lastmod 25.09.2026):**
  - Kostenloser Service für **Behörden und Ämter** zum sicheren, verschlüsselten digitalen Empfang von CSS-Dokumenten (Rechnungen, Policen und weitere Dokumente) als **PDF** plus **JSON-Metadaten** (z. B. Versicherten- oder AHV-Nummer zur automatischen Dossierzuordnung). Abruf manuell per Login oder automatisiert via Schnittstelle (API). Kontakt zur Anbindung: `affinity@css.ch` (Hinweis auf Tippfehler `affintiy@css.ch` im Support-Absatz der Seite) ([Dokumente digital empfangen](https://www.css.ch/de/kampagne/file-transfer.html)).

---

## Typische Kundenfragen

### Fragen von Kundinnen und Kunden

**F: Warum hat die CSS die Rechnung meines Alternativtherapeuten abgelehnt oder nicht voll bezahlt?**
A: Dafür gibt es mehrere häufige Gründe: Entweder ist die Therapeutin oder der Therapeut nicht (mehr) bei der CSS anerkannt – z. B. fehlt bei Neuregistrierungen seit dem 1.1.2024 ein reglementierter Berufsabschluss oder bei Osteopathen seit dem 1.2.2025 die kantonale Berufsausübungsbewilligung –, oder die Rechnung wurde nicht korrekt nach dem verbindlichen Tarif 590 gestellt. Zudem vergütet die CSS nur bis zu den festgelegten Höchstpreisen pro 5 Minuten und innerhalb der zulässigen Behandlungsdauer; verlangt die Praxis mehr, tragen Sie die Differenz selbst ([Komplementärtherapie Anerkennung und Vergütung](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/tarifliches/komplementaertherapeuten-tarif-590.html), [Preis und zulässige Behandlungsdauer PDF](https://www.css.ch/content/dam/css/de/documents/leistungserbringer/alternativmedizin/stundenansatz-d.pdf)).

**F: Welche Komplementärtherapeuten sind bei der CSS anerkannt?**
A: Seit dem 1. Januar 2024 anerkennt die CSS neu nur noch Therapeutinnen und Therapeuten mit einem reglementierten Berufsabschluss (eidg. Diplom OdA AM/KT/Artecura, Branchenzertifikat OdA KT, Branchenzertifikat + EMR-Berufspraxisjahre OdA Artecura, Zertifikat OdA AM, eidg. Fachausweis Med. Masseur/FA SRK oder Bachelor/Master in Osteopathie), ausser für anerkannte Methoden ohne entsprechenden Abschluss. Wer bereits am 31.12.2023 anerkannt war, geniesst bei ununterbrochener EMR-Registrierung eine Übergangsfrist bis am 31.12.2039 ([Komplementärtherapie Anerkennung und Vergütung](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/tarifliches/komplementaertherapeuten-tarif-590.html), [Preis und zulässige Behandlungsdauer PDF](https://www.css.ch/content/dam/css/de/documents/leistungserbringer/alternativmedizin/stundenansatz-d.pdf)).

**F: Mein Osteopath verlangt mehr als die CSS bezahlt – darf er das?**
A: Ja, Therapeutinnen und Therapeuten dürfen ihre eigenen Tarife verrechnen. Die CSS vergütet jedoch maximal die festgelegten Höchstpreise pro 5 Minuten (bei Osteopathie je nach Abschluss CHF 14.50, CHF 16.00 oder CHF 18.00 pro 5 Minuten bei maximal 45 Minuten pro Behandlung). Ihre Osteopathin bzw. Ihr Osteopath ist verpflichtet, Sie über anfallende Selbstkosten aufzuklären ([Komplementärtherapie Anerkennung und Vergütung](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/tarifliches/komplementaertherapeuten-tarif-590.html), [Preis und zulässige Behandlungsdauer PDF](https://www.css.ch/content/dam/css/de/documents/leistungserbringer/alternativmedizin/stundenansatz-d.pdf)).

**F: Was muss mein Osteopath seit 2025 erfüllen, damit die CSS weiter zahlt?**
A: Wer in der Schweiz selbständig als Osteopathin oder Osteopath arbeitet, braucht spätestens seit dem 1. Februar 2025 eine kantonale Berufsausübungsbewilligung des Kantons, in dem die Praxis liegt. Fehlt diese Bewilligung, endet die CSS-Anerkennung automatisch ([Komplementärtherapie Anerkennung und Vergütung](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/tarifliches/komplementaertherapeuten-tarif-590.html)).

**F: Was ist eine Kostengutsprache nach Artikel 71 KVV?**
A: Mit einer Kostengutsprache nach Art. 71 KVV kann die Krankenkasse in begründeten Einzelfällen ausnahmsweise auch Behandlungen oder Medikamente mit speziellen Bestimmungen übernehmen, die nicht im Standardkatalog enthalten sind. Dafür muss Ihre Ärztin oder Ihr Arzt vor der Behandlung ein Gesuch beim Vertrauensärztlichen Dienst der CSS einreichen und die Genehmigung abwarten ([Kostengutsprache KVV 71](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/formulare/kostengutsprache-kvv71.html)).

**F: Mein Medikament ist nur befristet auf der Spezialitätenliste – brauche ich nach Ablauf eine neue Kostengutsprache?**
A: Wenn das BAG das Medikament nach Ablauf der Befristung definitiv oder erneut befristet auf der Spezialitätenliste belässt und sich die Limitation nicht ändert, verlängert sich Ihre Kostengutsprache automatisch – Sie müssen nichts unternehmen und können das Medikament weiter bei Arzt oder Apotheke beziehen. Ändert oder revidiert das BAG hingegen die Zulassung bzw. Limitation, ist zwingend eine neue Kostengutsprache nötig ([Befristete Arzneimittel](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/formulare/befristete-arzneimittel.html), [Pflege ambulant & stationär](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/prozesse-vorgehen/pflege-ambulant-stationaer.html)).

**F: Kann mein Arzt oder mein Spital die Rechnung direkt an die CSS schicken?**
A: Ja, die CSS unterstützt die direkte Abrechnung im System «Tiers payant», insbesondere auch elektronisch über EDI. Voraussetzung ist, dass der Leistungserbringer elektronisch angebunden ist und mindestens Ihre CSS-Kundennummer, AHV-Nummer oder Versichertenkarten-Nummer angibt. Bei bestimmten Leistungen – etwa psychologischer Psychotherapie über die Zusatzversicherung (VVG) – gilt hingegen das System «Tiers garant»: Sie erhalten die Rechnung selbst und reichen sie der CSS ein ([Häufige Fragen EDI](https://www.css.ch/de/leistungserbringer/austausch/antworten-kontakt/faq.html), [Psychologische Psychotherapie](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/tarifliches/psychologische-psychotherapie.html)).

**F: Auf meiner Arztrechnung steht jetzt TARDOC statt TARMED – ist das korrekt?**
A: Ja. Seit dem 1. Januar 2026 gilt in der Schweiz das neue Gesamttarifsystem für ambulante ärztliche Leistungen mit dem Einzelleistungstarif TARDOC und den Ambulanten Pauschalen. TARMED wurde per 31.12.2025 abgelöst und darf für Behandlungen ab 2026 nicht mehr verwendet werden ([Gesamttarifsystem für ambulante Leistungen](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/tarifliches/gesamttarifsystem.html)).

**F: Ich habe noch eine alte Arztrechnung von 2025 mit TARMED – wird die noch bezahlt?**
A: Ja. Behandlungen vor 2026 müssen weiterhin nach TARMED abgerechnet werden und können bis spätestens 31. Dezember 2030 eingereicht werden. Nach diesem Datum bestehen keine Ansprüche mehr für Behandlungen bis Ende 2025 ([Gesamttarifsystem für ambulante Leistungen](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/tarifliches/gesamttarifsystem.html)).

**F: Warum wurde eine Rechnung meines Arztes von der CSS zurückgewiesen?**
A: Die CSS prüft ambulante Rechnungen unter anderem auf Mengen- und Zeitlimiten, Kumulationsverbote, Doppelzahlungen, korrekte Preise, UVG/IVG-Zuständigkeit, Nichtpflichtleistungen sowie vollständige Angaben zu Diagnose, Fachbereich, Körperseite und Bezugsziffer. Auch eine unerlaubte Kombination von TARDOC und Ambulanten Pauschalen innerhalb derselben Behandlung führt zur Rückweisung; die Praxis erhält jeweils eine Begründung mit Rückweisungscode ([Gesamttarifsystem für ambulante Leistungen](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/tarifliches/gesamttarifsystem.html)).

**F: Wie wird psychologische Psychotherapie über die Grundversicherung bezahlt?**
A: Seit dem 1. Juli 2022 können psychologische Psychotherapeuten mit ärztlicher Anordnung selbständig über die Grundversicherung abrechnen (bei kantonal provisorischem Tarif direkt an die CSS). Pro ärztliche Anordnung übernimmt die CSS höchstens 15 Abklärungs- und Therapiesitzungen (oder 10 Sitzungen bei Krisenintervention/Kurztherapie bei schwerer Neudiagnose oder lebensbedrohlicher Situation). Soll die Therapie nach 30 Sitzungen weitergehen, braucht es einen Antrag auf Fallbeurteilung beim Vertrauensärztlichen Dienst ([Psychologische Psychotherapie](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/tarifliches/psychologische-psychotherapie.html)).

**F: Zahlt meine Zusatzversicherung, wenn mein Psychotherapeut bereits über die Grundversicherung abrechnen darf?**
A: Nein. Aufgrund des Tarifschutzes dürfen psychotherapeutische Leistungen nicht aus Grund- und Zusatzversicherung gemischt werden. Eine CSS-Anerkennung in der Zusatzversicherung ist generell nur möglich, wenn die Therapeutin oder der Therapeut in keinem Kanton eine Grundversicherungs-Zulassung (OKP) hat und ab 1.3.2025 über eine ZSR-Nummer für Psychotherapie VVG verfügt ([Psychologische Psychotherapie](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/tarifliches/psychologische-psychotherapie.html)).

**F: Ich bin bei einer Psychotherapeutin in Weiterbildung – übernimmt die CSS das?**
A: Leistungen von Personen in Weiterbildung (z. B. akkreditierte Weiterbildung, drittes klinisches Jahr oder zwei Jahre nach postgradualem Abschluss ohne SIWF-Jahr) werden unter Vorbehalt und unter enger fachlicher Aufsicht vergütet; Sie müssen über diesen Vorbehalt informiert werden. Ist zusätzlich eine OKP-anerkannte Fachperson anwesend, darf die Sitzung nur einmal verrechnet werden ([Psychologische Psychotherapie](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/tarifliches/psychologische-psychotherapie.html)).

**F: Ich hatte einen Zahnunfall – was muss ich tun und was macht der Zahnarzt?**
A: Sie müssen der CSS den Unfallhergang melden (über die Formulare unter «Unfall melden»). Ihre Zahnarztpraxis füllt zusätzlich das Formular «Zahnschäden gemäss Grundversicherung» aus und reicht es mit Röntgenbildern und Kostenvoranschlag online oder per Post bei der CSS ein. Wichtig: Für die Krankenkasse gilt nur der SSO-Zahnarzttarif 96 mit Taxpunktwert CHF 3.10 – der Tarif Dentotar ist nicht gültig ([Zahnschaden-Meldung](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/prozesse-vorgehen/unfall-zahnschaden.html)).

**F: Übernimmt die Grundversicherung Behandlungen am Kiefer?**
A: Grundsätzlich sind zahnärztliche Behandlungen nach Art. 31 KVG und Art. 17–19 lit. b KLV keine Pflichtleistung der Grundversicherung, ausser im Zusammenhang mit einer in der KLV aufgeführten Grunderkrankung. Nach Art. 34 KVG und gültiger Rechtsprechung gelten auch sämtliche Erkrankungen des Kiefers, des Kauapparates und des Zahnhalteapparates als zahnärztliche Behandlungen ([Zahnschaden-Meldung](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/prozesse-vorgehen/unfall-zahnschaden.html)).

**F: Braucht es für Dialyse, künstliche Ernährung, Heimventilation oder eine Transplantation eine Kostengutsprache?**
A: Für Zentrums-/Heimdialyse und künstliche Ernährung verzichtet die CSS seit 2018 auf ein vorgängiges Kostengutsprache-Gesuch – es genügt das ausgefüllte Verordnungsformular (bei künstlicher Ernährung direkt an den Homecare Service; bei Heimdialyse an den Lieferanten plus Kopie an die CSS). Bei mechanischer Heimventilation (KVG-Pflichtleistung) geht das Verordnungsformular an den Vertrauensärztlichen Dienst, und bei einer geplanten Transplantation ist vorgängig das Formular «Kostengutsprache Transplantation» nötig ([Dialyse](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/formulare/dialyse.html), [Künstliche Ernährung](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/formulare/kuenstliche-ernaehrung.html), [Mechanische Heimventilation](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/formulare/mechanische-heimventilation.html), [Transplantation](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/formulare/transplantation.html)).

**F: Werden Kosten wie Erwerbsausfall oder Reisekosten eines Lebendspenders übernommen?**
A: Falls bei einer Transplantation Spenderkosten wie Erwerbsausfall oder Reisekosten anfallen, kann dafür das Formular «Erwerbsausfall Lebendspender» zusammen mit den nötigen Unterlagen beim Leistungsprüfung Backoffice der CSS in Luzern eingereicht werden ([Transplantation](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/formulare/transplantation.html)).

**F: Kann ich meine Rehabilitation auch im nahen Ausland machen?**
A: Die CSS arbeitet mit Rehabilitationskliniken im süddeutschen Raum zusammen, um lange Wartefristen in der Schweiz zu überbrücken. Dieses erweiterte Angebot gilt für zusatzversicherte Kundinnen und Kunden ([Zusammenarbeit mit Auslandkliniken](https://www.css.ch/de/leistungserbringer/partnerschaft/partner-werden/auslandkliniken.html)).

**F: Was ist die persönliche Patientenbegleitung der CSS nach einem Spitalaufenthalt?**
A: Bei komplexen Situationen oder umfangreicher Nachbehandlung unterstützt eine Fachperson der CSS Sie und Ihr Spital vor und nach dem Austritt – etwa bei Fragen zur Heimkehr, Spitex, ambulanten Therapien, Hilfsmitteln und Entlastung der Angehörigen. Die CSS arbeitet dafür eng mit Ärztinnen und Spitälern zusammen, unter anderem mit dem Schweizer Paraplegiker-Zentrum Nottwil, REHAB Basel, Clienia Littenheid und Clinica Hildebrand ([Dienstleistungen für Ihre Patienten](https://www.css.ch/de/leistungserbringer/partnerschaft/partner-werden/patienten-dienstleistungen.html), [Rehabilitation & Partnerschaft](https://www.css.ch/de/leistungserbringer/partnerschaft/partner-werden/rehabilitation-und-partnerschaft.html)).

**F: Warum kann ich im Hausarztmodell kein Spital als Hausarzt wählen?**
A: Auf der Liste der CSS-anerkannten Hausärzte stehen überwiegend Grundversorger (Allgemeine Innere Mediziner, praktische Ärzte, Kinder- und Jugendärzte) mit eigener ZSR-Nummer oder Gruppenpraxis-ZSR. Institutionen wie Spitäler, Kliniken oder Pflegeheime können nicht auf die Hausarztliste aufgenommen werden ([Ärzte](https://www.css.ch/de/leistungserbringer/partnerschaft/partner-werden/aerzte.html)).

**F: Investiert die CSS meine Grundversicherungsprämien über SwissHealth Ventures in Start-ups?**
A: Nein. Die 100 Millionen Franken, mit denen die SwissHealth Ventures AG in Digital-Health-Start-ups investiert, stammen laut CSS aus Überschüssen aus dem Zusatzversicherungsgeschäft ([Über uns – SwissHealth Ventures](https://www.css.ch/de/swisshealth-ventures/ueber-uns.html)).

**F: Was haben OnlineDoctor, active365 oder Pflegewegweiser mit der CSS zu tun?**
A: SwissHealth Ventures (die Venture-Gesellschaft der CSS Gruppe) hat in diese Unternehmen investiert: OnlineDoctor (inzwischen Exited) ist bei der CSS als «Online Haut-Check» verankert, Humanoo (inzwischen Exited) bildet die technische Basis der CSS-Belohnungs-App active365 (bis CHF 400 pro Jahr), und das Pflege-Start-up Entyre betreibt in der Schweiz die Spitex «Pflegewegweiser» für pflegende Angehörige ([OnlineDoctor](https://www.css.ch/de/swisshealth-ventures/portfolio/online-doctor.html), [Humanoo](https://www.css.ch/de/swisshealth-ventures/portfolio/humanoo.html), [Entyre](https://www.css.ch/de/swisshealth-ventures/portfolio/entyre.html)).

**F: Wie funktioniert der CSS Coin und was passiert, wenn ich meine Coins nicht aufbrauche?**
A: Mit der CSS Coin-App kaufen Zusatzversicherte (ab 16 Jahren, mind. 1 Jahr Laufzeit) bis zu 500 Coins pro Jahr mit 30% Rabatt (1 Coin kostet CHF 0.70 und hat CHF 1 Wert; mit CSS Verein zusätzlich 10% Rabatt, bis CHF 200 Ersparnis pro Jahr) und zahlen per QR-Code bei über 1'500 Partnern. Coins gelten bis Ende des Folgejahres; nicht genutzte Coins werden danach automatisch zum Kaufbetrag auf Ihr hinterlegtes IBAN-Konto zurückerstattet ([CSS Coin nutzen](https://www.css.ch/de/kampagne/coin-onboarding.html)).

### Fragen von Leistungserbringern (Kurzblock)

**F: Wie binde ich meine Praxis für den elektronischen Datenaustausch (EDI) an die CSS an?**
A: Lassen Sie Ihre Software durch Ihren Softwarepartner konfigurieren, schliessen Sie sich an MediData oder medidoc an und senden Sie ca. 5 Testrechnungen im Test-Modus an die Test-GLN `2099988870314` (produktive GLN CSS: `7601003001082`). Informieren Sie danach das EDI-Team per E-Mail an `projekte.edi@css.ch`; bei technischen Fragen hilft `058 277 18 81` ([Onboarding](https://www.css.ch/de/leistungserbringer/austausch/datenaustausch/anbindung.html), [Häufige Fragen EDI](https://www.css.ch/de/leistungserbringer/austausch/antworten-kontakt/faq.html)).

**F: Bis wann akzeptiert die CSS noch Rechnungen im Format generalInvoice XML 4.5?**
A: Das End of Life für `generalInvoice XML 4.5` ist der 30. Juni 2027. Danach werden neue Leistungsrechnungen nur noch in `generalInvoice XML 5.0` (aktiv seit 1.1.2026) akzeptiert; Stornos und Mahnungen in XML 4.5 bleiben nur für ursprünglich in XML 4.5 eingereichte Rechnungen möglich ([Standards beim Datenaustausch](https://www.css.ch/de/leistungserbringer/austausch/datenaustausch/standards.html), [Häufige Fragen EDI](https://www.css.ch/de/leistungserbringer/austausch/antworten-kontakt/faq.html)).

**F: Wie komme ich als Ärztin auf die CSS-Hausarztliste oder werde Partner für Multimed?**
A: Für die Hausarztliste übernimmt die CSS Ihre Daten automatisch von der SASIS AG, sobald Sie eine aktive Registrierungsnummer (eigene oder Gruppenpraxis-ZSR) haben und überwiegend als Grundversorgerin tätig sind; Adressänderungen melden Sie ebenfalls an die SASIS AG. Für Fragen zur hausärztlichen Tätigkeit im Produkt Multimed oder bei Praxisaufgabe nutzen Sie das jeweilige Online-Kontaktformular der CSS ([Ärzte](https://www.css.ch/de/leistungserbringer/partnerschaft/partner-werden/aerzte.html)).

**F: Welchen Tarif muss ich als freischaffender Physiotherapeut verwenden?**
A: Sie müssen dem Vertrag mit ASPI oder Physioswiss beitreten (auch ohne Verbandsmitgliedschaft möglich) und bei der Rechnungsstellung den Tarif 312 verwenden ([Tarif Physiotherapie](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/tarifliches/tarif-physiotherapeuten.html)).

**F: Wie kann mein Spital eine «stillschweigende» Kostengutsprache für Rehabilitationen erhalten?**
A: Im Rahmen einer vertieften Partnerschaft mit Spitälern und Rehabilitationskliniken bietet die CSS eine direkte Ansprechperson und kürzere Prüfzeiten bis hin zur stillschweigenden Kostengutsprache. Kontaktieren Sie die CSS über das Kontaktformular «Rehabilitation & Partnerschaft» ([Rehabilitation & Partnerschaft](https://www.css.ch/de/leistungserbringer/partnerschaft/partner-werden/rehabilitation-und-partnerschaft.html)).

**F: Wann findet der nächste CSS Quality Award statt?**
A: Der 4. CSS Quality Award wurde am 18. September 2025 verliehen. Die nächste Ausschreibung ist für das Jahr 2027 geplant; Fragen beantwortet `qualityaward@css.ch` ([CSS Quality Award](https://www.css.ch/de/leistungserbringer/partnerschaft/veranstaltungen/2025-quality-award.html)).

**F: Wie kann sich unser Digital-Health-Start-up bei SwissHealth Ventures um eine Finanzierung bewerben?**
A: Wenn Ihr europäisches Start-up in der Wachstumsphase (Series A/B, idealerweise 2–3 Jahre alt, erste zahlende Kunden) liegt und Synergien mit der CSS Gruppe bietet (Ticketgrösse CHF 0,5 bis 4 Mio., Beteiligung meist unter 20%), können Sie über das Online-Formular «Get Funded» oder per E-Mail an `shv@css.ch` Kontakt aufnehmen ([Unser Investment-Fokus](https://www.css.ch/de/swisshealth-ventures/investment-fokus.html), [Über uns – SwissHealth Ventures](https://www.css.ch/de/swisshealth-ventures/ueber-uns.html)).

**F: Wie biete ich der CSS eine Kooperation für ein digitales Gesundheitsangebot an?**
A: Ihr Angebot muss marktreif, in der Schweiz und in mindestens einer Landessprache (DE/FR/IT) verfügbar sowie wissenschaftlich belegt wirksam sein und darf nicht bereits durch die Grundversicherung gedeckt oder für andere Versicherte kostenlos sein. Senden Sie Ihre Anfrage mit den geforderten Angaben an `angebotsentwicklung@css.ch` ([Dienstleistungen für Ihre Patienten](https://www.css.ch/de/leistungserbringer/partnerschaft/partner-werden/patienten-dienstleistungen.html)).

---

## Abläufe und nächste Schritte

### Für Kundinnen und Kunden
1. **Zahnunfall melden:** Unfallhergang selbst über das Privatkunden-Formular ([Unfall melden](https://www.css.ch/de/privatkunden/schnell-erledigt/selber-erledigen/melden/unfall.html)) melden; Zahnarzt bitten, die Zahnschaden-Meldung mit Röntgenbildern und Kostenvoranschlag nach **SSO-Tarif 96 (TPW CHF 3.10)** über das [Upload-Formular](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/prozesse-vorgehen/unfall-zahnschaden/zahnschadenmeldung-upload.html) oder per Post (CSS, Postfach 2550, 6002 Luzern) einzureichen ([Zahnschaden-Meldung](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/prozesse-vorgehen/unfall-zahnschaden.html)).
2. **Kostengutsprache für Spezialbehandlung oder Medikament (KVV 71 / befristetes SL-Medikament):** Behandelnde Ärztin oder behandelnden Arzt bitten, das Gesuch vor Behandlungsbeginn beim Vertrauensärztlichen Dienst (`avd.d@css.ch` / Postfach 2568, 6002 Luzern) einzureichen und den Entscheid abzuwarten ([Kostengutsprache KVV 71](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/formulare/kostengutsprache-kvv71.html), [Befristete Arzneimittel](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/formulare/befristete-arzneimittel.html)).
3. **Psychologische Psychotherapie starten:**
   - *Grundversicherung (OKP):* Ärztliche Anordnung (max. 15 Sitzungen bzw. 10 bei Krisenintervention) einholen; Therapeutin reicht Anordnung mit erster Rechnung direkt an CSS ein; ab der 30. Sitzung Antrag Fallbeurteilung an Vertrauensärztlichen Dienst.
   - *Zusatzversicherung (VVG):* Vorab prüfen, ob Therapeutin CSS-anerkannt ist (keine OKP-Zulassung in irgendeinem Kanton, ab 01.03.2025 ZSR-Nummer VVG); Rechnung selbst erhalten und der CSS zur Rückerstattung einreichen ([Psychologische Psychotherapie](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/tarifliches/psychologische-psychotherapie.html)).
4. **CSS Coin einrichten (3 Schritte):** (1) Kostenlose CSS Coin-App (iOS 15+ / Android 9.0+) herunterladen, (2) mit enjoy365-Login anmelden oder neues Konto mit Kundennummer (auf Versicherungskarte) und E-Mail erstellen, (3) Paket (50, 150 oder 250 Coins) mit 30% Rabatt via Twint/Kreditkarte/PayPal/PFPay aufladen und per QR-Code bezahlen ([CSS Coin nutzen](https://www.css.ch/de/kampagne/coin-onboarding.html)).

### Für Leistungserbringer & Institutionen
1. **EDI-Onboarding:** Softwarepartner konfiguriert XML 5.0 (bzw. 4.5 für Kostengutsprache/Bedarfsmeldung) + Anschluss an MediData/medidoc → ca. 5 Testrechnungen im Test-Modus an Test-GLN `2099988870314` → Meldung an `projekte.edi@css.ch` → Abnahme durch CSS → produktiver Versand an GLN `7601003001082` ([Onboarding](https://www.css.ch/de/leistungserbringer/austausch/datenaustausch/anbindung.html), [Häufige Fragen EDI](https://www.css.ch/de/leistungserbringer/austausch/antworten-kontakt/faq.html)).
2. **Behörden / Ämter (CSS File Transfer):** Kontakt über Ansprechpartner oder `affinity@css.ch` → Planung, Testphase und Abnahme → kostenloser PDF-+JSON-Empfang über Plattform oder API ([Dokumente digital empfangen](https://www.css.ch/de/kampagne/file-transfer.html)).

---

## Hinweise für den Bot (Leitplanken)

### Keine eigenen Empfehlungen, keine Werbung, kein medizinischer Rat
Der Bot darf folgende Werbe-, Qualitäts- oder Wirksamkeitsaussagen aus den Quellseiten **nicht** als eigene Empfehlung oder medizinischen Rat ausgeben, sondern höchstens neutral als Eigendarstellung der CSS oder des jeweiligen Anbieters wiedergeben:
- **Werbe-/Superlativ-Aussagen:** «führender Krankenversicherer in der Schweiz» ([Über uns – SwissHealth Ventures](https://www.css.ch/de/swisshealth-ventures/ueber-uns.html)), «Beste Qualität für Sie» ([Starke Partnerschaften](https://www.css.ch/de/leistungserbringer.html)), «zu einem konkurrenzfähigen Preis-Leistungs-Verhältnis» ([Zusammenarbeit mit Auslandkliniken](https://www.css.ch/de/leistungserbringer/partnerschaft/partner-werden/auslandkliniken.html)), «revolutionieren die Gesundheitsversorgung» ([SwissHealth Ventures](https://www.css.ch/de/swisshealth-ventures.html)).
- **Medizinische / therapeutische Aussagen zu Portfolio-Start-ups und Projekten:** Aussagen wie «erschwingliche und effektive Lösung [...], um Depressionen zu lindern» ([Flow Neuroscience](https://www.css.ch/de/swisshealth-ventures/portfolio/flow-neuroscience.html)), «zuverlässigen Zyklus-Tracker» / «hormonfreie Verhütung» ([Inne](https://www.css.ch/de/swisshealth-ventures/portfolio/inne.html)), «erste digitale Gesundheits-App für die Behandlung von erektiler Dysfunktion» ([Kranus Health](https://www.css.ch/de/swisshealth-ventures/portfolio/kranus.html)), «klinisch nachgewiesen» bei Migräne ([Hemi Health](https://www.css.ch/de/swisshealth-ventures/portfolio/hemi.html)), «reduzieren das Risiko für ernährungsbedingte Krankheiten und sind damit erwiesenermassen gesünder» ([CSS Quality Award](https://www.css.ch/de/leistungserbringer/partnerschaft/veranstaltungen/2025-quality-award.html)). Der Bot darf diese Produkte **nicht** für konkrete Beschwerden empfehlen und muss bei medizinischen Fragen auf medizinische Fachpersonen verweisen.
- **Keine Leistungszusage im Einzelfall:** Ob eine bestimmte Zusatzversicherung eine Komplementärtherapie, eine Psychotherapie VVG, eine Reha-Klinik in Süddeutschland oder eine Einzelfallbehandlung (KVV 71) effektiv übernimmt, hängt vom persönlichen Vertrag und ggf. der vertrauensärztlichen Prüfung ab.

### Übergabe an Leistungserbringer- und Privatkunden-Kanäle
Der Kunden-Bot beantwortet allgemeine Verständnisfragen von Versicherten (z. B. was Tarif 590, TARDOC oder eine Kostengutsprache ist). Sobald eine Person **als Leistungserbringer** anruft oder **persönliche Vertrags-, Abrechnungs- oder Gesundheitsdaten** betroffen sind, muss der Bot gezielt übergeben:

| Fragestellung / Anrufertyp | Übergabe an Kanal | Kontakt / Link |
|---|---|---|
| Persönliche Deckungs-, Rechnungs- oder Vertragsfragen von **Privatkunden** (z. B. konkrete Ablehnung, eigene Police, Reha-Deckung, Anerkennung eines konkreten Therapeuten für die eigene Police) | CSS Privatkunden-Service / myCSS | [Fragen von Privatpersonen / Hilfe erhalten](https://www.css.ch/de/privatkunden/schnell-erledigt/hilfe-erhalten.html) ([Kontaktformular Leistungserbringer](https://www.css.ch/de/leistungserbringer/partnerschaft/kontakt/kontaktformular.html)) |
| **Leistungserbringer:** Fachliche Fragen zu Abrechnungen, Rückweisungen, Tarifen, Zusammenarbeit | Leistungserbringer-Hotline / Kontaktformular | **0844 277 777** (Mo–Fr 8–18 Uhr) · [Kontaktformular Leistungserbringer](https://www.css.ch/de/leistungserbringer/partnerschaft/kontakt/kontaktformular.html) |
| **Leistungserbringer:** Technische EDI-Fragen, XML-Anbindung, Testversand | EDI-Team | **058 277 18 81** (nur technische Fragen) · `projekte.edi@css.ch` · [Kontaktformular EDI](https://www.css.ch/de/leistungserbringer/austausch/antworten-kontakt/kontakt-edi.html) |
| **Leistungserbringer:** Fachliche/technische Fragen zu TARDOC-Codes, XML-5.0-Attributen oder Vertragsbeitritt | Softwarepartner bzw. Berufsverbände / OAAT | Software-Anbieter, **FMH**, **H+**, Fachgesellschaften, **OAAT** ([Gesamttarifsystem](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/tarifliches/gesamttarifsystem.html)) |
| **Leistungserbringer:** Konkrete Fragen zu Tarif 590, Physiotherapie (Tarif 312), Psychologischer Psychotherapie | Fach-Kontaktformulare / Fach-E-Mail | [Kontakt Tarif 590](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/tarifliches/komplementaertherapeuten-tarif-590/kontakt.html) · [Kontakt Physiotherapie](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/tarifliches/tarif-physiotherapeuten/kontakt.html) · `info.psychotherapeuten@css.ch` |
| **Leistungserbringer:** Vertrauensärztliche Einzelfallgesuche (KVV 71, Transplantation, Heimventilation, PPT ab 30. Sitzung) | Vertrauensärztlicher Dienst | CSS, Vertrauensärztlicher Dienst, Postfach 2568, 6002 Luzern · HIN `avd.d@css.ch` |
| **Leistungserbringer:** Hausarztliste, Adressänderung, Praxisaufgabe, Multimed | SASIS AG bzw. Ärzte-Formulare | Adressänderung/Aufnahme via **SASIS AG**; sonst [Kontakt Hausarztliste](https://www.css.ch/de/leistungserbringer/partnerschaft/partner-werden/aerzte/kontakt-hausarzt.html) / [Kontakt Multimed](https://www.css.ch/de/leistungserbringer/partnerschaft/partner-werden/aerzte/kontakt-multimed.html) |
| **Spitäler / Kliniken / Auslandkliniken / Qualität / Patientenbegleitung / Angebotskooperation** | Jeweilige Fachstelle | [Kontakt Reha](https://www.css.ch/de/leistungserbringer/partnerschaft/partner-werden/rehabilitation-und-partnerschaft/kontakt.html) · `qualitaet@css.ch` · `patientendienstleistungen@css.ch` · `angebotsentwicklung@css.ch` · `qualityaward@css.ch` |
| **Start-ups (Funding)** / **Behörden (File Transfer)** / **CSS Coin Support** | Spezial-Kanäle | `shv@css.ch` & [Get Funded](https://www.css.ch/de/swisshealth-ventures/investment-fokus/get-funded.html) · `affinity@css.ch` · `info@css-coin.ch` |

---

## Widersprüche, veraltete oder unklare Stellen

1. **Veralteter Linktext «Tarmed» nach Ablösung per 31.12.2025:** Sowohl die Startseite ([Starke Partnerschaften](https://www.css.ch/de/leistungserbringer.html), lastmod 01.05.2026) als auch die Tarif-Übersicht ([Tarife & Vergütung](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/tarifliches.html), lastmod 14.04.2026) verwenden noch den Linktext **«Tarmed»**, verlinken aber auf [Gesamttarifsystem für ambulante Leistungen](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/tarifliches/gesamttarifsystem.html), wo explizit steht, dass TARMED per **31.12.2025** beendet und durch TARDOC / Ambulante Pauschalen ersetzt wurde.
2. **Tippfehler in Support-E-Mail bei CSS File Transfer:** Auf [Dokumente digital empfangen](https://www.css.ch/de/kampagne/file-transfer.html) (lastmod 25.09.2026) steht in Schritt 1 `affinity@css.ch`, drei Zeilen darunter im Support-Hinweis jedoch fehlerhaft `affintiy@css.ch`.
3. **Unstimmiger Teaser-Text und Link auf «Partner werden»:** Auf [Zusammenarbeit für beste Versorgung](https://www.css.ch/de/leistungserbringer/partnerschaft/partner-werden.html) (lastmod 26.05.2026) bewirbt die Kachel «Spitäler & Kliniken» die 11 Grundsätze für VVG-Mehrleistungen (zudem im informellen Du: «Entdecke die 11 anerkannten CSS-Grundsätze»), verlinkt aber auf [Rehabilitation & Partnerschaft](https://www.css.ch/de/leistungserbringer/partnerschaft/partner-werden/rehabilitation-und-partnerschaft.html) statt auf [Mehrleistungen VVG](https://www.css.ch/de/leistungserbringer/partnerschaft/engagement/mehrleistungen-vvg.html).
4. **Vermischter Inhalt & leicht abweichende Formulierung zu befristeten Arzneimitteln:** Die Seite [Pflege ambulant & stationär](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/prozesse-vorgehen/pflege-ambulant-stationaer.html) (lastmod 16.03.2026) enthält unter der Überschrift «Pflege ambulant & stationär» praktisch vollständig den Abschnitt «Spezialitätenliste / befristete Arzneimittel» (vermutlich Altlast der FR-URL `liste-des-specialites`). Zudem heisst es dort, die Kostengutsprache verlängere sich bei unveränderter Limitation automatisch «bis zur nächsten, allenfalls befristeten Limitation», während [Befristete Arzneimittel](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/formulare/befristete-arzneimittel.html) (lastmod 10.02.2026) schreibt, sie verlängere sich automatisch «bis zum Datum, welches wir auf der Kostengutsprache mitgeteilt haben» (dort zudem Tippfehler «Konstengutsprache-Gesuch»).
5. **Abgelaufene Bewerbungsseiten CSS Quality Award 2025 noch aktiv:** [Bewerbung CSS Quality Award](https://www.css.ch/de/leistungserbringer/partnerschaft/veranstaltungen/2025-quality-award/bewerbung.html) (lastmod 10.12.2025) und [Versand erfolgreich](https://www.css.ch/de/leistungserbringer/partnerschaft/veranstaltungen/2025-quality-award/bewerbung/erfolgreich.html) (lastmod 10.04.2025, Text: «Die Preisträger werden bis 10. August 2025 persönlich informiert») sind weiterhin abrufbar, obwohl der Award 2025 am 18. September 2025 vergeben wurde und die nächste Ausschreibung erst 2027 geplant ist ([CSS Quality Award](https://www.css.ch/de/leistungserbringer/partnerschaft/veranstaltungen/2025-quality-award.html)).
6. **Alte Ärzte-Seite (lastmod 2022) und fehlende HMO-Nennung:** [Ärzte](https://www.css.ch/de/leistungserbringer/partnerschaft/partner-werden/aerzte.html) wurde zuletzt am **21.04.2022** geändert und erwähnt nur Ärztenetzwerke, Multimed, das Hausarzt-Modell und Zweitmeinungsärzte – ein HMO-Modell wird dort nicht ausdrücklich genannt.
7. **Fehlende Datierung und Unschärfen im PDF `stundenansatz-d.pdf`:** Das [Preis und zulässige Behandlungsdauer PDF](https://www.css.ch/content/dam/css/de/documents/leistungserbringer/alternativmedizin/stundenansatz-d.pdf) enthält kein Gültigkeitsjahr bzw. Ausgabedatum. Zudem enthält es zwei verschiedene Zeilen für «Ayurvedatherapie mit einem reglementierten Berufsabschluss» (Ziffer 1215 à CHF 14.00 und Ziffer 1021 à CHF 13.50), eine Zeile «Osteopathie/Ethiopatie» ohne Abschluss-Bezeichnung sowie mehrere Schreibfehler («Antrophosophische Medizin», «regelemtierten», «Rythmische»).
8. **Spannungen zwischen SwissHealth-Ventures-Fokus und Portfolio sowie Exits:**
   - [Unser Investment-Fokus](https://www.css.ch/de/swisshealth-ventures/investment-fokus.html) nennt Series A und Series B (Gründung mind. 2–3 Jahre zurück), im Portfolio sind jedoch auch eine Pre-A-Beteiligung ([DasLab](https://www.css.ch/de/swisshealth-ventures/portfolio/das-lab.html)) sowie zwei Frühphasen-VC-Fonds ([Heal Capital](https://www.css.ch/de/swisshealth-ventures/portfolio/heal-capital.html), [Calm/Storm](https://www.css.ch/de/swisshealth-ventures/portfolio/calm-storm.html)).
   - Auf der Portfolio-Übersicht ([Unser Portfolio](https://www.css.ch/de/swisshealth-ventures/portfolio.html), lastmod 25.09.2026) fehlt bei **Humanoo** und **OnlineDoctor** der Hinweis «Exited», der auf den jeweiligen Detailseiten ([Humanoo](https://www.css.ch/de/swisshealth-ventures/portfolio/humanoo.html), [OnlineDoctor](https://www.css.ch/de/swisshealth-ventures/portfolio/online-doctor.html)) steht.
   - Auf [Unser Investment-Fokus](https://www.css.ch/de/swisshealth-ventures/investment-fokus.html) stehen Schreibfehler («Chronicle Care», «Frühzeiterkennung»).
9. **Englische Metadaten auf deutscher Seite:** [Qualität durch Dialog und Kooperationen](https://www.css.ch/de/leistungserbringer/partnerschaft/engagement/cooperations.html) weist auf der deutschen Seite den englischen Breadcrumb «Quality» und eine englische Description auf.
10. **Leere FAQ-Fragetexte im Crawl:** Auf mehreren Seiten ([Häufige Fragen EDI](https://www.css.ch/de/leistungserbringer/austausch/antworten-kontakt/faq.html), [Gesamttarifsystem](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/tarifliches/gesamttarifsystem.html), [Befristete Arzneimittel](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/formulare/befristete-arzneimittel.html), [Pflege ambulant & stationär](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/prozesse-vorgehen/pflege-ambulant-stationaer.html), [Zahnschaden-Meldung](https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/prozesse-vorgehen/unfall-zahnschaden.html), [Ärzte](https://www.css.ch/de/leistungserbringer/partnerschaft/partner-werden/aerzte.html), [CSS Coin nutzen](https://www.css.ch/de/kampagne/coin-onboarding.html)) wurden die Akkordeon-Fragen als leere `###`-Überschriften extrahiert; die Antworttexte sind vollständig vorhanden.
11. **18 verlinkte PDFs lokal nicht vorhanden (übersprungen):** Von 19 in den Front-Matter-Metadaten verlinkten PDFs liegt nur `stundenansatz-d.pdf` lokal vor. Die folgenden 18 PDFs fehlen im lokalen Crawl unter `pdfs/de/documents/leistungserbringer/`:
    - `26_d_formular_zahnschaeden.pdf`
    - `anordnung-psychologische-psychotherapie-de.pdf`
    - `antrag-fallbeurteilung-psychologische-psychotherapie-de.pdf`
    - `merkblatt_fuer_leistungserbringer_ambulant_d.pdf`
    - `merkblatt_fuer_leistungserbringer_stationaer_d.pdf`
    - `alternativmedizin/emr-methoden-anerkennung-abschluss-d.pdf`
    - `alternativmedizin/faq_d_komplementaermedizin.pdf`
    - `alternativmedizin/infoblatt-d-neuregistrierte-therapeuten.pdf`
    - `alternativmedizin/infoschreiben-tarifziffer-1146-anwendung-d-2021.pdf`
    - `alternativmedizin/lerb_dfi_590_liste_software_anbieter.pdf`
    - `alternativmedizin/methoden-anerkennung-ohne-abschluss-d.pdf`
    - `alternativmedizin/richtlinien_d_css_komplementaermedizin.pdf`
    - `alternativmedizin/tarif590_brief_d_2019.pdf`
    - `spezialthemen/88_d_css_verordn_heimventilation.pdf`
    - `spezialthemen/89_d_css_monatsabr_heimdialyse.pdf`
    - `spezialthemen/90_d_css_erwerbsausfall_lebendspender.pdf`
    - `spezialthemen/91_d_css_kostengutsprache_transplantation.pdf`
    - `spezialthemen/92_d_css_verordn_kuenstliche_ernaehrung.pdf`

---

## Quellenverzeichnis

### Webseiten (75 gelesen)

| Titel | URL | lastmod | lokale Datei |
|---|---|---|---|
| Starke Partnerschaften | https://www.css.ch/de/leistungserbringer.html | 2026-05-01 | `pages/de/leistungserbringer.md` |
| Daten sicher austauschen | https://www.css.ch/de/leistungserbringer/austausch.html | 2026-10-13 | `pages/de/leistungserbringer/austausch.md` |
| Antworten & Kontakt | https://www.css.ch/de/leistungserbringer/austausch/antworten-kontakt.html | 2026-05-01 | `pages/de/leistungserbringer/austausch/antworten-kontakt.md` |
| Häufige Fragen | https://www.css.ch/de/leistungserbringer/austausch/antworten-kontakt/faq.html | 2026-05-01 | `pages/de/leistungserbringer/austausch/antworten-kontakt/faq.md` |
| Kontaktformular | https://www.css.ch/de/leistungserbringer/austausch/antworten-kontakt/kontakt-edi.html | — | `pages/de/leistungserbringer/austausch/antworten-kontakt/kontakt-edi.md` |
| Elektronischer Datenaustausch mit der CSS | https://www.css.ch/de/leistungserbringer/austausch/datenaustausch.html | 2026-05-01 | `pages/de/leistungserbringer/austausch/datenaustausch.md` |
| Onboarding | https://www.css.ch/de/leistungserbringer/austausch/datenaustausch/anbindung.html | 2026-05-01 | `pages/de/leistungserbringer/austausch/datenaustausch/anbindung.md` |
| Elektronischer Datenaustausch | https://www.css.ch/de/leistungserbringer/austausch/datenaustausch/elektronischer-datenaustausch.html | 2026-05-01 | `pages/de/leistungserbringer/austausch/datenaustausch/elektronischer-datenaustausch.md` |
| Standards beim Datenaustausch | https://www.css.ch/de/leistungserbringer/austausch/datenaustausch/standards.html | 2026-10-14 | `pages/de/leistungserbringer/austausch/datenaustausch/standards.md` |
| Leistungen abrechnen mit der CSS | https://www.css.ch/de/leistungserbringer/leistungen-abrechnen.html | 2026-04-08 | `pages/de/leistungserbringer/leistungen-abrechnen.md` |
| Gesuche & Anträge | https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/formulare.html | 2026-04-08 | `pages/de/leistungserbringer/leistungen-abrechnen/formulare.md` |
| Befristete Arzneimittel | https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/formulare/befristete-arzneimittel.html | 2026-02-10 | `pages/de/leistungserbringer/leistungen-abrechnen/formulare/befristete-arzneimittel.md` |
| Dialyse | https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/formulare/dialyse.html | 2024-09-27 | `pages/de/leistungserbringer/leistungen-abrechnen/formulare/dialyse.md` |
| Kostengutsprache KVV 71 | https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/formulare/kostengutsprache-kvv71.html | 2025-04-24 | `pages/de/leistungserbringer/leistungen-abrechnen/formulare/kostengutsprache-kvv71.md` |
| Künstliche Ernährung | https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/formulare/kuenstliche-ernaehrung.html | 2021-02-01 | `pages/de/leistungserbringer/leistungen-abrechnen/formulare/kuenstliche-ernaehrung.md` |
| Mechanische Heimventilation | https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/formulare/mechanische-heimventilation.html | 2021-11-10 | `pages/de/leistungserbringer/leistungen-abrechnen/formulare/mechanische-heimventilation.md` |
| Transplantation | https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/formulare/transplantation.html | 2021-11-10 | `pages/de/leistungserbringer/leistungen-abrechnen/formulare/transplantation.md` |
| Prozesse & Vorgaben für Kostenübernahmen | https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/prozesse-vorgehen.html | 2026-04-08 | `pages/de/leistungserbringer/leistungen-abrechnen/prozesse-vorgehen.md` |
| Pflege ambulant & stationär | https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/prozesse-vorgehen/pflege-ambulant-stationaer.html | 2026-03-16 | `pages/de/leistungserbringer/leistungen-abrechnen/prozesse-vorgehen/pflege-ambulant-stationaer.md` |
| Zahnschaden-Meldung | https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/prozesse-vorgehen/unfall-zahnschaden.html | 2026-07-22 | `pages/de/leistungserbringer/leistungen-abrechnen/prozesse-vorgehen/unfall-zahnschaden.md` |
| Zahnschaden melden | https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/prozesse-vorgehen/unfall-zahnschaden/zahnschadenmeldung-upload.html | — | `pages/de/leistungserbringer/leistungen-abrechnen/prozesse-vorgehen/unfall-zahnschaden/zahnschadenmeldung-upload.md` |
| Tarife & Vergütung | https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/tarifliches.html | 2026-04-14 | `pages/de/leistungserbringer/leistungen-abrechnen/tarifliches.md` |
| Gesamttarifsystem für ambulante Leistungen | https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/tarifliches/gesamttarifsystem.html | 2026-03-17 | `pages/de/leistungserbringer/leistungen-abrechnen/tarifliches/gesamttarifsystem.md` |
| Komplementärtherapie Anerkennung und Vergütung | https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/tarifliches/komplementaertherapeuten-tarif-590.html | 2026-06-12 | `pages/de/leistungserbringer/leistungen-abrechnen/tarifliches/komplementaertherapeuten-tarif-590.md` |
| Komplementärmedizin | https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/tarifliches/komplementaertherapeuten-tarif-590/kontakt.html | — | `pages/de/leistungserbringer/leistungen-abrechnen/tarifliches/komplementaertherapeuten-tarif-590/kontakt.md` |
| Psychologische Psychotherapie (PPT) | https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/tarifliches/psychologische-psychotherapie.html | 2026-08-12 | `pages/de/leistungserbringer/leistungen-abrechnen/tarifliches/psychologische-psychotherapie.md` |
| Tarif Physiotherapie | https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/tarifliches/tarif-physiotherapeuten.html | 2026-06-26 | `pages/de/leistungserbringer/leistungen-abrechnen/tarifliches/tarif-physiotherapeuten.md` |
| Tarif Physiotherapeuten | https://www.css.ch/de/leistungserbringer/leistungen-abrechnen/tarifliches/tarif-physiotherapeuten/kontakt.html | — | `pages/de/leistungserbringer/leistungen-abrechnen/tarifliches/tarif-physiotherapeuten/kontakt.md` |
| Partnerschaft pflegen | https://www.css.ch/de/leistungserbringer/partnerschaft.html | 2026-05-26 | `pages/de/leistungserbringer/partnerschaft.md` |
| Unser Engagement für die Branche | https://www.css.ch/de/leistungserbringer/partnerschaft/engagement.html | 2026-04-14 | `pages/de/leistungserbringer/partnerschaft/engagement.md` |
| Qualität durch Dialog und Kooperationen | https://www.css.ch/de/leistungserbringer/partnerschaft/engagement/cooperations.html | 2026-02-25 | `pages/de/leistungserbringer/partnerschaft/engagement/cooperations.md` |
| Mehrleistungen VVG: transparente und faire Tarife | https://www.css.ch/de/leistungserbringer/partnerschaft/engagement/mehrleistungen-vvg.html | 2026-03-30 | `pages/de/leistungserbringer/partnerschaft/engagement/mehrleistungen-vvg.md` |
| Vernetzte Gesundheitsversorgung | https://www.css.ch/de/leistungserbringer/partnerschaft/engagement/vernetzte-gesundheitsversorgung.html | 2026-06-16 | `pages/de/leistungserbringer/partnerschaft/engagement/vernetzte-gesundheitsversorgung.md` |
| Leistungserbringer: Fragen Sie uns | https://www.css.ch/de/leistungserbringer/partnerschaft/kontakt.html | 2026-02-25 | `pages/de/leistungserbringer/partnerschaft/kontakt.md` |
| Kontaktformular für Leistungserbringer | https://www.css.ch/de/leistungserbringer/partnerschaft/kontakt/kontaktformular.html | — | `pages/de/leistungserbringer/partnerschaft/kontakt/kontaktformular.md` |
| Zusammenarbeit für beste Versorgung | https://www.css.ch/de/leistungserbringer/partnerschaft/partner-werden.html | 2026-05-26 | `pages/de/leistungserbringer/partnerschaft/partner-werden.md` |
| Ärzte | https://www.css.ch/de/leistungserbringer/partnerschaft/partner-werden/aerzte.html | 2022-04-21 | `pages/de/leistungserbringer/partnerschaft/partner-werden/aerzte.md` |
| Kontaktformular (Hausarztliste) | https://www.css.ch/de/leistungserbringer/partnerschaft/partner-werden/aerzte/kontakt-hausarzt.html | — | `pages/de/leistungserbringer/partnerschaft/partner-werden/aerzte/kontakt-hausarzt.md` |
| Kontaktformular (Multimed) | https://www.css.ch/de/leistungserbringer/partnerschaft/partner-werden/aerzte/kontakt-multimed.html | — | `pages/de/leistungserbringer/partnerschaft/partner-werden/aerzte/kontakt-multimed.md` |
| Zusammenarbeit mit Auslandkliniken | https://www.css.ch/de/leistungserbringer/partnerschaft/partner-werden/auslandkliniken.html | 2026-04-01 | `pages/de/leistungserbringer/partnerschaft/partner-werden/auslandkliniken.md` |
| Dienstleistungen für Ihre Patienten | https://www.css.ch/de/leistungserbringer/partnerschaft/partner-werden/patienten-dienstleistungen.html | 2026-03-26 | `pages/de/leistungserbringer/partnerschaft/partner-werden/patienten-dienstleistungen.md` |
| Rehabilitation & Partnerschaft | https://www.css.ch/de/leistungserbringer/partnerschaft/partner-werden/rehabilitation-und-partnerschaft.html | 2026-01-29 | `pages/de/leistungserbringer/partnerschaft/partner-werden/rehabilitation-und-partnerschaft.md` |
| Kontaktformular (Rehabilitation) | https://www.css.ch/de/leistungserbringer/partnerschaft/partner-werden/rehabilitation-und-partnerschaft/kontakt.html | — | `pages/de/leistungserbringer/partnerschaft/partner-werden/rehabilitation-und-partnerschaft/kontakt.md` |
| Veranstaltungen für Leistungserbringer | https://www.css.ch/de/leistungserbringer/partnerschaft/veranstaltungen.html | 2026-04-14 | `pages/de/leistungserbringer/partnerschaft/veranstaltungen.md` |
| 5. CSS-Kongress: KI im Gesundheitswesen | https://www.css.ch/de/leistungserbringer/partnerschaft/veranstaltungen/2024-ki-im-gesundheitswesen.html | 2026-02-26 | `pages/de/leistungserbringer/partnerschaft/veranstaltungen/2024-ki-im-gesundheitswesen.md` |
| CSS Quality Award | https://www.css.ch/de/leistungserbringer/partnerschaft/veranstaltungen/2025-quality-award.html | 2025-09-24 | `pages/de/leistungserbringer/partnerschaft/veranstaltungen/2025-quality-award.md` |
| Bewerbung CSS Quality Award | https://www.css.ch/de/leistungserbringer/partnerschaft/veranstaltungen/2025-quality-award/bewerbung.html | 2025-12-10 | `pages/de/leistungserbringer/partnerschaft/veranstaltungen/2025-quality-award/bewerbung.md` |
| Das hat geklappt! (Quality Award) | https://www.css.ch/de/leistungserbringer/partnerschaft/veranstaltungen/2025-quality-award/bewerbung/erfolgreich.html | 2025-04-10 | `pages/de/leistungserbringer/partnerschaft/veranstaltungen/2025-quality-award/bewerbung/erfolgreich.md` |
| SwissHealth Ventures: digital, innovativ, persönlich. | https://www.css.ch/de/swisshealth-ventures.html | 2025-02-28 | `pages/de/swisshealth-ventures.md` |
| Unser Investment-Fokus | https://www.css.ch/de/swisshealth-ventures/investment-fokus.html | 2025-02-28 | `pages/de/swisshealth-ventures/investment-fokus.md` |
| Get Funded | https://www.css.ch/de/swisshealth-ventures/investment-fokus/get-funded.html | 2026-07-23 | `pages/de/swisshealth-ventures/investment-fokus/get-funded.md` |
| Das hat geklappt – vielen Dank! (Get Funded) | https://www.css.ch/de/swisshealth-ventures/investment-fokus/get-funded/erfolgreich.html | 2025-05-13 | `pages/de/swisshealth-ventures/investment-fokus/get-funded/erfolgreich.md` |
| Unser Portfolio | https://www.css.ch/de/swisshealth-ventures/portfolio.html | 2026-09-25 | `pages/de/swisshealth-ventures/portfolio.md` |
| Aepsy | https://www.css.ch/de/swisshealth-ventures/portfolio/aepsy.html | 2025-07-03 | `pages/de/swisshealth-ventures/portfolio/aepsy.md` |
| Calm/Storm | https://www.css.ch/de/swisshealth-ventures/portfolio/calm-storm.html | 2026-01-15 | `pages/de/swisshealth-ventures/portfolio/calm-storm.md` |
| DasLab | https://www.css.ch/de/swisshealth-ventures/portfolio/das-lab.html | 2025-08-19 | `pages/de/swisshealth-ventures/portfolio/das-lab.md` |
| deepc | https://www.css.ch/de/swisshealth-ventures/portfolio/deepc.html | 2025-07-03 | `pages/de/swisshealth-ventures/portfolio/deepc.md` |
| Entyre | https://www.css.ch/de/swisshealth-ventures/portfolio/entyre.html | 2025-10-10 | `pages/de/swisshealth-ventures/portfolio/entyre.md` |
| Flow Neuroscience | https://www.css.ch/de/swisshealth-ventures/portfolio/flow-neuroscience.html | 2025-06-20 | `pages/de/swisshealth-ventures/portfolio/flow-neuroscience.md` |
| Heal Capital | https://www.css.ch/de/swisshealth-ventures/portfolio/heal-capital.html | 2025-07-03 | `pages/de/swisshealth-ventures/portfolio/heal-capital.md` |
| Heartbeat Medical | https://www.css.ch/de/swisshealth-ventures/portfolio/heartbeat-medical.html | 2025-07-03 | `pages/de/swisshealth-ventures/portfolio/heartbeat-medical.md` |
| Hemi Health | https://www.css.ch/de/swisshealth-ventures/portfolio/hemi.html | 2026-04-22 | `pages/de/swisshealth-ventures/portfolio/hemi.md` |
| Humanoo (Exited) | https://www.css.ch/de/swisshealth-ventures/portfolio/humanoo.html | 2025-06-20 | `pages/de/swisshealth-ventures/portfolio/humanoo.md` |
| Inne | https://www.css.ch/de/swisshealth-ventures/portfolio/inne.html | 2026-09-29 | `pages/de/swisshealth-ventures/portfolio/inne.md` |
| Kranus Health | https://www.css.ch/de/swisshealth-ventures/portfolio/kranus.html | 2025-07-03 | `pages/de/swisshealth-ventures/portfolio/kranus.md` |
| Lyfegen | https://www.css.ch/de/swisshealth-ventures/portfolio/lyfegen.html | 2026-01-15 | `pages/de/swisshealth-ventures/portfolio/lyfegen.md` |
| Marta | https://www.css.ch/de/swisshealth-ventures/portfolio/marta.html | 2025-07-03 | `pages/de/swisshealth-ventures/portfolio/marta.md` |
| OnlineDoctor (Exited) | https://www.css.ch/de/swisshealth-ventures/portfolio/online-doctor.html | 2025-07-03 | `pages/de/swisshealth-ventures/portfolio/online-doctor.md` |
| Oska Health | https://www.css.ch/de/swisshealth-ventures/portfolio/oska.html | 2026-04-22 | `pages/de/swisshealth-ventures/portfolio/oska.md` |
| Pregnolia | https://www.css.ch/de/swisshealth-ventures/portfolio/pregnolia.html | 2025-06-20 | `pages/de/swisshealth-ventures/portfolio/pregnolia.md` |
| Über uns | https://www.css.ch/de/swisshealth-ventures/ueber-uns.html | 2025-12-18 | `pages/de/swisshealth-ventures/ueber-uns.md` |
| Was wir bieten | https://www.css.ch/de/swisshealth-ventures/ueber-uns/bieten.html | 2025-02-28 | `pages/de/swisshealth-ventures/ueber-uns/bieten.md` |
| Unser Team | https://www.css.ch/de/swisshealth-ventures/ueber-uns/team.html | 2026-11-02 | `pages/de/swisshealth-ventures/ueber-uns/team.md` |
| CSS Coin nutzen – in 3 Schritten startklar | https://www.css.ch/de/kampagne/coin-onboarding.html | — | `pages/de/kampagne/coin-onboarding.md` |
| Dokumente digital empfangen | https://www.css.ch/de/kampagne/file-transfer.html | 2026-09-25 | `pages/de/kampagne/file-transfer.md` |

### PDFs (1 gelesen, 18 weitere verlinkte lokal nicht vorhanden)

| Titel | URL | lastmod / Stand | lokale Datei |
|---|---|---|---|
| Preis und zulässige Behandlungsdauer (Tarif 590, Metadaten-Titel «Memo») | https://www.css.ch/content/dam/css/de/documents/leistungserbringer/alternativmedizin/stundenansatz-d.pdf | abgerufen 2026-12-04 (im PDF undatiert) | `pdfs/de/documents/leistungserbringer/alternativmedizin/stundenansatz-d.md` |
