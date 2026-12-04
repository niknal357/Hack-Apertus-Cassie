# Basel-Stadt profile: modern city Baseldytsch (SwissDial-normalized)

**Use case:** six translators will render health-insurance service conversations for a Piper SwissDial BS voice. This is a production reference, not a claim that Basel has one official written standard.

## 1. Scope and variant

- Target the everyday city Basel-Stadt variety represented by the BS speaker in ETH SwissDial and its sample transcripts.
- Do not imitate the highly stylized, older *Daig* / Fasnacht “pure” Baseldytsch orthography. Its classic phonology and spelling are well documented, but modern Basel speech has shifted and varies by speaker.
- Normalize to the SwissDial sample’s relatively readable, phonetic-but-standard-near spelling. The voice is the reason for choosing this register: the official BS examples write **Küeche**, **Kind**-type K forms, **zwei/drei**, **ich**, **si**, **isch**, **het**, **vo dr**, and **no**.
- Basel-Stadt itself is the anchor. Do not drift into Baselbieterdeutsch, Fricktal, Zürich, Bern, or generic “Swiss German.” Local alternatives are recorded as uncertainty, then the chosen SwissDial-facing spelling is used throughout.
- Use a calm professional register. Keep medical and insurance loans recognizable when a dialect version is not well evidenced. Do not add artificial old-fashioned spellings to sound “more Basel.”
- Confidence marks in the lexicon: `SwissDial sample`, `WP Baseldeutsch n=…`, `City bs n=…` are direct spelling evidence; `(inferred)` means no exact form count was found and the proposed form is a transparent, conservative choice. WP counts come from a broad Baseldeutsch-labeled written corpus, not spoken insurance conversations. City counts are spelling evidence only.

## 2. Orthography rules for this dataset

1. **Length:** double a vowel only where the SwissDial form or the selected lexical form does so (`Schwiizer`, `Ziitalter`, `Huus`, `Johr`). Do not mechanically apply Rudolf Suter’s older doubling system to every word.
2. **Vowels:** write modern rounded `ö/ü` in familiar forms (`hüt`, `Lüt`, `Brülle`, `über`). Retain `ie/üe` when the selected voice transcript uses it (`Ziitalter`, `Küeche`). Do not convert all `ö/ü` to old `ee/yy/i`.
3. **Ä/e:** use `ä` for a clearly open vowel when this is the selected form (`Wätter`, `Adrässe`, `Momänt`, `Prozänt`). Use unstressed `e` for ordinary schwa. SwissDial sample 4 writes `ä schmals Leerzeiche`; use `e` as the default indefinite article and `ä` only where the open sound is intended.
4. **Initial k:** standardize to `k/K` in this dataset (`Kind`, `Küeche`, `Krankekasse`, `kunnt`). Basel speakers differ: the Alemannic article reports that some now say initial `ch` in `Kind`; this profile picks the K spelling used in the short card and held-out BS spelling sample. Do not blanket-convert every K to `ch`.
5. **st/sp:** write familiar compounds with `st/sp`, not a blanket `scht/schp` substitution. Specifically retain `Selbstbehalt`, `Spital`, and `Frist`. Write lexicalized dialect sounds as attested (`schnäll`, `Schwiizer`). The Suter dictionary’s more phonetic `scht/schp` rules describe its older convention, not the SwissDial-normalized target.
6. **Articles:** `dr` masculine nominative (`dr Arzt`); `d` feminine and plural (`d Frau`, `d Rechnige`); `s` neuter (`s Wätter`); `de/em/dr` in common oblique contexts (`mit em Arzt`, `vo dr Kasse`, `mit de Unterlage`). Use separate words.
7. **Clitics:** use `s` and `d` as separate tokens (`Git s no öppis?`, `d Franchise`). Capitalize only sentence-initial `D`/`S`. Do not introduce `D'` or apostrophes for ordinary articles in BS.
8. **Linking n:** prefer the uncontracted SwissDial spelling `wo ich`. If a natural, clearly audible binding n occurs, attach it to the preceding word (`won ich`), never write a free hyphenated `wo-n-i`. The older dictionary documents this attachment rule; avoid over-contracting formal service speech.
9. **Spelling compounds:** keep familiar compounds readable (`Grundversicherig`, `Selbstbehalt`, `Krankekasse`). Do not write compressed phonetic strings that a TTS model may parse as one unfamiliar token.
10. **s and z:** use ordinary `s/z` and `sch` spellings; do not mimic the old Suter dictionary’s specialist `gg`/accent inventory unless the chosen form requires it.
11. **Capitalization:** capitalize nouns, names, months, and sentence starts as in the SwissDial sample. Keep ordinary pronouns and function words lower case. Capitalize formal `Si`, `Ihne`, `Ihri` consistently.
12. **Numbers:** keep numeric values as digits in `gsw` (`300`, `10 %`, `1'500`, `Fr. 15.50`, `30. Novämber`, `2026`). Put the spoken expansions in `gsw_spoken`; do not spell out a number in one field and leave digits in another field inconsistently.
13. **Punctuation:** use ordinary Swiss punctuation and a comma before subordinate clauses where needed. Use `?` for direct questions. Do not spell pauses with repeated dots or TTS hints.
14. **Amounts:** write `Franke`/`Rappe` as ordinary words after the digits (`CHF 300`, `Fr. 15.50`). In speech, say the amount naturally and clearly; no currency code is spoken.
15. **Standard loanwords:** retain `Prämie`, `Franchise`, `App`, `Physiotherapie`, and `E-Mail` unless a native speaker or SwissDial BS sample provides a strong local form. This is a health-service clarity choice.
16. **Negation:** choose `nid` as this profile’s normalized form (WP count 385 vs `nit` 189; `nöd` had no exact matches in the BS-labeled corpus). Keep `nüt` for “nothing.” Do not alternate `nid/nit/nöd` within a conversation.
17. **Notable stable forms:** prefer `hüt` over old `hit`; `öbbis` for “something”; `scho` for “already”; `no` for “still”; `saage` for “say”; `zwei/drei` for cardinals 2/3. Some are not directly sampled in the 5 official BS examples; see confidence notes.
18. **Vocalization and pronunciation:** spell the lexical form, not a guessed phonetic transcription of the speaker’s r. Basel’s uvular r is not a written `ch`; do not transform every r into ch.
19. **Subject pronouns:** write `ich`, not Zürich-like `i` as the default; write `mir` for “we” where that is the subject form and `si` for “they/she.”
20. **Plural verbs:** use the Basel plural `-e` form for regular verbs (`mir läbe`, `si mache`, `Si chönne`). Avoid generic Zurich/Bern `-ed` plurals. Fixed polite subjunctives below are a separate conventional service formula.

## 3. Morphology

### 3.1 Personal pronouns

| Person/case | Basel form | Notes |
|---|---|---|
| I, subject/object | ich / mich | SwissDial spells `ich`; keep it. |
| you, singular informal | du / di / dir | Use only if the customer has opted into informal address. |
| he | er / en / em | `em` is a common dative form. |
| she | si / si / ere | Context distinguishes singular “she” and plural “they.” |
| it | s / s | Neuter pronoun can cliticize as a separate `s`. |
| we | mir / eus | `mir` is subject; `eus` as object is inferred and avoidable. |
| you, plural informal | ir / eich | Not used to address a single customer formally. |
| they | si / si / ene | Dative plural `ene` is a conservative inferred form. |
| formal you | Si / Si / Ihne | Use capital letters; polite verb takes a plural form. |
| possessive formal you | Ihri / Ihre | `Ihri Rächnig`, `Ihri Prämie`; keep formal capitalization. |

### 3.2 Articles

| Use | Form | Example |
|---|---|---|
| masculine nominative | dr | `dr Arzt` |
| feminine nominative/accusative | d | `d Franchise` |
| neuter nominative/accusative | s | `s Formular` |
| plural nominative/accusative | d | `d Unterlage` |
| masculine/neuter dative | em | `mit em Arzt`, `mit em Formular` |
| feminine dative | dr | `vo dr Kasse` |
| plural dative | de | `mit de Unterlage` |
| indefinite | e; ä when clearly open | `e Termin`, `ä schmals Leerzeiche` |
| negative | kei / keini | `kei Rückerstattig`, `keini Zusatzversicherig` |

