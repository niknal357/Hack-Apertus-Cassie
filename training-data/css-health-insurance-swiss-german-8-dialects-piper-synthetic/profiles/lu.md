# Luzern / Innerschweiz dialect reference profile (LU)

**Target spelling:** SwissDial-aligned central Luzern German, in a consistent readable Dieth-like texting style. Numbers in `gsw` stay digits. `gsw_spoken` uses the spoken forms below. No `ß`.

## 1. Scope and selected variety

Use the urban Luzern / central Luzern–Sempach–Sursee–Seetal variety. This is the high-Alemannic core described for Luzern in the dialect overview, and it fits the SwissDial LU label. Do not treat the whole canton or all Innerschweiz as one dialect. [S1][S3][S4]

Leave out Entlebuch features that lean Bernese, Schongau forms that lean toward Aargau Freiamt, and the Rigi communities' Schwyzer forms. The Luzerner Hinterland also has local variation. [S3][S4]

For this dataset, normalize variation to the SwissDial LU sample spellings: `ech`, `ond`, `esch`, `de`, `hed`, `mer`, `no`, `öber`, `läbend`, `träffed`. SwissDial samples are brief, so this is a repeatable generation profile, not a claim that every Luzerner uses each form. [S1][C1][C2]

When forms conflict, use modern SwissDial and held-out LU spelling counts before older archival spelling. `ned` is the chosen negative particle; local evidence is mixed and weak, so mark negative forms for native review. Do not reproduce the archival mixture as a second style. [C1][C2][C3]

## 2. Evidence and calibration

| Evidence | Use and limits |
|---|---|
| SwissDial public LU samples [S1] | Direct modern spellings; samples include `ech`, `esch`, `hed`, `de`, `mer`, `ond`, `no`, `öber`, `Chueche`, and plural `-ed` / `-end` forms. This is the primary calibration source. |
| Luzerndeutsch Wikipedia pairs [C1] | 198 pairs tagged `Luzerndeutsch`; mixed topics and localities, including Willisau. Lowercase word counts: `ond` 139 vs `und` 69; `esch` 123 vs `isch` 6; `send` 25 vs `sind` 3; `hed` 31 vs `het` 31; `ned` 3 vs `nid` 0 and `nöd` 0; `de` 236; `em` 71. Frequency supports spellings, not an ideal modern register. |
| Held-out city set [C2] | Read only for spelling counts; no sentences copied. 48 `lu` sentences / 386 tokens: `ech` 13 vs `ich` 0; `mer` 10 vs `mir` 0; `ond` 22 vs `und` 0; `esch` 7 vs `isch` 0; `höt` 3; `de` 6, `d` 3; `chond` 2. No negation tokens in this small subset. |
| ArchiMob R1 [C3] | Old interview transcription spellings from five people resident in LU, 33,209 word tokens. It disagrees: `ned` 95, `nöd` 40, `nid` 14; `und` 434 / `ond` 29; `isch` 375 / `esch` 57; `het` 690 / `hed` 80. Treat it as evidence of age, place, and transcription variation, not as the target norm. |
| Regional descriptions [S3][S4][S8] | Use for the Luzern-area boundary and article description. Fischer's grammar covers the canton but focuses on Sursee/Gäu. |

The local `sgtext.parquet` region column is `unknown` throughout, so it cannot support a Luzern frequency query. The `statworx` set labels LU but is too short and not aligned bilingual evidence. Do not use `city.parquet` sentence content in examples.

## 3. Orthography for this dataset

- Write the sound heard in the selected profile, but keep the spellings and word boundaries easy to read. Swiss German has no single binding everyday orthography. [S5]
- Prefer the public SwissDial spellings over a theoretically consistent phonetic rewrite. `Schwiizer` and `Ziitalter` use doubled `ii`; `Chueche` uses `ue`; `Rögge` preserves the umlaut. [S1]
- Double a long vowel only where the selected LU spelling shows it or the form is established (`Schwiizer`, `Ziitalter`, `bliibe`, `Johr`). Do not insert `ie` for a long /iː/; reserve `ie` for a real glide or established loan spelling. [S1][S5]
- Use `ä`, `ö`, `ü` when that is the selected sound: `Rächnig`, `för`, `öber`, `nöi`. The exact vowel in domain compounds is inferred; keep the lexicon spelling fixed.
- `ue` is retained for the Swiss German diphthong in `Chueche`; do not freely alternate `ue` and `üe`. [S1]
- Use `ech` for first-person singular, `för` for `für`, and `Lozärn` for Luzern. These are specifically noted for the Luzern area. [S5]
- Write initial `ch` for the affricated native forms `Chind`, `Chueche`, `Chrank-`. Do not mechanically replace every standard `k`: keep technical and foreign forms such as `Konto`, `Krankenkasse` only as the lexicon directs. [S1][S7]
- Use standard `st` / `sp` at the beginning of a syllable. Use `scht` when the audible cluster is at a syllable edge, as in the chosen `Selbschtbehalt` and `Frischt`. This choice is consistent across the domain lexicon. [S5]
- Spell the masculine article `de`, feminine `d`, neuter `s`, plural `d`; after `in` use contractions such as `em` where the LU sample has them. Fischer describes the reduced article as `de(r), d, (d)s`; this profile picks the SwissDial-friendly forms. [S1][S8]
- Do not add apostrophes to contractions: `d Frau`, `s Formular`, `s isch` if needed. Write apostrophes only for a genuine omitted letter. [S5]
- Use sentence-case capitalization and capitalize nouns as in Swiss Standard German. Use `Si` for polite address; keep pronouns lower-case except at sentence start. Public LU samples capitalize the sentence-initial articles inconsistently, so normalize them. [S1]
- Use spaces between words. Write the nasal linker fused where SwissDial does: `woni`; avoid unclear glued strings elsewhere. [S1][S5]
- No l-vocalization rule is adopted: the evidence gathered here does not establish a consistent LU `l` pattern. Do not add `u` spellings such as `Bue` by analogy with another region.
- Punctuation follows Swiss Standard German. Use question marks for questions; commas for subordinate clauses; Swiss quotes `«…»` when quotes are needed. Avoid spelling a dialect pronunciation by deleting punctuation.
- Write numbers with digits in the translation field: `300 Franke`, `10 %`, `1'500`, `Fr. 15.50`. Spell them as words only in `gsw_spoken`.

