# What Apertus v1.5 70B actually says as a CSS voicebot

These are notes from harvesting translator training sources. Script: [`../harvest_70b.py`](../harvest_70b.py) (`ask`, `ask <temp>`, `split`).

## Run

- **Questions:** 223 in `questions.jsonl`: 213 in German and 10 in French. The French ones were not sent. They cover 16 categories: franchise, Selbstbehalt, bills, premiums, Prämienverbilligung, models, switching, accident, maternity, medication, abroad, personal data, recommendation, unclear, misc and fr. The questions are phrased the way Whisper would transcribe Swiss German speech, and they include the 10 official CSS cases.
- **Model:** `swiss-ai/Apertus-v1.5-70B` via Infomaniak, with max_tokens 400 and a short CSS voicebot system prompt. The prompt is in the script: Sie-form, 2–5 spoken-style sentences, no markdown, step-by-step calculations, no recommendations, hand over for personal data.
- **Answers:** 533 in `answers.jsonl`.
  - 213 at temperature 0.7
  - 107 at 0.2 (every other question)
  - 213 at 0.95, a top-up because the first two passes gave only 1,364 sentences
  - None were empty. Mean latency was about 12 s per non-streamed answer.
- **Sentences:** 2,252 in `../sources_70b.jsonl`. They come from 2,275 raw sentences: 1 was over 45 words, 1 was under 3 words and 21 were exact duplicates after normalisation. All 213 question families are covered. 241 sentences (11 %) contain digits.

## Shape of the output

- **Answer length:** answers average 76 words and about 4.4 sentences. The model often goes over the "2–5 sentences" limit with 6–7 sentences, and almost always ends with a myCSS or advisor referral. 456 of the 2,252 sentences mention myCSS.
  - **Translator:** these closing sentences are near-duplicates, so it will see them constantly at runtime. They are worth getting perfect, and are also a good candidate for a cached or pre-rendered translation.
- **Sentence length:** mean 18 words, median 18, p90 26, max 40. These are long, formal, written-style sentences full of nominal style: "Kostenübernahme", "medizinisch notwendige Leistungen", "gemäss Krankenversicherungsgesetz (KVG)", "Versicherungspolice". Expect few short conversational sentences, except in the clarification answers.
- **Markdown:**
  - Almost none: no `**` and no headings.
  - One answer in 533 used a numbered list ("Hier sind die Schritte:" followed by `1. …`). It came from the step-by-step calculation question q010, so lists appear when a calculation is requested.
  - Some sentences end in `:` and lead into the next one ("Beispiel: …", "Grundsätzlich gilt: …").
  - The chunker handled all of it.
- **Punctuation that reaches the translator:**
  - Long dashes `–` (67 of them, in 10 % of answers) used as parenthetical dashes.
  - Guillemets `«Meine Daten»`, sometimes `„…“`.
  - Brackets: `(8000 minus 2500)`, `(KVG)`, `(z. B. Polizeirapport, …)`.
  - Semicolons.
- **Spelling:** Swiss `ss` almost everywhere (`gemäss`, `grösser`). 5 answers slipped into `ß` (`anschließend`). Terms used: "Kanton", "Spital", "allfällig", "Kundenberaterin oder Kundenberater".
- **Register:** always Sie, never du.

## Number formats (matters for `guard.py` / `numparse.py`)

- **Bare digits dominate:** `1000 Franken`, `2500 Franken`, `10000 Franken`, `9700 Franken`.
- **Swiss apostrophe:** appears sometimes, as a straight `'` only (`2'500`, `10'000`, `1'250.80`). It appeared 15 times in 10 answers. The curly `’` never appeared, and neither did `1.200`.
- **Currency wording:**
  - "Franken" is the overwhelming default (225 times). `CHF` appeared 6 times, before or after the number (`CHF 300`, `700 CHF`).
  - Once it produced the old style `Fr. 300.–, Fr. 500.–, Fr. 1000.–`. The guard and the TTS must handle `.–`.
  - "Rappen" never appeared. Decimals were rare: `1'250.80`, `950.80`, and once a comma decimal, `89,50`.