### 3.3 Present-tense core paradigms

Use the listed citation forms consistently. Many short-card paradigms are not present in the five public BS sentences; these cells are inferred from Basel forms and should be treated as the lower-confidence part of the profile. `mir/ir/si` share the selected plural shape. Formal `Si` uses the same verb as plural `si`.

| Verb | Infinitive | ich | du | er/sie/es | mir / ir / si / Si |
|---|---|---|---|---|---|
| sein | sii | bi | bisch | isch | sin |
| haben | ha | ha | hesch | het | hän |
| werden | wärde | wird | wirsch | wird | wärde |
| können | chönne | cha | kasch | ka | chönne |
| müssen | müesse | muess | muesch | muess | müesse |
| wollen | welle | will | wotsch | will | welle |
| sollen | sölle | söll | söllsch | söll | sölle |
| dürfen | dörfe | darf | dörfsch | darf | dörfe |
| gehen | gön | gang | gosch | goht | göön |
| kommen | choo | chum | chunsch | chunnt | chömme |
| geben | gee | gib | gisch | git | gäbe |
| nehmen | nä | nim | nimmsch | nimmt | näme |
| sagen | saage | saag | saagsch | saagt | saage |
| machen | mache | mach | machsch | macht | mache |
| zahlen | zaale | zaal | zaalsch | zaalt | zaale |
| schicken | schicke | schick | schicksch | schickt | schicke |
| bekommen | überchoo | überchum | überchunsch | überchunnt | überchömme |
| wissen | wüsse | weiss | weisch | weiss | wüsse |
| sehen | gseh | gseh | gsehsch | gseht | gseh |
| look/watch | luege | lueg | luegsch | luegt | luege |
| tun | due | due | duesch | duet | due |

### 3.4 Participles, infinitives, and requests

| Standard German | Basel participle/citation | Note |
|---|---|---|
| been | gsi | Frequent in Basel writing; use perfect, not a productive Standard German preterite. |
| had | gha | Common participle. |
| become/become (aux.) | worde | Common passive/auxiliary participle. |
| been able | chönne | Modal participle often matches the infinitive. |
| had to | müesse | Modal participle. |
| wanted | welle | Modal participle. |
| should | sölle | Modal participle. |
| been allowed | dörfe | Modal participle. |
| gone | gange | Common participle. |
| come | cho | Common participle. |
| given | gee / ggee | Spelling varies; use `gee` in simple service lines. |
| taken | gno | Inferred. |
| said | gseit | Common form. |
| made | gmacht | Common form. |
| paid | zaalt | Inferred from selected `zaale`. |
| sent | gschickt | Corpus-supported. |
| received | übercho | Corpus-supported. |
| known | gwüsst | Corpus-supported, low count. |
| seen | gseh | Corpus-supported. |
| looked | gluegt | Inferred. |
| done | ta / taa | Low confidence; avoid unless necessary. |

- Regular infinitives usually end in `-e` (`mache`, `zahle`, `luege`). Do not restore Standard German `-en`.
- The everyday plural ending is `-e` (`mir läbe`, `si mache`, `Si chönne`). A few suppletive and modal forms (`sin`, `hän`) are lexical, not a general `-ed` rule.
- Polite requests can use the conventional subjunctive formulas `chönnted Si …?`, `wäred Si so guet …?`, `hätted Si …?`. These are formulaic service patterns; do not impose `-ed` on ordinary present-tense plurals.
- Diminutive: `-li`, neuter (`es Formularli`, `es Chindli`). Use sparingly in insurance speech; often inappropriate for serious claims.
- Negation: `nid` after the verb (`Ich cha das nid säge`); `nüt` = nothing; `kei` = no/not any. Place `nid` near the predicate, not before the verb as in English.
- Question words: `wer`, `was`, `wo`, `wänn`, `wie`, `wieso`, `wo ane`, `wo här`, `wievil`. The longer forms are partly inferred; prefer the short common ones.
- Connectors: `wil` (because), `dass`, `wenn`, `ob`, `damit`, `aber`, `oder`, `also`, `denn`. `wil` is the most dialect-marked choice. `wenn` can mean both “when” and “if”; context disambiguates.

## 4. Numbers and units for `gsw_spoken`

The written `gsw` field keeps all numbers as digits. These are the spoken Baseldeutsch expansions for TTS. The number forms are deliberately Basel-near and mostly standard-like, matching the SwissDial sample’s `drei zu zwei` and `achzig`; the long lists beyond the sampled words are lower confidence.

| Value | Spoken form | Value | Spoken form |
|---:|---|---:|---|
| 0–10 | null, eis, zwei, drei, vier, fünf, sechs, sibe, acht, nün, zehn | 11–20 | elf, zwölf, dreizehn, vierzehn, fünfzehn, sechzehn, siebzehn, achtzehn, neunzehn, zwanzig |
| 30 | dreissig | 40 | vierzig | 50 | fünfzig |
| 60 | sechzig | 70 | siebzig | 80 | achtzig | 90 | neunzig |
| 100 | hundert | 1'000 | tausig | 1'500 | tausig fünfhundert |
| 2'500 | zwei tusig fünfhundert | 10 % | zehn Prozänt | CHF 300 | drei hundert Franke |
| Fr. 15.50 | fünfzehn Franke fünfzig Rappe | 2026 | zwei tusig sechsundzwanzig | 30. Novämber | am drissigscht Novämber |

- For amounts under CHF 1, say the integer Franke, then Rappe (`Fr. 15.50` → `fünfzehn Franke fünfzig Rappe`). Exact coin phrasing is inferred; do not add `Rappe` if the source says an integral amount.
- For percentages, say the number then `Prozänt` (`10 %` → `zehn Prozänt`).
- Ordinals add the Basel spoken ordinal (`am achte`, `am drissigscht`). Date spellings stay numeric in `gsw` (`30. Novämber`). Ordinal inflection is inferred; if uncertain, say the date with a neutral number phrase.
- Month names: Januar, Februar, März, April, Mai, Juni, Juli, August, September, Oktober, November, Dezember. `Novämber` is an optional pronunciation cue for speech, but written `gsw` stays `November`.
- Weekdays: Mentig, Zischtig, Mittwuch, Dunschtig, Friitig, Samschtig, Sunntig. City BS corpus supports the first five spellings.
- For years, pronounce grouped numbers naturally (`2026` → `zwei tusig sechsundzwanzig`). Keep `2026` in written `gsw`.
- Time examples: `am halbi nüüni` for 8:30, `am achti` for 8:00, or `8 Uhr` when the service script reads a clock time formally. These speech forms are plausible but not validated in the five SwissDial sentences.
- Read phone numbers digit by digit with a short pause between groups, e.g. `079 123 45 67` → `null siebe nün eis zwei drei vier fünf sechs sibe`; never convert to one large cardinal.

## 5. Health-insurance lexicon

The forms below are the fixed first choice for this dataset. Counts are exact case-insensitive whole-word or phrase occurrences in the local Basel-labeled corpora. The corpus label indicates dialect text, but it does not prove conversational frequency. Keep recognizable insurance terms when no dialect attestation exists.

