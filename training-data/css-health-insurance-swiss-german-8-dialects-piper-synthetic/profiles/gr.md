# GR reference profile — Chur Rhine-valley German

Status: evidence-based working norm for the synthetic CSS health-insurance dialogues. This is a dialect-specific profile, not an official orthography. The code `GR` means the contemporary Chur / Churer Rheintal target described below.

## 1. Scope and variant choice

- Target the contemporary urban Chur variety as the practical centre of the Churer Rheintal pronunciation used by the GR speaker in ETH SwissDial.
- The intended speech community is Chur and the Churer Rheintal, including nearby towns with the same broad regional pattern. Do not represent every German-speaking Grisons variety.
- Exclude Walserdeutsch from Prättigau, Davos, Schanfigg, Vals, Safien and other Walser settlements; exclude Samnaun's South Bavarian dialect; exclude Romansh and Italian dialects. Grisons has several distinct dialect groups [S3, S8].
- “Bündnerdeutsch” is often used loosely for Churer Rheintal German outside Graubünden, but internally it can cover unlike varieties. Use `Chur / Churer Rheintal` when naming this target [S3, S8].
- For internal Chur variation, prefer the modern, widely intelligible urban form represented in SwissDial and current Churerdeutsch notes. Do not imitate an older speaker's local, family-specific or Romansh-contact form unless a task explicitly asks for it.
- The SwissDial GR speech is one speaker's translation and recording. Its spellings and selected forms are the primary TTS target; Churerdeutsch publications provide independent local grammar and pronunciation evidence [S1–S6].
- Local Chur sources sometimes use a more detailed scholarly phonetic spelling than SwissDial. Where they differ, this profile prefers SwissDial's plain spelling when it remains readable; an exception is `scht/schp` in ordinary Churer words where the local written examples support it.
- Do not make every word sound “extra Bündner.” Aim for everyday customer-service speech: direct, unhurried and clear. Keep the technical insurance term where a Churer speaker would normally use the Swiss German / Swiss Standard German term.

## 2. Orthography rules for this dataset

1. There is no single official Swiss German spelling. Follow the GR spellings in SwissDial and use the choices below consistently [S1, S2].
2. Keep `ß` out. Use `ss` or the dialect spelling supported by the word.
3. Keep nouns and names capitalized, as in SwissDial. Capitalize polite `Si` and the start of a sentence; capitalize `I` only when it is the pronoun at sentence start or when using the source form `i` (normally lower-case mid-sentence).
4. Write long vowels with doubled vowels when the selected form shows them: `Ziitalter`, `tuusig`, `sääga`, `flüüga`. Do not double every vowel mechanically.
5. Prefer the GR diphthong spellings attested in SwissDial: `miar`, `dia`, `Kuacha`, `Muatter`, `Afüahrigszeicha`. Use `ia` / `ua` in these established forms; keep a Swiss Standard loanword's spelling where changing it would make it hard to recognize.
6. Use `ä` where it is part of the attested word (`wohrschinli`, `Afüahrigszeicha`); do not replace every Standard German `e` with `ä`. The full-a ending is often more important than a blanket `ä/e` conversion.
7. Spell the native GR endings as `-a` in forms supported by the sources: infinitives `macha`, `singa`; participles `gessa`, `bacha`, `gschlicha`; and regional weak forms such as `Muatter`. Keep German loanwords and technical names recognizable.
8. Chur speech has a characteristic aspiration of initial /k/ in many words. The profile writes the letter `k` in the SwissDial way (`Kuacha`, not `Chue` and not systematically `Khua`); spelling `k` does not mean the sound should lose its aspiration [S1, S3].
9. Spell an audible Churer /ʃt/ or /ʃp/ as `scht` / `schp` in dialect words when it is clearly pronounced that way. Use `Selbschtbehalt`, consistently, as the chosen written form. Avoid mixing `Selbstbehalt` into the same output. For technical or brand names normally read in Standard German, keep the recognizable standard spelling.
10. Preserve other `sch` spellings in SwissDial words (`Schwizer`, `schlicha`). Do not apply Bernese `u`-vocalization or a neighbouring dialect's consonant rule.
11. Use the short articles `dr` (masculine), `d` (feminine/plural), `s` or `ds` (neuter). Use the article form `ds` in the selected form `ds Kind`; Churer local writing sometimes adds `kh` to mark aspiration, but this profile uses plain `k` for SwissDial consistency [S11].
12. For article clitics, write the chosen short forms without apostrophe: `d Frau`, `d Rechnig`, `s Formular`, `ds Kind`. At sentence start use `D Frau`. Avoid Bern's `D'` and Zürich-style contractions.
13. Indefinite articles in common examples are `a` (masculine/feminine) and `as` (neuter): `a Moment`, `a Aafraag`, `as Formular`. Match gender to the noun; this is not a universal “a” rule [S3, S11].
14. Keep the phonological linking `n` in relative clauses when it is naturally present: `wo-n-i ...`. Use no hyphen if the n is not spoken. SwissDial also has `wo i`; do not force an n into every `wo` phrase [S1, S11].
15. Use `nit` for the selected negator. Churer language notes document `nit`; `nitta` is described as a newer form that is fading. Do not use Zürich `nöd` as the default [S5].
16. Distinguish `no` “still / yet / again” from `noch` “to / after / toward” in the selected spellings: `no aktiv`, `no einisch`; `noch Chur`. Context may make `no` ambiguous, so rewrite if needed.
17. Prefer the GR present plural `-end` in regular verbs: `miar lebend`, `si iifassend`. This is the SwissDial-written form. Churer grammar describes a single plural form for all three persons, often represented as `-an(d)`; keep `-end` here for TTS consistency [S1, S4].
18. Use the present and perfect in ordinary speech. Do not mechanically translate German simple past or future with a dialect past / future tense; use a perfect, present, or time expression [S4].
19. Use punctuation and sentence boundaries normally. Avoid densely subordinated Standard German syntax. Short clauses joined with `und`, `aber`, `will`, `dass` or `wenn` sound more natural in Chur [S4].
20. Standard Swiss loanwords such as `Franchise`, `App`, `E-Mail`, `HMO`, `Police`, `Spital` and `Medikament` may stay unchanged. SwissDial says foreign and code-switching words were transferred as they appeared; Churer writing also documents long-term borrowing [S2, S7].
21. In `gsw`, leave all values as digits (`300`, `10 %`, `1'500`, `15.50`, `30. November`). In `gsw_spoken`, spell out the way the selected Chur speaker should read them. Keep `Franka` after amounts in plural contexts.
22. Write dates as `30. November`, not with a spelled ordinal in `gsw`. Write money as `CHF 300` or `300 Franka` and cents as `15.50`; do not put a currency amount in a spoken-only form inside the `gsw` field.