## 4. Morphology and function words

### Personal pronouns

| Person | Subject | Object | Possessive / note |
|---|---|---|---|
| 1 singular | `ech` | `mech` | `min`; first-person spellings supported by LU samples / regional guidance [S1][S5] |
| 2 singular familiar | `du` | `dech` | `din`; forms beyond the pronoun are working defaults |
| 3 singular masculine | `er` | `en` | `sin` |
| 3 singular feminine | `si` | `si` | `ihri` |
| 3 singular neuter | `es` | `es` | `sis` |
| 1 plural | `mer` | `eis` | `üsi`; `mer` is attested in SwissDial and city spellings [S1][C2] |
| 2 plural | `ir` | `eich` | `öichi` |
| 3 plural | `si` | `si` | `ihri` |
| Polite singular/plural | `Si` | `Ihne` | `Ihri`; use plural verb agreement, an inferred customer-service convention |

### Articles

| Function | Masculine | Feminine | Neuter | Plural |
|---|---|---|---|---|
| Definite, subject/object | `de` | `d` | `s` | `d` |
| After `in` / common dative | `em` | `de` | `em` | `de` |
| Indefinite | `en` | `e` | `es` | — |

Use `de Blair`, `d Frau`, `s Formular`, `d Unterlage`; not Bernese `dr` as the default. Definite article evidence is Fischer plus SwissDial (`de Blair`, `d Schwiizer`, `D Frau`). [S1][S8]

### Verb paradigms

These are usable translator defaults. Forms in bold are directly supported by the calibration evidence; the rest are regularized working forms and need native review. `Si` agrees with the plural. Plural suffixes are lexical: SwissDial has both `träffed` and `läbend` / `ifassend`, so do not apply one ending blindly. [S1][C1]

| Verb | Infinitive | ech | du | er / si / es | mer / ir / si / Si |
|---|---|---|---|---|---|
| sein | si | be | besch | **esch** | **send** |
| haben | ha | ha | hasch | **hed** | **hend** |
| werden | wärde | wärde | wirsch | wird | wärded |
| können | chöne | cha | chasch | cha | **chönd** |
| müssen | müesse | mues | muesch | mues | müend |
| wollen | welle | wott | wottsch | wott | wend |
| sollen | sölle | söll | söllsch | söll | söled |
| dürfen | dörfe | derf | derfsch | derf | dörfed |
| gehen | go | gang | gasch | goht | **gönd** |
| kommen | cho | chum | chunsch | **chond** | **chömed** |
| geben | gäh | gibe | gisch | git | gänd |
| nehmen | näh | nim | nimmsch | nimmt | nähmed |
| sagen | säge | säg | sägsch | seit | säged |
| machen | mache | mach | machsch | macht | mached |
| zahlen | zahle | zahl | zahlsch | zahlt | zahled |
| schicken | schicke | schick | schicksch | schickt | schicked |
| bekommen | übercho | überchume | überchunsch | überchond | überchömed |
| wissen | wüsse | weiss | weisch | weiss | wüssed |
| sehen | gseh | gseh | gsehsch | gseht | gsehnd |
| look / luege | luege | luege | luegsch | luegt | lueged |
| tun | tue | tue | tuesch | tuet | tüend |

`kommen` is chosen as `chond` for third singular and `chömed` for plural; the city spelling evidence has two `chond` tokens and one SwissDial sample has `chömed`. This resolves the v1 card's `chond (?) / chunnt`. `haben` uses `hed` because SwissDial uses it, while local written and archival samples vary with `het`. [S1][C1][C2]

### Participles, negation, and grammar

| Infinitive | Past participle | Infinitive | Past participle |
|---|---|---|---|
| sein | `gsi` | haben | `gha` |
| werden | `worde` | können | `chöne` |
| müssen | `müesse` | wollen | `welle` |
| sollen | `sölle` | dürfen | `dörfe` |
| gehen | `gange` | kommen | `cho` |
| geben | `gäh` | nehmen | `gno` |
| sagen | `gseit` | machen | `gmacht` |
| zahlen | `zahlt` | schicken | `gschickt` |
| bekommen | `übercho` | wissen | `gwüsst` |
| sehen | `gseh` | luege | `gluegt` |
| tun | `ta` | — | — |