| Lexicon entries (each mapping includes POS and its own evidence) |
|---|
| Krankenkasse → Krankekasse (Nomen; (inferred)) — Schreibung als Basler K-Form; die genaue Kompositumsform ist nur schwach belegt.<br>Versicherung → Versicherig (Nomen; WP Baseldeutsch n=6) — -ung wird im Dialekt oft zu -ig.<br>Grundversicherung → Grundversicherig (Nomen; (inferred)) — Kompositum; Fachwortstamm bleibt erkennbar. |
| Zusatzversicherung → Zusatzversicherig (Nomen; (inferred)) — Kompositum; Fachwortstamm bleibt erkennbar.<br>Prämie → Prämie (Nomen; (inferred)) — Schweizer Versicherungswort; natürliches Lehnwort, nicht lautmalerisch umformen.<br>Franchise → Franchise (Nomen; (inferred)) — Schweizer Versicherungswort; Fachbegriff unverändert lassen. |
| Selbstbehalt → Selbstbehalt (Nomen; (inferred)) — Fachwort im SwissDial-nahen Schriftbild unverändert lassen.<br>Kostenbeteiligung → Choschtebeteiligig (Nomen; (inferred)) — Kompositum aus Choschte + Beteiligig.<br>Rechnung → Rächnig (Nomen; WP Baseldeutsch n=2) — Belegtes Dialektwort; nicht das Zürcher Rechnig als alternative Form einführen. |
| Leistungsabrechnung → Leistigsabrechnig (Nomen; (inferred)) — Kompositum, transparent gebildet.<br>Rückerstattung → Rückerstattig (Nomen; (inferred)) — Fachwortstamm bleibt erkennbar; -ung > -ig.<br>Rückzahlung → Rückzahlig (Nomen; (inferred)) — Kompositum; -ung > -ig. |
| Arzt → Arzt (Nomen; WP Baseldeutsch n=9) — Standardnahes Fachwort.<br>Hausarzt → Huusarzt (Nomen; (inferred)) — Haus > Huus; compound noun.<br>Ärztin → Ärztin (Nomen; (inferred)) — Fachwort mit üblicher Schriftform. |
| Spital → Spital (Nomen; WP Baseldeutsch n=11) — Schweizer Standardwort, unverändert.<br>Notfall → Notfall (Nomen; (inferred)) — Standardnahes Fachwort.<br>Apotheke → Apotheke (Nomen; WP Baseldeutsch n=2) — Standardnahes Lehnwort. |
| Medikament → Medikament (Nomen; (inferred)) — Fachwort unverändert.<br>Rezept → Rezept (Nomen; (inferred)) — Fachwort unverändert.<br>Unfall → Unfall (Nomen; WP Baseldeutsch n=1) — Standardnahes Fachwort. |
| Schwangerschaft → Schwangerschaft (Nomen; (inferred)) — Fachwort unverändert; unsicher, ob eine stärker lokale Kurzform passt.<br>Brille → Brülle (Nomen; (inferred)) — Modern rounded ü; the older unrounded form is a different spelling.<br>Zahnarzt → Zahnarzt (Nomen; (inferred)) — Fachwort unverändert. |
| Physiotherapie → Physiotherapie (Nomen; (inferred)) — Langes medizinisches Lehnwort; nicht künstlich einkürzen.<br>Kündigung → Kündigung (Nomen; (inferred)) — Schweizer Versicherungswort.<br>Frist → Frist (Nomen; (inferred)) — Standardnahes Fachwort. |
| Vertrag → Vertrag (Nomen; WP Baseldeutsch n=3) — Standardnahes Fachwort.<br>Konto → Konto (Nomen; (inferred)) — Standardnahes Fachwort.<br>Adresse → Adrässe (Nomen; WP Baseldeutsch n=2) — Belegter lokaler Vokal; use the Swiss spelling. |
| Umzug → Umzug (Nomen; WP Baseldeutsch n=8) — Im Infinitivkontext Verb umziehe; als Nomen standardnah.<br>Kind → Kind (Nomen; WP Baseldeutsch n=5) — SwissDial-nahe K-Schreibung. Lokale Aussprache variiert bis Chind.<br>Geburt → Geburt (Nomen; WP Baseldeutsch n=4) — Standardnahes Wort. |
| Formular → Formular (Nomen; (inferred)) — Fachwort unverändert.<br>App → App (Nomen; (inferred)) — Technisches Lehnwort unverändert.<br>Termin → Termin (Nomen; WP Baseldeutsch n=2) — Standardnahes Wort. |
| Brief → Brief (Nomen; WP Baseldeutsch n=6) — Standardnahes Wort.<br>Post → Post (Nomen; WP Baseldeutsch n=4) — Standardnahes Wort.<br>E-Mail → E-Mail (Nomen; (inferred)) — Technisches Lehnwort unverändert. |
| Telefon → Telefon (Nomen; (inferred)) — Standardnahes Wort.<br>Kundenservice → Kundeservice (Nomen; (inferred)) — Kompositum; alternative Service-Schreibung möglich.<br>Beratung → Berootig (Nomen; WP Baseldeutsch n=1) — Basel-vokalisiertes oo, -ung > -ig; inferred. |
| Beraterin → Beroterin (Nomen; (inferred)) — Dialektnahe Vokalform; inferred, keep plain where uncertain.<br>Prämienverbilligung → Prämieverbilligung (Nomen; (inferred)) — Schweizer policy term; keep transparent.<br>Versicherungskarte → Versicherigskarte (Nomen; (inferred)) — Compound with dialect -ig. |
| Versichertennummer → Versicherte Nummere (Nomen; (inferred)) — Clear spoken phrase; separated for readability.<br>Mitglied → Mitglied (Nomen; WP Baseldeutsch n=3) — Standardnahes Wort.<br>Leistung → Leischtig (Nomen; (inferred)) — -ung > -ig. |
| Behandlung → Behandlig (Nomen; WP Baseldeutsch n=6) — -ung > -ig.<br>Behandlungskosten → Behandligschoschte (Nomen; (inferred)) — Transparent compound.<br>Kosten → Choschte (Nomen; (inferred)) — Dialect form; exact spelling inferred. |
| Rechnungskopie → Rächnigskopie (Nomen; (inferred)) — Compound.<br>Beleg → Beleg (Nomen; WP Baseldeutsch n=2) — Standardnahes Wort.<br>Quittung → Quittig (Nomen; (inferred)) — -ung > -ig. |
| Auszahlung → Uuszaalig (Nomen; (inferred)) — -ung > -ig; initial vowel form inferred.<br>Deckung → Deckig (Nomen; (inferred)) — -ung > -ig.<br>Diagnose → Diagnose (Nomen; WP Baseldeutsch n=1) — Medical loanword. |
| Arztzeugnis → Arztzügnis (Nomen; (inferred)) — Dialect -nis spelling inferred.<br>Arbeitsunfähigkeit → Arbetsunfähigkeit (Nomen; (inferred)) — Transparent compound; orthographic reduction inferred.<br>Zusatzdeckung → Zusatzdeckig (Nomen; (inferred)) — Compound. |
| Kundin → Kundin (Nomen; (inferred)) — Standardnahes Wort.<br>Dokument → Dokumänt (Nomen; WP Baseldeutsch n=17) — Vowel is inferred; standard Dokument is also acceptable in careful speech.<br>Unterlage → Unterlage (Nomen; (inferred)) — Standardnahes noun. |
| Prämienrechnung → Prämierächnig (Nomen; (inferred)) — Compound.<br>Versicherungsvertrag → Versicherigsvertrag (Nomen; (inferred)) — Compound.<br>Kundenberater → Kundesberater (Nomen; (inferred)) — Compound; inferred. |
| zahlen → zaale (Verb; WP Baseldeutsch n=18) — Basel source spelling; SwissDial transcript is phonetic but not this item.<br>bezahlen → bezale (Verb; (inferred)) — Transparent prefix + zaale.<br>kosten → choschte (Verb; (inferred)) — Dialect form; exact conjugation varies. |
| warten → warte (Verb; WP Baseldeutsch n=6) — Regular verb; full -e infinitive.<br>verstehen → verstoh (Verb; (inferred)) — Common Basel form; inferred.<br>erklären → erkläre (Verb; WP Baseldeutsch n=1) — Standard-like with -e infinitive. |
| helfen → hälfe (Verb; WP Baseldeutsch n=10) — Umlauted present stem; inferred.<br>fragen → froge (Verb; (inferred)) — Dialect vowel; inferred.<br>antworten → antworte (Verb; (inferred)) — Standard-like; -e infinitive. |
| geben → gee (Verb; WP Baseldeutsch n=274) — Common Swiss German form; corpus-supported.<br>schicken → schicke (Verb; WP Baseldeutsch n=2) — Keep SwissDial-like k/st spelling.<br>erhalten → erhalte (Verb; WP Baseldeutsch n=33) — Formal register; standard-like alternative to überchoo. |
| bekommen → überchoo (Verb; WP Baseldeutsch n=196) — Swiss German lexical choice; corpus-supported.<br>einreichen → iireiche (Verb; (inferred)) — Compound, transparent.<br>anmelden → aamelde (Verb; (inferred)) — Dialect prefix and -e ending. |
| ändern → ändere (Verb; WP Baseldeutsch n=7) — Dialect infinitive ending.<br>umziehen → zügle (Verb; (inferred)) — Common Swiss German verb; use only when context means move house.<br>kündigen → kündige (Verb; (inferred)) — Standard-like; -e ending. |
| beantragen → aatrage (Verb; (inferred)) — Dialect prefix and vowel; inferred.<br>prüfen → prüefe (Verb; (inferred)) — Dialect infinitive.<br>bestätigen → bestätige (Verb; WP Baseldeutsch n=3) — Standard-like; -e ending. |
| melden → melde (Verb; (inferred)) — Standard-like; -e ending.<br>brauchen → bruuche (Verb; WP Baseldeutsch n=23) — Vowel length shown with double vowel.<br>ausfüllen → uusfülle (Verb; (inferred)) — Compound. |
| unterschreiben → unterschriibe (Verb; WP Baseldeutsch n=1) — Dialect long i.<br>zurückschicken → zruggschicke (Verb; (inferred)) — Compound; local form inferred.<br>sprechen → rede (Verb; (inferred)) — Use Basel-common rede for speak; do not force standard sprechen. |
| telefonieren → telefoniere (Verb; (inferred)) — Loan verb; regular -e ending.<br>suchen → sueche (Verb; WP Baseldeutsch n=5) — Dialect ue sequence.<br>finden → finde (Verb; WP Baseldeutsch n=35) — Standard-like -e ending. |
| zeigen → zeige (Verb; WP Baseldeutsch n=5) — Standard-like -e ending.<br>verbinden → verbinde (Verb; WP Baseldeutsch n=5) — Standard-like -e ending.<br>empfehlen → empfehle (Verb; (inferred)) — Standard-like; -e ending. |
| wählen → wähle (Verb; (inferred)) — Standard-like; -e ending.<br>lesen → läse (Verb; (inferred)) — Dialect vowel; inferred.<br>sehen → gseh (Verb; WP Baseldeutsch n=20; City bs n=4) — Swiss German lexical choice; corpus-supported. |
| schauen → luege (Verb; WP Baseldeutsch n=8) — Common Swiss German lexical choice; corpus-supported.<br>wissen → wüsse (Verb; WP Baseldeutsch n=5) — Dialect form; corpus-supported.<br>machen → mache (Verb; WP Baseldeutsch n=95; City bs n=5) — SwissDial sample uses backe; plural -e pattern. |
| sagen → saage (Verb; WP Baseldeutsch n=5) — Basel shibboleth; SRF notes saage.<br>nehmen → nä (Verb; WP Baseldeutsch n=4) — Short Basel infinitive; low-frequency corpus form.<br>tun → due (Verb; WP Baseldeutsch n=30) — Basel spelling from dialect corpus. |
| gehen → gön (Verb; WP Baseldeutsch n=1) — Modern Basler form; limited counts, conjugation uncertain.<br>kommen → choo (Verb; WP Baseldeutsch n=155) — Swiss German lexical choice; corpus-supported.<br>sein → sii (Verb; WP Baseldeutsch n=15) — Swiss German infinitive; corpus-supported. |
| haben → ha (Verb; SwissDial sample; WP Baseldeutsch n=15; City bs n=12) — Swiss German infinitive; corpus-supported.<br>werden → wärde (Verb; WP Baseldeutsch n=308) — Common dialect form; corpus-supported.<br>können → chönne (Verb; WP Baseldeutsch n=247) — Swiss German infinitive; corpus-supported. |
| müssen → müesse (Verb; WP Baseldeutsch n=186) — Swiss German infinitive; corpus-supported.<br>wollen → welle (Verb; WP Baseldeutsch n=131) — Swiss German infinitive; corpus-supported.<br>sollen → sölle (Verb; WP Baseldeutsch n=23) — Swiss German infinitive; corpus-supported. |
| dürfen → dörfe (Verb; WP Baseldeutsch n=6) — Swiss German infinitive; corpus-supported.<br>bestellen → bestelle (Verb; (inferred)) — Standard-like; -e ending.<br>öffnen → öffne (Verb; (inferred)) — Standard-like; -e ending. |
| richtig → richtig (Adjektiv; WP Baseldeutsch n=15) — Standard-like; common discourse word.<br>falsch → falsch (Adjektiv; WP Baseldeutsch n=3) — Standard-like.<br>genau → gnau (Adjektiv/Adverb; WP Baseldeutsch n=4) — Dialect contraction. |
| ungefähr → öppe (Adverb; WP Baseldeutsch n=24) — Basel word often means approximately; contexts can differ.<br>natürlich → natürlich (Adverb; WP Baseldeutsch n=1) — Standard loan kept in careful customer-service speech.<br>leider → leider (Adverb; WP Baseldeutsch n=2) — Standard-like discourse word. |
| gern → gärn (Adverb; WP Baseldeutsch n=14; City bs n=3) — Common dialect vowel.<br>möglich → meeglig (Adjektiv; WP Baseldeutsch n=2) — Traditional written evidence; modern rounded variant möglich is also heard.<br>unmöglich → unmeeglig (Adjektiv; WP Baseldeutsch n=2) — Derived from meeglig. |
| dringend → dringend (Adjektiv; WP Baseldeutsch n=3) — Standard-like; inferred.<br>wichtig → wichtig (Adjektiv; WP Baseldeutsch n=6) — Standard-like.<br>nötig → nötig (Adjektiv; (inferred)) — Modern rounded vowel. |
| vollständig → vollständig (Adjektiv; WP Baseldeutsch n=14) — Formal customer-service word.<br>gültig → gültig (Adjektiv; WP Baseldeutsch n=4) — Formal customer-service word.<br>aktuell → aktuell (Adjektiv; WP Baseldeutsch n=6) — Loan/standard form. |
| offen → offe (Adjektiv; WP Baseldeutsch n=38) — Dialect -e ending.<br>kostenfrei → gratis (Adjektiv; WP Baseldeutsch n=15) — Use common loan gratis; inferred.<br>zufrieden → zfriede (Adjektiv; (inferred)) — Dialect reduction. |
| erreichbar → erreichbar (Adjektiv; WP Baseldeutsch n=1) — Standard-like; technical term.<br>online → online (Adjektiv; WP Baseldeutsch n=1) — Technical loan unchanged.<br>persönlich → persönlich (Adjektiv; WP Baseldeutsch n=1) — Common loan unchanged in careful speech. |
| kurz → kurz (Adjektiv/Adverb; WP Baseldeutsch n=10; City bs n=5) — Standard-like; City evidence.<br>schnell → schnäll (Adjektiv/Adverb; WP Baseldeutsch n=18) — Local vowel; inferred.<br>später → spöter (Adverb; WP Baseldeutsch n=40; City bs n=5) — Modern rounded vowel; City evidence. |
| früher → früener (Adverb; WP Baseldeutsch n=51) — Common Basel form.<br>wichtigsten → wichtigschte (Adjektiv; WP Baseldeutsch n=1) — Dialect superlative ending; inferred.<br>klar → klar (Adjektiv; WP Baseldeutsch n=7) — Standard-like. |
| sicher → sicher (Adjektiv/Adverb; WP Baseldeutsch n=23) — Standard-like.<br>ungewiss → unsicher (Adjektiv; (inferred)) — Prefer transparent standard-like lexeme.<br>bereit → bereit (Adjektiv; (inferred)) — Standard-like. |
| fällig → fällig (Adjektiv; (inferred)) — Standard-like.<br>höchstens → höchschtens (Adverb; (inferred)) — Dialect spelling inferred.<br>danke → danke (Interjektion; WP Baseldeutsch n=1) — Standard-like service expression. |
| bitte → bitte (Interjektion; WP Baseldeutsch n=2) — Standard-like service expression.<br>Entschuldigung → Entschuldigung (Interjektion; WP Baseldeutsch n=1) — Long formula; standard-like.<br>Moment → Momänt (Nomen; WP Baseldeutsch n=5) — Dialect vowel; inferred. |
| nächstes Jahr → nöchscht Johr (Zeitangabe; (inferred)) — Modern rounded vowel; inferred.<br>letzten Monat → letscht Monet (Zeitangabe; (inferred)) — Inferred phrase.<br>heute → hüt (Adverb; WP Baseldeutsch n=49; City bs n=7) — Modern Basel form; City spelling evidence. |
| morgen → morn (Adverb; City bs n=7) — City spelling evidence; distinguishes day-after-today.<br>gestern → geschter (Adverb; (inferred)) — Common Basel form; low evidence.<br>schon → scho (Adverb; WP Baseldeutsch n=343) — SwissDial sample spelling; corpus-supported. |
| noch → no (Adverb; SwissDial sample; WP Baseldeutsch n=658) — SwissDial sample spelling; corpus evidence.<br>nur → nume (Adverb; WP Baseldeutsch n=292) — Common Basel form; corpus-supported.<br>auch → au (Adverb; WP Baseldeutsch n=1476) — Common dialect form. |
| immer → immer (Adverb; WP Baseldeutsch n=285) — Standard-like.<br>nie → nie (Adverb; WP Baseldeutsch n=24) — Standard-like.<br>etwas → öbbis (Pronomen; WP Baseldeutsch n=23) — Local form; corpus-supported, low count. |
| nichts → nüt (Pronomen; WP Baseldeutsch n=23) — Swiss German form; corpus-supported.<br>viel → viel (Pronomen/Adverb; WP Baseldeutsch n=4) — Standard-like.<br>wenig → wenig (Pronomen/Adverb; WP Baseldeutsch n=27) — Standard-like. |
| mehr → mehr (Pronomen/Adverb; SwissDial sample; WP Baseldeutsch n=7) — SwissDial example spells mehr.<br>weniger → weniger (Pronomen/Adverb; WP Baseldeutsch n=35) — Standard-like.<br>alle → alli (Pronomen; WP Baseldeutsch n=189) — Dialect ending. |
| jeder → jede (Pronomen; WP Baseldeutsch n=29) — Common declensional form in sentence context.<br>zusammen → zämme (Adverb; WP Baseldeutsch n=144) — Common Basel form.<br>vielleicht → villicht (Adverb; WP Baseldeutsch n=26) — Common dialect form. |
| sofort → sofort (Adverb; WP Baseldeutsch n=8) — Standard-like.<br>gleich → glych (Adverb; WP Baseldeutsch n=3) — Traditional spelling; common modern form.<br>sonst → susch (Adverb; WP Baseldeutsch n=1) — Common dialect form. |
| wer → wär (Interrogativpronomen; WP Baseldeutsch n=19) — Basel vowel form; uncertain, standard wer acceptable.<br>was → was (Interrogativpronomen; WP Baseldeutsch n=137) — Standard-like.<br>wo → wo (Interrogativpronomen; SwissDial sample; WP Baseldeutsch n=3812) — SwissDial sample evidence. |
| wann → wänn (Interrogativpronomen; WP Baseldeutsch n=2) — Question form; distinguish conjunction wenn.<br>wie → wie (Interrogativpronomen; WP Baseldeutsch n=580) — SwissDial/Corpus evidence.<br>warum → wieso (Interrogativpronomen; (inferred)) — Common lexical choice. |
| wohin → wone (Interrogativpronomen; WP Baseldeutsch n=3) — Basel form, inferred.<br>woher → wonehär (Interrogativpronomen; (inferred)) — Inferred compound.<br>wenn → wenn (Konjunktion; WP Baseldeutsch n=142) — Common SwissDial-style spelling. |
| ob → ob (Konjunktion; WP Baseldeutsch n=4) — Standard-like.<br>dass → dass (Konjunktion; WP Baseldeutsch n=199) — Swiss German often writes dass; keep this form.<br>weil → wil (Konjunktion; WP Baseldeutsch n=270) — Common Baseldeutsch spelling; corpus-supported. |
| aber → aber (Konjunktion; WP Baseldeutsch n=850; City bs n=5) — SwissDial style, corpus-supported.<br>oder → oder (Konjunktion; WP Baseldeutsch n=399) — Standard-like.<br>also → also (Konjunktion; WP Baseldeutsch n=39) — Standard-like. |
| damit → damit (Konjunktion; WP Baseldeutsch n=1) — Standard-like.<br>deshalb → drum (Adverb; WP Baseldeutsch n=41) — Common dialect choice.<br>und → und (Konjunktion; WP Baseldeutsch n=10113; City bs n=57) — Standard-like; dialect pronunciation remains recognizable. |
| mit → mit (Präposition; WP Baseldeutsch n=2177; City bs n=6) — Standard-like.<br>ohne → ohni (Präposition; WP Baseldeutsch n=31) — Common dialect form.<br>für → für (Präposition; WP Baseldeutsch n=1649; City bs n=10) — Rounded spelling retained. |
| von → vo (Präposition; SwissDial sample; WP Baseldeutsch n=6648; City bs n=18) — SwissDial sample evidence; corpus-supported.<br>nach → no (Präposition; SwissDial sample; WP Baseldeutsch n=658) — Context-sensitive; use uf for destination, no for direction/time.<br>zu → zue (Präposition; WP Baseldeutsch n=68) — Common Basel form. |
| in → in (Präposition; WP Baseldeutsch n=3308; City bs n=58) — Standard-like.<br>am → am (Präposition; WP Baseldeutsch n=1249; City bs n=19) — Standard-like.<br>beim → bim (Präposition; WP Baseldeutsch n=305) — Dialect contraction. |
| über → über (Präposition; SwissDial sample; WP Baseldeutsch n=438) — SwissDial sample spelling.<br>unter → under (Präposition; WP Baseldeutsch n=346) — Dialect form; corpus-supported.<br>auf → uf (Präposition; SwissDial sample; WP Baseldeutsch n=1893; City bs n=4) — SwissDial sample and corpus evidence. |
| ein → e (Artikel; WP Baseldeutsch n=4329) — Unstressed indefinite form; before vowel e often ä in the sample orthography.<br>eine → e (Artikel; WP Baseldeutsch n=4329) — Default indefinite article; ä only where the open vowel is clearly intended.<br>der → dr (Artikel; SwissDial sample; WP Baseldeutsch n=11515; City bs n=13) — Masculine nominative and feminine dative; context decides. |
| die → d (Artikel; SwissDial sample; WP Baseldeutsch n=6501; City bs n=11) — Feminine singular and plural article.<br>das → s (Artikel; WP Baseldeutsch n=4698; City bs n=13) — Neuter article.<br>kein → kei (Artikel/Pronomen; WP Baseldeutsch n=21) — Standard Swiss German form. |
| nein → nei (Partikel; WP Baseldeutsch n=2) — Common Basel form; do not confuse with negator nid.<br>ja → ja (Partikel; (inferred)) — Standard-like.<br>doch → doch (Partikel; WP Baseldeutsch n=40) — Common discourse particle; context dependent. |
| jetzt → jetz (Adverb; WP Baseldeutsch n=38) — Corpus shows both; select shorter Basel spelling.<br>Jahr → Johr (Nomen; WP Baseldeutsch n=295) — Basel vowel form; corpus-supported.<br>Monat → Monet (Nomen; WP Baseldeutsch n=7) — Basel vowel form. |
| Woche → Wuche (Nomen; WP Baseldeutsch n=31) — Swiss German form.<br>Tag → Daag (Nomen; WP Baseldeutsch n=41) — Basel lengthening; AlsWiki example.<br>Montag → Mentig (Nomen; City bs n=5) — City spelling evidence. |
| Dienstag → Zischtig (Nomen; WP Baseldeutsch n=1) — City spelling evidence.<br>Mittwoch → Mittwuch (Nomen; WP Baseldeutsch n=14; City bs n=5) — City spelling evidence.<br>Donnerstag → Dunschtig (Nomen; WP Baseldeutsch n=2) — City spelling evidence. |
| Freitag → Friitig (Nomen; (inferred)) — City spelling evidence.<br>Samstag → Samschtig (Nomen; WP Baseldeutsch n=4) — Common Basel form.<br>Sonntag → Sunntig (Nomen; WP Baseldeutsch n=8) — Common Basel form. |
| Januar → Januar (Nomen; WP Baseldeutsch n=58) — Month name; standard form.<br>Februar → Februar (Nomen; WP Baseldeutsch n=53) — Month name; standard form.<br>März → März (Nomen; WP Baseldeutsch n=8) — Month name; standard form. |
| April → April (Nomen; WP Baseldeutsch n=47) — Month name; standard form.<br>Mai → Mai (Nomen; WP Baseldeutsch n=65) — Month name; standard form.<br>Juni → Juni (Nomen; WP Baseldeutsch n=51) — Month name; standard form. |
| Juli → Juli (Nomen; WP Baseldeutsch n=47) — Month name; standard form.<br>August → August (Nomen; WP Baseldeutsch n=81) — Month name; standard form.<br>September → September (Nomen; WP Baseldeutsch n=7) — Month name; standard form. |
| Oktober → Oktober (Nomen; WP Baseldeutsch n=56) — Month name; standard form.<br>November → November (Nomen; WP Baseldeutsch n=6) — Month name; standard form.<br>Dezember → Dezember (Nomen; WP Baseldeutsch n=3) — Month name; standard form. |
| Franke → Franke (Nomen; WP Baseldeutsch n=59) — Baseldeutsch corpus and existing SwissDial-oriented card; plural quantity stays Franke.<br>Rappen → Rappe (Nomen; WP Baseldeutsch n=4) — Currency unit; inferred, use for spoken decimals.<br>Prozent → Prozänt (Nomen; WP Baseldeutsch n=8) — Spoken unit; inferred. |
| Uhr → Uhr (Nomen; WP Baseldeutsch n=8) — Keep the unit; written gsw number remains digits.<br>Eins → eis (Zahlwort; WP Baseldeutsch n=10) — Spoken only; gsw field still contains the digit 1.<br>Zwei → zwei (Zahlwort; WP Baseldeutsch n=107) — SwissDial sample uses zwei. |
| Drei → drei (Zahlwort; WP Baseldeutsch n=264) — SwissDial sample uses drei.<br>Vier → vier (Zahlwort; WP Baseldeutsch n=136) — Near-standard Basel number.<br>Fünf → fünf (Zahlwort; WP Baseldeutsch n=6) — Near-standard Basel number. |
| Sechs → sechs (Zahlwort; (inferred)) — Near-standard Basel number.<br>Sieben → sibe (Zahlwort; (inferred)) — Common Basel/Swiss form; inferred.<br>Acht → acht (Zahlwort; WP Baseldeutsch n=30) — SwissDial sample has achzig. |
| Neun → nün (Zahlwort; WP Baseldeutsch n=1) — Swiss German form.<br>Zehn → zehn (Zahlwort; (inferred)) — Near-standard Basel number.<br>Elf → elf (Zahlwort; WP Baseldeutsch n=14) — Near-standard Basel number. |
| Zwölf → zwölf (Zahlwort; WP Baseldeutsch n=21) — Near-standard Basel number.<br>Dreizehn → dreizehn (Zahlwort; (inferred)) — Use Basel -zehn series.<br>Vierzehn → vierzehn (Zahlwort; (inferred)) — Use Basel -zehn series. |
| Fünfzehn → fünfzehn (Zahlwort; (inferred)) — Use Basel -zehn series.<br>Sechzehn → sechzehn (Zahlwort; (inferred)) — Use Basel -zehn series.<br>Siebzehn → siebzehn (Zahlwort; (inferred)) — Use Basel -zehn series. |
| Achtzehn → achtzehn (Zahlwort; (inferred)) — Use Basel -zehn series.<br>Neunzehn → neunzehn (Zahlwort; (inferred)) — Use Basel -zehn series.<br>Zwanzig → zwanzig (Zahlwort; WP Baseldeutsch n=14) — Use Basel -zig series, not generic -zg. |
| Dreissig → dreissig (Zahlwort; (inferred)) — Swiss spelling without ß; Basel -zig pronunciation.<br>Vierzig → vierzig (Zahlwort; WP Baseldeutsch n=9) — Basel -zig series.<br>Fünfzig → fünfzig (Zahlwort; (inferred)) — Basel -zig series. |
| Sechzig → sechzig (Zahlwort; (inferred)) — Basel -zig series.<br>Siebzig → siebzig (Zahlwort; WP Baseldeutsch n=1) — Basel -zig series.<br>Achtzig → achtzig (Zahlwort; (inferred)) — SwissDial sample has achzig; normalized to full standard spelling. |
| Neunzig → neunzig (Zahlwort; (inferred)) — Basel -zig series.<br>Hundert → hundert (Zahlwort; WP Baseldeutsch n=26) — Standard-like.<br>Tausend → tausig (Zahlwort; (inferred)) — Basel has [tausig]; differs from many Swiss tuusig forms. |