## 3. Morphology and function words

### Personal pronouns

| Person | Subject | Object / possessive guidance |
|---|---|---|
| 1sg | `i` | `mi` (me); possessive `min` / `mini` |
| 2sg familiar | `du` | `di`; possessive `din` / `dini` |
| 3sg masculine | `är` | `na` (object, only when natural); `sin` |
| 3sg feminine | `si` | `si`; `ihri` / `ihra` |
| 3sg neuter | `s` | `s`; `sis` |
| 1pl | `miar` | `eus` / `-ni` clitic only where natural; possessive `üsa` |
| 2pl familiar | `iar` | `eu`; possessive `üra` |
| 3pl | `si` | `si`; possessive `ihri` |
| polite | `Si` | subject verb follows plural form; object `Ihna` and possessive `Ihri` are usable contemporary forms, but less directly attested here |

`i`, `miar`, `si`, `Si`, and the common attachment of pronouns to verbs are supported by SwissDial and Churer notes [S1, S6, S11]. Use polite `Si` with older or unknown customers. Avoid `Dir` / `Öich` (Bernese) and Zürich `ich` / `mir` as default GR spellings.

### Articles

| Function | Masculine | Feminine | Neuter | Plural |
|---|---|---|---|---|
| Definite | `dr` | `d` | `s` / `ds` | `d` |
| Indefinite | `a` | `a` | `as` | — |
| In a customer phrase | `dr Arzt` | `d Rechnig` | `s Formular` | `d Unterlage` |

### Verb forms

The table gives a practical paradigm for translators. Directly sourced forms are cited; `†` marks a productive but incompletely attested cell. Use `-end` for regular plural forms throughout this dataset. The personal pronoun does not change the plural verb ending. The table is a written working norm, not a claim that every Churer speaker uses every cell identically.

