# Aargau (AG) — SwissDial speaker profile for health-insurance dialogue

## 1. Scope and selection

This profile targets the **AG annotator/speaker represented by ETH SwissDial**, because that is the voice used by the requested Piper model. It does not claim to represent all Aargau. ETH describes Swiss dialect boundaries as continuous and its one-speaker-per-region selection as a discretization; the paper does not identify the AG speaker's municipality or subregion [1]. The public examples do establish a coherent working voice: `mer`, `ond`, `esch`, `D'`, `öber`, `no`, `woni`, and the AG-specific short-vowel spellings [2].

The starter card's “Freiamt / central-eastern AG” label is **not verified**. SRF documents four Aargau dialect zones and specifically identifies Freiämter plural forms in `-id`; that ending is absent from the public SwissDial AG examples, which instead show `träffe`, while the auxiliaries appear as `hend`/`send` [3]. We therefore call the target **SwissDial AG**, not Freiamt, Aarau, or Ostaargau.

Internal variation is handled by selecting the public SwissDial AG sample spellings wherever they appear. For gaps, use the single canonical forms below and mark them as editorial choices; do not mix in distinctive neighboring forms. The local Aargau-labeled wikipairs slice is useful as a broad comparison only: it has 605 rows, but its spellings are mixed and it is not tied to the SwissDial speaker [8].

## 2. Orthography rules for this dataset

1. **Source hierarchy:** SwissDial AG sample spelling first; this profile's chosen form second; never “correct” a dialect word back to Standard German. Swiss German has no official spelling, and SwissDial itself documents this data issue [1, 4].
2. **Vowel length:** use a doubled vowel when the chosen sample form has one (`Rögge`, `Chüeche`, `Johr`); retain the source spelling of short forms (`Zitalter`, `gässe`). Do not add a German length `h` by rule. The Dieth-style length principle is a useful guide, not a dialect-wide law [4].
3. **AG vowel spellings:** prefer the SwissDial forms `esch`, `öber`, `Rögge`, `Gedold`, `zwösche`, `emmer`, `achtzgi`, `gässe`. For the target voice use `i` in reduced subject/clitic positions (`woni`); this does not justify replacing every full `ich` without context. This profile writes free 1sg `i` for consistency, while confidence remains medium.
4. **Ä/e and diphthongs:** preserve word-specific forms rather than applying a global conversion. This profile chooses `Rächnig`, `gässe`, `Gedold`, `öber`, `Chüeche`, `drü`, and `nüün`. Do not normalize `ü` to `ue`; use `üe` only in the attested `Chüeche` spelling.
5. **`ch` spelling:** write `ch` where the local word is pronounced with the Swiss German fricative (`Chrankekasse`, `Chind`, `chönne`). Do not mechanically replace every written `k`: keep the k in loans and technical labels such as `Konto`, `KVG`, and `Kontaktlinse`.
6. **`st`/`sp`:** do not insert `sch` mechanically. Keep the conventional technical term `Selbstbehalt`; use `scht`/`schp` only where it reflects the chosen word's pronunciation. There is not enough target-speaker evidence to spell this loanword `Selbschtbehalt`.
7. **Articles:** use `D'` for an elided feminine or plural article at the beginning of a sentence (`D'Franchise`, `D'Frau`) and `d` in running text (`d Rächnig`). Use `de` for masculine, `s` for neuter, and `d` for feminine/plural. The examples vary between curly and straight apostrophes; standardize to straight ASCII `'`. Write neuter `s`, not a mixed `ds`/`s` system.
8. **Clitics and n-insertion:** attach the reduced `n` without a hyphen: `woni`, as in the public example. Do not alternate between `wo-n-i`, `woni`, and `wo ich` in one dataset.
9. **Capitalization:** capitalize nouns and sentence beginnings as in the SwissDial samples. Preserve standard capitalization of acronyms and product names (`KVG`, `App`, `Telmed`).
10. **Punctuation:** ordinary German punctuation and question marks are fine. Avoid overusing apostrophes; reserve them for the chosen article elision.
11. **Numbers:** in the `gsw` field, keep digits, separators, and units (`1'500`, `10 %`, `CHF 300`, `Fr. 15.50`). In `gsw_spoken`, render the same values as the spoken strings in section 4. SwissDial explicitly stores dialect numerals as digits and also provides a text version for speech [1, §3.5].
12. **No ß:** use `ss` where it is part of a spelling. Standard Swiss spelling already avoids ß.

### Canonical spelling decisions

| Meaning | Use | Avoid as the default here | Reason |
|---|---|---|---|
| and | `ond` | `und` | AG sample evidence; align all 600 translations to the voice [2]. |
| is | `esch` | `isch` | AG sample evidence; do not borrow the more frequent broad wikipairs form. |
| we | `mer` | `mir` | AG sample evidence; broad wikipairs contains `mer`, no `mir`. |
| not | `nid` | `nöd`, `ned`, `niid` | Canonical editorial choice, not secure speaker evidence; see confidence note. |
| also | `au` | `och` | Broad AG corpus has `au`; starter card's `och` is unverified. |
| invoice | `Rächnig` | `Rechnig` | Keep the card's dialect-vowel choice; not attested in SwissDial samples. |
| self-retention | `Selbstbehalt` | `Selbschtbehalt` | Preserve the insurance loanword; do not add scht mechanically. |

The `nid` choice is a consistency device, not a claim that every Aargau speaker says this. SRF explicitly reports a regional contrast between eastern `nööd` and western `niid` [3]. Neither the target municipality nor this form occurs in the short SwissDial examples, so the auto-check deliberately does not flag `nöd`/`ned`.

## 3. Morphology

Forms marked **sample** are directly represented in the SwissDial public AG examples. Other paradigms are practical, regularized forms for generation and should be treated as medium/low confidence where Aargau speakers vary.

### Personal pronouns

| Person | Subject | Object / dative | Possessive | Note |
|---|---|---|---|---|
| 1sg | `i` | `mi(r)` / `mir` | `mi` | `i` is seen in `woni`; the full independent form is not shown in the small AG sample. Use `i` consistently here. |
| 2sg informal | `du` | `di` / `der` | `di` | Regular Swiss German form; inferred. |
| 3sg masc | `er` | `en` / `ihm` | `sin` | `er` appears in SwissDial examples; other cases inferred. |
| 3sg fem | `sie` | `si` / `ere` | `ihri` | Sample has both `sie` and `si` in different contexts. |
| 3sg neuter | `s` / `es` | `s` / `ihm` | `sis` | Use `s` when clitic, `es` when independent. |
| 1pl | `mer` | `üs` | `üsi` | `mer` sample form. |
| 2pl informal | `ihr` | `öich` | `öii` | Inferred; do not use as the customer-service polite form. |
| 3pl | `si` | `si` / `ene` | `ihri` | Sample has `si`; keep subject `si` distinct from polite `Si` by capitalization. |
| polite sg/pl | `Si` | `Ihne` | `Ihri` | Starter card has `Si/Ihne/Ihri`; no public sample explicitly tests the polite paradigm. Always use plural agreement. |

### Articles and common contractions

| Function | Canonical form | Example |
|---|---|---|
| masculine nominative/accusative | `de` | `de Arzt` |
| feminine nominative/accusative | `d` / sentence-initial `D'` | `d Rächnig`, `D'Franchise` |
| neuter nominative/accusative | `s` | `s Formular` |
| plural nominative/accusative | `d` / sentence-initial `D'` before elision | `d Chind`, `D'Schwizer` (sample) |
| dative masculine/neuter | `em` | `em Johr`, `em Formular` |
| dative feminine | `de` | `de Chrankekasse` |
| dative plural | `dene` | `dene Chind` |
| in + dative | `im` / `i de` | `im Spital`, `i de App` |
| of / to | `of`, `zo` | sample `of Russland`, `zo zwoi` |

### Present-tense templates

The table gives 1sg / 2sg / 3sg / 1pl / polite `Si` / 3pl. Auxiliaries preserve their own forms. For other verbs, use the Aargau sample's `-e` plural where directly visible (`träffe`) and do not add Freiämter `-id` across the board [2, 3].

| Verb | Infinitive | 1sg | 2sg | 3sg | 1pl | polite `Si` | 3pl | Evidence |
|---|---|---|---|---|---|---|---|---|
| sein | `si` | `bi` | `bisch` | `esch` | `send` | `send` | `send` | `esch`, `send` sample/card; other slots inferred |
| haben | `ha` | `han` | `hesch` | `het` | `hend` | `hend` | `hend` | `han`, `het`, `hend` sample/card |
| werden | `wärde` | `wirde` | `wirsch` | `wird` | `werde` | `werded` | `werde` | inferred |
| können | `chöne` | `cha` | `chasch` | `cha` | `chönd` | `chönd` | `chönd` | card form; polite plural regularized |
| müssen | `müesse` | `muess` | `muesch` | `mues` | `müend` | `müend` | `müend` | inferred |
| wollen | `welle` | `wott` | `wotsch` | `wott` | `wend` | `wend` | `wend` | card form; inflected forms inferred |
| sollen | `sölle` | `söll` | `söllsch` | `söll` | `sölled` | `sölled` | `sölled` | sample `söll`; other forms inferred |
| dürfen | `dörfe` | `darf` | `darfsch` | `darf` | `dörfed` | `dörfed` | `dörfed` | inferred |
| gehen | `gah` | `gang` | `gasch` | `goht` | `gönd` | `gönd` | `gönd` | starter card has `gönd`; other slots inferred |
| kommen | `cho` | `chum` | `chunsch` | `chunnt` | `chömed` | `chömed` | `chömed` | card has `chömed` for polite; other forms inferred |
| geben | `gäh` | `gib` | `gisch` | `git` | `gäbe` | `gäbed` | `gäbe` | sample `gäh` is in card phrase; inflection inferred |
| nehmen | `näh` | `nimme` | `nimmsch` | `nimmt` | `nähmed` | `nähmed` | `nähmed` | inferred |
| sagen | `säge` | `säge` | `seisch` | `seit` | `säge` | `säged` | `säge` | sample `gseit`; regularized plural; do not substitute `sägid` |
| machen | `mache` | `mache` | `machsch` | `macht` | `mache` | `mached` | `mache` | inferred; regularized -e plural |
| zahlen | `zahle` | `zahle` | `zahlsch` | `zahlt` | `zahle` | `zahled` | `zahle` | inferred; regularized -e plural |
| schicken | `schicke` | `schicke` | `schicksch` | `schickt` | `schicke` | `schicked` | `schicke` | inferred |
| bekommen | `becho` | `becho` | `besch` | `bechunnt` | `bechömed` | `bechömed` | `bechömed` | inferred; prefer `übercho` where natural |
| wissen | `wüsse` | `weiss` | `weisch` | `weiss` | `wüsse` | `wüsset` | `wüsse` | inferred |
| sehen | `gseh` | `gseh` | `gsehsch` | `gseht` | `gseh` | `gseht` | `gseh` | sample participle `gässe` is a different verb; paradigm inferred |
| look | `luege` | `luege` | `luegsch` | `luegt` | `luege` | `lueged` | `luege` | starter customer-service example; inferred |
| tun | `tue` | `tue` | `tuesch` | `t tut` | `tue` | `tued` | `tue` | inferred; write phrase-level forms rather than force table cells |