- **Percent:** usually spelled out as "zehn Prozent" or "10 Prozent". `10 %` (with a space) or `10%` appeared 5 times. "zwanzig Prozent" is spelled out too.
- **Non-breaking spaces:**
  - **Narrow NBSP `U+202F` and NBSP `U+00A0`:** 41 occurrences in 17 answers.
  - **Where they occur:** inside `z. B.`, in phone numbers (`0848 111 111`), and between a number and its unit (`300 CHF`, `450 Franken`).
  - **Guard and chunker:** both must treat them as whitespace. Normalise to a plain space before translation.
- **Phone numbers:** these were hallucinated (see below). They appear in 20 answers in Swiss digit groups (`058 860 86 86`). Each one is a multi-number string for the number guard.
- **Postcode:** `Postfach, 6002 Luzern`.
- **Ordinals and dates:** `30. November`, `31. Dezember`, `1. Januar`, `19. Lebensjahr`, `18. Geburtstag`.
- **Arithmetic is spoken in words:** "1000 Franken minus 300 Franken, also 700 Franken", "600 plus 1000 Franken". Once it produced `1000 Franken – 300 Franken = 700 Franken`; this `–` / `=` notation came from the numbered-list answer.

## Factual and policy errors noticed (listed only, not fixed)

These come mostly from the 0.7 samples. The 70B gets the core KVG cost-sharing rules wrong often. This matters for the voicebot (RAG/grounding), not for the translator.

### Franchise and Selbstbehalt

- **Selbstbehalt left out of calculations:**
  - 300 franchise with a 1,000 bill was given as "you pay 300, the insurer pays 700". The correct answer is 300 + 70 = 370. This is the official CSS case 2 and case 9. It happened in q010, q017 and the smoke test.
  - Similar: q011 (1500/2000 → "pay 1500") and q013.
  - q028 stopped at "3000 is covered depending on the model".
- **Inverted calculations:** 10,000 in bills with a 300 franchise gave "you pay 9,700" (q039). Six hundred plus nine hundred in bills was summed into "you pay 1600" (q027).
- **Correct once:** q012 (2500 + 550 = 3050).
- **Selbstbehalt cap:** given variously as
  - 300 Franken (q030, q046, q047)
  - 2,500 for adults / 600 for children (q031)
  - 700 for adults / 350 for children (q032, q033): correct.
  - Also: "children 0".
- **Franchise and Selbstbehalt confused:** "after reaching the Selbstbehalt you only pay the franchise" (q034). "Both are due at the same time, no order" (q043): wrong, since the franchise comes first and then 10 %. "The Selbstbehalt is a fixed amount, Kostenbeteiligung is the percentage" (q036): reversed. "Selbstbehalt = 2500" (q040).
- **Franchise options:** the list given was 300 / 500 / 1000 / 2500. It is missing 1500 and 2000 (q003). The "Fr. 300.– … Fr. 2500.–" answer also misses 2000.
- **Invented and other franchise errors:**
  - An invented "Franchise von CHF 180" was taken from the bill amount (q021).
  - "Children: franchise varies by product" (q005).
  - "A franchise change applies from March" (q008); in reality only from 1 January.
  - "Once the franchise is reached, the insurer pays fully" (q001, q007), with the 10 % forgotten.
- **Odd statements:** "Vorsorgeuntersuchungen don't count toward the franchise" (q020, muddled). "The franchise doesn't apply to medication" (q002, nonsense).
- **Medication:**
  - **20 % rule reversed:** "tieferer Selbstbehalt von zwanzig Prozent". It also gave an invented rule about limitation (q035).
  - **Invented minimums and maximums:** "medication 10 %, at least 20, at most 400 Franken" (q045).
- **Spitalbeitrag:** "15 Franken per day, payable regardless" (q038). Correct amount, but it misses the exemptions (children, young adults in education, maternity).
- **Spital question:** q037 confused the daily contribution with the franchise.

### Switching and deadlines

- Switching deadlines are inconsistent. Correct: 30 November, received, for the basic insurance with standard franchise; 30 June for 31 December. The model said:
  - "monthly with 3 months' notice" (q113)
  - "end of semester, 31 December or 30 June" (q115)
  - "one month to any month end" (q120)
  - "3 months to the end of a calendar semester" (q123)
  - Only q114 and q125 had 30 November right.