| Standard verb | Infinitive | i | du | är/si/s | miar / iar / si / Si | Perfect / participle |
|---|---|---|---|---|---|---|
| sein | `sii` | `bin` | `bischt`† | `isch` | `sind` | `gsii` [S1, S3] |
| haben | `haa` | `han` | `häsch` | `hät` | `hend` | `ghaa` / `ggha` [S1] |
| werden | `werda`† | `wir`† | `wirsch`† | `wird`† | `werdend`† | `worda`† |
| können | `könna`† | `kann` | `kasch`† | `kann`† | `könnend`† | `könnt`† |
| müssen | `müassa`† | `muass`† | `muasch`† | `muass`† | `müassend`† | `müassa`† (modal perfect) |
| wollen | `wella`† | `will` | `witt`† | `will` | `wend` | `gwellt`† |
| sollen | `sölla`† | `söll` | `söllsch`† | `söll` | `söllend`† | `gsöllt`† |
| dürfen | `dörfa`† | `derf`† | `darfsch`† | `derf`† | `dörfend`† | `dörfa`† (modal perfect) |
| gehen | `gaa`† | `gang`† | `gasch`† | `gaht`† | `gönd`† | `gganga`† |
| kommen | `kuma`† | `kumm`† | `kunnsch`† | `kunnt`† | `kömmend`† | `kumma` [S1, S3] |
| geben | `gea`† | `gib`† | `gisch`† | `git`† | `geend`† | `ggee` [S3, S6] |
| nehmen | `nämma`† | `nimm`† | `nimmsch`† | `nimmt`† | `nämmed`† | `gnoo`† |
| sagen | `sääga` [S3] | `säg`† | `sägsch`† | `sägt`† | `säägend`† | `gsait`† |
| machen | `macha` [S3] | `mach`† | `machsch`† | `macht`† | `machend`† | `gmacht`† |
| zahlen | `zahla`† | `zahl`† | `zahlsch`† | `zahlt`† | `zahlend`† | `zahlt`† |
| schicken | `schicka`† | `schick`† | `schicksch`† | `schickt`† | `schickend`† | `gschickt`† |
| bekommen | `überchoo`† | `überchum`† | `überchunsch`† | `überchunnt`† | `überchömmend`† | `überchoo`† |
| wissen | `wissa`† | `waiss`† | `waissisch`† | `waiss`† | `wissend`† | `gwüsst`† |
| sehen | `gsähha` [S3, S11] | `gsäh`† | `gsiehsch`† | `gsieht`† | `gsähhend`† | `gsähha` [S4] |
| luege / look | `luaga`† | `luag`† | `luagsch`† | `luagt`† | `luagend`† | `gluegt`† |
| tun | `tua`† | `tua`† | `tuasch`† | `tuat`† | `tuand`† | `taa`† |

### Perfect, infinitives and requests

- Build ordinary past-time statements with `haa` or `sii` plus the participle: `I han d Rechnig gseh`; `Si sind geschter choo`. Use the sourced Chur pattern `han gschriba` as the model for the perfect [S4].
- Many infinitives end in `-a` (`macha`, `singa`, `luaga`) and many participles end in `-a` (`gessa`, `bacha`, `gschlicha`). Some common forms are irregular; use the table and lexicon rather than forcing `-a` onto loans [S1, S3, S4].
- Regular plural and polite verb: use `-end` (`miar lebend`, `Si iifassend`). `hend`, `sind`, and other common auxiliary forms remain their attested forms. Chur has one plural form across 1st, 2nd and 3rd person, unlike Walser patterns [S1, S4].
- For a soft customer request, prefer an indirect conditional or question over a bare imperative: `Täätand Si mir bitte ...?`; `Wäred Si so guat und ...?`; `Könnti i ... haa?`. Churer notes explicitly support `Täätand Si`, `Wäred Si` and `Khönnti`; the `Si` address is contemporary [S6].
- For this dataset, a consistent practical polite pattern is `Könntand Si mir ...?`† or `Täätand Si mir ...?`. Do not mechanically use Standard German `würden Sie` word order if a short Churer request works.
- Do not use the old hypothetical Churer `Iar` as the ordinary business honorific. Modern Churer notes say the `Si` form has prevailed [S6].

### Diminutives, negation, questions and connectives

- Diminutive suffix: `-li`, normally neuter (`Nüütali` is directly attested) [S5]. For new technical nouns, avoid inventing a diminutive.
- Negation: `nit`; “nothing” `nüüt`; “no one” `niamert` are locally attested [S5]. “No” as determiner can be `kai` / `khai`; chosen SwissDial-style spelling here is `kai`†. Do not add a second negative unless the source expression really requires it.
- Question words: `wer`†, `was`†, `wo` [S11], `woher`†, `wänn`†, `warum`†, `wia`† / `wie`†, `wievil`†, `öb`†. The exact spelling of unstressed questions is an open point; use short clear words.
- Conjunctions: `wil` “because” [S4], `dass` [S4], `wenn`†, `öb`†, `damit`†, `aber`, `oder`, `also`. Keep subordinate clauses short. Churer grammar specifically cautions that long chains of Standard German connectors sound bookish [S4].
- Prepositions: `vu` “from/of” [S1]; `uf` “on/to”; `mit`; `bi`; `in`; `für`; `noch` “to/after” [S1].

## 4. Numbers, amounts, dates and spoken units

The `gsw` field keeps digits. The forms below are the `gsw_spoken` readout. Forms marked `†` are a usable phonetic working choice inferred from GR patterns; have a native speaker check before using them as a hard exclusion or pronunciation test. The SwissDial sample directly supports `drei`, `zwei`, `zweituusig`, and `dreihundert` in GR [S1].