### Participles, infinitives, and polite subjunctive

- **Past participles:** `gsi` (sample: `esch ...` context; starter phrase), `gha`, `gworde`, `chöne`, `müesse`, `welle`, `sölle`, `dörfe`, `gange`, `cho`, `gäh`, `gno`, `gseit` (sample), `gmacht`, `zahlt`, `gschickt`, `becho`, `gwüsst`, `gseh`, `ta`. Only `gseit` and related sample words such as `gässe` are directly attested in the short AG examples; remaining items are inferred.
- **Infinitives:** regular verbs usually end in `-e` (`mache`, `zahle`, `schicke`, `luege`). Short/irregular forms include `si`, `ha`, `gah`, `cho`, `gäh`, `näh`, `gseh`, `tue`.
- **Plural agreement:** use a common `-e` form for ordinary lexical verbs (`mer träffe`, `si träffe`) and `-ed` when the selected auxiliary/second-person form requires it (`Si chönd`, `Si hend`, `Si send`). This resolves the sample evidence conservatively; do not generalize Freiamt `-id` forms to this voice.
- **Polite requests:** use `Chönnted Si ...?`, `Wäred Si so fründlich ...?`, and `Hätted Si ...?`; for a 1sg/3sg hypothetical use `hätt` (`I hätt no e Frag`). These are practical polite templates, not attestations from the short SwissDial sample.
- **Diminutives:** use `-li` when the concept is genuinely small or familiar (`Chärtli`, `Briefli`, `Chindli`); do not make official documents or products cute by default. Inferred for this target.
- **Negation:** canonical form `nid` (`Das chan i nid bestätige`). Negation's local spelling is regionally divided; confidence is low. Keep it consistent in prose, but do not reject a speaker's `nöd` as non-Aargau.
- **Questions:** `wär` (who), `was`, `wo`, `wänn`, `wieso`, `wie`, `weli/welche`, `öb` (whether), `wievil` (how much/how many). Use `woni` in relative/fused clauses (`d Unterlage, woni gschickt ha`).
- **Prepositions/conjunctions:** `will` (because), `dass`, `wänn` (when/if), `öb`, `demit`, `aber`, `oder`, `also`, `vo`, `of`, `zo`, `met`, `i`, `us`, `öber`, `zwösche`, `wäge`. `will` may introduce a verb-final clause; keep the syntax conversational, not word-for-word Standard German.

## 4. Numbers and units for `gsw_spoken`

`gsw` keeps digits. `gsw_spoken` uses the following reading forms. The table is a practical TTS guide; long compound number pronunciation has some speaker variation.

### Cardinal numbers

| Number | Spoken form | Number | Spoken form |
|---:|---|---:|---|
| 0 | null | 11 | elf |
| 1 | eis | 12 | zwelf |
| 2 | zwei | 13 | drizäh |
| 3 | drü | 14 | vierzäh |
| 4 | vier | 15 | füfzäh |
| 5 | füf | 16 | sächzäh |
| 6 | sechs | 17 | sibezäh |
| 7 | sibe | 18 | achtzäh |
| 8 | acht | 19 | nüünzäh |
| 9 | nüün | 20 | zwänzg |
| 10 | zäh | 30 | drissg |
| 40 | vierzg | 50 | füfzg |
| 60 | sechzg | 70 | sibezg |
| 80 | achtzg | 90 | nüünzg |
| 100 | hundert | 200 | zweihundert |
| 1'000 | tuusig | 1'500 | tuusigfüfhundert |
| 2'500 | zweituusigfüfhundert | 10'000 | zäh tuusig |

### Money, dates, times, and units

| `gsw` form | `gsw_spoken` form |
|---|---|
| `10 %` | `zäh Prozänt` |
| `CHF 300` | `drühundert Franke` |
| `Fr. 15.50` | `füfzäh Franke füfzg Rappe` |
| `am 30. Novämber` | `am drissigschte Novämber` |
| `2026` | `zweituusigsechsäzwänzg` |
| `8 Uhr` | `acht Uhr` |
| `am halbi nüüni` | `am halbi nüüni` |
| `079 123 45 67` | `null sibe nüün eis zwei drü vier füf vier füf sechse sibe` (read every digit separately, preserving zeros) |
| `1'500 Franke` | `tuusigfüfhundert Franke` |
| `2'500 Franke` | `zweituusigfüfhundert Franke` |

The **date ordinal** is spoken in dialect (`erschte`, `zweite`, `drissigschte`); month names are usually recognizable loanwords and should be spoken with dialect pronunciation. Do not spell those numbers out in `gsw`.

### Month and weekday names

- Months: `Januar`, `Februar`, `März`, `April`, `Mai`, `Juni`, `Juli`, `Auguscht`, `Septämber`, `Oktober`, `Novämber`, `Dezämber`.
- Weekdays: `Määntig`, `Zischtig`, `Mittwuch`, `Dunschtig`, `Friitig`, `Samschtig`, `Sunntig`.
- Currency units: `Franke`, `Rappe`; percent: `Prozänt`; use singular currency word after the digit sequence as in `300 Franke`.
- Read phone numbers digit by digit, not as cardinal pairs or grouped numbers. Keep a spoken `null` for each zero.

## 5. Domain lexicon (DE → AG)

The machine-readable version is in `ag_lexicon.tsv`. Evidence tags distinguish the SwissDial public sample, exact-token hits in a broad Aargau-labeled wikipairs slice, and inferred forms. A broad corpus hit is evidence that the spelling exists in Aargau-labeled text, not proof that the SwissDial speaker used it.