## 6. Shibboleths and common errors

| Avoid | Use | Why |
|---|---|---|
| `nöd` | `nid` | Strong Basel-vs-Zürich distinction in this profile; local corpus has 0 `nöd` and 385 `nid`. |
| `zwöi` | `zwei` | SwissDial BS sample explicitly has `drei zu zwei`; keep the target voice spelling. |
| `drü` | `drei` | Same SwissDial number choice; do not import generic Swiss German. |
| `Chind` everywhere | `Kind` | Basel speakers vary on [k/ch]; normalize to K in this SwissDial-facing set. Do not flag an occasional local [ch] as impossible. |
| `Grüezi` as the only Basel greeting | `Griezi` or `Guete Tag` | Modern Basel integrates the greeting as `Griezi`; avoid overclaiming a single greeting. |
| `i` | `ich` | Public BS examples use `ich`; Zurich/Bern `i` is not the default here. |
| `gsi` as a forbidden Zurichism | `gsi` is allowed | Basel written corpora use `gsi` frequently; do not wrongly ban it. |
| `Selbschtbehalt` | `Selbstbehalt` | Fixed technical compound for this dataset; follow SwissDial-readable spelling. |
| generic `-ed` plural (`mir mached`) | `mir mache` | Basel set uses the `-e` plural rule; the city sentence sample and SwissDial samples show it. |
| `hit` | `hüt` | `hüt` matches current Basel BS spelling sample; `hit` is older/less current. |
| `Frangge` | `Franke` | The selected service register uses the common, readable money form. |
| old unrounding everywhere (`scheen`, `Lyt`) | modern `schön`, `Lüt` | Older stylized Baseldytsch is not the profile target. |
| `wo-n-i` | `wo ich` | Keep words separated; no hyphenated linking-n transcription. |
| `ß` | `ss` | Swiss spelling throughout. |