| Value | Spoken form |
|---|---|
| 0 | `null`† |
| 1 | `ains`† |
| 2 | `zwei` [S1] |
| 3 | `drei` [S1] |
| 4 | `vier`† |
| 5 | `füf`† |
| 6 | `sächs`† |
| 7 | `siba`† |
| 8 | `acht`† |
| 9 | `nüün`† |
| 10 | `zäh`† |
| 11 | `elf`† |
| 12 | `zwelf`† |
| 13 | `drizäh`† |
| 14 | `vierzäh`† |
| 15 | `füfzäh`† |
| 16 | `sächzäh`† |
| 17 | `sibazäh`† |
| 18 | `achzäh`† |
| 19 | `nüünzäh`† |
| 20 | `zwanzg`† |
| 30 / 40 / 50 / 60 / 70 / 80 / 90 | `drissg`† / `vierzg`† / `füfzg`† / `sächzg`† / `sibezg`† / `achzg`† / `nüünzg`† |
| 100 / 200 / 300 / 400 | `hundert`† / `zweihundert`† / `dreihundert` [S1] / `vierhundert`† |
| 1,000 / 1,500 / 2,000 / 2,500 | `tuusig`† / `tuusigfüfhundert`† / `zweituusig` [S1] / `zweituusigfüfhundert`† |

### Money, percentages, dates, times and telephone numbers

- `10 %` → `zäh Prozänt`†.
- `CHF 300` → `drühundert Franka`†; `Fr. 15.50` → `füfzäh Franka füfzg Rappa`†. Keep `Franka` / `Rappa` in this GR profile; both are extrapolated from the regional `-a` pattern.
- `1'500 Franken pro Jahr` → in `gsw`, `1'500 Franka pro Johr`; in `gsw_spoken`, `tuusigfüfhundert Franka pro Johr`†.
- Dates remain numeric in `gsw`: `am 30. November`. Spoken readout: `am drissgischt Novämber`†. Month forms: `Januar`, `Februar`, `März`, `April`, `Mai`, `Juni`, `Juli`, `August`, `September`, `Oktober`, `Novämber`, `Dezember`†.
- Weekdays: `Mäntig`, `Zischtig`, `Mittwuch`, `Dunschtig`, `Friitig`, `Samschtig`, `Sunntig`†.
- Year `2026`: write `2026` in `gsw`; `zweituusigsechsazwanzg`† in `gsw_spoken`. For years after 2000 use the local speaker's normal compound number, not English-style digits.
- `8 Uhr`: `am achti`† / `um achti`†. `8:30 Uhr`: `am halbi nüüni`† (Swiss half-nine convention). In the written field preserve `8 Uhr` / `8:30 Uhr` as requested by the number policy.
- Read phone numbers digit by digit, with a short pause after the area code. Example `081 256 52 52` → `null acht eis, zwei füf sechs, füf zwei, füf zwei`†. Do not read it as a whole cardinal number.
- Write ranges as separate spoken amounts where clarity matters: `1'000–1'500 Franka` → `tuusig bis tuusigfüfhundert Franka`†.

## 5. Health-insurance lexicon

The machine-readable lexicon is in [`gr_lexicon.tsv`](gr_lexicon.tsv). It contains over 200 Standard German → GR entries with a POS, evidence label and note. Insurance vocabulary that lacks Churer-specific attestation is explicitly marked `(inferred)`; familiar official loanwords are retained where that is the most natural customer-service choice. Do not turn legal terms into speculative sound spellings. For term definitions, use BAG / Priminfo terminology; those sources support the Standard German meaning, not the GR translation [S9].

## 6. Shibboleths and common translation errors

| Avoid as the default | Prefer for this GR profile | Reason |
|---|---|---|
| Zürich `nöd` | `nit` | Churer notes directly identify `nit` as the simple negator [S5]. |
| Zürich `ich` / generic `mir` | `i` / `miar` | SwissDial repeatedly gives `i` and `miar` for GR [S1]. |
| generic Swiss `-ed` plural (`lebed`) | `-end` (`lebend`) | SwissDial GR has `lebend` and `iifassend`; keep one spelling [S1]. |
| infinitives `mache`, `singe` | `macha`, `singa` | Churer full-a ending is a live feature [S3]. |
| spelling `Chue` for the Chur aspirated initial sound | `Kuacha` where that is the chosen word | SwissDial GR writes initial `k`; remember that Chur pronunciation is aspirated [S1, S3]. |
| `Selbstbehalt` in one line, `Selbschtbehalt` in another | always `Selbschtbehalt` | This profile chooses one phonetic cluster spelling. |
| Bernese `Dir` / `Öich` as a polite form | `Si` | Modern Churer direct address uses `Si` [S6]. |
| generic `gsi` spelling without considering the long vowel | `gsii` in the chosen Churer style | Churer local writing documents the long vowel; use `gsii` as this profile’s spelling [S3]. |
| Walser `wier`, `schi`, `welt` or `wellend` paradigms | `miar`, `si`, shared plural `-end` | Those forms belong to neighbouring Walser speech, which this brief excludes [S3, S4]. |
| invented `ch` substitution for initial k | plain `k` in SwissDial spelling | Keep the written GR sample convention; aspiration belongs to pronunciation [S1, S3]. |
| `no` for “to / after” | `noch` | Churer/SwissDial examples support `noch` for directional “nach” [S1]. |
| direct imperative as the only polite strategy | conditional / question: `Täätand Si ...?` | Churer politeness is commonly indirect; local source examples support it [S6]. |