| DE | gsw | POS | Evidence | Note |
|---|---|---|---|---|
| Krankenkasse | Chrankekasse | noun | (inferred) | Dialect spelling follows local ch/short-vowel pattern; inferred. |
| Versicherung | Versicherig | noun | (inferred) | Dialect noun ending; inferred. |
| Grundversicherung | Grundversicherig | noun | (inferred) | Compound with local noun ending; inferred. |
| Zusatzversicherung | Zuesatzversicherig | noun | (inferred) | Compound; inferred. |
| obligatorische Krankenpflegeversicherung | obligatorischi Chrankepflegeversicherig | noun | (inferred) | Long formal compound; inferred, simplify in speech when possible. |
| Prämie | Prämie | noun | (inferred) | Swiss insurance term retained as a loanword. |
| Franchise | Franchise | noun | (inferred) | Swiss insurance term retained as a loanword; feminine article D'. |
| Selbstbehalt | Selbstbehalt | noun | (inferred) | Technical term kept in SwissDial-friendly spelling; no blanket scht insertion. |
| Kostenbeteiligung | Choschtebeteiligig | noun | (inferred) | Compound; inferred. |
| Prämienverbilligung | Prämieverbilligung | noun | (inferred) | Swiss administrative term; inferred. |
| Versichertenkarte | Versichertecharte | noun | (inferred) | Compound; inferred. |
| Police | Police | noun | (inferred) | Insurance loanword retained; inferred. |
| Deckung | Deckig | noun | (inferred) | Dialect noun ending; inferred. |
| Leistung | Leistig | noun | (inferred) | Dialect noun ending; inferred. |
| Leistungsabrechnung | Leistigsabrechnig | noun | (inferred) | Compound; inferred. |
| Rechnung | Rächnig | noun | (inferred) | Vowel spelling follows card; uncertain in broad Aargau text. |
| Rückerstattung | Rückerstattig | noun | (inferred) | Dialect noun ending; inferred. |
| Vergütung | Vergüetig | noun | (inferred) | Dialect noun ending; inferred. |
| Kostengutsprache | Choschtegutsproch | noun | (inferred) | Formal compound; inferred. |
| Antrag | Aatrag | noun | wikipairs Aargauerdeutsch exact token count 1/605 [8] | Dialect vowel length; inferred. |
| Anmeldung | Aamäldig | noun | (inferred) | Dialect vowel length and noun ending; inferred. |
| Kündigung | Chündigung | noun | (inferred) | Ch spelling for local pronunciation; inferred. |
| Wechsel | Wächsel | noun | (inferred) | Dialect vowel; inferred. |
| Versicherungsschutz | Versicherigsschutz | noun | (inferred) | Compound; inferred. |
| Leistungsumfang | Leistigsomfang | noun | (inferred) | Compound; inferred. |
| Versicherungsbeginn | Versicherigsbeginn | noun | (inferred) | Compound; inferred. |
| Versicherungsjahr | Versicherigsjohr | noun | (inferred) | Compound; inferred. |
| Jahresfrist | Johrsfrist | noun | (inferred) | Dialect year form; inferred. |
| Franchisebetrag | Franchisebetrag | noun | (inferred) | Technical compound retained; inferred. |
| Prämienrechnung | Prämierächnig | noun | (inferred) | Compound; inferred. |
| Prämienübersicht | Prämieöbersicht | noun | (inferred) | Compound; inferred. |
| Unfallversicherung | Unfallversicherig | noun | (inferred) | Compound; inferred. |
| Zusatzdeckung | Zuesatzdeckig | noun | (inferred) | Compound; inferred. |
| Hausarztmodell | Huusarztmodell | noun | (inferred) | Compound; inferred. |
| Telmed | Telmed | noun | (inferred) | Product label retained. |
| KVG | KVG | abbr | (inferred) | Abbreviation retained. |
| AVB | AVB | abbr | (inferred) | Abbreviation retained. |
| Krankenkassenmodell | Chrankekassemodell | noun | (inferred) | Compound; inferred. |
| Arzt | Arzt | noun | (inferred) | Common loan-like medical term; inferred. |
| Hausarzt | Huusarzt | noun | (inferred) | Dialect vowel length; inferred. |
| Facharzt | Facharzt | noun | (inferred) | Technical term retained; inferred. |
| Ärztin | Ärztin | noun | (inferred) | Technical term retained; inferred. |
| Patient | Patient | noun | (inferred) | Technical term retained; inferred. |
| Patientin | Patientin | noun | (inferred) | Technical term retained; inferred. |
| Spital | Spital | noun | wikipairs Aargauerdeutsch exact token count 1/605 [8] | Swiss standard term retained; inferred. |
| Klinik | Klinik | noun | wikipairs Aargauerdeutsch exact token count 2/605 [8] | Loanword retained; inferred. |
| Notfall | Notfall | noun | (inferred) | Loanword retained; inferred. |
| Notaufnahme | Notufnahm | noun | (inferred) | Compound; inferred. |
| Apotheke | Apothek | noun | (inferred) | Final vowel may be reduced; inferred. |
| Apotheker | Apotheker | noun | (inferred) | Loanword retained; inferred. |
| Medikament | Medikament | noun | (inferred) | Medical loanword retained. |
| Arzneimittel | Arzneimittel | noun | (inferred) | Formal term; usually prefer Medikament; inferred. |
| Rezept | Rezept | noun | (inferred) | Medical loanword retained. |
| Dosierung | Dosierig | noun | (inferred) | Dialect noun ending; inferred. |
| Behandlung | Behandlig | noun | (inferred) | Dialect noun ending; inferred. |
| Untersuchung | Untersuchig | noun | (inferred) | Dialect noun ending; inferred. |
| Diagnose | Diagnos | noun | (inferred) | Final vowel reduction; inferred. |
| Therapie | Therapie | noun | (inferred) | Medical loanword retained. |
| Physiotherapie | Physiotherapie | noun | (inferred) | Medical loanword retained. |
| Zahnarzt | Zahnarzt | noun | (inferred) | Common term; inferred. |
| Augenarzt | Augearzt | noun | (inferred) | Compound; inferred. |
| Brille | Brülle | noun | (inferred) | Vowel change; inferred. |
| Kontaktlinse | Kontaktlinse | noun | (inferred) | Medical loanword retained; inferred. |
| Schwangerschaft | Schwangerschaft | noun | (inferred) | Medical term retained; inferred. |
| Geburt | Gebort | noun | (inferred) | Dialect vowel quality; inferred. |
| Kind | Chind | noun | wikipairs Aargauerdeutsch exact token count 2/605 [8] | Ch spelling; inferred. |
| Baby | Baby | noun | (inferred) | Loanword retained. |
| Unfall | Unfall | noun | (inferred) | Swiss German cognate; inferred. |
| Krankheit | Chranket | noun | (inferred) | Ch spelling and dialect ending; inferred. |
| Beschwerden | Beschwärde | noun | (inferred) | Dialect vowel; inferred. |
| Schmerz | Schmerz | noun | (inferred) | Common term; inferred. |
| Fieber | Fieber | noun | (inferred) | Common term; inferred. |
| Wunde | Wunde | noun | (inferred) | Common term; inferred. |
| Operation | Operation | noun | (inferred) | Medical loanword retained. |
| Impfung | Impfung | noun | (inferred) | Medical term; inferred. |
| Pflege | Pfleg | noun | (inferred) | Final vowel reduction; inferred. |
| Pflegepersonal | Pflegepersonal | noun | (inferred) | Formal compound retained; inferred. |
| Arztzeugnis | Arztzügnis | noun | (inferred) | Dialect vowel; inferred. |
| Abwesenheit | Abwäseheit | noun | (inferred) | Formal term; inferred. |
| Formular | Formular | noun | (inferred) | Administrative loanword retained. |
| Dokument | Dokumänt | noun | wikipairs Aargauerdeutsch exact token count 3/605 [8] | Loanword with dialect vowel spelling; inferred. |
| Beleg | Beleg | noun | (inferred) | Administrative term; inferred. |
| Quittung | Quittig | noun | (inferred) | Dialect noun ending; inferred. |
| Original | Original | noun | (inferred) | Loanword retained. |
| Kopie | Kopie | noun | (inferred) | Loanword retained. |
| Unterschrift | Underschrift | noun | (inferred) | Dialect consonant spelling; inferred. |
| Unterschrift | Unterschrift | noun | (inferred) | Swiss spelling also common; alternative rejected for consistency. |
| E-Mail | E-Mail | noun | (inferred) | Loanword retained. |
| Brief | Brief | noun | wikipairs Aargauerdeutsch exact token count 1/605 [8] | Common term; inferred. |
| Post | Poscht | noun | (inferred) | Conventional Swiss spelling; inferred. |
| Telefon | Telefon | noun | (inferred) | Loanword retained. |
| Anruf | Aaruef | noun | (inferred) | Dialect vowel length; inferred. |
| Nachricht | Nochricht | noun | (inferred) | Dialect vowel; inferred. |
| App | App | noun | (inferred) | Loanword retained. |
| Webseite | Websiite | noun | (inferred) | Compound with local vowel length; inferred. |
| Portal | Portal | noun | (inferred) | Loanword retained. |
| Login | Login | noun | (inferred) | Loanword retained. |
| Passwort | Passwort | noun | (inferred) | Loanword retained. |
| Konto | Konto | noun | (inferred) | Swiss German pronunciation preserves k; inferred. |
| Bankkonto | Bankkonto | noun | (inferred) | Compound retained; inferred. |
| IBAN | IBAN | abbr | (inferred) | Abbreviation retained. |
| Zahlung | Zahlig | noun | (inferred) | Dialect noun ending; inferred. |
| Einzahlung | Iizahlig | noun | (inferred) | Compound; inferred. |
| Überweisung | Öberwiisig | noun | (inferred) | Dialect vowel and noun ending; inferred. |
| Frist | Frist | noun | (inferred) | Common term; inferred. |
| Termin | Termin | noun | (inferred) | Loanword retained. |
| Adresse | Adress | noun | (inferred) | Final vowel reduction; inferred. |
| Wohnort | Wohnort | noun | (inferred) | Administrative compound; inferred. |
| Umzug | Umzug | noun | (inferred) | Common term; inferred. |
| Postleitzahl | Poschtleitzahl | noun | (inferred) | Compound; inferred. |
| Kunde | Kund | noun | (inferred) | Final vowel reduction; inferred. |
| Kundin | Kundin | noun | (inferred) | Common term; inferred. |
| Berater | Berater | noun | (inferred) | Professional title retained; inferred. |
| Beraterin | Beraterin | noun | (inferred) | Professional title retained; inferred. |
| Team | Team | noun | (inferred) | Loanword retained. |
| Abteilung | Abteilig | noun | (inferred) | Dialect noun ending; inferred. |
| Öffnungszeit | Öffnigsziit | noun | (inferred) | Dialect compound; inferred. |
| Rückruf | Rückruef | noun | (inferred) | Dialect vowel length; inferred. |
| Warteschlaufe | Warteschlaufe | noun | (inferred) | Swiss service term; inferred. |
| Unterlage | Onderlag | noun | (inferred) | Dialect vowel; inferred. |
| Versicherungspolice | Versicherigspolice | noun | (inferred) | Compound; inferred. |
| Kundendienst | Kundedienscht | noun | (inferred) | Compound; inferred. |
| Schalter | Schalter | noun | (inferred) | Common term; inferred. |
| Büro | Büro | noun | (inferred) | Loanword retained. |
| Schalteröffnungszeit | Schalteröffnigsziit | noun | (inferred) | Compound; inferred. |
| Mitarbeiter | Mitarbeiter | noun | (inferred) | Common professional term; inferred. |
| Mitarbeiterin | Mitarbeiterin | noun | (inferred) | Common professional term; inferred. |
| Abklärung | Abklärig | noun | (inferred) | Dialect noun ending; inferred. |
| Auskunft | Uuskunft | noun | (inferred) | Dialect vowel length; inferred. |
| Ausweis | Uuswiis | noun | (inferred) | Dialect vowel length; inferred. |
| ID | ID | abbr | wikipairs Aargauerdeutsch exact token count 11/605 [8] | Abbreviation retained. |
| Unterschriftenfeld | Underschriftefeld | noun | (inferred) | Compound; inferred. |
| Postfach | Poschtfach | noun | (inferred) | Compound; inferred. |
| warten | warte | verb | (inferred) | Dialect infinitive/present form; inferred. |
| nachschauen | noluege | verb | (inferred) | Swiss German compound; inferred. |
| prüfen | prüefe | verb | (inferred) | Dialect infinitive; inferred. |
| bezahlen | bezahle | verb | (inferred) | Common dialect form; inferred. |
| überweisen | öberwiise | verb | (inferred) | Dialect infinitive; inferred. |
| einreichen | iireiche | verb | (inferred) | Dialect infinitive; inferred. |
| senden | sände | verb | (inferred) | Dialect infinitive; inferred. |
| schicken | schicke | verb | (inferred) | Common dialect form; inferred. |
| erhalten | übercho | verb | wikipairs Aargauerdeutsch exact token count 5/605 [8] | Prefer conversational Swiss German; inferred. |
| bekommen | becho | verb | wikipairs Aargauerdeutsch exact token count 1/605 [8] | Conversational form; inferred. |
| ausfüllen | uusfülle | verb | (inferred) | Dialect infinitive; inferred. |
| unterschreiben | underschribe | verb | wikipairs Aargauerdeutsch exact token count 1/605 [8] | Dialect infinitive; inferred. |
| melden | mälde | verb | (inferred) | Dialect infinitive; inferred. |
| anrufen | aalüte | verb | (inferred) | Common Swiss German verb; inferred. |
| verbinden | verbinde | verb | (inferred) | Common dialect form; inferred. |
| weiterleiten | wiiterleite | verb | (inferred) | Common dialect form; inferred. |
| erklären | erkläre | verb | (inferred) | Common dialect form; inferred. |
| verstehen | versta | verb | (inferred) | Dialect infinitive; inferred. |
| beantworten | beantworte | verb | (inferred) | Common dialect form; inferred. |
| wiederholen | widerhole | verb | (inferred) | Dialect infinitive; inferred. |
| helfen | hälfe | verb | wikipairs Aargauerdeutsch exact token count 1/605 [8] | Aargau vowel; inferred. |
| brauchen | bruche | verb | (inferred) | Aargau vowel reduction; inferred. |
| kosten | choschte | verb | (inferred) | Dialect initial consonant/vowel; inferred. |
| gelten | gelte | verb | (inferred) | Common dialect form; inferred. |
| übernehmen | öberneh | verb | (inferred) | Dialect infinitive; inferred. |
| anmelden | aamälde | verb | (inferred) | Dialect infinitive; inferred. |
| abmelden | abmälde | verb | (inferred) | Dialect infinitive; inferred. |
| kündigen | chündige | verb | (inferred) | Ch spelling; inferred. |
| wechseln | wächsle | verb | (inferred) | Dialect infinitive; inferred. |
| verlängern | verlängere | verb | (inferred) | Common dialect form; inferred. |
| berechnen | berächne | verb | (inferred) | Dialect vowel; inferred. |
| zurückerstatten | zrugg-erstatte | verb | (inferred) | Compound; inferred. |
| anhängen | aahänke | verb | (inferred) | Dialect infinitive; inferred. |
| hochladen | ufelade | verb | (inferred) | Swiss German compound; inferred. |
| herunterladen | aberlade | verb | (inferred) | Swiss German compound; inferred. |
| akzeptieren | akzeptiere | verb | (inferred) | Loan verb retained; inferred. |
| ablehnen | ablehne | verb | (inferred) | Common dialect form; inferred. |
| dürfen | dörfe | verb | (inferred) | Dialect infinitive; inferred. |
| fragen | fröge | verb | (inferred) | Aargau vowel; inferred. |
| antworten | antworte | verb | (inferred) | Common dialect form; inferred. |
| lesen | läse | verb | (inferred) | Dialect infinitive; inferred. |
| schreiben | schriibe | verb | (inferred) | Dialect infinitive; inferred. |
| öffnen | öffne | verb | (inferred) | Common dialect form; inferred. |
| schliessen | schliesse | verb | (inferred) | Swiss no-ß spelling; inferred. |
| zeigen | zeige | verb | wikipairs Aargauerdeutsch exact token count 1/605 [8] | Common dialect form; inferred. |
| finden | finde | verb | wikipairs Aargauerdeutsch exact token count 3/605 [8] | Common dialect form; inferred. |
| ändern | ändere | verb | (inferred) | Common dialect form; inferred. |
| vergleichen | verglieche | verb | (inferred) | Dialect infinitive; inferred. |
| telefonieren | telefoniere | verb | (inferred) | Loan verb retained; inferred. |
| klären | kläre | verb | (inferred) | Common dialect form; inferred. |
| beantragen | beaatrage | verb | (inferred) | Compound; inferred. |
| beanstanden | beaanstande | verb | (inferred) | Compound; inferred. |
| erneuern | erneuere | verb | (inferred) | Common dialect form; inferred. |
| verschieben | verschiebe | verb | (inferred) | Common dialect form; inferred. |
| mitteilen | mitteile | verb | (inferred) | Common dialect form; inferred. |
| arbeiten | schaffe | verb | (inferred) | Conversational equivalent; inferred. |
| sprechen | rede | verb | wikipairs Aargauerdeutsch exact token count 1/605 [8] | Conversational equivalent; inferred. |
| sagen | säge | verb | wikipairs Aargauerdeutsch exact token count 2/605 [8] | Dialect infinitive; inferred. |
| machen | mache | verb | wikipairs Aargauerdeutsch exact token count 4/605 [8] | Dialect infinitive; inferred. |
| zahlen | zahle | verb | (inferred) | Dialect infinitive; inferred. |
| sein | si | verb | wikipairs Aargauerdeutsch exact token count 40/605 [8] | Swiss German infinitive; inferred. |
| haben | ha | verb | wikipairs Aargauerdeutsch exact token count 1/605 [8] | Aargau first-person form is attested as han in SwissDial; base retained; see morphology. |
| werden | wärde | verb | wikipairs Aargauerdeutsch exact token count 5/605 [8] | Dialect infinitive; inferred. |
| können | chöne | verb | wikipairs Aargauerdeutsch exact token count 1/605 [8] | Dialect infinitive; inferred. |
| müssen | müesse | verb | wikipairs Aargauerdeutsch exact token count 7/605 [8] | Dialect infinitive; inferred. |
| wollen | welle | verb | wikipairs Aargauerdeutsch exact token count 3/605 [8] | Dialect infinitive; inferred. |
| sollen | sölle | verb | (inferred) | Dialect infinitive; inferred. |
| gehen | gah | verb | (inferred) | Swiss German infinitive; inferred. |
| kommen | cho | verb | wikipairs Aargauerdeutsch exact token count 19/605 [8] | Swiss German infinitive; inferred. |
| geben | gäh | verb | wikipairs Aargauerdeutsch exact token count 6/605 [8] | Swiss German infinitive; inferred. |
| nehmen | näh | verb | (inferred) | Swiss German infinitive; inferred. |
| wissen | wüsse | verb | (inferred) | Dialect infinitive; inferred. |
| sehen | gseh | verb | wikipairs Aargauerdeutsch exact token count 1/605 [8] | Common Swiss German infinitive; inferred. |
| luege | luege | verb | (inferred) | Swiss German verb retained; inferred. |
| tun | tue | verb | (inferred) | Swiss German infinitive; inferred. |
| danke | danke | interjection | (inferred) | Common Swiss form; inferred. |
| bitte | bitte | interjection | (inferred) | Common Swiss form; inferred. |
| Entschuldigung | Entschuldigung | interjection | (inferred) | Loan/formal term retained; inferred. |
| richtig | rächt | adjective | wikipairs Aargauerdeutsch exact token count 5/605 [8] | Aargau quality; inferred. |
| falsch | falsch | adjective | (inferred) | Common form; inferred. |
| genau | gnau | adjective | wikipairs Aargauerdeutsch exact token count 3/605 [8] | Dialect vowel reduction; inferred. |
| ungefähr | öppe | adverb | wikipairs Aargauerdeutsch exact token count 30/605 [8] | Common Swiss German equivalent; inferred. |
| natürlich | natürli | adverb | (inferred) | Dialect final vowel reduction; inferred. |
| leider | leider | adverb | wikipairs Aargauerdeutsch exact token count 2/605 [8] | Common form; inferred. |
| gern | gärn | adverb | (inferred) | Swiss German form; inferred. |
| Moment | Momänt | noun | (inferred) | SwissDial sample spelling supports this form in starter card; word not in public sample. |
| nächstes | nächscht | adjective | (inferred) | Dialect contraction; inferred. |
| letztes | letscht | adjective | wikipairs Aargauerdeutsch exact token count 1/605 [8] | Dialect contraction; inferred. |
| heute | hüt | adverb | wikipairs Aargauerdeutsch exact token count 29/605 [8] | Common Swiss German form; inferred. |
| morgen | morn | adverb | (inferred) | Common Swiss German form; inferred. |
| gestern | geschter | adverb | (inferred) | SwissDial AG sample form. |
| schon | scho | adverb | wikipairs Aargauerdeutsch exact token count 32/605 [8] | SwissDial AG sample form. |
| noch | no | adverb | SwissDial AG sample [1] | SwissDial AG sample form. |
| nur | nume | adverb | wikipairs Aargauerdeutsch exact token count 11/605 [8] | Common Swiss German form; inferred. |
| auch | au | adverb | wikipairs Aargauerdeutsch exact token count 107/605 [8] | Aargau-labeled corpus uses au; exact count is supplied if present. |
| immer | emmer | adverb | SwissDial AG sample [1] | SwissDial AG sample spelling. |
| nie | nie | adverb | wikipairs Aargauerdeutsch exact token count 2/605 [8] | Common form; inferred. |
| etwas | öppis | pronoun | wikipairs Aargauerdeutsch exact token count 3/605 [8] | Swiss German form; inferred. |
| nichts | nüt | pronoun | wikipairs Aargauerdeutsch exact token count 4/605 [8] | Swiss German form; inferred. |
| viel | vil | adjective | wikipairs Aargauerdeutsch exact token count 10/605 [8] | Dialect spelling; inferred. |
| wenig | wenig | adjective | wikipairs Aargauerdeutsch exact token count 2/605 [8] | Common form; inferred. |
| mehr | meh | adverb | SwissDial AG sample [1] | Common Swiss German form; inferred. |
| weniger | weniger | adverb | wikipairs Aargauerdeutsch exact token count 1/605 [8] | Common form; inferred. |
| vielleicht | villicht | adverb | (inferred) | Common Swiss German form; inferred. |
| sofort | grad | adverb | wikipairs Aargauerdeutsch exact token count 11/605 [8] | Conversational equivalent; inferred. |
| später | spöter | adverb | wikipairs Aargauerdeutsch exact token count 9/605 [8] | Dialect vowel; inferred. |
| früher | früener | adverb | wikipairs Aargauerdeutsch exact token count 6/605 [8] | Common Swiss German form; inferred. |
| manchmal | mängisch | adverb | wikipairs Aargauerdeutsch exact token count 5/605 [8] | Common Swiss German form; inferred. |
| oft | oft | adverb | (inferred) | Common form; inferred. |
| selten | sälte | adverb | wikipairs Aargauerdeutsch exact token count 1/605 [8] | Common Swiss German form; inferred. |
| zusammen | zäme | adverb | wikipairs Aargauerdeutsch exact token count 5/605 [8] | Common Swiss German form; inferred. |
| alle | alli | pronoun | wikipairs Aargauerdeutsch exact token count 17/605 [8] | Common form; inferred. |
| einige | es paar | pronoun | wikipairs Aargauerdeutsch exact token count 18/605 [8] | Conversational phrase; inferred. |
| beide | beidi | pronoun | wikipairs Aargauerdeutsch exact token count 3/605 [8] | Common form; inferred. |
| diese | die | pronoun | SwissDial AG sample [1] | Common form; inferred. |
| jene | die | pronoun | SwissDial AG sample [1] | Common form; inferred. |
| welche | weli | pronoun | (inferred) | Common form; inferred. |
| wer | wär | pronoun | (inferred) | Dialect vowel; inferred. |
| was | was | pronoun | wikipairs Aargauerdeutsch exact token count 11/605 [8] | Common form. |
| wo | wo | adverb | wikipairs Aargauerdeutsch exact token count 213/605 [8] | SwissDial AG sample form. |
| wann | wänn | adverb | (inferred) | Dialect vowel; inferred. |
| warum | wieso | adverb | (inferred) | Common spoken equivalent; inferred. |
| wie | wie | adverb | wikipairs Aargauerdeutsch exact token count 27/605 [8] | Common form. |
| weil | will | conjunction | wikipairs Aargauerdeutsch exact token count 3/605 [8] | Common Swiss German form; inferred. |
| dass | dass | conjunction | wikipairs Aargauerdeutsch exact token count 20/605 [8] | Common form; inferred. |
| wenn | wänn | conjunction | (inferred) | Dialect vowel; inferred. |
| ob | öb | conjunction | (inferred) | Dialect vowel; inferred. |
| damit | demit | conjunction | (inferred) | Dialect vowel; inferred. |
| aber | aber | conjunction | SwissDial AG sample [1] | SwissDial AG sample form. |
| oder | oder | conjunction | wikipairs Aargauerdeutsch exact token count 24/605 [8] | Common form. |
| also | also | conjunction | wikipairs Aargauerdeutsch exact token count 7/605 [8] | SwissDial AG sample form. |
| deshalb | drum | adverb | wikipairs Aargauerdeutsch exact token count 5/605 [8] | Conversational equivalent; inferred. |
| darum | drum | adverb | wikipairs Aargauerdeutsch exact token count 5/605 [8] | Conversational equivalent; inferred. |
| trotzdem | trotzdem | adverb | wikipairs Aargauerdeutsch exact token count 3/605 [8] | Common form; inferred. |
| dank | dank | preposition | wikipairs Aargauerdeutsch exact token count 3/605 [8] | Common form; inferred. |
| für | für | preposition | wikipairs Aargauerdeutsch exact token count 65/605 [8] | Swiss orthographic form retained; inferred. |
| mit | met | preposition | wikipairs Aargauerdeutsch exact token count 13/605 [8] | Starter card uses met; inferred for target sample. |
| nach | noch | preposition | wikipairs Aargauerdeutsch exact token count 8/605 [8] | Conservative local form; uncertain; inferred. |
| zu | zo | preposition | SwissDial AG sample [1] | SwissDial AG sample form in number phrase. |
| auf | of | preposition | SwissDial AG sample [1] | SwissDial AG sample form. |
| ab | ab | preposition | wikipairs Aargauerdeutsch exact token count 9/605 [8] | Common form; inferred. |
| bei | bi | preposition | wikipairs Aargauerdeutsch exact token count 73/605 [8] | Common Swiss German form; inferred. |
| in | i | preposition | wikipairs Aargauerdeutsch exact token count 105/605 [8] | Common form; inferred. |
| aus | us | preposition | wikipairs Aargauerdeutsch exact token count 48/605 [8] | Common Swiss German form; inferred. |
| von | vo | preposition | wikipairs Aargauerdeutsch exact token count 485/605 [8] | Common Swiss German form; inferred. |
| über | öber | preposition | SwissDial AG sample [1] | SwissDial AG sample form. |
| unter | onder | preposition | wikipairs Aargauerdeutsch exact token count 1/605 [8] | Dialect vowel; inferred. |
| vor | vor | preposition | wikipairs Aargauerdeutsch exact token count 19/605 [8] | Common form; inferred. |
| hinter | hender | preposition | (inferred) | SwissDial AG sample form. |
| ohne | ohni | preposition | wikipairs Aargauerdeutsch exact token count 2/605 [8] | Common Swiss German form; inferred. |
| während | während | preposition | wikipairs Aargauerdeutsch exact token count 3/605 [8] | Formal term retained; inferred. |
| wegen | wäge | preposition | wikipairs Aargauerdeutsch exact token count 6/605 [8] | Common Swiss German form; inferred. |
| gegen | gege | preposition | (inferred) | Common Swiss German form; inferred. |
| um | om | preposition | wikipairs Aargauerdeutsch exact token count 3/605 [8] | Dialect vowel; inferred. |
| bis | bis | preposition | wikipairs Aargauerdeutsch exact token count 70/605 [8] | Common form; inferred. |
| zwischen | zwösche | preposition | SwissDial AG sample [1] | SwissDial AG sample form. |
| heute Morgen | hüt Morge | phrase | (inferred) | Time expression; inferred. |
| nächste Woche | nächsti Wuche | phrase | (inferred) | Time expression; inferred. |
| letzten Monat | letscht Monet | phrase | (inferred) | Time expression; inferred. |
| nächstes Jahr | nächst Johr | phrase | (inferred) | Time expression; inferred. |
| dieses Jahr | dies Johr | phrase | (inferred) | Time expression; inferred. |
| letztes Jahr | letscht Johr | phrase | (inferred) | Time expression; inferred. |
| Montag | Määntig | noun | (inferred) | Weekday; inferred. |
| Dienstag | Zischtig | noun | (inferred) | Weekday; inferred. |
| Mittwoch | Mittwuch | noun | (inferred) | Weekday; inferred. |
| Donnerstag | Dunschtig | noun | (inferred) | Weekday; inferred. |
| Freitag | Friitig | noun | (inferred) | Weekday; inferred. |
| Samstag | Samschtig | noun | (inferred) | Weekday; inferred. |
| Sonntag | Sunntig | noun | wikipairs Aargauerdeutsch exact token count 1/605 [8] | Weekday; inferred. |
| Januar | Januar | noun | wikipairs Aargauerdeutsch exact token count 2/605 [8] | Month loanword; inferred. |
| Februar | Februar | noun | wikipairs Aargauerdeutsch exact token count 1/605 [8] | Month loanword; inferred. |
| März | März | noun | wikipairs Aargauerdeutsch exact token count 6/605 [8] | Month loanword; inferred. |
| April | April | noun | wikipairs Aargauerdeutsch exact token count 2/605 [8] | Month loanword; inferred. |
| Mai | Mai | noun | wikipairs Aargauerdeutsch exact token count 4/605 [8] | Month loanword; inferred. |
| Juni | Juni | noun | wikipairs Aargauerdeutsch exact token count 4/605 [8] | Month loanword; inferred. |
| Juli | Juli | noun | wikipairs Aargauerdeutsch exact token count 2/605 [8] | Month loanword; inferred. |
| August | Auguscht | noun | wikipairs Aargauerdeutsch exact token count 2/605 [8] | Month spelling; inferred. |
| September | Septämber | noun | (inferred) | Month spelling; inferred. |
| Oktober | Oktober | noun | wikipairs Aargauerdeutsch exact token count 2/605 [8] | Month loanword; inferred. |
| November | Novämber | noun | (inferred) | Month spelling; inferred. |
| Dezember | Dezämber | noun | wikipairs Aargauerdeutsch exact token count 1/605 [8] | Month spelling; inferred. |
| Franken | Franke | noun | (inferred) | Swiss currency form; inferred. |
| Rappen | Rappe | noun | (inferred) | Swiss currency form; inferred. |
| Prozent | Prozänt | noun | wikipairs Aargauerdeutsch exact token count 9/605 [8] | Dialect spelling; inferred. |
| Frankenbetrag | Frankebetrag | noun | (inferred) | Compound; inferred. |
| Betrag | Betrag | noun | (inferred) | Common administrative term; inferred. |
| Geld | Gäld | noun | (inferred) | Dialect vowel; inferred. |
| Preis | Priis | noun | (inferred) | Dialect vowel length; inferred. |
| Kosten | Choschte | noun | (inferred) | SwissDial-compatible ch spelling; inferred. |
| Kilometer | Kilometer | noun | wikipairs Aargauerdeutsch exact token count 17/605 [8] | Unit retained; inferred. |
| Meter | Meter | noun | wikipairs Aargauerdeutsch exact token count 34/605 [8] | Unit retained; inferred. |
| Uhr | Uhr | noun | (inferred) | Time unit retained; inferred. |
| Minute | Minute | noun | (inferred) | Time unit retained; inferred. |
| Stunde | Stund | noun | (inferred) | Final vowel reduction; inferred. |
| Tag | Tag | noun | wikipairs Aargauerdeutsch exact token count 2/605 [8] | Common term; inferred. |
| Woche | Wuche | noun | (inferred) | Common Swiss German form; inferred. |
| Monat | Monet | noun | (inferred) | Swiss German form; inferred. |
| Jahr | Johr | noun | wikipairs Aargauerdeutsch exact token count 24/605 [8] | SwissDial AG sample form. |
| Nummer | Nummer | noun | (inferred) | Common term; inferred. |
| Telefonnummer | Telefonnummer | noun | (inferred) | Compound retained; inferred. |
| Ziffer | Ziffer | noun | (inferred) | Number term retained; inferred. |
| Null | null | numeral | (inferred) | Swiss German number; inferred. |
| eins | eis | numeral | wikipairs Aargauerdeutsch exact token count 3/605 [8] | Swiss German number; inferred. |
| zwei | zwei | numeral | wikipairs Aargauerdeutsch exact token count 15/605 [8] | Swiss German number; inferred. |
| drei | drü | numeral | SwissDial AG sample [1] | SwissDial AG sample form. |
| vier | vier | numeral | wikipairs Aargauerdeutsch exact token count 14/605 [8] | Swiss German number; inferred. |
| fünf | füf | numeral | wikipairs Aargauerdeutsch exact token count 1/605 [8] | Swiss German number; inferred. |
| sechs | sechs | numeral | (inferred) | Swiss German number; inferred. |
| sieben | sibe | numeral | (inferred) | Swiss German number; inferred. |
| acht | acht | numeral | wikipairs Aargauerdeutsch exact token count 3/605 [8] | Swiss German number; inferred. |
| neun | nüün | numeral | wikipairs Aargauerdeutsch exact token count 2/605 [8] | SwissDial AG sample form. |
| zehn | zäh | numeral | wikipairs Aargauerdeutsch exact token count 1/605 [8] | Swiss German number; inferred. |
| elf | elf | numeral | (inferred) | Swiss German number; inferred. |
| zwölf | zwelf | numeral | (inferred) | Swiss German number; inferred. |
| dreizehn | drizäh | numeral | (inferred) | Swiss German number; inferred. |
| vierzehn | vierzäh | numeral | (inferred) | Swiss German number; inferred. |
| fünfzehn | füfzäh | numeral | (inferred) | Swiss German number; inferred. |
| sechzehn | sächzäh | numeral | (inferred) | Swiss German number; inferred. |
| siebzehn | sibezäh | numeral | (inferred) | Swiss German number; inferred. |
| achtzehn | achtzäh | numeral | (inferred) | Swiss German number; inferred. |
| neunzehn | nüünzäh | numeral | (inferred) | Swiss German number; inferred. |
| zwanzig | zwänzg | numeral | (inferred) | Swiss German number; inferred. |
| dreissig | drissg | numeral | wikipairs Aargauerdeutsch exact token count 1/605 [8] | Swiss German number; inferred. |
| vierzig | vierzg | numeral | wikipairs Aargauerdeutsch exact token count 1/605 [8] | Swiss German number; inferred. |
| fünfzig | füfzg | numeral | (inferred) | Swiss German number; inferred. |
| sechzig | sechzg | numeral | (inferred) | Swiss German number; inferred. |
| siebzig | sibezg | numeral | (inferred) | Swiss German number; inferred. |
| achtzig | achtzg | numeral | (inferred) | SwissDial AG sample form. |
| neunzig | nüünzg | numeral | (inferred) | Swiss German number; inferred. |
| hundert | hundert | numeral | wikipairs Aargauerdeutsch exact token count 3/605 [8] | Swiss German number; inferred. |
| tausend | tuusig | numeral | wikipairs Aargauerdeutsch exact token count 1/605 [8] | Swiss German number; inferred. |
| heute | hüt | adverb | wikipairs Aargauerdeutsch exact token count 29/605 [8] | Common Swiss German form; inferred. |
| jetzt | jetzt | adverb | wikipairs Aargauerdeutsch exact token count 3/605 [8] | Keep SwissDial starter-card form; inferred. |
| spätestens | spöteschtens | adverb | (inferred) | Dialect spelling; inferred. |
| ungefähr | öppe | adverb | wikipairs Aargauerdeutsch exact token count 30/605 [8] | Conversational equivalent; inferred. |
| ungewiss | unsicher | adjective | (inferred) | Use standard loan if needed; inferred. |
| verfügbar | verfügbar | adjective | (inferred) | Administrative term retained; inferred. |
| versichert | versicheret | adjective | (inferred) | Dialect participle; inferred. |
| krank | chrank | adjective | (inferred) | Ch spelling; inferred. |
| gesund | gsund | adjective | (inferred) | Dialect contraction; inferred. |
| früh | früeh | adverb | (inferred) | Dialect vowel; inferred. |
| spät | spaat | adjective | (inferred) | Dialect length; inferred. |
| frühestens | früehschtens | adverb | (inferred) | Dialect spelling; inferred. |
| alt | alt | adjective | wikipairs Aargauerdeutsch exact token count 5/605 [8] | Common form. |
| jung | jung | adjective | wikipairs Aargauerdeutsch exact token count 1/605 [8] | Common form. |
| neu | neu | adjective | wikipairs Aargauerdeutsch exact token count 2/605 [8] | Common form. |
| gültig | gültig | adjective | (inferred) | Common form. |
| ungültig | ungültig | adjective | (inferred) | Common form. |
| monatlich | monatlich | adjective | (inferred) | Common form; inferred. |
| jährlich | jährlich | adjective | (inferred) | Common form; inferred. |
| provisorisch | provisorisch | adjective | (inferred) | Formal term retained; inferred. |
| persönlich | persönlich | adjective | (inferred) | Swiss German pronunciation may vary; written form retained. |
| empfehlenswert | empfehligswert | adjective | (inferred) | Dialect noun/adj compound; inferred. |
| notwendig | nötig | adjective | wikipairs Aargauerdeutsch exact token count 1/605 [8] | Conversational equivalent; inferred. |
| möglich | möglich | adjective | wikipairs Aargauerdeutsch exact token count 2/605 [8] | Common form. |
| unmöglich | unmöglich | adjective | (inferred) | Common form. |
| kostenlos | chöschtefrei | adjective | (inferred) | Conversational equivalent; inferred. |
| teuer | tüür | adjective | (inferred) | Swiss German form; inferred. |
| günstig | günschtig | adjective | (inferred) | Dialect consonant; inferred. |
| korrekt | korrekt | adjective | (inferred) | Loanword retained. |
| falsch | falsch | adjective | (inferred) | Common form. |
| fründlich | fründlich | adjective | (inferred) | Common form. |
| ruhig | ruig | adjective | (inferred) | Dialect spelling; inferred. |
| vertraulich | vertraulich | adjective | (inferred) | Formal term retained; inferred. |
| verständlich | verständlich | adjective | (inferred) | Formal term retained; inferred. |
| einfach | eifach | adjective | wikipairs Aargauerdeutsch exact token count 1/605 [8] | Common Swiss German form; inferred. |
| kompliziert | kompliziert | adjective | (inferred) | Loanword retained; inferred. |
| ungefähr | öppe | adverb | wikipairs Aargauerdeutsch exact token count 30/605 [8] | Common conversational equivalent. |
| noch einmal | nomol | phrase | (inferred) | Conversational form; inferred. |
| einen Moment | en Momänt | phrase | (inferred) | Starter card form; inferred. |
| kein Problem | kei Problem | phrase | (inferred) | Common service phrase; inferred. |
| sonst noch etwas | sus no öppis | phrase | (inferred) | Service phrase; inferred. |
| alles klar | alles klar | phrase | (inferred) | Common phrase; inferred. |
| sehr gern | sehr gärn | phrase | (inferred) | Common phrase; inferred. |