- Use the perfect, not a German-style preterite: `Ech ha ... gmacht`, `Mer send ... gange`. Swiss German generally lacks a productive simple past. [S7]
- Ordinary infinitives often end in `-e`; spoken endings may reduce. Keep the lexicon's `-e` where shown. Common short forms include `si`, `ha`, `go`, `cho`, `gäh`, `näh`, `gseh`, `tue`.
- Use familiar forms `ned` (not), `kei` (no/none), `nüt` (nothing), `no` (still/yet), `scho` (already). Only `ned` has mixed local count evidence; this is a selected house form. [C1][C3]
- Relative `wo` is general Swiss German; use the linker in `woni` where natural. [S1][S7]
- Diminutives use `-li`: `Chindli`, `Briefli`, `Momentli`. [S7]
- Questions: `wär` who, `was` what, `wo` where, `wohi` where to, `wocher` from where, `wänn` when, `wieso` why, `wie` how, `wie viel` how much, `ob` whether. These exact LU spellings are mostly inferred.
- Function words: `will` because, `dass`, `wenn`, `ob`, `demet` (so that), `aber`, `oder`, `aso` (so), `i` (in), `em` (in the), `uf` (on/to), `vo` (of/from), `met` (with), `för` (for). `will` and `demet` need local review.
- Polite subjunctive: `Chönnted Si mir bitte ...?`, `Wäred Si so guet ...?`, `Hätted Si no ...?`; first-person conditional `Ech hätt ...`. Use `chönnted Si`, not an informal `du` request.

## 5. Numbers and units as spoken

Keep digits in `gsw`; read them using these working Luzern forms in `gsw_spoken`. The numbered forms are common Swiss German but this full table is inferred rather than directly recorded in the small LU sample set. Mark it for native review. [S1][C2]

| Digits | Spoken form |
|---|---|
| 0–10 | `null, eis, zwoi, drü, vier, füf, sechs, sibe, acht, nüün, zäh` |
| 11–20 | `ölf, zwöuf, drizäh, vierzäh, füfzäh, sächzäh, sibezäh, achzäh, nünzäh, zwänzg` |
| Tens | `zwänzg, drissg, vierzg, füfzg, sächzg, sibezg, achzg, nünzg` (20–90) |
| Hundreds | `hundert, zweihundert, drühundert, vierhundert, fünfhundert, sechshundert, siebehundert, achthundert, neunhundert` |
| Thousands | `tuusig, zweituusig, drütuusig`; compose larger values transparently |
| 1'500 / 2'500 | `tuusig fünfhundert` / `zweituusig fünfhundert` |
| 10 % | `zäh Prozänt` |
| CHF 300 | `drühundert Franke` |
| Fr. 15.50 | `füfzäh Franke füfzg Rappe` |
| Ordinal dates | `am 1. Januar` is spoken `am erschte Januar`; `am 30. Novämber` is `am drissigste Novämber` |
| Year 2026 | `im Johr 2026`; spoken `im Johr zwöituusig sechsäzwänzg` (inferred; a speaker may say the year differently) |
| Times | `8 Uhr` is read `am achti`; 8:30 as `am halbi nüüni` |
| Phone | Read each digit separately; e.g. `079 123 45 67` -> `null sibe nüün eis zwei drü vier füf sechs sibe` |

| German month | LU form | German weekday | LU form |
|---|---|---|---|
| Januar | Januar | Montag | Mäntig |
| Februar | Februar | Dienstag | Zischtig |
| März | März | Mittwoch | Mettwoch |
| April | April | Donnerstag | Donschtig |
| Mai | Mai | Freitag | Friitig |
| Juni | Juni | Samstag | Samschtig |
| Juli | Juli | Sonntag | Sunntig |
| August | Auguscht | — | — |
| September | Septämber | — | — |
| Oktober | Oktober | — | — |
| November | Novämber | — | — |
| Dezember | Dezämber | — | — |

`Mettwoch`, `Mäntig`, `Zischtig`, `Friitig`, and `morn` / `höt` are supported by the held-out LU spelling list; its sentences are not reproduced. Other date and time forms are inferred. [C2]

## 6. Domain lexicon (Standard German → LU)

Evidence codes refer to the Sources section. `inf.` means no direct Luzern form was found; it is a translator proposal, not a verified local lexeme. The TSV contains full notes for each entry.