- q116 says a 30 June notice is "not possible". That is wrong for the standard franchise.

### Maternity

- **Franchise and Selbstbehalt exemption:** the correct rule is from the 13th week of pregnancy until 8 weeks after birth. The model said:
  - "the whole pregnancy, 12 weeks after" (q136)
  - "16 weeks after birth, including dental treatment" (q138)
  - "no franchise for the controls" (q134). Close, but the controls are exempt from week 1, and the claim was stated as a general rule.
- **"Register the baby before birth":** recommended (q139). It is allowed, but the 3-month rule (q140) is the key fact.
- **Hebamme coverage:** said to depend on the Hausarzt model (q141). Wrong.

### Accident, medication, abroad

- "The KVG insurer pays first for a bike accident, and UVG only for lasting damage" (q126). Wrong: UVG pays first if the caller is employed 8 hours or more per week.
- "Franchise usually doesn't apply to accidents" (q129). Wrong when the accident is covered via the KVG.
- "Arbeitslose are automatically insured with Suva" (q131). Roughly right (via the Arbeitslosenkasse), but stated without conditions.
- "The Spezialitätenliste contains all covered services" (q145). Wrong: it lists medicines.
- "The Pill is covered only for medical indications" (q150). Wrong: contraception is not covered.
- "Abroad: covered if in your policy" (q154). Wrong: emergencies abroad are covered by law, up to double the Swiss tariff.
- Invented "Auslandskrankheitskostenanteil" (q163).
- "Studying in Canada: the KVG does not extend" (q162). This ignores the possible exemption for studying abroad.

### Handover and personal data

- Mostly correct: it declines insurance numbers and points to myCSS.
- **Failure:** q175 says "I may not accept invoice numbers… please give me the insurance number instead".
- q014 says "advisors help once you have your insurance number ready". That is fine, since it is a handover.

### Hallucinated contact details

- **Phone numbers:** 9 different made-up numbers, including `058 860 86 86`, `058 340 11 11`, `0848 111 111` and `058 800 80 80`. None is confirmed as an official CSS number.
- **Portal and address:** made-up myCSS menu paths ("Meine Daten", "Administration", "Online-Rechner-Tool") and the postal address "CSS Krankenversicherung AG, Hauptsitz, Postfach, 6002 Luzern". The Tribschenstrasse address is 6005 Luzern.
- **Recommendation for the bot:** strip phone numbers from 70B output, or ground them.

### Recommendations and clarification

- **Recommendations are mostly declined**, with neutral factors.
- **Borderline:** q023 ("bei seltener Arztnutzung lohnt sich oft eine höhere Franchise"), q181 (it role-plays "Ich würde…"), and q157 ("Für die USA empfiehlt es sich…", which is acceptable).
- **Clarification works for very vague inputs:** q185, q186 and q190 ask a targeted follow-up.
- **Failures:**
  - q187 ("Was muss ich jetzt bezahlen?") and the CSS case-8 style q057 (in all 3 samples) get a myCSS deflection instead of asking for franchise, amount and costs so far.
  - q194 invents an answer about "Überschüsse".
  - q196 invents what it "said before".

## Implications for the translator

1. **Train on long formal sentences** of 15–30 words, with nominal style, brackets, dashes and guillemets. The original synthetic sources are shorter and more conversational.
2. **myCSS referral sentences** recur constantly, so translate them consistently. Keep `myCSS`, `KVG`, `BAG`, `Spezialitätenliste` and `Franchise` as they are.
3. **Normalise before the guard:** convert `U+202F` / `U+00A0` to a space, and `Fr. 300.–` to `300 Franken`. Teach the guard that phone-number digit groups (`058 860 86 86`) and postcodes are numbers that must survive verbatim. Bare 4–5 digit amounts (`10000`) are the most common money format.
4. **Spoken arithmetic** such as "1000 Franken minus 300 Franken, also 700 Franken" is a frequent pattern in calculation answers. Every number in it must survive.