## 6. Shibboleths and pitfalls

| LLM drift / wrong default | Use here | Why |
|---|---|---|
| `und` | `ond` | Direct SwissDial AG sample marker [2]. |
| `isch` | `esch` | Direct sample marker; keep even though the broad wikipairs slice contains more `isch`. |
| `mir` for “we” | `mer` | Direct sample; broad Aargau text has 21 `mer`, 0 `mir` in the current query. |
| `gsi` everywhere in present tense | `esch` for “is”; `gsi` only for “been” | Different grammatical jobs. |
| `nöd` as a blanket Zürich giveaway | `nid` is this profile's canonical form | Aargau itself has a documented east/west negation split; do not treat one as universal. |
| `mir träffed` everywhere | `mer träffe` | Align ordinary lexical plural to the SwissDial sample; keep auxiliary forms like `hend` distinct. |
| `si sägid` across all of AG | `si säge` (canonical) | SRF identifies `-id` as a specifically Freiämter marker [3], while the SwissDial examples point to `-e` here. |
| Bernese `Dir` / `Öich` as customer politeness | `Si` / `Ihne` / `Ihri` | Follow the SwissDial-oriented starter-card decision; keep plural agreement. |
| Zürich-like `nöd`, `hät`, `mir`, `isch` blended into every line | `nid`, `het`, `mer`, `esch` per canonical choices | Avoid switching spelling systems; note `nöd` remains geographically possible within AG. |
| `Selbschtbehalt` | `Selbstbehalt` | Preserve the technical insurance loanword instead of applying scht mechanically. |
| `ech`, `ich`, and `i` mixed in one file | `i` | Use the reduced target form consistently; direct sample has enclitic `-i` in `woni`. |
| `wo-n-i` | `woni` | The public sample attaches n without a hyphen. |
| spelled-out amounts in `gsw` | digits (`1'500`, `10 %`) | SwissDial digit post-processing is part of the Piper text convention [1]. |