## 7. Customer-service phrases

| Standard German | Basel-Stadt |
|---|---|
| Guten Tag. | Guete Tag. |
| Grüezi, hier ist die Krankenkasse. | Griezi, do isch d Krankekasse. |
| Guten Morgen, wie kann ich Ihnen helfen? | Guete Morge, wie ka ich Ihne hälfe? |
| Guten Abend. | Guete Oobe. |
| Auf Wiederhören. | Uf Widerhöre. |
| Auf Wiedersehen. | Uf Widerluege. |
| Vielen Dank. | Vil Dank. |
| Danke für Ihre Geduld. | Danke für Ihri Geduld. |
| Bitte schön. | Bitte schön. |
| Einen Moment bitte. | E Momänt bitte. |
| Ich schaue das kurz nach. | Ich lueg das schnäll noo. |
| Ich prüefe das für Sie. | Ich prüefe das für Si. |
| Habe ich Sie richtig verstanden? | Ha ich Si richtig verstande? |
| Habe ich richtig verstanden, dass …? | Ha ich richtig verstande, dass …? |
| Können Sie das wiederholen? | Chönnted Si das bitte widerhole? |
| Können Sie etwas langsamer sprechen? | Chönnted Si chli langsamer rede? |
| Wie lautet Ihre Versichertennummer? | Wie lautet Ihri Versicherte Nummere? |
| Können Sie mir Ihre Adresse nennen? | Chönnted Si mir Ihri Adrässe säge? |
| Ich prüefe Ihre Rechnung. | Ich prüefe Ihri Rächnig. |
| Ihre Prämie beträgt CHF 300 pro Monat. | Ihri Prämie isch CHF 300 pro Monet. |
| Die Franchise beträgt CHF 300 pro Jahr. | D Franchise isch CHF 300 pro Johr. |
| Danach zahlen Sie 10 % Selbstbehalt. | Denn zahle Si 10 % Selbstbehalt. |
| Die Rechnung ist noch offen. | D Rächnig isch no offe. |
| Wir haben Ihre Zahlung erhalten. | Mir hän Ihri Zahlig überchoo. |
| Die Rückerstattung kommt nächste Woche. | D Rückerstattig chunnt nöchscht Wuche. |
| Bitte schicken Sie uns das Formular. | Schicked Si eus bitte s Formular. |
| Sie können das per App einreichen. | Si chönne das per App iireiche. |
| Ich verbinde Sie mit einer Beraterin. | Ich verbind Si mit ere Beroterin. |
| Ich leite Sie an die zuständige Stelle weiter. | Ich leit Si a d zuständig Stell wiiter. |
| Das darf ich Ihnen nicht persönlich empfehlen. | Das derf ich Ihne nid persönlich empfehle. |
| Dafür bruuche ich noch eine Bestätigung. | Defür bruuche ich no e Bestätigung. |
| Ihr Vertrag läuft bis Ende Jahr. | Dr Vertrag lauft bis Ändi Johr. |
| Sie können den Vertrag bis am 30. November kündigen. | Si chönne de Vertrag bis am 30. November kündige. |
| Ich kann Ihnen die Frist erklären. | Ich cha Ihne d Frist erkläre. |
| Ihre Zusatzversicherung ist weiterhin gültig. | Ihri Zusatzversicherig isch wiiterhin gültig. |
| Gibt es sonst noch etwas? | Git s suscht no öppis? |
| Haben Sie noch eine Frage? | Hän Si no e Frog? |
| Ich verstehe Ihre Frage. | Ich verstoh Ihri Frog. |
| Das ist leider nicht möglich. | Das isch leider nid möglich. |
| Ich melde mich morgen wieder bei Ihnen. | Ich meld mich morn wider bi Ihne. |
| Ich wünsche Ihnen einen schönen Tag. | Ich wünsch Ihne e schöne Daag. |