| Entry | Entry | Entry | Entry |
|---|---|---|---|
| Krankenkasse → Chrankekasse [inf.] | Krankenversicherung → Chrankevericherig [inf.] | Versicherung → Versicherig [inf.] | Grundversicherung → Grondversicherig [inf.] |
| Zusatzversicherung → Zuesatzversicherig [inf.] | Prämie → Prämie [inf.] | Franchise → Franchise [inf.] | Selbstbehalt → Selbschtbehalt [inf.] |
| Kostenbeteiligung → Choschtebeteiligig [inf.] | Rechnung → Rächnig [inf.] | Leistungsabrechnung → Leistigsabrechnig [inf.] | Rückerstattung → Rückerstattig [inf.] |
| Rückzahlung → Rückzahlig [inf.] | Versicherungspolice → Versicherigspolice [inf.] | Police → Police [inf.] | Versichertenkarte → Chrankekassecharte [inf.] |
| Krankenkassenkarte → Chrankekassecharte [inf.] | Versicherungsdeckung → Versicherigsdeckig [inf.] | Deckung → Deckig [inf.] | Leistung → Leistig [inf.] |
| Anspruch → Aspruch [inf.] | Beitrag → Biitrag [inf.] | Gebühr → Gebühr [inf.] | Kosten → Choschte [inf.] |
| Kostenübernahme → Choschteübernahm [inf.] | Versicherungsvertrag → Versicherigsvertrag [inf.] | Vertrag → Vertrag [inf.] | Versicherungsmodell → Versicherigsmodell [inf.] |
| Hausarztmodell → Huusarztmodell [inf.] | HMO → HMO [inf.] | Telmed → Telmed [inf.] | Prämienverbilligung → Prämieverbilligung [inf.] |
| Krankheit → Chrankheit [inf.] | Krankheitsfall → Chrankheitsfall [inf.] | Unfallversicherung → Unfallversicherig [inf.] | Unfalldeckung → Unfalldeckig [inf.] |
| Kündigung → Chündigung [inf.] | Kündigungsfrist → Chündigungsfrischt [inf.] | Vertragsänderung → Vertragsänderig [inf.] | Zusatzleistung → Zuesatzleistig [inf.] |
| Spitalzusatz → Spitalzuesatz [inf.] | Versicherungsnachweis → Versicherigsnachewiis [inf.] | Selbstbehaltgrenze → Selbschtbehaltgränze [inf.] | Franchisebetrag → Franchisebetrag [inf.] |
| Jahresfranchise → Jahresfranchise [inf.] | Beleg → Beleg [inf.] | Quittung → Quittig [inf.] | Formular → Formular [inf.] |
| Antrag → Aatrag [inf.] | Anmeldung → Aamäldig [inf.] | Abmeldung → Abmäldig [inf.] | Offerte → Offerte [inf.] |
| Saldo → Saldo [inf.] | Kontoauszug → Kontoouszug [inf.] | Konto → Konto [inf.] | Daten → Date [inf.] |
| Datenschutz → Dateschutz [inf.] | Prämienrechnung → Prämierächnig [inf.] | Fälligkeit → Fälligkeit [inf.] | Frist → Frischt [inf.] |
| Geburtsdatum → Geburtsdatum [inf.] | Versicherungsnummer → Versicherigsnummer [inf.] | Abrechnung → Abrechnig [inf.] | Tarif → Tarif [inf.] |
| Leistungskatalog → Leistigskatalog [inf.] | Rückfrage → Rückfrag [inf.] | Verlängerung → Verlängerig [inf.] | Kündigungsschreiben → Chündigungsschriibe [inf.] |
| Überweisung → Überwiisig [inf.] | Bankverbindung → Bankverbindig [inf.] | Mahnung → Mahnig [inf.] | Arzt → Arzt [inf.] |
| Ärztin → Ärztin [inf.] | Hausarzt → Huusarzt [inf.] | Hausärztin → Huusärztin [inf.] | Arztpraxis → Arztpraxis [inf.] |
| Spital → Spital [inf.] | Notfall → Notfall [inf.] | Notfallnummer → Notfallnummer [inf.] | Apotheke → Apothek [inf.] |
| Medikament → Medikament [inf.] | Rezept → Rezept [inf.] | Unfall → Unfall [inf.] | Schwangerschaft → Schwangerschaft [inf.] |
| Brille → Brüle [inf.] | Zahnarzt → Zahnarzt [inf.] | Zahnärztin → Zahnärztin [inf.] | Physiotherapie → Physiotherapie [inf.] |
| Facharzt → Facharzt [inf.] | Kinderarzt → Chinderaarzt [inf.] | Patient → Patient [inf.] | Patientin → Patientin [inf.] |
| Behandlung → Behandlig [inf.] | Untersuchung → Untersuechig [inf.] | Diagnose → Diagnose [inf.] | Operation → Operation [inf.] |
| Schmerz → Schmerz [inf.] | Schmerzen → Schmerze [inf.] | Beschwerde → Bschwerde [inf.] | Krankheitsbild → Chrankheitsbild [inf.] |
| Gesundheit → Gsondheit [inf.] | Pflege → Pfleg [inf.] | Arzttermin → Arzttermin [inf.] | Krankenwagen → Chrankewage [inf.] |
| Röntgen → Röntge [inf.] | Labor → Labor [inf.] | Blut → Bluet [inf.] | Fieber → Fieber [inf.] |
| Impfung → Impfig [inf.] | Allergie → Allergie [inf.] | Reha → Reha [inf.] | Station → Station [inf.] |
| Geburt → Geburt [inf.] | Geburtstermin → Geburtstermin [inf.] | Kind → Chind [S7] | Baby → Baby [inf.] |
| Erwachsene → Erwachseni [inf.] | Angehörige → Aaghörigi [inf.] | Krankenakte → Chrankegschicht [inf.] | Wartezimmer → Wartezimmer [inf.] |
| Gesundheitskarte → Gsondheitscharte [inf.] | Umzug → Umzug [inf.] | Adresse → Adress [inf.] | Familie → Familie [inf.] |
| Name → Name [inf.] | Vorname → Vorname [inf.] | Nachname → Nachname [inf.] | Wohnort → Wohnort [inf.] |
| Telefonnummer → Telefonnummer [inf.] | E-Mail → E-Mail [inf.] | Telefon → Telefon [inf.] | Brief → Brief [inf.] |
| Post → Poscht [inf.] | App → App [inf.] | Termin → Termin [inf.] | Datum → Datum [inf.] |
| Tag → Tag [inf.] | Monat → Monet [inf.] | Jahr → Johr [S1/C1] | Entschuldigung → Entschuldigung [inf.] |
| Moment → Momänt [inf.] | Woche → Wuche [inf.] | Stunde → Stund [inf.] | Minute → Minute [inf.] |
| Sekunde → Sekunde [inf.] | Franken → Franke [S1] | Rappen → Rappe [inf.] | Prozent → Prozänt [inf.] |
| Betrag → Betrag [inf.] | Zahlung → Zahlig [inf.] | Rückmeldung → Rückmäldig [inf.] | Geduld → Geduld [S1] |
| Beraterin → Beraterin [inf.] | Berater → Berater [inf.] | Mitarbeiter → Mitarbeiter [inf.] | warten → warte [inf.] |
| verstehen → verstah [inf.] | erklären → erkläre [inf.] | helfen → hälfe [inf.] | fragen → frage [inf.] |
| antworten → antworte [inf.] | sagen → säge [inf.] | geben → gäh [inf.] | nehmen → näh [inf.] |
| machen → mache [C2] | zahlen → zahle [inf.] | schicken → schicke [inf.] | bekommen → übercho [inf.] |
| wissen → wüsse [inf.] | sehen → gseh [inf.] | schauen → luege [S1] | verbinden → verbinde [inf.] |
| prüfen → prüefe [inf.] | melden → mälde [inf.] | bleiben → bliibe [inf.] | senden → schicke [inf.] |
| übernehmen → überneh [inf.] | rechnen → rechne [inf.] | bezahlen → bezahle [inf.] | unterschreiben → unterschriibe [inf.] |
| einreichen → iireiche [inf.] | anrufen → aalüte [inf.] | wiederholen → nomol säge [inf.] | brauchen → bruuche [inf.] |
| dürfen → dörfe [inf.] | können → chöne [inf.] | müssen → müesse [inf.] | wollen → welle [inf.] |
| sollen → sölle [inf.] | reisen → reise [C2] | fahren → fahre [inf.] | kommen → cho [C1/C2] |
| gehen → go [inf.] | lesen → läse [inf.] | unterschieden → unterschide [inf.] | anmelden → aamälde [inf.] |
| abmelden → abmälde [inf.] | anpassen → apasse [inf.] | zeigen → zeige [inf.] | bestätigen → bestätige [inf.] |
| ändern → ändere [inf.] | verlängern → verlängere [inf.] | stornieren → storniere [inf.] | beantragen → beaatrage [inf.] |
| sich erinnern → sech erinnere [S1/C1] | nächstes Jahr → nöchscht Johr [inf.] | letzten Monat → letscht Monet [inf.] | heute → höt [C2] |
| morgen → morn [C2] | gestern → geschter [inf.] | jetzt → jetz [inf.] | nie → nie [inf.] |
| schon → scho [S1/C1] | noch → no [S1/C1] | nur → nume [inf.] | auch → au [C1] |
| etwas → öppis [C3] | nichts → nüt [inf.] | viel → viel [inf.] | wenig → wenig [inf.] |
| mehr → meh [C1] | weniger → weniger [C1] | alle → alli [inf.] | beide → beidi [inf.] |
| wer → wär [inf.] | was → was [inf.] | welcher → welche [inf.] | welche → welchi [inf.] |
| welches → welches [inf.] | wo → wo [C1] | wann → wänn [inf.] | wie viel → wie viel [inf.] |
| ob → ob [inf.] | weil → will [inf.] | dass → dass [S1] | wenn → wenn [inf.] |
| aber → aber [C1] | oder → oder [C1] | also → aso [C1] | und → ond [S1/C1/C2] |
| nicht → ned [C1/C3] | kein → kei [inf.] | keine → kei [inf.] | ja → jo [C1] |
| nein → näi [inf.] | vielleicht → vilicht [inf.] | natürlich → natürlich [inf.] | leider → leider [inf.] |
| gern → gärn [C1] | bitte → bitte [inf.] | danke → danke [inf.] | richtig → rächt [inf.] |
| falsch → falsch [inf.] | genau → gnau [inf.] | ungefähr → öppe [inf.] |  |

