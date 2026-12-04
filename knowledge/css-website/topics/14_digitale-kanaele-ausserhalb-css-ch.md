---
title: "Digitale Kanäle der CSS ausserhalb von www.css.ch"
retrieved: "2026-12-04"
quellen: "lokaler Crawl pages/de (Stand 4.12.2026) + öffentliche Webseiten, App-Stores, öffentliche Konfigurations- und Übersetzungsdateien der Web-Apps (nur GET, kein Login, keine Formulareingaben)"
---

# Digitale Kanäle der CSS ausserhalb von www.css.ch

Alle Angaben wurden am **4.12.2026** abgerufen. «Nicht verifiziert» heisst: konnte ich nicht selbst auf einer Quelle nachprüfen.
Es wurde nichts eingeloggt, nichts registriert und kein Formular abgeschickt.

## 1. Kurzüberblick

- **Eigene Web-Apps der CSS** laufen auf Subdomains: `calculator.css.ch` (Prämienrechner Krankenversicherung), `home.css.ch` (Hausrat/Haftpflicht-Offerte), `travel.css.ch` (Reiseversicherung), `my.css.ch` (Kundenportal myCSS), dazu `jobs.css.ch`, `event.css.ch`, `dialog.css.ch` und kleinere Kampagnenseiten.
- **Technik passt zu unserem Stack:** Der Prämienrechner und myCSS sind **Angular-Single-Page-Apps**. myCSS nutzt **Ionic-Komponenten** (`ion-app`, `ion-content`) und **Capacitor** (iOS/Android) – Web-Portal und App kommen also aus derselben Codebasis. Login läuft über `id.css.ch` (OAuth2/OIDC) und **Kobil** (`login.css.ch`, Geräteaktivierung und 6-stelliger App-Code). Logging geht an Azure Application Insights (Region Switzerland North). Quelle: öffentliche `config.json`-Dateien und JS-Bundles der Apps.
- **CSS hat bereits einen KI-Chatbot**: Im myCSS-Kundenportal/der App gibt es einen Chatbot (Plattform **Cognigy Webchat**), Titel «Rechnung einfach erklärt», mit Wasserzeichen «Diese Inhalte hat eine KI für Sie erstellt.». Er erklärt **Leistungsabrechnungen**. Nutzungsbedingungen: https://www.css.ch/de/privatkunden/schnell-erledigt/mycss-kundenportal/chatbot.html (Kurz-URL https://www.css.ch/lea-bot). Die App-Release-Notes 3.0.1850 (Nov. 2026) nennen «Smarter Chat: Unser Chat-Assistent beantwortet deine Fragen zu Leistungen jetzt noch besser.»
- **myCSS kann Schweizerdeutsch:** Das Portal hat neben DE/FR/IT/EN eine Sprache **«Schwiizerdütsch»** (Übersetzungsdatei `ch.json`, rund 1'900 Texte in Mundart, z. B. «Zrogg», «Grondversicherig sischtiere», «Franchise ändere»).
- **Weitere CSS-Apps:** active365 (Bonus-/Präventions-App, Betreiberin eTherapists GmbH, hat einen KI-Assistenten auf Amazon Bedrock), Well (Gesundheitsplattform, Well Gesundheit AG), enjoy365 (Shop, Health Service 365 AG), CSS Coin (Bezahl-App, Health Service 365 AG).
- **Kein offizieller WhatsApp-Kanal** gefunden. myCSS hat einen Messenger «so ähnlich wie WhatsApp» (Mitarbeitende, «Persönlechi Berotig»).
- **Offene Prämiendaten:** BAG-Datensatz «Krankenversicherungsprämien» auf opendata.swiss. CSS erscheint als **«CSS», BAG-Nr. 8** (CSS Kranken-Versicherung AG, Luzern). Der Download-Server war am 4.12.2026 gestört (HTTP 503).

## 2. Externe Domains, auf die www.css.ch (DE) verlinkt

Ausgewertet: alle Markdown-Seiten unter `pages/de`. Insgesamt **738 verschiedene Hosts** ausser www.css.ch mit **4'067 Links**. Die meisten sind Quellenangaben in Gesundheitsartikeln (Fachzeitschriften, Ligen, Tourismus). Unten die Hosts, die für Kanäle und Übergaben wichtig sind, plus alle mit mindestens 10 Links.

| Domain | Links | Was es ist |
|---|---:|---|
| play.google.com | 543 | App-Links; 505× Well (`ch.well.healthapp`), 20× myCSS (`ch.css.mycss`), 15× active365 (`ch.css.active365`), je 1× enjoy365, SRK Erste Hilfe, EatSmarter |
| apps.apple.com | 543 | 505× Well (id1566346365), 20× myCSS (id1133551270), 15× active365 (id1524922370), 1× enjoy365 (id1520382107) |
| hlink.active365.app | 218 | Deep-/Store-Links für die active365-App |
| enjoy365.ch (+ www.) | 149 | Gesundheits-Shop enjoy365 |
| open.spotify.com | 124 | Podcast «Hallo Gesundheit» (+ «Hallo Entspannung») |
| podcasts.apple.com | 123 | dito |
| music.youtube.com | 120 | dito |
| gesundheits-podcast.podigee.io | 120 | RSS-Feed des Podcasts |
| calculator.css.ch | 115 | Prämienrechner Krankenversicherung |
| jobs.css.ch | 113 | Stellenportal |
| my.css.ch | 100 | Kundenportal myCSS (Login, Onboarding, Deep-Links) |
| www.google.com | 94 | Kartenlinks |
| www.bag.admin.ch | 86 | Bundesamt für Gesundheit |
| home.css.ch | 66 | Offertrechner Hausrat/Privathaftpflicht |
| travel.css.ch | 64 | Online-Abschluss Reiseversicherung |
| www.ncbi.nlm.nih.gov / pubmed / pmc | 77 | Studienquellen |
| www.sge-ssn.ch, link.springer.com, selbsthilfeschweiz.ch, aha.ch, krebsliga.ch, rheumaliga.ch, usz.ch, sciencedirect.com, eda.admin.ch, bergfex.ch, doi.org, who.int, swisstph.ch, swissheart.ch, onlinelibrary.wiley.com | je 10–33 | Fachquellen in Artikeln |
| my.calenso.com / book.calenso.com | 21 | Terminbuchung Gesundheitscoach |
| event.css.ch | 17 | Anmeldung zu CSS-Webinaren/Kursen |
| www.linkedin.com / ch.linkedin.com | 16 | Profile von Autorinnen und Autoren (keine Firmenseite im Crawl) |
| css-csscoin.onelink.me | 8 | Store-Links CSS Coin-App |
| dialog.css.ch | 4 | Gesundheitspolitischer Blog der CSS |
| www.zurrose.ch, kundenkonto.zurrose.ch | 3 | Online-Apotheke Zur Rose (CSS-Landingpage), Medi+ |
| www.benu.ch | 1 | Online-Apotheke BENU (CSS-Landingpage) |
| app.aepsy.com / www.aepsy.com | 2 | Psychologische Beratung Aepsy |
| www.onlinedoctor.ch | 2 | Online-Hautcheck |
| idana.app | 3 | Gesundheits-Check in Gesundheitsnetzwerken |
| css-coin.ch | 2 | Partner-Bewerbung CSS Coin |
| active365.css.ch | 3 | Punkte-Rechner active365 |
| www.well.ch | 1 | Well-Plattform |
| www.priminfo.admin.ch | 1 | Franchisenrechner des BAG |
| www.medidata.ch | 1 | Datenaustausch Leistungserbringer |
| glaub-an-dich.css.ch, mentalcheck.css.ch, lebenszeit.css.ch, insightcommunity.css.ch, report2025.css.ch, 125.css.ch | je 1–3 | Kampagnen, Selbsttest psychische Gesundheit, Kundencommunity, Geschäftsbericht, Jubiläum |

Die Social-Media-Links stehen nur im Seitenfooter, den der Crawl entfernt hat; sie sind in Abschnitt 9 aus dem Live-HTML von www.css.ch belegt.

## 3. Prämienrechner `calculator.css.ch`

Quellen: https://calculator.css.ch/start?lang=de, die öffentliche Übersetzungsdatei https://calculator.css.ch/api/translations/de und `https://calculator.css.ch/assets/config/config.json` (abgerufen 4.12.2026). Den Rechner habe ich nicht ausgefüllt.

- **Technik:** Angular-SPA (Seitentitel «Prämienrechner», Paket `web-calc-health`). Sie ruft die API `api.css.ch/css/angebot/v2/kv/web/rechner` und öffentliche Stammdaten (z. B. alle PLZ) ab.
- **Schritte (Navigationsleiste):** Personen → Versicherungen → Angebot → Personalien/Bestellung → Abschluss.
- **Schritt «Personen erfassen»:** pro Person **Geschlecht**, **Geburtsdatum** (Tag/Monat/Jahr; für Ungeborene «Geburtstermin»/«vorgeburtlich»), **PLZ**, **Vorname (optional)**. Mehrere Personen möglich («Person hinzufügen»), Hinweis auf Familienrabatt. Button «Preis sehen», Option «Empfehlung der CSS anzeigen».
- **Schritt «Versicherung auswählen»:** Grundversicherung mit Modell (Standard, Hausarzt, HMO/Gesundheitspraxis, Telmed, Multimed), **Franchise**, **Unfalldeckung mit/ohne**, ggf. Wahl von Arzt/Praxis (mit Arztsuche, Filter «Rabatt», «Nimmt neue Personen auf»). Zusatzversicherungen u. a. Ambulant/Spital/Alternativ myFlex (Stufen Economy/Balance/Premium), Gesundheitskonto, Zahnpflege, Heilungskosten Unfall, Kapital bei Tod/Invalidität, Private Assistance.
- **Ausgabe:** Prämie in **CHF pro Monat** pro Person und «Total aller Personen». Danach «Angebot prüfen» mit Versicherungsbeginn und Vertragsdauer für Zusatzversicherungen.
- **Ohne Personendaten zum Preis?** Laut Ablauf ja: Für den Preis braucht es nur Geburtsdatum, Geschlecht und PLZ; der Vorname ist optional. Name, Adresse, E-Mail, Telefon, Nationalität und bisherige Kasse werden erst im Schritt «Offerte bestellen» bzw. für den Online-Abschluss verlangt. Für Zusatzversicherungen folgen **Gesundheitsfragen** (Grösse/Gewicht, Krankengeschichte, Medikamente usw.). *Nicht live durchgespielt, abgeleitet aus Schrittfolge und Texten.*
- **Weitere Funktionen:** «Später fortsetzen» (Link per E-Mail), Offerte als PDF per E-Mail, Hilfe-Telefon 0844 277 277 (Mo–Fr 8–18 Uhr). Hinweis im Text: Die Offerte basiert auf den Prämien eines Jahres; nach BAG-Genehmigung gelten ab dem Folgejahr ggf. neue Prämien.
- **Verwandt:** `home.css.ch/start` (Hausrat/Haftpflicht) und `travel.css.ch/start` (Reiseversicherung) sind eigene Rechner/Abschlussstrecken (nur aus den lokalen Links bekannt, Inhalt nicht geprüft).

## 4. myCSS (Web-Portal) – öffentliche Seiten

Quellen: https://my.css.ch/?lang=de&tid=91, öffentliche Konfiguration https://my.css.ch/env/config.json, Übersetzungen https://my.css.ch/assets/translations/de.json und …/ch.json, lokale Seiten `mycss-kundenportal.md`, `mycss-app.md`, `support.md`.

- **Host:** `my.css.ch` (Login: https://my.css.ch/?lang=de&tid=91; Registrierung: https://my.css.ch/onboarding/start?lang=de&tid=91). Identity-Provider `id.css.ch`, Kobil-Geräteaktivierung über `login.css.ch`.
- **Wer darf:** Alle Personen ab 18, die bei der CSS Gruppe krankenversichert sind.
- **Registrierung (laut css.ch, ca. 5 Minuten):** Kundennummer, Mobiltelefon (SMS-Code), E-Mail-Adresse, AHV-Nummer (beides auf der Versicherungskarte) und eine CSS-Dokumentennummer. Laut Übersetzungstexten gibt es alternativ einen **Aktivierungsbrief per Post** («Sie erhalten den Aktivierungscode in den nächsten Tagen per Post»). Passwortregeln: mind. 8 Zeichen, eine Zahl, Gross- und Kleinbuchstaben.
- **Login-Methoden (aus den Texten):** Web mit Konto/Passwort über id.css.ch (Details *nicht verifiziert*); App mit **6-stelligem App-Code**, optional **Face ID / Fingerabdruck**. Nach dem ersten Login: Nutzungsvereinbarung, Push-Benachrichtigungen, Umstellung auf digitale Dokumente.
- **Funktionen laut css.ch:** Rechnungen einreichen (App: Foto), Status «Empfangen/In Bearbeitung/Abgerechnet», Leistungsabrechnungen mit NVK, «Was zahlt die CSS?»/Leistungscheck, anerkannte Anbieter und Therapeuten in der Nähe, Medizinische Hilfe (Anlaufstelle je Modell, Telmed/Multimed-Zeitfenster verlängern), Versicherung anpassen (Franchise, Unfalldeckung, Modell, Arzt-Praxis, Sistierung), Dokumente der letzten 5 Jahre (Policen, Steuerauszug, Versicherungsnachweis), digitale Versicherungskarte (App), **Messenger**, **KI-Chatbot** zu Leistungsabrechnungen. Über 1 Mio. Nutzende.
- **Deep-Links im Crawl** (nur nach Login nutzbar): `/entry/insurance/benefit-check`, `/entry/invoice/send-invoice`, `/entry/invoice/statements/open-statements`, `/entry/insurance/doctor-mutation`, `/entry/insurance/basic-insurance-mutation`, `/entry/insurance/accident-coverage-mutation`, `/entry/insurance/insurance-card`, `/entry/insurance/insurance-confirmation`, `/entry/profile/documents/policies`, `/entry/profile/documents/tax-statements`, `/entry/profile/address-mutation`, `/entry/profile/settings/personal-data`, `/entry/profile/settings/payment-details`, `/entry/health/medical-help`, `/entry/notifications/general-request-form`, `/entry/notifications/invoice-inquiry-form`, `/entry/notifications/benefit-inquiry-form`, `/entry/notifications/request-consultation-form`, `/entry/notifications/basic-insurance-break`, `/entry/notifications/accident-report-creation/start`.
- **Sprachen:** Deutsch, Français, Italiano, English und **Schwiizerdütsch** (Einstellung «Sproch»). In den Übersetzungsdateien gibt es keinen Hinweis auf weitere Dialekte (Wallis, Bern usw.).
- **Support:** Kontaktformulare App-Support und Portal-Support auf css.ch, Telefon 0844 277 397 (myCSS-Support) bzw. 0844 277 277 (Kundenservice, Mo–Fr 8–18 Uhr, Wartezeit ca. 3 Min.).

## 5. myCSS-App in App Store und Google Play

| | Apple App Store (CH) | Google Play (CH) |
|---|---|---|
| Link | https://apps.apple.com/ch/app/mycss/id1133551270 | https://play.google.com/store/apps/details?id=ch.css.mycss |
| Anbieterin | CSS Kranken-Versicherung AG | CSS Kranken-Versicherung AG |
| Bewertung | **4,5 / 5** bei **26'147** Bewertungen | **4,3 / 5**, ca. **11'000** Rezensionen (Zahl aus dem Seitenquelltext, Zuordnung nicht ganz eindeutig) |
| Downloads | – | **500'000+** |
| Version | 3.0.1850 | 3.0.1850 |
| Letztes Update | 19. Nov. (Jahr nicht angezeigt, vermutlich 2026) | 17.11.2026 |
| Voraussetzung | iOS/iPadOS 17.0 oder neuer, 101,2 MB | *nicht verifiziert* (css.ch nennt noch «ab iOS 15 und Android 10») |
| Sprachen | Deutsch, Englisch, Französisch, Italienisch | *nicht angezeigt* |
| Preis | gratis, Kategorie Gesundheit & Fitness, Alter 9+ | gratis |

**Beschreibung (beide Stores):** «myCSS ist das beliebte Kundenportal für Versicherte der CSS.» Sofort sehen, was die CSS zahlt; Rechnungen in Sekunden online einreichen; alle Versicherungen und Kosten im Überblick; vieles selber erledigen; personalisierte Empfehlungen; rund um die Uhr; geschützter Zugriff «wie beim E-Banking»; Unterlagen der letzten 5 Jahre. Nur in den Stores der Schweiz und der Nachbarländer erhältlich.

**Release Notes 3.0.1850 (wörtlich):** «Dank der Rückmeldungen unserer Nutzer haben wir myCSS weiter optimiert und verbessert. … Smarter Chat: Unser Chat-Assistent beantwortet deine Fragen zu Leistungen jetzt noch besser. Feinschliff: Einzelne Abläufe in der App laufen jetzt noch etwas reibungsloser.»

**Häufige Kritik in Rezensionen** (nur die öffentlich sichtbaren, kleine Stichprobe):
- PDFs lassen sich in der App teils nicht öffnen («Bitte versuchen Sie es erneut»).
- Unklar, welche Rechnungen bezahlt bzw. noch offen sind; Mahnung für eine nicht bemerkte Rechnung.
- Kinderprofil kann nur mit einem Elternteil verknüpft werden.
- iPad nur im Hochformat.
- Frühere Login-Probleme (2020, laut Entwicklerantwort behoben).
- Kritik an App-Berechtigungen (WLAN-Steuerung) und am Namen «myCSS»; Ärger über Beratung beim Wechsel.
- Lob: nützlich, übersichtlich.

## 6. Weitere Apps und Dienste der CSS

**active365** – Präventions- und Bonus-App (Bewegung, Ernährung, Achtsamkeit), bis CHF 400 pro Jahr in activePoints (für Zusatz- oder Sachversicherte der CSS Versicherung AG), ab 16 Jahren. Betreiberin: **eTherapists GmbH**, im Store unter CSS Kranken-Versicherung AG. Hat laut Datenschutzinformation einen **KI-gestützten Assistenten** (läuft auf Amazon Bedrock, AWS-Rechenzentren in der EU; Konversationen gehen nicht an die CSS; nur mit ausdrücklicher Einwilligung). Separates Login, nicht mit myCSS verbunden. App Store: 4,5 / 5 bei 7'639 Bewertungen, Version 27.3.0, Sprachen DE/EN/FR/IT/ES. Support 0844 277 365.
Links: https://www.css.ch/de/privatkunden/meine-gesundheit/gesundheit-foerdern/active365.html · https://apps.apple.com/ch/app/active365/id1524922370 · https://play.google.com/store/apps/details?id=ch.css.active365 · Punkte-Rechner https://active365.css.ch/

**Well** – Gesundheitsplattform: Symptom-Checker, «Mein Assistent» (was im Krankheitsfall zu tun ist, je Modell), Arzt-Chat, Telemedizin, e-Rezept/Online-Apotheke, Apothekensuche, persönliches Dossier. Betreiberin: **Well Gesundheit AG**, gemeinsam getragen von CSS, Medi24, Visana, Zur Rose, Galenica und SMN. Gratis für CSS-Versicherte; keine Gesundheitsdaten an Versicherer. Für Telmed-Versicherte ist der Symptom-Checker eine anerkannte Erstanlaufstelle (laut Rechner-Texten). App Store: 4,0 / 5 bei 312 Bewertungen, Version 2026.11.20, DE/EN/FR/IT.
Links: https://www.css.ch/de/privatkunden/meine-gesundheit/beratung/well.html · https://www.well.ch/funktionalitaten/ · https://apps.apple.com/app/apple-store/id1566346365 · https://play.google.com/store/apps/details?id=ch.well.healthapp

**enjoy365** – Gesundheits-Shop für CSS-Versicherte, 30–70 % Rabatt für Zusatzversicherte (Kundenvorteil max. CHF 2'000/Jahr), Partner-Angebote auch für Grundversicherte. Angebot der CSS Holding AG, betrieben von **Health Service 365 AG** (Tochter der Nishcom AG), Telefon 031 539 13 52. Separates Login. App Store: 4,5 / 5 bei 503 Bewertungen, Version 4.3.12, DE/EN.
Links: https://enjoy365.ch/?tid=91 · https://apps.apple.com/ch/app/enjoy365/id1520382107 · https://play.google.com/store/apps/details?id=ch.enjoy365.app

**CSS Coin** – Prepaid-Bezahl-App: 1 Coin kostet CHF 0.70 und ist CHF 1 wert, über 1'500 Partner, max. 500 Coins pro Jahr, ab 16 Jahren mit Zusatzversicherung. Betrieb durch Health Service 365 AG, Rabatt finanziert durch CSS Holding AG. Support info@css-coin.ch. App Store: «CSS Coin», 4,5 / 5 bei 348 Bewertungen, Version 1.3.49, DE/EN. Der Google-Play-Kurzlink führt auf das Paket `ch.enjoy365.app.reverse`.
Links: https://www.css.ch/de/privatkunden/richtig-versichert/krankenkasse/sparen-optimieren/coin.html · https://apps.apple.com/ch/app/css-coin/id6743491581 · https://css-coin.ch/partner

**Aepsy** – digitale Plattform für psychologische Beratung (auch ohne Diagnose, nicht für Krisen). Fragen beantworten, Vorschläge mit Hörproben, Bezahlung bei Aepsy, Rechnung bei der CSS einreichen. Aepsy ist auch im Portfolio von SwissHealth Ventures (CSS).
Links: https://www.css.ch/de/privatkunden/schnell-erledigt/hilfe-erhalten/leistungscheck/psychologische-beratung.html · https://app.aepsy.com/p/css · https://www.aepsy.com/de/

**Online-Apotheken** – Zur Rose (Rabatte auf Generika/Biosimilars, Kennenlern-Paket, Medi+ für Medikamentenplan; Voraussetzung Grundversicherung CSS + Zur-Rose-Konto) und BENU; ausserdem MediService (nur Bestellformular-PDF im Crawl).
Links: https://www.css.ch/de/privatkunden/meine-gesundheit/beratung/apotheken-medikamente/online-apotheke.html · https://www.zurrose.ch/de/css · https://www.benu.ch/css

**Weitere** (nur aus lokalen Links, Inhalt nicht live geprüft):
- Gesundheitscoach-Terminbuchung über Calenso: https://my.calenso.com/book/css-gesundheitscoach
- Online-Hautcheck: https://www.onlinedoctor.ch/css
- Selbsttest psychische Gesundheit: https://mentalcheck.css.ch/de/
- Webinare/Kurse: https://event.css.ch/ (einzelne Event-Links im Crawl)
- Podcast «Hallo Gesundheit»: https://open.spotify.com/show/71NAPhC5f2uyIPBpo18555 · https://podcasts.apple.com/ch/podcast/hallo-gesundheit-der-podcast-der-css/id1569562493
- Kunden-Community: https://insightcommunity.css.ch/landingpage/
- Gesundheitspolitischer Blog: https://dialog.css.ch
- Geschäftsbericht: https://report2025.css.ch/
- Stellen: https://jobs.css.ch/

## 7. Chatbot, Voicebot, WhatsApp, KI im Kundenservice

**Was es heute gibt (verifiziert):**
1. **KI-Chatbot in myCSS – «Rechnung einfach erklärt».** Die myCSS-Übersetzungsdatei enthält: Titel «Rechnung einfach erklärt», Wasserzeichen «Diese Inhalte hat eine KI für Sie erstellt.», Link auf https://www.css.ch/lea-bot und Dialog «Chat beenden». Im Code wird das **Cognigy Webchat**-Widget geladen (`assets/cognigy-webchat/webchat.js`, Anmeldung per OIDC-Token). Es gibt Feature-Flags `cognigy-webchat` (Standard aus) und `cognigy-webchat-mobile-only` (Standard an). Das deutet auf **App-first** hin; die echten Flag-Werte kommen live von Flagsmith und sind *nicht verifiziert*. Der Name «Lea» steht nur in der Kurz-URL; ob der Bot so heisst, ist *nicht verifiziert*.
   - **Nutzungsbedingungen** (https://www.css.ch/de/privatkunden/schnell-erledigt/mycss-kundenportal/chatbot.html): «Der Chatbot im Kundenportal myCSS unterstützt Sie rund um die Uhr bei Fragen zur Leistungsauskunft.» Antworten mit Sprachmodellen, «rechtlich unverbindlich», können «unvollständig, ungenau, missverständlich oder nicht aktuell sein». Massgebend sind Leistungsabrechnung und Entscheide. Daten gehen per HTTPS an eine Azure-Cloud in der EU, betrieben von einem Vertragspartner in Deutschland; Transkripte bis **30 Tage** gespeichert; Konversationen werden zur Verbesserung ausgewertet. Wer das nicht will, soll Portalnachrichten nutzen. Eine automatische Übergabe an Menschen wird nicht erwähnt. Modell und Anbieter werden nicht genannt.
   - **Release Notes** myCSS 3.0.1850 (Nov. 2026): «Smarter Chat: Unser Chat-Assistent beantwortet deine Fragen zu Leistungen jetzt noch besser.»
2. **Messenger in myCSS** (Mitarbeitende): «Fragen Sie uns doch einfach per Messenger – das ist so ähnlich wie WhatsApp.» (lokal `mycss-app.md`). In der Mundart-Version heisst der Chat «Persönlechi Berotig». Es gibt auch ein Flag für «Rückruf-Termin» (contact-center-callback-appointment-button).
3. **KI-Assistent in active365** (Coaching, Amazon Bedrock, EU; siehe Abschnitt 6).
4. **Kundenservice-Center** arbeitet laut Stellenbeschrieb «telefonisch, per E-Mail oder Chat» (lokal `berufswelten/kundenservice-center.md`).

**Frühere/weitere Hinweise:**
- **Sprachassistent (CSS Kickbox, 2021):** Ein Usability Engineer der CSS baute einen Prototyp mit Spracherkennung und -ausgabe für Fragen zu Prämie, Franchise und Leistungsdeckung, gezielt für ältere Menschen; Auszeichnung mit einer «GoldBox». Ob daraus ein Produkt wurde: *nicht verifiziert*. https://www.css.ch/de/ueber-css/antrieb/innovationen/css-kickbox-sprachassistent.html
- **«SIA», intelligenter Assistent auf der CSS-Website:** Fallstudie der Agentur VASS/One Inside (20.9.2024), gebaut mit Unic; NLP, Middleware, SolrCloud, Adobe Experience Manager. https://vasscompany.com/en/our-work/insurance-bot-css/ – In den heutigen JS-Bundles von www.css.ch fand ich **kein** Chat-Widget. Ob SIA noch live ist: *nicht verifiziert*.
- **Voicebot am Telefon / WhatsApp-Kanal:** nichts gefunden (*nicht verifiziert*, dass es keinen gibt). Die CSS warnt, dass Betrüger per SMS/WhatsApp auf gefälschte Seiten locken (lokal `phishing-mails.md`).

**Was CSS öffentlich zu KI sagt:**
- KI in der **Rechnungsprüfung** (Leistungskostenmanagement), laut CSS «im Sinne unserer Kundschaft»: https://www.css.ch/de/ueber-css/antrieb/innovationen/rechnungspruefung-ki.html
- **CSS Gesundheitsstudie 2026:** Der Anteil, der KI-Chatbots zur Einordnung von Symptomen nutzt, stieg von 20 auf 42 %: https://www.css.ch/de/ueber-css/story/medien-publikationen/medien/medienmitteilungen/css-gesundheitsstudie-2026.html
- Interne Entwicklerkonferenz DevCon mit Fokus KI («Generative AI bei der CSS», 2026 «KI & Gesellschaft») – lokal `devcon-*.md`.

## 8. Offizielle Prämiendaten (Open Data)

- **Datensatz:** «Krankenversicherungsprämien», Herausgeber Bundesamt für Gesundheit (BAG), jährlich aktualisiert. Datensatzseite https://opendata.swiss/de/dataset/health-insurance-premiums (Seite lieferte mir HTTP 403; Metadaten über die CKAN-API https://ckan.opendata.swiss/api/3/action/package_show?id=health-insurance-premiums gelesen, letzte Änderung 4.12.2026).
- **Störung:** In der Beschreibung steht: «Aufgrund einer technischen Störung des Download-Servers ist der Zugriff auf die Prämien-Datensätze derzeit nicht möglich.» Mein Testabruf auf `opendata.bagnet.ch` gab HTTP 503.
- **Dateien (laut API):**
  - **Aktuelles Prämienjahr = 2027** (Stand 29.9.2026): `Prämien_CH.csv` / `Prämien_CH.xlsx` (Schweiz), `Prämien_EU.csv/.xlsx`, `Prämien_CHEU.xlsx` (20.11.2026), `Tarife.csv/.xlsx`, `Versichertenbestand_CH.csv/.xlsx`, `Einzugsgebiete.csv/.xlsx`, `Eingeschr.-Tät.gebiete.csv/.xlsx`, `Erläuterungen zu den Prämiendaten.xlsx`.
  - **Prämien 2026:** `Archiv_Praemien_2026.zip` (Archive bis 2011 zurück).
  - Download-URLs haben die Form `https://opendata.bagnet.ch/?r=/download&path=<Base64-Pfad>`, z. B. Prämien_CH.csv: `https://opendata.bagnet.ch/?r=/download&path=L1ByYWVtaWVuL1Byw6RtaWVuX0NILmNzdg%3D%3D`.
- **Lizenz:** opendata.swiss-Nutzungsbedingungen. `Prämien_CH.*`, `Prämien_CHEU.xlsx` und die Archive ab 2021 stehen unter **«Open use»** (`terms_open`). Die übrigen Dateien (Tarife, Versichertenbestand, Prämien_EU, Erläuterungen, Archive bis 2020) unter **«Open use. Must provide the source.»** (`terms_by`). Siehe https://opendata.swiss/terms-of-use.
- **Spalten der Prämiendatei:** *nicht verifiziert* (Erläuterungsdatei wegen 503 nicht abrufbar). Aus früheren Jahrgängen bekannt sind Spalten wie Versicherer (BAG-Nr.), Kanton, Region, Altersklasse, Unfalleinschluss, Tarif/Tariftyp, Franchisestufe/Franchise und Prämie. Vor der Nutzung mit der Erläuterungsdatei prüfen.
- **priminfo.admin.ch:** Downloadseite https://www.priminfo.admin.ch/de/downloads/aktuell mit PDF-Prämienübersichten 2027 (ganze Schweiz `gesamtbericht_ch-2027.pdf`, je Kanton `wegweiser_<KT>-2027.pdf`, z. B. `wegweiser_VS-2027.pdf`), `praemienregionen-2027.xlsx` (Prämienregion je Gemeinde/PLZ/BFS-Nr.), `anzahl_versicherte-2027.pdf`, Versichererverzeichnis `zugelassene-krankenversicherer-2026-10.xlsx/.pdf`, `mutationen_krankenversicherer_2027_de.xlsx`. Eine Lizenz nennt die Seite nicht. Ein Prämienarchiv für frühere Jahre ist verlinkt.
- **CSS im Verzeichnis** (`zugelassene-krankenversicherer-2026-10.xlsx`, geprüft): **BAG-Nr. 8**, Kurzname **«CSS»**, Firma **CSS Kranken-Versicherung AG**, UID CHE-110.130.047, Tribschenstrasse 21, 6002 Luzern, Rechtsform AG, Tätigkeitsgebiet CH sowie EU/EFTA/UK. Arcosana, Intras und Sanagate kommen im Verzeichnis vom Oktober 2026 nicht als eigene Versicherer vor.
- **Kontext:** Mittlere Prämie 2027 laut BAG CHF 412 pro Monat (Medienmitteilung 29.9.2026), 2026 CHF 393.30 (+4,4 %). Diese Werte stammen nur aus einer Suchzusammenfassung; die BAG-Medienmitteilung habe ich nicht selbst geöffnet (*nicht verifiziert*).

## 9. Social Media und weitere offizielle Kanäle

Aus dem Footer von www.css.ch (Live-HTML von https://www.css.ch/de/privatkunden.html, 4.12.2026):

- LinkedIn: https://ch.linkedin.com/company/css_ch
- Instagram: https://www.instagram.com/css_deutsch/
- Facebook: https://www.facebook.com/css.gesundheitspartnerin
- TikTok: https://www.tiktok.com/@cssgesundheitspartnerin
- YouTube: https://www.youtube.com/c/cssch
- Podcast «Hallo Gesundheit» (Spotify): https://open.spotify.com/show/71NAPhC5f2uyIPBpo18555
- myCSS-App: App Store / Google Play (siehe Abschnitt 5)

Nicht gefunden bzw. *nicht verifiziert*: X/Twitter, WhatsApp-Kanal, französisch- oder italienischsprachige Instagram-Konten.

## 10. Was das für unser Produkt bedeutet

**Übergabe-Links für den Bot (Handover):**

| Anliegen | Übergabe an | Link |
|---|---|---|
| Prämie berechnen / Offerte | Prämienrechner | https://calculator.css.ch/start?lang=de |
| Ungeborenes Kind versichern | Prämienrechner | https://calculator.css.ch/start?lang=de&gender=p&firstname=Baby&resume=false |
| Hausrat/Haftpflicht, Reise | Rechner | https://home.css.ch/start?lang=de · https://travel.css.ch/start?lang=de |
| Persönliche Daten, Abrechnung, Rechnung einreichen, Franchise/Modell ändern | myCSS (Login) | https://my.css.ch/?lang=de&tid=91 |
| Noch kein myCSS-Konto | Registrierung | https://my.css.ch/onboarding/start?lang=de&tid=91 |
| Leistungsabrechnung erklären lassen | myCSS-Chatbot «Rechnung einfach erklärt» | via myCSS-App; Bedingungen https://www.css.ch/lea-bot |
| Problem mit myCSS | myCSS-Support | https://www.css.ch/de/privatkunden/schnell-erledigt/mycss-kundenportal/support.html · Tel. 0844 277 397 |
| Allgemeine Frage, Mensch gewünscht | Kundenservice | Tel. 0844 277 277 (Mo–Fr 8–18) · https://www.css.ch/de/privatkunden/schnell-erledigt/hilfe-erhalten/allgemeine-frage.html |
| Symptome / krank | Well-App bzw. 24h medizinischer Rat | https://www.css.ch/de/privatkunden/meine-gesundheit/beratung/well.html · https://www.css.ch/de/privatkunden/meine-gesundheit/beratung/medizinischer-rat-24h.html |
| Psychische Belastung (keine Krise) | Aepsy | https://www.css.ch/de/privatkunden/schnell-erledigt/hilfe-erhalten/leistungscheck/psychologische-beratung.html |
| Medikamente bestellen | Online-Apotheke | https://www.css.ch/de/privatkunden/meine-gesundheit/beratung/apotheken-medikamente/online-apotheke.html |
| Bonus/Prävention | active365 | https://www.css.ch/de/privatkunden/meine-gesundheit/gesundheit-foerdern/active365.html |
| Neutrale Franchisenberechnung | BAG | https://www.priminfo.admin.ch/de/sparen/franchisenrechner |

**Was myCSS schon kann – unser Konto- und Chatverlauf-Feature soll das nicht nachbauen:**
- Login mit Identität (id.css.ch/Kobil, App-Code, Face ID), Dokumente der letzten 5 Jahre, Policen, Steuerauszüge, Versicherungskarte → **kein eigenes Kundenkonto mit Versicherungsdaten**. Unser Konto höchstens als Demo-Profil oder als Platzhalter «hier würde myCSS/Kobil-SSO andocken» (passt zur arc42-Kontextsicht).
- Rechnungen einreichen, Status, Leistungsabrechnung, «Was zahlt die CSS?», Mutationen → **nicht nachbauen**, sondern per Deep-Link übergeben.
- **KI-Chat zu Leistungsabrechnungen existiert schon** (Cognigy, Azure EU, Speicherung bis 30 Tage). Unser Mehrwert liegt woanders: **Sprache rein (Voice), Antwort im Dialekt der Kundin/des Kunden**, allgemeine Versicherungsfragen vor dem Login, souverän mit Apertus (Schweizer Open-Weights-Modell) statt eines nicht genannten Cloud-Modells.
- **myCSS hat schon «Schwiizerdütsch» als UI-Sprache** (ein generischer Mundart-Text). Unser Unterschied: regionaler Dialekt passend zur Eingabe (Wallis rein, Wallis raus). Die Mundart-Texte in `ch.json` eignen sich als Stilreferenz für Fachbegriffe (z. B. «Grondversicherig», «Unfalldeckig», «Franchise ändere»).
- **Chatverlauf:** myCSS speichert Chat-Transkripte beim Partner höchstens 30 Tage, active365 bis zum Ende der Berechtigung. Unser Verlauf sollte darum kurz, lokal bzw. sitzungsbezogen und ohne Gesundheitsdaten sein, mit klarer KI-Kennzeichnung (wie CSS: «Diese Inhalte hat eine KI für Sie erstellt.») und Hinweis «rechtlich unverbindlich».
- **Technisch anschlussfähig:** CSS baut myCSS mit Angular + Ionic + Capacitor, den Rechner mit Angular, Logging mit Azure. Unser Angular/Ionic-Frontend kann man also plausibel als Widget in myCSS denken, analog zum eingebetteten Cognigy-Webchat.