## 8. Reference sentence pairs

These 60 lines are original calibration examples, not copied from the public or local corpora. Their short lexical and grammatical decisions follow the cited Basel evidence. Eighteen of the sixty contain numbers (30%). Keep the digits in the dialect `gsw` form.

| # | Standard German | Basel-Stadt |
|---:|---|---|
| 1 | Guten Tag, Sie sprechen mit der Krankenkasse. | Guete Tag, Si rede mit dr Krankekasse. |
| 2 | Wie kann ich Ihnen helfen? | Wie ka ich Ihne hälfe? |
| 3 | Ihre Prämie ist heute eingegangen. | Ihri Prämie isch hüt yygange. |
| 4 | Ich prüfe die Rechnung. | Ich prüefe d Rächnig. |
| 5 | Die Franchise bleibt gleich. | D Franchise bliibt glych. |
| 6 | Ich habe Ihre Adresse richtig verstanden. | Ich ha Ihri Adrässe richtig verstande. |
| 7 | Können Sie die Nummer wiederholen? | Chönnted Si d Nummere widerhole? |
| 8 | Wir schicken Ihnen das Formular per Post. | Mir schicke Ihne s Formular per Post. |
| 9 | Ihre Zusatzversicherung ist noch gültig. | Ihri Zusatzversicherig isch no gültig. |
| 10 | Ihre Monatsprämie beträgt 325 Franken. | Ihri Monetprämie isch 325 Franke. |
| 11 | Ich verbinde Sie mit einer Beraterin. | Ich verbind Si mit ere Beroterin. |
| 12 | Die Apotheke hat das Medikament bestellt. | D Apotheke het s Medikament bstellt. |
| 13 | Bitte schicken Sie uns den Beleg. | Schicked Si eus bitte de Beleg. |
| 14 | Die Rückerstattung kommt nächste Woche. | D Rückerstattig chunnt nöchscht Wuche. |
| 15 | Sie können die Rechnung in der App einreichen. | Si chönne d Rächnig i dr App iireiche. |
| 16 | Der Selbstbehalt beträgt 10 Prozent. | Dr Selbstbehalt isch 10 %. |
| 17 | Die Franchise beträgt 300 Franken pro Jahr. | D Franchise isch 300 Franke pro Johr. |
| 18 | Ich kann den Vertrag heute prüfen. | Ich cha de Vertrag hüt prüefe. |
| 19 | Haben Sie eine Frage zur Rechnung? | Hän Si e Frog zur Rächnig? |
| 20 | Wir haben Ihre Zahlung von CHF 300 erhalten. | Mir hän Ihri Zahlig vo CHF 300 überchoo. |
| 21 | Die Rechnung ist noch offen. | D Rächnig isch no offe. |
| 22 | Bitte warten Sie einen Moment. | Warted Si bitte 1 Momänt. |
| 23 | Ich erkläre Ihnen die Kostenbeteiligung. | Ich erklär Ihne d Choschtebeteiligig. |
| 24 | Das Formular ist vollständig ausgefüllt. | S Formular isch vollständig uusgfüllt. |
| 25 | Der Termin ist morgen um acht Uhr. | Dr Termin isch morn am achti. |
| 26 | Wir haben Ihre Kündigung erhalten. | Mir hän Ihri Kündigung überchoo. |
| 27 | Sie müssen das bis am 30. November schicken. | Si müesse das bis am 30. November schicke. |
| 28 | Der Arzt hat das Rezept geschickt. | Dr Arzt het s Rezept gschickt. |
| 29 | Ich kann Ihnen keine persönliche Empfehlung geben. | Ich cha Ihne kei persönligi Empfehlig gee. |
| 30 | Die Rechnung ist 1'500 Franken. | D Rächnig isch 1'500 Franke. |
| 31 | Ihre Adresse hat sich geändert. | Ihri Adrässe het sich gänderet. |
| 32 | Sie können die Prämie online bezahlen. | Si chönne d Prämie online bezale. |
| 33 | Ich brauche Ihre Versichertennummer. | Ich bruuche Ihri Versicherte Nummere. |
| 34 | Haben Sie die Rechnung schon erhalten? | Hän Si d Rächnig scho überchoo? |
| 35 | Wir schicken die Bestätigung in 2 Tagen. | Mir schicke d Bestätigung in 2 Täg. |
| 36 | Der Notfall war gestern. | Dr Notfall isch geschter gsi. |
| 37 | Ich leite Ihre Frage weiter. | Ich leit Ihri Frog wiiter. |
| 38 | Die Behandlung kostet ungefähr 250 Franken. | D Behandlig choschtet öppe 250 Franke. |
| 39 | Die Rechnung wird nächste Woche bezahlt. | D Rächnig wird nöchscht Wuche zaalt. |
| 40 | Sie haben noch 700 Franken Selbstbehalt offen. | Si hän no 700 Franke Selbstbehalt offe. |
| 41 | Ich weiss, dass Sie schon angerufen haben. | Ich weiss, dass Si scho aglüte hän. |
| 42 | Können Sie mir das bitte erklären? | Chönnted Si mir das bitte erkläre? |
| 43 | Ihr Kind braucht ein neues Rezept. | S Kind brucht es nöis Rezept. |
| 44 | Wir prüfen die Unfallmeldung. | Mir prüefe d Unfallmäldig. |
| 45 | Sie erhalten die Antwort per E-Mail. | Si überchöme d Antwort per E-Mail. |
| 46 | Die Prämie steigt nächstes Jahr um 5 Prozent. | D Prämie stiigt nöchscht Johr um 5 %. |
| 47 | Ich kann Ihnen sagen, dass die Frist am 31. März endet. | Ich cha Ihne säge, d Frist ändet am 31. März. |
| 48 | Das Medikament kostet 15 Franken 50 Rappen. | S Medikament choschtet Fr. 15.50. |
| 49 | Die Physiotherapie ist in der Grundversicherung gedeckt. | D Physiotherapie isch i dr Grundversicherig deckt. |
| 50 | Sie können am Montag wieder anrufen. | Si chönne am Mentig wider alüte. |
| 51 | Ich habe Ihre 2 Fragen verstanden. | Ich ha Ihri 2 Froge verstande. |
| 52 | Ihr Spitalaufenthalt war im letzten Monat. | Dr Spitalufenthalt isch letschte Monet gsi. |
| 53 | Bitte unterschreiben Sie das Formular auf Seite 2. | Unterschriibe Si bitte s Formular uf Site 2. |
| 54 | Ich sende Ihnen die neue Versicherungskarte. | Ich schick Ihne d nöii Versicherigskarte. |
| 55 | Der Betrag ist 2'500 Franken. | Dr Betrag isch 2'500 Franke. |
| 56 | Die Ärztin hat den Bericht geschickt. | D Ärztin het de Bericht gschickt. |
| 57 | Ist Ihre neue Adresse schon im System? | Isch Ihri nöii Adrässe scho im System? |
| 58 | Wir zahlen die 200 Franken zurück. | Mir zahle d 200 Franke zrugg. |
| 59 | Sie erhalten die Rückerstattung am 30. November 2026. | Si überchöme d Rückerstattig am 30. November 2026. |
| 60 | Gibt es sonst noch etwas, wobei ich Ihnen helfen kann? | Git s suscht no öppis, wo ich Ihne cha hälfe? |