## 7. Shibboleths and pitfalls

- `ech`, `för`, `Lozärn` are Luzern/Aargau area spellings; don't replace them with Zürich-style `ich`, `für`, `Züri`. [S5]
- Use `ond`, `esch`, `mer`, `de`, `hed` in this normalized profile. They appear in the LU samples / local spellings. Avoid a generic ZH palette such as `nöd`, `isch`, `mir`, `hät` throughout. Some are historical or individual LU variants, so a flagged occurrence merits review rather than a claim about every speaker. [S1][C1][C2][C3]
- Use `ned` for nicht. Do not default to Bernese `nid` or Zürich `nöd`. ArchiMob shows overlap, so this is a project spelling selection, not a strict dialect boundary. [C1][C3]
- Keep masculine `de`, not Bernese-style `dr`; `d` for feminine, no apostrophe. [S1][S5][S8]
- Use the selected plural forms (`mer läbend`, `d Schwiizer träffed`, `Si hend`). Do not force a generic `-ed` ending onto irregular verbs or change `-end` to `-ed` in the attested `läbend`. [S1]
- Keep `Rossland` for the proper noun in a transliteration adapted from the public LU sample; ordinary foreign proper names can keep their normal spelling. [S1]
- `Grüezi` is the greeting default. Do not use Bernese `Grüessech` as the standard greeting. This service-register choice is conventional, not directly represented in SwissDial samples.
- Do not translate technical Swiss insurance words into unfamiliar regional coinages. Keep `Franchise`, `Prämie`, `App`, `HMO`, `Telmed`, and `E-Mail` recognizable. The domain compounds in the lexicon are conservative phonetic proposals.