Do not treat a single spelling in the `city` hold-out corpus as proof of the whole dialect. It contains both `miar` and `mir`; this profile selects `miar` because SwissDial uses it consistently in the GR samples.

## 7. Customer-service phrases

These are constructed practice lines, not copied corpus sentences. `†` words or inflections remain inferred; use the source-backed GR morphology above.

| Standard German | Chur / Churer Rheintal GR |
|---|---|
| Guten Tag, wie kann ich Ihnen helfen? | Grüezi, wie chan i Ihna hälfa? |
| Guten Morgen. | Guata Morga. |
| Guten Tag. | Guata Tag. |
| Guten Tag zusammen. | Grüezi mitenand. |
| Auf Wiedersehen. | Uf Wiederluaga. |
| Auf Wiederhören. | Uf Wiederhöra. |
| Danke für Ihren Anruf. | Danke für Ihra Aaruaf. |
| Danke für Ihre Geduld. | Danke für Ihri Geduld. |
| Bitte, gern. | Bitte, gäära. |
| Bitte, kein Problem. | Bitte, kai Problem. |
| Einen Moment bitte, ich schaue das kurz im System nach. | A Moment bitte, i lueg das schnell im System noch. |
| Können Sie einen Moment warten? | Könnend Si a Moment warta? |
| Ich bin gleich wieder bei Ihnen. | I bi grad wieder bi Ihna. |
| Können Sie mir Ihre Versicherungsnummer nennen? | Könntand Si mir Ihri Versicherigsnummer nenne? |
| Können Sie mir Ihre Adresse bestätigen? | Könntand Si mir Ihri Adress bestätiga? |
| Habe ich Sie richtig verstanden? | Han i Sie richtig verstanda? |
| Habe ich richtig verstanden, dass Sie die Rechnung schon bezahlt haben? | Han i richtig verstanda, dass Si d Rechnig scho zahlt hend? |
| Können Sie das bitte wiederholen? | Könntand Si das bitte wiederhola? |
| Können Sie bitte etwas langsamer sprechen? | Könntand Si bitte chli langsamer redä? |
| Möchten Sie, dass ich Ihnen das erkläre? | Wend Si, dass i Ihna das erklära? |
| Ich erkläre Ihnen die Abrechnung gern. | I erklär Ihna d Abrächnig gärn. |
| Ich verbinde Sie mit einer Beraterin. | I verbinda Sie mit ere Beraterin. |
| Die Beraterin meldet sich bei Ihnen. | D Beraterin meldet sich bi Ihna. |
| Ich leite Ihre Anfrage weiter. | I leit Ihri Aafraag wiiter. |
| Ich prüfe das gleich. | I prüef das grad. |
| Ich sehe die Zahlung noch nicht. | I gseh d Zahlig no nit. |
| Die Zahlung ist heute eingegangen. | D Zahlig isch hüt iiganga. |
| Die Prämie ändert sich ab Januar. | D Prämie änderet sich ab Januar. |
| Ich darf Ihnen keine persönliche Empfehlung geben. | I darf Ihna kei persönliche Empfehlig geh. |
| Die Wahl der Franchise liegt bei Ihnen. | D Wahl vo dr Franchise liit bi Ihna. |
| Sie können die Unterlagen per E-Mail schicken. | Si könnend d Unterlage per E-Mail schicka. |
| Bitte schicken Sie das unterschriebene Formular zurück. | Schickend Si bitte s unterschribne Formular zrugg. |
| Es fehlt noch die Unterschrift. | D Unterschrift fehlt no. |
| Ich schicke Ihnen eine Bestätigung per E-Mail. | I schick Ihna e Bestätigung per E-Mail. |
| Gibt es sonst noch etwas? | Git s suscht no öppis? |
| Gibt es sonst noch etwas, wobei ich helfen kann? | Git s suscht no öppis, wo-n-i hälfa cha? |
| Es tut mir leid, dass Sie so lange warten mussten. | Es tuat mer leid, dass Si so lang hend müassa warte. |
| Die Apotheke kann das Rezept direkt an uns schicken. | D Apoteka cha s Rezept direkt a eus schicka. |
| Danke, dass Sie uns angerufen haben. | Danke, dass Si bi eus aagrüaft hend. |
| Ich wünsche Ihnen einen schönen Tag. | I wünsch Ihna an schöna Tag. |

## 8. Reference sentence pairs

The pairs below are newly written for the insurance domain. They apply the selected profile; no full source sentence is reused. At least 20 pairs contain numeric values. Numbers stay digits in the GR `gsw` side so the translators can follow the data-field rule.