## 9. Confidence notes and unresolved variants

- **The central choice is register, not one spelling law.** Swiss German has no binding orthography. The “modern city + SwissDial-readable” decision is intentional; it trades off old Fasnacht spelling for a stable TTS training convention.
- **Old vs current Basel:** traditional Baseldytsch clearly has extensive vowel unrounding and special spellings; current everyday speech has largely restored rounded vowels. Both the German and Alemannic Wikipedia summaries describe this change. Avoid presenting one period’s forms as universal.
- **Initial k/ch:** Basel speakers differ. SwissDial’s five BS samples do not include the word “child,” but the local held-out bs spelling has K-initial `kunnt` and the short card uses K. We normalize K forms; never claim that every Basel speaker pronounces only [k].
- **Negation:** exact WP counts favor `nid` (385) over `nit` (189); the older Baseldytsch poem and some other sources use `nit`. SwissDial’s public BS samples contain no negation token. `nid` is a practical fixed choice, medium confidence; `nöd` is the neighboring form we explicitly avoid.
- **Formal pronoun/verb:** SwissDial gives no direct polite address sample. `Si/Ihne/Ihri` and plural `hän/sin/chönne` are normalized from the short card and broader Basel forms. Have a native Basel reviewer verify these before using them as a speech grammar.
- **Paradigms:** the exact 2sg/subjunctive shapes are less supported than common forms `isch`, `het`, `gsi`, `gha`, `worde`, `chönne`, `choo`, `gseh`, and `gseit`. The table is a consistent prompting aid, not a full descriptive grammar.
- **Health lexicon:** technical terms and customer-service phrases are mostly transparent Swiss Standard German compounds because the public corpus contains little insurance conversation. Any marked `(inferred)` item should be replaced if a Basel-native CSS glossary becomes available.
- **Amounts, dates, and time:** numeral words beyond `zwei/drei/achzig` are weakly sourced. Keep digits in `gsw`; the `gsw_spoken` expansions are read-aloud guidance, with phone numbers read digit by digit.
- **Evidence counts are not balanced by genre:** 9,015 rows labeled Baseldeutsch in wikipairs are mostly written encyclopedic text and may reflect older spellings or a community editor. The 131 bs city sentences are only a small held-out spelling reference. The unlabeled-region `sgtext.parquet` corpus was not used as regional evidence.
- **One card item fixed:** the old card’s `hit`, `ebbis`, `Si gön`, and `Grüezi` question marks were checked. Use `hüt` (City bs 7, WP 49 vs old `hit` WP 5), `öbbis` (WP 23, `ebbis` WP 2), `Si göön` remains a low-confidence paradigm; use `Griezi` or `Guete Tag` as the greeting. Do not mix older `hit` into this profile.