| Avoid as the default | Use in this profile |
|---|---|
| `ich` | `ech` |
| `mir` (we) | `mer` |
| `und` | `ond` |
| `isch` | `esch` |
| `nöd` / `nid` | `ned` |
| `hät` / `het` | `hed` |
| `dr Frau` / `d'Frau` | `d Frau` |
| generic `-ed` on every plural verb | lexical forms: `send`, `hend`, `chönd`, `läbend`, `träffed` |

## 8. Customer-service phrases

These are authored working phrases, not copied corpus sentences. Their spellings follow the profile; domain word choices marked inferred above remain unverified.

| Standard German | Luzern / Innerschweiz |
|---|---|
| Guten Tag. | Grüezi. |
| Guten Morgen. | Guete Morge. |
| Guten Abend. | Guete Abig. |
| Wie kann ich Ihnen helfen? | Wie cha-n-i Ihne hälfe? |
| Was kann ich für Sie tun? | Was cha-n-i für Si mache? |
| Einen Moment bitte. | En Momänt bitte. |
| Ich schaue das kurz nach. | Ech luege das schnell noche. |
| Danke für Ihre Geduld. | Danke für Ihri Geduld. |
| Vielen Dank. | Vill Dank. |
| Bitte schön. | Bitte schön. |
| Gern geschehen. | Gärn gscheh. |
| Entschuldigen Sie bitte. | Entschuldige Si bitte. |
| Leider sehe ich Ihre Zahlung noch nicht. | Leider gseh ech Ihri Zahlige no ned. |
| Ich habe Ihre Angaben hier. | Ech ha Ihri Date do. |
| Habe ich richtig verstanden, dass …? | Han ech rächt verstande, dass …? |
| Können Sie das bitte wiederholen? | Chönd Si das bitte nomol säge? |
| Bitte sprechen Sie etwas langsamer. | Reded Si bitte chli langsamer. |
| Können Sie mir Ihre Versichertennummer nennen? | Chönd Si mer Ihri Versicherigsnummer säge? |
| Ich verbinde Sie mit einer Beraterin. | Ech verbinde Si mit ere Beraterin. |
| Ich bleibe kurz in der Leitung. | Ech bliibe churz i de Leitig. |
| Die Verbindung ist unterbrochen. | D Verbindig esch underbroche. |
| Ihre Rechnung ist noch offen. | Ihri Rächnig esch no offe. |
| Die Prämie wird am 1. Januar abgebucht. | D Prämie wird am 1. Januar abbuucht. |
| Ihre Franchise beträgt 300 Franken. | Ihri Franchise esch 300 Franke. |
| Der Selbstbehalt beträgt 10 %. | De Selbschtbehalt esch 10 %. |
| Wir übernehmen 80 % der Kosten. | Mer übernehmed 80 % vo de Choschte. |
| Das ist durch die Grundversicherung gedeckt. | Das esch dur d Grondversicherig deckt. |
| Die Zusatzversicherung ist nicht betroffen. | D Zuesatzversicherig esch ned betroffe. |
| Bitte schicken Sie uns die Quittung. | Schicked Si eus bitte d Quittig. |
| Sie können das Formular per App einreichen. | Si chönd s Formular per App iireiche. |
| Ich sende Ihnen das Formular per E-Mail. | Ech schick Ihne s Formular per E-Mail. |
| Ich brauche Ihre aktuelle Adresse. | Ech bruuche Ihri aktuelli Adress. |
| Haben Sie seit dem Umzug eine neue Adresse? | Hend Si sit em Umzug e nöii Adress? |
| Ihr Termin ist am 30. November um 8 Uhr. | De Termin esch am 30. Novämber um 8 Uhr. |
| Wir haben Ihre Unterlagen am 12. März erhalten. | Mer hend Ihri Unterlage am 12. März übercho. |
| Der Betrag von CHF 1'500 wurde überwiesen. | De Betrag vo CHF 1'500 esch überwiese worde. |
| Die Zahlung von Fr. 15.50 ist eingegangen. | D Zahlige vo Fr. 15.50 esch iigange. |
| Sie haben 30 Tage Zeit. | Si hend 30 Täg Ziit. |
| Ihre Prämie steigt nächstes Jahr um 4 %. | Ihri Prämie stiigt nöchscht Johr um 4 %. |
| Wir sind morgen ab 9 Uhr erreichbar. | Mer send morn ab 9 Uhr erreichbar. |
| Gibt es sonst noch etwas? | Gits susch no öppis? |
| Gibt es sonst noch etwas, womit ich Ihnen helfen kann? | Gits susch no öppis, wo-n-i Ihne cha hälfe? |

## 9. Reference sentence pairs

New health-insurance examples; none are copied from the held-out city set or copied verbatim from SwissDial. Digits are preserved in the dialect column as required. Around one third contain numeric values.