| # | Standard German | GR (`gsw`) |
|---:|---|---|
| 1 | Guten Tag, ich rufe wegen meiner Grundversicherung an. | Grüezi, i rüef wäge minere Grundversicherig a. |
| 2 | Ihre monatliche Prämie beträgt CHF 305.50. | Ihri monatlichi Prämie isch CHF 305.50. |
| 3 | Die gewählte Franchise beträgt 300 Franken pro Jahr. | D gwählti Franchise isch 300 Franka pro Johr. |
| 4 | Danach zahlen Sie 10 % Selbstbehalt. | Denn zahlend Si 10 % Selbschtbehalt. |
| 5 | Der Selbstbehalt ist auf 700 Franken im Jahr begrenzt. | Dr Selbschtbehalt isch uf 700 Franka im Johr begränzt. |
| 6 | Ihre Rechnung über 125.40 Franken ist heute eingegangen. | Ihri Rechnig über 125.40 Franka isch hüt iiganga. |
| 7 | Ich habe Ihre Zahlung von 1'000 Franken gefunden. | I han Ihri Zahlig vo 1'000 Franka gfunda. |
| 8 | Wir erstatten Ihnen 48.70 Franken zurück. | Miar erstattend Ihna 48.70 Franka zrugg. |
| 9 | Die Zusatzversicherung beginnt am 1. Januar. | D Zusatzversicherig fangt am 1. Januar a. |
| 10 | Ihr Vertrag läuft bis zum 30. November 2026. | Ihra Vertrag lauft bis am 30. November 2026. |
| 11 | Ihre Kündigung muss bis zum 30. November bei uns eintreffen. | Ihri Chündigung muass bis am 30. November bi eus iitreffa. |
| 12 | Bitte überweisen Sie den Betrag innerhalb von 30 Tagen. | Bitte überwiised Si dr Betrag innert 30 Täg. |
| 13 | Die Prämie steigt im nächsten Jahr um 12 Franken. | D Prämie stiigt im nächschta Johr um 12 Franka. |
| 14 | Für Ihr Kind gilt eine Franchise von 0 Franken. | Für Ihra Kind gilt e Franchise vo 0 Franka. |
| 15 | Ihr Kind ist 2 Jahre alt. | Ihra Kind isch 2 Johr alt. |
| 16 | Die neue Monatsprämie beträgt 318 Franken. | D nüi Monatsprämie isch 318 Franka. |
| 17 | Bei einer Franchise von 2'500 Franken ist die Prämie tiefer. | Bi ere Franchise vo 2'500 Franka isch d Prämie tüüfer. |
| 18 | Für die Behandlung bezahlen Sie zuerst 300 Franken selbst. | Für d Behandlig zahlend Si zerscht 300 Franka sälber. |
| 19 | Wir haben Ihre Unterlagen am 14. März erhalten. | Miar hend Ihri Unterlage am 14. März überchoo. |
| 20 | Ihr Termin ist am 8. April um 8 Uhr. | Ihra Termin isch am 8. April um 8 Uhr. |
| 21 | Können Sie uns am 12. Juni nochmals anrufen? | Könntand Si eus am 12. Juni no einisch aaruafa? |
| 22 | Die Beratung findet am 30. November um 8:30 Uhr statt. | D Beratig isch am 30. November am halbi nüüni. |
| 23 | Ich sende Ihnen die Bestätigung bis zum 5. Januar. | I schick Ihna d Bestätigung bis am 5. Januar. |
| 24 | Bitte nennen Sie mir Ihre Telefonnummer. | Nennend Si mir bitte Ihri Telefonnummer. |
| 25 | Die Nummer lautet 081 256 52 52. | D Nummer isch 081 256 52 52. |
| 26 | Wir sind seit 2024 bei derselben Krankenkasse. | Miar sind sit 2024 bi dr gliicha Krankakassa. |
| 27 | Seit dem 1. Juli ist Ihre Adresse geändert. | Sit em 1. Juli isch Ihri Adress gänderet. |
| 28 | Im letzten Monat haben wir zwei Rechnungen erhalten. | Im letschta Monet hend miar zwei Rechniga überchoo. |
| 29 | Die Rechnung enthält 3 Positionen. | D Rechnig het 3 Positione. |
| 30 | Ihre Rückerstattung ist 15.50 Franken. | Ihri Rückerstattig isch 15.50 Franka. |
| 31 | Die Prämie wird am 25. des Monats abgebucht. | D Prämie wird am 25. vom Monet abbuacht. |
| 32 | Sie haben noch 2 offene Rechnungen. | Si hend no 2 offeni Rechniga. |
| 33 | Die Apotheke hat das Rezept gestern geschickt. | D Apoteka het s Rezept geschter gschickt. |
| 34 | Der Arzt hat Ihnen 1 Medikament verschrieben. | Dr Arzt het Ihna 1 Medikament verschriba. |
| 35 | Für den Notfall gilt diese Telefonnummer: 144. | Für dr Notfall gilt die Telefonnummer: 144. |
| 36 | Die Versicherung übernimmt 90 % der anerkannten Kosten. | D Versicherig übernimt 90 % vo de Koschte, wo anerkannt sind. |
| 37 | Ich sehe Ihre Zahlung von 2'500 Franken noch nicht. | I gseh Ihri Zahlig vo 2'500 Franka no nit. |
| 38 | Sie haben 700 Franken Selbstbehalt erreicht. | Si hend 700 Franka Selbschtbehalt erreicht. |
| 39 | Ihre Prämie für 2026 ist im Brief aufgeführt. | Ihri Prämie für 2026 isch im Brief ufgführt. |
| 40 | Wir haben am 3. Oktober einen Brief geschickt. | Miar hend am 3. Oktober a Brief gschickt. |
| 41 | Die App zeigt den aktuellen Stand Ihrer Rechnung. | D App zeigt dr aktuell Stand vo Ihra Rechnig. |
| 42 | Sie können den Termin online ändern. | Si könnend dr Termin online ändera. |
| 43 | Die Physiotherapie ist in der Abrechnung aufgeführt. | D Physiotherapie isch i dr Abrächnig ufgführt. |
| 44 | Ich kann Ihnen die Kostenbeteiligung erklären. | I cha Ihna d Koschtebeteiligig erklära. |
| 45 | Für die Brille brauchen wir eine ärztliche Verordnung. | Für d Brilla bruuched miar e ärztlichi Verordnig. |
| 46 | Die Unfallversicherung ist in Ihrer Police eingeschlossen. | D Unfallversicherig isch i Ihra Police igschlosse. |
| 47 | Ihre Adresse hat sich nach dem Umzug geändert. | Ihri Adress het sich noch em Umzug gänderet. |
| 48 | Bitte schicken Sie das Formular mit Ihrer Unterschrift zurück. | Schickend Si s Formular mit Ihra Unterschrift bitte zrugg. |
| 49 | Ich prüfe, ob die Rechnung bereits bezahlt ist. | I prüef, öb d Rechnig scho zahlt isch. |
| 50 | Sie können die Rechnung in der App ansehen. | Si könnend d Rechnig i dr App aluega. |
| 51 | Ihre Versicherungskarte ist noch gültig. | Ihri Versicherigskarte isch no gültig. |
| 52 | Die Grundversicherung deckt diesen Notfall ab. | D Grundversicherig deckt dä Notfall ab. |
| 53 | Ich verbinde Sie gleich mit einer Beraterin. | I verbinda Sie grad mit ere Beraterin. |
| 54 | Bitte warten Sie, ich frage kurz nach. | Könnend Si bitte chli warta? I frag schnell noch. |
| 55 | Haben Sie noch eine Frage zur Prämie? | Hend Si no e Frag zur Prämie? |
| 56 | Nein, danke, ich habe alles verstanden. | Nai, danke, i han alles verstanda. |
| 57 | Ja, bitte erklären Sie mir den Unterschied. | Jo, bitte erklärend Si mir dr Unterschied. |
| 58 | Wir schicken den Brief morgen ab. | Miar schickend dr Brief moora ab. |
| 59 | Die Zahlung ist noch nicht auf unserem Konto. | D Zahlig isch no nit uf üsem Konto. |
| 60 | Danke, dass Sie sich bei uns gemeldet haben. | Danke, dass Si sich bi eus gmeldet hend. |