Do **not** use strict “never” checks for `nöd`, `ned`, `isch`, or `und`: the broad Aargau evidence is mixed and the SwissDial sample is short. `ag_checks.json` includes only a confident neighboring polite marker as a hard negative.

## 7. Customer-service phrases

These are standardized, reusable chunks. They use the canonical forms above and are not verbatim corpus quotations.

1. `Grüezi, wie chan i Ihne hälfe?`
2. `Grüezi, i rüefe vo de Chrankekasse aa.`
3. `Danke, dass Si aagrüeft hend.`
4. `E Momänt bitte, i luege das schnell noh.`
5. `Chönd Si mir bitte Ihre Name säge?`
6. `Han i Ihre Name rächt verstande?`
7. `Chönd Si das bitte nomol wiederhole?`
8. `I verbinde Si mit ere Beraterin.`
9. `Ich cha Ihne leider kei persönlechi Empfehlig gäh.`
10. `Gits sus no öppis, wo i für Si tue chan?`
11. `Danke für Ihre Geduld.`
12. `I luege gärn noh und mälde mi wider.`
13. `Dörf i Sie churz i d Warteschlaufe näh?`
14. `Chönd Si bitte am Apparat bliibe?`
15. `I schick Ihne d Unterlage per E-Mail.`
16. `Mir fehlt no Ihre Unterschrift.`
17. `Bitte fülled Si s Formular vollständig uus.`
18. `Ihre Adresse isch bi üs no aktuell.`
19. `Hend Si s Dokument scho iigreicht?`
20. `De Betrag wird uf Ihr Konto überwiese.`
21. `Die Rechnung isch no offe.`
22. `D Franchise gilt pro Versicherigsjohr.`
23. `De Selbstbehalt chunnt nach de Franchise dezue.`
24. `I erkläre Ihne gärn, wie d Choschtebeteiligig funktioniert.`
25. `Das Medikament isch vo de Grundversicherig gedeckt.`
26. `Für die Behandlig bruuched Si es Rezept.`
27. `I bruuche no d Quittig vo de Apotheke.`
28. `Bitte rüefed Si üs bi Frage aa.`
29. `D Chündigung mues schriftlich iigreicht wärde.`
30. `De Vertrag lauft bis Ändi Johr.`
31. `Uf Wiederluege und en schöne Tag.`
32. `I wünsch Ihne gueti Besserig.`
33. `Danke für Ihre Aafrag. Mir melded üs bald.`
34. `I ha Ihre Fall wiitergleitet.`
35. `Chönd Si mir säge, was genau passiert isch?`
36. `Das chan i im Momänt no nid bestätige.`
37. `I prüefe das und gib Ihne Bschaid.`
38. `Wänn passt Ihne en Rückruf am beschte?`
39. `Sobald d Abrechnig fertig isch, schicked mir sie aa Si.`
40. `Falls Si wänd, chan i de Betrag mit Ihne duregaa.`
41. `I cha das leider nid telefonisch empfehle.`
42. `Hend Si no e anderi Frag?`
43. `I danke Ihne fürs Warte.`
44. `D Prämie wird monatlich belastet.`
45. `I säge Ihne, was mir scho wüsse.`
46. `Si chönd d Rächnig au i de App aluege.`
47. `Wenn öppis unklar isch, fröged Si bitte no einisch.`
48. `Mir sind gärn für Si da.`
49. `De Brief sött i de nächste Täg acho.`
50. `D Prämie für nächsts Johr isch no nid bekannt.`