| Standard German | Luzern / Innerschweiz |
|---|---|
| Guten Tag, Sie sprechen mit der Krankenkasse. | Grüezi, Si reded mit de Chrankekasse. |
| Wie kann ich Ihnen heute helfen? | Wie cha-n-i Ihne höt hälfe? |
| Können Sie mir Ihren Namen sagen? | Chönd Si mer Ihre Name säge? |
| Wie lautet Ihr Geburtsdatum? | Wie luutet Ihr Geburtsdatum? |
| Haben Sie Ihre Versichertenkarte zur Hand? | Hend Si Ihri Chrankekassecharte grad zur Hand? |
| Ich suche Ihre Versicherungsnummer im System. | Ech sueche Ihri Versicherigsnummer im System. |
| Ihre Grundversicherung ist aktiv. | Ihri Grondversicherig esch aktiv. |
| Ihre Zusatzversicherung beginnt im Januar. | Ihri Zuesatzversicherig fangt im Januar aa. |
| Die Prämie wird monatlich abgebucht. | D Prämie wird monatlech abbuucht. |
| Ihre Franchise beträgt 300 Franken pro Jahr. | Ihri Franchise esch 300 Franke pro Johr. |
| Sie zahlen 10 % Selbstbehalt. | Si zahled 10 % Selbschtbehalt. |
| Der maximale Selbstbehalt beträgt 700 Franken. | De höchschti Selbschtbehalt esch 700 Franke. |
| Die Rechnung ist am 15. November ausgestellt worden. | D Rächnig esch am 15. Novämber usgstellt worde. |
| Wir haben Ihre Zahlung über CHF 300 erhalten. | Mer hend Ihri Zahlige über CHF 300 übercho. |
| Der offene Betrag beträgt Fr. 15.50. | De offe Betrag esch Fr. 15.50. |
| Die Rückerstattung kommt in 5 bis 10 Tagen. | D Rückerstattig chunnt i 5 bis 10 Täg. |
| Bitte senden Sie die Rechnung per E-Mail. | Schicked Si d Rächnig bitte per E-Mail. |
| Sie können den Beleg in der App hochladen. | Si chönd de Beleg i de App ufelade. |
| Der Antrag ist noch nicht vollständig. | De Aatrag esch no ned vollständig. |
| Bitte ergänzen Sie das Formular auf Seite 2. | Ergänzed Si s Formular bitte uf Siite 2. |
| Die Frist endet am 30. Juni. | D Frischt endet am 30. Juni. |
| Wir brauchen noch eine Kopie Ihres Vertrags. | Mer bruuched no e Kopie vo Ihrem Vertrag. |
| Ihre Adresse wurde am 1. April geändert. | Ihri Adress esch am 1. April gänderet worde. |
| Haben Sie seit dem 1. Mai ein neues Konto? | Hend Si sit em 1. Mai es nöis Konto? |
| Ihr Umzug ist bei uns eingetragen. | Ihr Umzug esch bi eus iitreit. |
| Wir haben 2 Unterlagen erhalten. | Mer hend 2 Unterlage übercho. |
| Eine Zahlung von CHF 1'500 ist eingegangen. | E Zahlige vo CHF 1'500 esch iigange. |
| Die Kosten betragen ungefähr CHF 250. | D Choschte sind öppe CHF 250. |
| Die Apotheke hat das Rezept am 8. März erhalten. | D Apothek hed s Rezept am 8. März übercho. |
| Ihr Arzttermin ist am 12. Oktober um 8 Uhr. | Ihr Arzttermin esch am 12. Oktober um 8 Uhr. |
| Der Unfall war am 3. Februar. | De Unfall esch am 3. Februar gsi. |
| Die Physiotherapie beginnt nächste Woche. | D Physiotherapie fangt nöchscht Wuche aa. |
| Bitte rufen Sie uns unter dieser Telefonnummer an. | Lüted Si eus bitte under dere Telefonnummer aa. |
| Wir sind am Montag wieder erreichbar. | Mer send am Mäntig wieder erreichbar. |
| Das Gespräch dauert ungefähr 5 Minuten. | S Gspröch duurt öppe 5 Minute. |
| Ich verbinde Sie in 2 Minuten weiter. | Ech verbinde Si i 2 Minute wiiter. |
| Der Betrag wird innerhalb von 14 Tagen überwiesen. | De Betrag wird innert 14 Täg überwiese. |
| Ihre Prämie steigt im nächsten Jahr um 3 %. | Ihri Prämie stiigt nöchscht Johr um 3 %. |
| Wir prüfen die Kostenbeteiligung für 2026. | Mer prüefed d Choschtebeteiligig für 2026. |
| Die Rechnung über CHF 2'500 ist noch offen. | D Rächnig über CHF 2'500 esch no offe. |
| Der Versicherungsvertrag läuft bis am 31. Dezember. | De Versicherigsvertrag lauft bis am 31. Dezämber. |
| Wir können den Termin auf 14 Uhr verschieben. | Mer chönd de Termin uf 14 Uhr verschiebe. |
| Die Behandlung kostet Fr. 80. | D Behandlig choschtet Fr. 80. |
| Ihre Tochter ist im 2. Monat versichert. | Ihri Tochter esch im 2. Monet versicheret. |
| Ihr Sohn ist seit dem 1. Januar bei uns versichert. | Ihr Sohn esch sit em 1. Januar bi eus versicheret. |
| Haben Sie eine neue Rechnung vom Spital? | Hend Si e nöii Rächnig vom Spital? |
| Die Versicherung übernimmt 80 % der Behandlungskosten. | D Versicherig übernimt 80 % vo de Behandligs-Choschte. |
| Sie erhalten innerhalb von 7 Tagen eine Antwort. | Si überchömed innert 7 Täg e Antwort. |
| Der Rückruf erfolgt morgen um 10 Uhr. | De Rückruef chunnt morn am 10 Uhr. |
| Ihre Unterlagen sind bei uns angekommen. | Ihri Unterlage sind bi eus acho. |
| Bitte warten Sie einen Moment. | Warted Si bitte en Momänt. |
| Ich erkläre Ihnen die Franchise kurz. | Ech erkläre Ihne d Franchise churz. |
| Habe ich richtig verstanden, dass Sie umgezogen sind? | Han ech rächt verstande, dass Si umgzoge sind? |
| Können Sie Ihre Frage noch einmal stellen? | Chönd Si Ihri Frag no einisch stelle? |
| Ich kann Ihnen keine persönliche Empfehlung geben. | Ech cha Ihne kei persönlechi Empfehlig gäh. |
| Ist sonst noch etwas offen? | Esch susch no öppis offe? |
| Nein, das ist alles. Vielen Dank. | Näi, das esch alles. Vill Dank. |
| Gern. Ich wünsche Ihnen einen schönen Tag. | Gärn. Ech wönsche Ihne en schöne Tag. |
| Auf Wiederhören. | Uf Wiederlose. |
| Auf Wiedersehen und einen schönen Abend. | Uf Wiederluege ond en schöne Abig. |