## 9. Confidence notes and unresolved points

- **High confidence:** target boundary (Chur / Churer Rheintal, not all Graubünden), Chur's initial aspirated k, full-a endings, the `miar` form, a shared plural verb form, `Si` politeness and `nit` negation [S1, S3–S6, S8].
- **Medium confidence:** spellings `ia` / `ua`, `-end`, the `dr/d/s/ds` article set, and the chosen consistent `Selbschtbehalt`. SwissDial has within-dialect variation, so this is a prompt normalization rather than a universal rule [S1, S2].
- **Low confidence / explicitly inferred:** most health-insurance nouns outside the common Swiss words; many present-tense cells in the verb table; several number names, weekday forms, ordinal forms, decimal and telephone readouts. The public source set has few direct examples for these exact words and tasks.
- The polite `Si` is well-supported, but a Churer-specific object form equivalent to “Ihnen” is less directly illustrated in the sources. This profile uses `Ihna` for practical service speech while also using the Churer-documented `Täätand Si miar ...` request pattern [S6].
- The source SwissDial GR examples include both a historical/phonetic choice set and a spoken TTS model output. The reference profile follows the manually transcribed speaker examples when they conflict with the model output [S1, S2].
- The local `wikipairs.parquet` subset labelled `Bündnerdeutsch` has 8 rows, all from Paul Meinherz; these are not contemporary Chur SwissDial samples. Counts for `miar`, `mir`, `nit` and `nid` in those 8 rows are all 0, so they cannot settle current Chur variants.
- `sgtext.parquet` has 103,462 rows and all `region` values are `unknown`. Whole-file counts (`nid` 6,791; `nit` 4,016; `nöd` 3,936; `miar` 136; `mir` 10,363; `Rechnig` 22; `Rächnig` 40; `Franka` 3) are not GR-specific and were not used to choose this variety.
- The held-out `city.parquet` set has 40 rows tagged `gr`. It was queried only for orthographic counts and no sentences were copied: `miar` 3, `mir` 2, `noch` 14, `no` 0, `nit` 0, `nid` 0, `nöd` 0. These rows do not test negation. SwissDial's repeated `miar` form wins for this profile.
- `statworx` and `did_ch` have no GR-region annotation in the inspected local schemas; NTREX files supplied are BE and ZH only. Those were not treated as dialect evidence.
- For an actual 600-line translation run, native review is especially valuable for the inferred number readout, polite object forms, and technical insurance words.