## 8. Reference sentence pairs

`gsw` preserves digits for the training text; `gsw_spoken` spells out the reading for TTS. These are newly written examples following the canonical choices, not copied whole sentences from the local corpora.

| # | Standard German | gsw | gsw_spoken |
|---:|---|---|---|
| 01 | Grüezi, wie chan i Ihne hälfe? | Grüezi, wie chan i Ihne hälfe? | Grüezi, wie chan i Ihne hälfe? |
| 02 | Grüezi, i rüefe vo de Chrankekasse aa. | Grüezi, i rüefe vo de Chrankekasse aa. | Grüezi, i rüefe vo de Chrankekasse aa. |
| 03 | Danke, dass Si aagrüeft hend. | Danke, dass Si aagrüeft hend. | Danke, dass Si aagrüeft hend. |
| 04 | E Momänt bitte, i luege das schnell noh. | E Momänt bitte, i luege das schnell noh. | E Momänt bitte, i luege das schnell noh. |
| 05 | Chönd Si mir bitte Ihre Name säge? | Chönd Si mir bitte Ihre Name säge? | Chönd Si mir bitte Ihre Name säge? |
| 06 | Han i Ihre Name rächt verstande? | Han i Ihre Name rächt verstande? | Han i Ihre Name rächt verstande? |
| 07 | Chönd Si das bitte nomol wiederhole? | Chönd Si das bitte nomol wiederhole? | Chönd Si das bitte nomol wiederhole? |
| 08 | I verbinde Si mit ere Beraterin. | I verbinde Si mit ere Beraterin. | I verbinde Si mit ere Beraterin. |
| 09 | Ich cha Ihne leider kei persönlechi Empfehlig gäh. | Ich cha Ihne leider kei persönlechi Empfehlig gäh. | Ich cha Ihne leider kei persönlechi Empfehlig gäh. |
| 10 | Gits sus no öppis, wo i für Si tue chan? | Gits sus no öppis, wo i für Si tue chan? | Gits sus no öppis, wo i für Si tue chan? |
| 11 | Danke für Ihre Geduld. | Danke für Ihre Geduld. | Danke für Ihre Geduld. |
| 12 | I luege gärn noh und mälde mi wider. | I luege gärn noh und mälde mi wider. | I luege gärn noh und mälde mi wider. |
| 13 | Dörf i Sie churz i d Warteschlaufe näh? | Dörf i Sie churz i d Warteschlaufe näh? | Dörf i Sie churz i d Warteschlaufe näh? |
| 14 | Chönd Si bitte am Apparat bliibe? | Chönd Si bitte am Apparat bliibe? | Chönd Si bitte am Apparat bliibe? |
| 15 | I schick Ihne d Unterlage per E-Mail. | I schick Ihne d Unterlage per E-Mail. | I schick Ihne d Unterlage per E-Mail. |
| 16 | Mir fehlt no Ihre Unterschrift. | Mir fehlt no Ihre Unterschrift. | Mir fehlt no Ihre Unterschrift. |
| 17 | Bitte fülled Si s Formular vollständig uus. | Bitte fülled Si s Formular vollständig uus. | Bitte fülled Si s Formular vollständig uus. |
| 18 | Ihre Adresse isch bi üs no aktuell. | Ihre Adresse isch bi üs no aktuell. | Ihre Adresse isch bi üs no aktuell. |
| 19 | Hend Si s Dokument scho iigreicht? | Hend Si s Dokument scho iigreicht? | Hend Si s Dokument scho iigreicht? |
| 20 | De Betrag wird uf Ihr Konto überwiese. | De Betrag wird uf Ihr Konto überwiese. | De Betrag wird uf Ihr Konto überwiese. |
| 21 | Die Rechnung isch no offe. | Die Rechnung isch no offe. | Die Rechnung isch no offe. |
| 22 | D Franchise gilt pro Versicherigsjohr. | D Franchise gilt pro Versicherigsjohr. | D Franchise gilt pro Versicherigsjohr. |
| 23 | De Selbstbehalt chunnt nach de Franchise dezue. | De Selbstbehalt chunnt nach de Franchise dezue. | De Selbstbehalt chunnt nach de Franchise dezue. |
| 24 | I erkläre Ihne gern, wie d Kostenbeteiligig funktioniert. | I erkläre Ihne gärn, wie d Choschtebeteiligig funktioniert. | I erkläre Ihne gärn, wie d Choschtebeteiligig funktioniert. |
| 25 | Das Medikament isch vo de Grundversicherig gedeckt. | Das Medikament isch vo de Grundversicherig deckt. | Das Medikament isch vo de Grundversicherig deckt. |
| 26 | Für die Behandlig bruuched Si es Rezept. | Für die Behandlig bruuched Si es Rezept. | Für die Behandlig bruuched Si es Rezept. |
| 27 | I bruuche no d Quittig vo de Apotheke. | I bruuche no d Quittig vo de Apotheke. | I bruuche no d Quittig vo de Apotheke. |
| 28 | Bitte rüefed Si üs bi Frage aa. | Bitte rüefed Si üs bi Frage aa. | Bitte rüefed Si üs bi Frage aa. |
| 29 | D Kündigung mues schriftlich ireiche wärde. | D Chündigung mues schriftlich iigreicht wärde. | D Chündigung mues schriftlich iigreicht wärde. |
| 30 | De Vertrag lauft bis Ändi Johr. | De Vertrag lauft bis Ändi Johr. | De Vertrag lauft bis Ändi Johr. |
| 31 | Uf Wiederluege und en schöne Tag. | Uf Wiederluege und en schöne Tag. | Uf Wiederluege und en schöne Tag. |
| 32 | I wünsch Ihne gueti Besserig. | I wünsch Ihne gueti Besserig. | I wünsch Ihne gueti Besserig. |
| 33 | Danke für Ihre Aafrag. Mir melded üs bald. | Danke für Ihre Aafrag. Mir melded üs bald. | Danke für Ihre Aafrag. Mir melded üs bald. |
| 34 | I ha Ihre Fall wiitergleitet. | I ha Ihre Fall wiitergleitet. | I ha Ihre Fall wiitergleitet. |
| 35 | Chönd Si mir säge, was genau passiert isch? | Chönd Si mir säge, was genau passiert isch? | Chönd Si mir säge, was genau passiert isch? |
| 36 | Das chan i im Momänt no nid bestätige. | Das chan i im Momänt no nid bestätige. | Das chan i im Momänt no nid bestätige. |
| 37 | I prüefe das und gib Ihne Bschaid. | I prüefe das und gib Ihne Bschaid. | I prüefe das und gib Ihne Bschaid. |
| 38 | Wänn passt Ihne en Rückruf am beschte? | Wänn passt Ihne en Rückruf am beschte? | Wänn passt Ihne en Rückruf am beschte? |
| 39 | Sobald d Abrechnig fertig isch, schicked mir sie aa Si. | Sobald d Abrechnig fertig isch, schicked mir sie aa Si. | Sobald d Abrechnig fertig isch, schicked mir sie aa Si. |
| 40 | Falls Si wänd, chan i de Betrag mit Ihne duregaa. | Falls Si wänd, chan i de Betrag mit Ihne duregaa. | Falls Si wänd, chan i de Betrag mit Ihne duregaa. |
| 41 | I cha das leider nid telefonisch empfehle. | I cha das leider nid telefonisch empfehle. | I cha das leider nid telefonisch empfehle. |
| 42 | Hend Si no e anderi Frag? | Hend Si no e anderi Frag? | Hend Si no e anderi Frag? |
| 43 | I danke Ihne für s Warte. | I danke Ihne fürs Warte. | I danke Ihne fürs Warte. |
| 44 | D Prämie wird monatlich belastet. | D Prämie wird monatlich belastet. | D Prämie wird monatlich belastet. |
| 45 | I säge Ihne, was mir scho wüsse. | I säge Ihne, was mir scho wüsse. | I säge Ihne, was mir scho wüsse. |
| 46 | Si chönd d Rechnung au i de App aluege. | Si chönd d Rächnig au i de App aluege. | Si chönd d Rächnig au i de App aluege. |
| 47 | Wenn öppis unklar isch, fröged Si bitte no einisch. | Wenn öppis unklar isch, fröged Si bitte no einisch. | Wenn öppis unklar isch, fröged Si bitte no einisch. |
| 48 | Mir sind gärn für Si da. | Mir sind gärn für Si da. | Mir sind gärn für Si da. |
| 49 | De Brief sött i de nächste Täg acho. | De Brief sött i de nächste Täg acho. | De Brief sött i de nächste Täg acho. |
| 50 | D Prämie für nächsts Johr isch no nid bekannt. | D Prämie für nächsts Johr isch no nid bekannt. | D Prämie für nächsts Johr isch no nid bekannt. |
| 51 | Ihre Franchise beträgt 300 Franken pro Jahr. | D Franchise isch 300 Franke pro Johr. | D Franchise isch drühundert Franke pro Johr. |
| 52 | Sie haben 10 % Selbstbehalt. | Si hend 10 % Selbstbehalt. | Si hend zäh Prozänt Selbstbehalt. |
| 53 | Ihre Rechnung beträgt 1'500 Franken. | Ehri Rächnig isch 1'500 Franke. | Ehri Rächnig isch tuusigfüfhundert Franke. |
| 54 | Bitte überweisen Sie CHF 300 bis am 30. November. | Bitte überwiised Si CHF 300 bis am 30. Novämber. | Bitte überwiised Si drühundert Franke bis am drissigschte Novämber. |
| 55 | Die Rechnung über Fr. 15.50 ist noch offen. | D Rächnig vo Fr. 15.50 isch no offe. | D Rächnig vo Fr. füfzäh Franke füfzg Rappe isch no offe. |
| 56 | Wir haben die Unterlagen am 12. März erhalten. | Mir hend d Unterlage am 12. März becho. | Mir hend d Unterlage am zwölfti März becho. |
| 57 | Ihr Termin ist am 8. Juni um 14 Uhr. | Ihr Termin isch am 8. Juni um 14 Uhr. | Ihr Termin isch am 8. Juni um vierzäh Uhr. |
| 58 | Ich rufe Sie am 7. Mai um halb neun zurück. | I rüefe Si am 7. Mai am halbi nüüni zrugg aa. | I rüefe Si am sibte Mai am halbi nüüni zrugg aa. |
| 59 | Die Prämie steigt nächstes Jahr um 4 %. | D Prämie stiigt nächsts Johr um 4 %. | D Prämie stiigt nächsts Johr um vier Prozänt. |
| 60 | Wir haben Ihre Zahlung von 2'500 Franken verbucht. | Mir hend Ehri Zahlig vo 2'500 Franke verbuecht. | Mir hend Ehri Zahlig vo zweituusigfüfhundert Franke verbuecht. |
| 61 | Das Medikament kostet 23 Franken 40. | S Medikament choschtet 23 Franke 40. | S Medikament choschtet drüezwänzg Franke vierzg. |
| 62 | Die Frist endet am 30. November 2026. | D Frischt endet am 30. Novämber 2026. | D Frischt endet am drissigschte Novämber zweituusigsechsäzwänzg. |
| 63 | Bitte rufen Sie uns unter 079 123 45 67 an. | Bitte rüefed Si üs under 079 123 45 67 aa. | Bitte rüefed Si üs under 079 1drüezwänzg 45 67 aa. |
| 64 | Sie haben 700 Franken Selbstbehalt bezahlt. | Si hend 700 Franke Selbstbehalt zahlt. | Si hend sibe hundert Franke Selbstbehalt zahlt. |
| 65 | Der Spitalaufenthalt dauerte 3 Nächte. | De Spitalufenthalt het 3 Nächt duurt. | De Spitalufenthalt het 3 Nächt duurt. |
| 66 | Für 2 Kinder erhalten Sie einen Familienrabatt. | Für 2 Chind überchömed Si en Familienrabatt. | Für 2 Chind überchömed Si en Familienrabatt. |
| 67 | Die Rückerstattung erfolgt innerhalb von 5 Werktagen. | D Rückerstattig chunnt innerhalb vo 5 Werktäg. | D Rückerstattig chunnt innerhalb vo 5 Werktäg. |
| 68 | Ihre Versichertenkarte ist seit 1. Januar gültig. | Ehri Versichertecharte isch sit em 1. Januar gültig. | Ehri Versichertecharte isch sit em erschte Januar gültig. |
| 69 | Für diese Behandlung zahlen Sie 20 Franken. | Für die Behandlig zahled Si 20 Franke. | Für die Behandlig zahled Si 20 Franke. |
| 70 | Der Betrag von CHF 1'200 wird morgen überwiesen. | De Betrag vo CHF 1'200 wird morn überwiese. | De Betrag vo CHF 1'200 wird morn überwiese. |
| 71 | Wir haben am 9. September um 10 Uhr geöffnet. | Mir hend am 9. Septämber vo 10 Uhr aa offe. | Mir hend am 9. Septämber vo 10 Uhr aa offe. |
| 72 | Sie warten seit 6 Minuten. | Si warted sit 6 Minute. | Si warted sit 6 Minute. |
| 73 | Ihre Prämie beträgt 425 Franken pro Monat. | Ehri Prämie isch 425 Franke pro Monet. | Ehri Prämie isch vierhundertfüfezwänzg Franke pro Monet. |
| 74 | Die Kosten liegen ungefähr bei 80 Franken. | D Choschte liged öppe bi 80 Franke. | D Choschte liged öppe bi achtzg Franke. |
| 75 | Am 1. April beginnt Ihr neuer Vertrag. | Am 1. April fangt Ihr nöie Vertrag aa. | Am erschte April fangt Ihr nöie Vertrag aa. |
| 76 | Wir bearbeiten 15 Rechnungen pro Tag. | Mir bearbeited 15 Rächnige pro Tag. | Mir bearbeited 15 Rächnige pro Tag. |
| 77 | Sie erhalten die Bestätigung in 2 Tagen. | Si überchömed d Bestätigung i 2 Täg. | Si überchömed d Bestätigung i 2 Täg. |
| 78 | Die Behandlung kostet 1'050 Franken. | D Behandlig choschtet 1'050 Franke. | D Behandlig choschtet tuusigfüfzg Franke. |
| 79 | Der Beitrag beträgt 8 Franken 50 pro Monat. | De Biitrag isch 8 Franke 50 pro Monet. | De Biitrag isch 8 Franke 50 pro Monet. |
| 80 | Ihre Telefonnummer endet auf 42 18. | Ehri Telefonnummer hört uf 42 18. | Ehri Telefonnummer hört uf vier zwei eis acht. |
| 81 | Wir sprechen am 21. August wieder miteinander. | Mir reded am 21. Auguscht wider mitenand. | Mir reded am einäzwänzgschte Auguscht wider mitenand. |
| 82 | Die Versicherung übernimmt 90 % der Kosten. | D Versicherig übernimmt 90 % vo de Choschte. | D Versicherig übernimmt nünzg Prozänt vo de Choschte. |
| 83 | Sie haben am 2. Februar Geburtstag. | Si hend am 2. Februar Geburtstag. | Si hend am zweite Februar Geburtstag. |
| 84 | Der Selbstbehalt ist auf 700 Franken begrenzt. | De Selbstbehalt isch uf 700 Franke beschränkt. | De Selbstbehalt isch uf sibe hundert Franke beschränkt. |
| 85 | Bitte schicken Sie 3 Belege mit. | Bitte schicked Si 3 Beleg mit. | Bitte schicked Si 3 Beleg mit. |
| 86 | Der Rückruf erfolgt zwischen 11 und 12 Uhr. | De Rückruef chunnt zwösche 11 und 12 Uhr. | De Rückruef chunnt zwösche elf und zwölfi Uhr. |
| 87 | Sie erhalten die Police im Jahr 2026. | Si überchömed d Police im Johr 2026. | Si überchömed d Police im Johr zweituusigsechsäzwänzg. |
| 88 | Das Formular hat 4 Seiten. | S Formular het 4 Site. | S Formular het 4 Site. |
| 89 | Wir sehen uns am Mittwoch, 18. Juni. | Mir gsehnd üs am Mittwuch, 18. Juni. | Mir gsehnd üs am Mittwuch, achtzähte Juni. |
| 90 | Die Zahlung von 1'000 Franken ist eingegangen. | D Zahlig vo 1'000 Franke isch iigange. | D Zahlig vo tuusig Franke isch iigange. |
| 91 | Ihre Behandlung dauert voraussichtlich 2 Wochen. | Ehri Behandlig duurt öppe 2 Wuche. | Ehri Behandlig duurt öppe 2 Wuche. |
| 92 | Sie können die Rechnung bis am 15. März einreichen. | Si chönd d Rächnig bis am 15. März ireiche. | Si chönd d Rächnig bis am füfzähte März ireiche. |
| 93 | Die Sitzung beginnt um 8 Uhr 15. | D Sitzung fangt am 8 Uhr 15 aa. | D Sitzung fangt am acht Uhr füfzäh aa. |
| 94 | Wir senden Ihnen 2 Kopien per Post. | Mir schicked Ihne 2 Kopie per Poscht. | Mir schicked Ihne 2 Kopie per Poscht. |
| 95 | Der Betrag wurde am 5. Oktober belastet. | De Betrag isch am 5. Oktober belastet worde. | De Betrag isch am fünfte Oktober belastet worde. |
| 96 | Ihr Kind ist 4 Jahre alt. | Ihr Chind isch 4 Johr alt. | Ihr Chind isch 4 Johr alt. |
| 97 | Die Franchise können Sie zwischen 300 und 2'500 Franken wählen. | D Franchise chönd Si zwösche 300 und 2'500 Franke wähle. | D Franchise chönd Si zwösche drühundert und zweituusigfüfhundert Franke wähle. |
| 98 | Der Termin ist am 30. November um halb zehn. | De Termin isch am 30. Novämber am halbi zähni. | De Termin isch am drissigschte Novämber am halbi zähni. |
| 99 | Ihre monatliche Prämie sinkt um 12 Franken. | Ehri monatlichi Prämie sinkt um 12 Franke. | Ehri monatlichi Prämie sinkt um 12 Franke. |
| 100 | Bitte nennen Sie die Nummer Ziffer für Ziffer: 076 555 20 10. | Bitte säged Si d Nummer Ziffer für Ziffer: 076 555 20 10. | Bitte säged Si d Nummer Ziffer für Ziffer: null sibe sechs fünf fünf fünf zwei null eis null. |
| 101 | Wir schicken die neue Karte in 7 Tagen. | Mir schicked d nöii Charte i 7 Täg. | Mir schicked d nöii Charte i 7 Täg. |
| 102 | Sie haben 3 Monate Zeit für die Kündigung. | Si hend 3 Monet Ziit für d Chündigung. | Si hend 3 Monet Ziit für d Chündigung. |
| 103 | Die Rechnung umfasst 2 Positionen. | D Rächnig het 2 Poschtä. | D Rächnig het 2 Poschtä. |
| 104 | Wir haben 18 Franken 75 zurückerstattet. | Mir hend 18 Franke 75 zruggzahlt. | Mir hend 18 Franke 75 zruggzahlt. |
| 105 | Ihr Selbstbehalt beträgt noch 110 Franken. | Ihr Selbstbehalt isch no 110 Franke. | Ihr Selbstbehalt isch no hundertzäh Franke. |
| 106 | Am 6. Dezember 2026 läuft die Police aus. | Am 6. Dezämber 2026 lauft d Police uus. | Am 6. Dezämber zweituusigsechsäzwänzg lauft d Police uus. |
| 107 | Der Anruf dauerte 9 Minuten. | De Aaruef het 9 Minute duurt. | De Aaruef het 9 Minute duurt. |
| 108 | Sie erhalten eine Rückerstattung von CHF 250. | Si überchömed e Rückerstattig vo CHF 250. | Si überchömed e Rückerstattig vo zweihundertfüfzg Franke. |
| 109 | Der nächste Termin ist am 3. Juli um 16 Uhr. | De nächscht Termin isch am 3. Juli um 16 Uhr. | De nächscht Termin isch am drüüti Juli um sächzäh Uhr. |
| 110 | Die Medikamente reichen noch für 14 Tage. | D Medikament länged no für 14 Täg. | D Medikament länged no für 14 Täg. |
| 111 | Ihre Prämie wurde 2025 bereits angepasst. | Ehri Prämie isch 2025 scho aapasst worde. | Ehri Prämie isch zweituusigfüfezwänzg scho aapasst worde. |
| 112 | Wir sind am 24. Dezember nur bis 12 Uhr erreichbar. | Mir sind am 24. Dezämber nume bis am 12 Uhr erreichbar. | Mir sind am 24. Dezämber nume bis am zwölfi Uhr erreichbar. |