## 10. Confidence notes and open questions

- High confidence: target boundaries, regional distinctions, `ech`, `för`, `Lozärn`, SwissDial forms `de`, `hed`, `esch`, `mer`, `ond`, `no`, `öber`, `Chueche`, `Ziitalter`, `träffed` / `läbend`. [S1][S3][S5][C1][C2]
- Medium confidence: `send`, `ned`, `höt`, `chond`, and `chömed`. Some have small counts or conflict with older respondents. [C1][C2][C3]
- Low confidence: exact polite pronouns and subjunctive agreement; most verb cells outside the attested set; insurance compounds; number readings; month and weekday spellings outside the small test set.
- Rechecked v1 uncertainties: choose `chond` over `chunnt`; choose `hed` in the generation profile despite `het` being equally frequent in the mixed Luzerndeutsch pairs; choose `Grüezi` over `Grüessech`; choose `ned` but flag it for native confirmation. `nocher` remains a card form with no local corpus confirmation.
- The most useful next check is a native speaker from central Luzern who regularly writes dialect, especially for negative particle, polite forms, prices, and domain compounds.

## 11. Sources and corpus queries

1. [SwissDial public samples](https://gitlab.inf.ethz.ch/ou-mtc-public/swiss-dial-samples) — direct LU examples; primary orthographic calibration.
2. [SwissDial paper, arXiv:2103.11401](https://arxiv.org/abs/2103.11401) — dialect coverage, spoken corpus, and limits of standardized spelling.
3. [Kanton Luzern, Alemannic dialects](https://de.wikipedia.org/wiki/Kanton_Luzern#Alemannische_Dialekte) — subdialect geography and Fischer references.
4. [Lozäärntüütsch, Alemannische Wikipedia](https://als.wikipedia.org/wiki/Luzerndeutsch) — written regional article and internal subdialect distinctions; its spelling is not imposed on SwissDial outputs.
5. [SRF, Dialekt-Schrift – Wie schreibe ich Mundart?](https://www.srf.ch/radio-srf-1/mundart/dialekt-schrift-wie-schreibe-ich-mundart) — no unified orthography; discussion of `ie`, `scht` / `schp`, apostrophes, and Luzern-area `ech` / `för` / `Lozärn`.
6. [SADS Online](https://dialektsyntax.linguistik.uzh.ch/) — syntax atlas method and regional variation; no individual LU map claim is made here.
7. [Kleiner Sprachatlas, Swiss German features handout](https://www.kleinersprachatlas.ch/arbeitsmaterialien/2_I_KSDS_Arbeitsblaetter_DialekteUndGrammatik_S.pdf) — general Swiss German grammatical patterns (not a Luzern-specific authority for the examples quoted).
8. [FHNW study excerpt, article paradigms / Fischer's Luzerndeutsch](https://irf.fhnw.ch/bitstreams/cae6020f-7909-4bed-9942-49fd4ab912cf/download#page=120) — Fischer's `de(r), d, (d)s` article description and examples; grammar source is historical and regionally focused.
9. [Kanton Luzern, Sprache](https://gruezi.lu.ch/sprache_integration/sprache) — institutional context for spoken Swiss German in daily life.
10. [Schweizerisches Idiotikon](https://www.idiotikon.ch/) — consulted as a dictionary portal; no Luzern health-insurance entry was used because the accessible landing page supplied no entry-level evidence.
11. Local `wikipairs.parquet` query: filter `dialect == 'Luzerndeutsch'` (198 aligned pairs), lowercase `gsw_text`, tokenize words, count `ond/und`, `esch/isch`, `send/sind`, `hed/het`, `ned/nid/nöd`, `de`, `em`, `mer/mir`, and selected frequent items. No complete sentences copied.
12. Local held-out `city.parquet` query: filter `dialect_code == 'lu'` (48 examples, 386 tokens), count spellings only (`ech/ich`, `mer/mir`, `ond/und`, `esch/isch`, `de/d`, `höt`, `morn`, weekdays). No sentences copied or paraphrased.
13. Local ArchiMob Release 1 query: map transcript speaker IDs to `person_file.xml` residents ending `, LU`; count word tokens in their XML `<w>` elements. Historical interviewer / respondent transcriptions vary; used only for variant counts.

---
*Profile scope: central Luzern / Sursee / Seetal; project target: SwissDial LU style. This is a reference profile for synthesis and consistent translation, not a dictionary of every Innerschweiz variety.*