## 10. Sources and query log

[S1] ETH Zürich, *SwissDial sample corpus* (GR examples from the sample page): https://gitlab.inf.ethz.ch/ou-mtc-public/swiss-dial-samples

[S2] Dogan-Schönberger, Mäder & Hofmann, *SwissDial: Parallel Multidialectal Corpus of Spoken Swiss German*, arXiv:2103.11401 / ETH Research Collection: https://doi.org/10.3929/ethz-b-000524290 and https://arxiv.org/abs/2103.11401

[S3] Churerdeutsch.ch, “Churerdeutsch” (scope, Churer features, aspiration, full-a forms, diphthongs): https://churerdeutsch.ch/?page_id=44

[S4] Oscar Eckhardt, “Aifach andersch – Churerdeutsch ist eine vollwertige Sprache,” Churer Wörtetrugga 23 (plural, verbs, infinitives, syntax): https://churerdeutsch.ch/wp-content/uploads/2025/03/Trugga-23.pdf

[S5] Oscar Eckhardt, “Das gööttniamertnüüt aa – Formen der Verneinung im Churer Dialekt,” WÖRTERTRUGGA 34: https://churermagazin.ch/pages/archive/201008/dialekt.pdf

[S6] Oscar Eckhardt, “As git viilaterlai Möglichkhaita zum höfli sii – Churerdeutschen Höflichkeitsformen nachgespürt,” Churer Wörtertrugga 24: https://churerdeutsch.ch/wp-content/uploads/2025/03/Trugga-24.pdf

[S7] Oscar Eckhardt, “Dia khooga Fremdwörter – Aus dem Alltag nicht wegzudenken,” WÖRTERTRUGGA 31: https://churerdeutsch.ch/wp-content/uploads/2025/03/Trugga-31.pdf

[S8] SRF, “Dialektratis Graubünden – So vielfältig ist Bündnerdeutsch!” (distinguishes Churer Rheintal from Walser/Samnaun): https://www.srf.ch/radio-srf-1/mundart/dialektratis-graubuenden-so-vielfaeltig-ist-buendnerdeutsch

[S9] Swiss Federal Office of Public Health, “Krankenversicherung: Prämien und Kostenbeteiligung” (Standard German term definitions only): https://www.bag.admin.ch/de/krankenversicherung-praemien-und-kostenbeteiligung ; BAG Easy Language health insurance terms: https://www.bag.admin.ch/de/die-kranken-versicherung-in-leichter-sprache

[S10] Kanton Graubünden Markenportal, dialect-region boundaries (Chur / Churer Rheintal vs Walserdeutsch and Samnaun): https://markenportal.graubuenden.ch/de/graubuenden/markensprache/systematik

[S11] Oscar Eckhardt, “Khuurer Wörtertrugga 16” (pronouns, clitics, relative `wo-n-i`, articles): https://churerdeutsch.ch/wp-content/uploads/2025/03/Trugga-16.pdf

Local corpus queries (read-only; no sentence copied):

- `wikipairs.parquet`: filter `dialect == "Bündnerdeutsch"`; n=8, source `Paul Meinherz` n=8. Case-insensitive token counts over `gsw_text`: `miar` 0, `mir` 0, `nit` 0, `nid` 0.
- `city.parquet`: filter `dialect_code == "gr"`; n=40. Count tokens in `normalized_text` only: `miar` 3, `mir` 2, `noch` 14, `no` 0, `nit` 0, `nid` 0, `nöd` 0. No held-out sentences used in examples.
- `sgtext.parquet`: all 103,462 rows report `region == unknown`, so counts are not used as regional evidence. Case-insensitive whole-file token counts: `nid` 6,791, `nit` 4,016, `nöd` 3,936, `miar` 136, `mir` 10,363, `Rechnig` 22, `Rächnig` 40, `Franka` 3.
- `statworx.parquet`: 4,743 rows, labels not GR regions; `did_ch/train.parquet`: 2,094 rows, binary labels; neither used for GR frequency. Supplied NTREX files are `gsw-BE` and `gsw-ZH`, not GR.