## 9. Confidence notes

- **High confidence:** the official target is the SwissDial AG speaker, its sample spelling of `ond`, `esch`, `mer`, `D'`, `öber`, `no`, `woni`, `gässe`, and its number-digit convention. These are visible in the ETH sample and supported by the paper's description of an Aargau-specific single annotator [1, 2].
- **Medium confidence:** the chosen regular `-e` plural for ordinary verbs, the free subject `i`, and technical-loanword retention. They make the profile internally consistent and fit available AG sample forms, but the public sample is too short to show a full paradigm.
- **Low confidence:** negation (`nid` selected, with `nöd`/`ned` not ruled out), exact polite pronoun case forms (`Ihne`, `Ihri`), many medical/insurance compounds, spoken compound numerals, and locality. The starter card marks some of these uncertain; no exact locality is given by ETH, and SRF describes strong within-canton variation [1, 3].
- The local wikipairs comparison (`Aargauerdeutsch`, 605 rows) contains mixed orthography: exact-token counts include `isch` 464 vs `esch` 43; `und` 531 vs `ond` 57; `nöd` 10, `nid` 7, `ned` 7, `niid` 1; `hend` 38 vs `händ` 33; `send` 19 vs `sind` 121. These are counts of tokens in the broad labeled slice, not speaker-specific estimates [8]. They explain why its raw majority is not used to override the SwissDial voice examples.
- `sgtext.parquet` in the supplied local store has 103,462 rows but its `region` field is `unknown` throughout; it cannot provide AG-specific evidence in this checkout [9].
- The lexicon is a drafting aid. Entries without direct source evidence are explicitly marked `(inferred)` in the TSV; the file is not native-speaker validated.