## 10. Sources and queries

1. ETH SwissDial public sample transcripts: <https://gitlab.inf.ethz.ch/ou-mtc-public/swiss-dial-samples>. BS sample 1 and examples 1–5; direct forms include `drei zu zwei`, `Mir läbe im Ziitalter vo dr Technik`, `D Frau … si … no`, `Küeche`, and `ich söll`.
2. Dogan-Schönberger, Mäder & Hofmann, *SwissDial: Parallel Multidialectal Corpus of Spoken Swiss German*, arXiv: <https://arxiv.org/abs/2103.11401>. Establishes the corpus and lack of a uniform Swiss German orthography.
3. ETH Media Technology Center dataset overview: <https://mtc.ethz.ch/publications/open-source/swiss-dial.html>.
4. University of Zurich Language and Space Lab, *Swiss German Dictionary*, Basel decisions, PDF: <https://www.spur.uzh.ch/dam/jcr%3A1fa4954d-48ff-42e2-a843-1b59d9dd7c90/Swisscom_dictionary-I.pdf>. Basel pronunciation/features and the use of Suter/Gasser plus speaker checks.
5. German Wikipedia, “Baseldeutsch”: <https://de.wikipedia.org/wiki/Baseldeutsch>. Traditional vs present-day speech, vowel unrounding, K/ch and number suffix changes.
6. Alemannic Wikipedia, “Baseldytsch”: <https://als.wikipedia.org/wiki/Baseldeutsch>. City scope, traditional vs modern speech, variation in initial K/ch, bibliography.
7. Online Baseldeutsch Wörterbuch (Suter 1995 entries and orthography notes): <https://baseldeutsch-woerterbuch.floatleft.ch/woerterbuch/>.
8. Online Wörterbuch note on new Baseldeutsch spellings: <https://baseldeutsch-woerterbuch.floatleft.ch/neues-baseldeutsch/>.
9. SRF language column, “Schaffe, nid arbäite!”: <https://www.srf.ch/radio-srf-1/mundart/schaffe-nid-arbaeite-mundartpolizisten-wissen-was-im-dialekt-richtig-und-falsch-ist>. Notes the old dictionary’s idealized register, `nid`, `zwo` vs `zwöi`, and `lehre` vs `lerne`.
10. SRF Dini Mundart, Baseldeutsch uniqueness and `saage`: <https://www.youtube.com/watch?v=wddEejEvvYs>.
11. AltBasel, Anna Keller’s Baseldytsch poem: <https://altbasel.ch/fussnoten/dialekt_baseldytsch.html>. Older/literary `nit` and a traditional orthography comparison.
12. Local query: `~/apertus-data/raw/wikipairs.parquet`, filter `dialect == 'Baseldeutsch'` (9,015 rows), case-insensitive whole-word/phrase counts over `gsw_text`. Used for spellings only; not copied into examples.
13. Local query: `~/apertus-data/raw/city.parquet`, filter `dialect_code == 'bs'` (131 rows), case-insensitive whole-word/phrase counts over `sentence_ch`. Held-out test set, spelling evidence only; no sentences copied.
14. Local schema check: `sgtext.parquet` has `region='unknown'` for all 103,462 rows; not used to infer Basel-specific forms.
15. Health-insurance terms lacking Basel-specific corpus attestations are explicitly marked `(inferred)` in the lexicon TSV and this table.