## 10. Sources and corpus queries

1. Dogan-Schönberger, Mäder & Hofmann, **SwissDial: Parallel Multidialectal Corpus of Spoken Swiss German**, arXiv:2103.11401 (methods, speaker-selection caveat, number post-processing): https://arxiv.org/abs/2103.11401
2. ETH Zürich, **SwissDial public samples** (AG example sentences and AG spellings): https://gitlab.inf.ethz.ch/ou-mtc-public/swiss-dial-samples
3. SRF, **Dialekte in der Schweiz – Aargauerdeutsch gibt es nicht** (four regional varieties, east/west contrasts, Freiämter `-id`): https://www.srf.ch/radio-srf-1/mundart/dialekte-in-der-schweiz-aargauerdeutsch-gibt-es-nicht
4. SRF, **Dialekt-Schrift – Wie schreibe ich Mundart?** (no binding orthography; Dieth length principle and variation): https://www.srf.ch/radio-srf-1/mundart/dialekt-schrift-wie-schreibe-ich-mundart
5. Hunziker2020, **Das Wörterbuch** (Hunziker's Aargauer dictionary is specifically in Leerau dialect, illustrating local scope): https://www.hunziker2020.ch/projekt/woerterbuch/
6. Piper SwissDial model README (AG model trained from the ETH regional speaker; 2,748 utterances): https://huggingface.co/d41k4n/piper-swissdial
7. UZH Leipzig repository, **Sprachvariation und Sprachwandel in Aarau** (Aargau-internal variation; used as a caution, not to assign this voice to Aarau): https://home.uni-leipzig.de/siebenh/pdf/siebenhaar_2000_Diss.pdf
8. Local read-only query: `~/apertus-data/raw/wikipairs.parquet`, select `dialect == "Aargauerdeutsch"` (`n=605`), lowercase `gsw_text`, count exact whole tokens with Unicode word boundaries. Counts cited above; no full sentence copied.
9. Local read-only query: `~/apertus-data/raw/sgtext.parquet`, inspect `region.value_counts(dropna=False)` (`n=103462`, all `unknown`); no region-specific evidence available.
10. Existing card reviewed: `profiles/v1_ag.md` and `profiles/v1_README.md`. Every `(?)` was evaluated: `ned` and `Ehne` unsupported for SwissDial AG; use canonical `nid` and `Ihne` with low confidence; `chömed` is kept as a plausible AG/polite form but not sample-confirmed; `Grondversicherig` is replaced by `Grundversicherig` for consistency with the source-style spelling; Freiamt/central-east attribution is removed because no municipality is documented.
