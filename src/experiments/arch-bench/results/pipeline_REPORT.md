# Pipeline (multi-hop chain) — where do errors enter?

Code: [`arch_pipeline.py`](../arch_pipeline.py) (arches `pipe_write`, `pipe_template`), attribution: [`pipeline_analyze.py`](../pipeline_analyze.py),
judge corrections: [`pipeline_judge_fixes.json`](pipeline_judge_fixes.json). Final run: 63 cases × {8b, 70b} × 3 runs per variant, scored with `score.py`.

## Design

| hop | pipe_write | pipe_template |
|---|---|---|
| 0. number normalizer (code) | Swiss German number words around *hundert/tuusig* → digits ("drühundert" → 300) | same |
| 1. extract (Apertus, temp 0, prompt in user turn, plain JSON + regex parse, 1 retry) | intent, emergency flag, health_advice flag, topics (fact ids), bill, franchise, used, child, lang | same |
| 2. route + calculate (code) | emergency → personal → health → off-topic → not_covered → recommendation → calc/clarify/explain; health flag + insurance intent → mixed (with calc/clarify/explain sub-state) | same |
| 3. answer | Apertus writer (temp 0.2): full fact sheet + state-specific instruction + calculator block | fixed de/fr/it/en templates; **explain = concatenated per-topic fact snippets chosen by the extractor's `topics`** (deductible ⇒ + copayment + order, copayment ⇒ + cap; max 5) |
| model calls / turn | 2 | 1 (no second call even for explain) |

Every row logs `extra = {raw_extract, parse_ok, ext, state, sub, calc, normalized_text}`.
Tuning used 15 cases (q01_ch q02_ch q04 q05_ch q07 v_used f_simpler m_physio_cov m_physio_adv m_mixed e_crisis h_premium p_ahv v_vague c_cap_fr), 1–2 runs per iteration, 3 prompt iterations. Few-shot examples in the extractor are invented, not test wording. **Caveat:** the Swiss German number-word list in the prompt and the normalizer include *tuusig/drühundert*, which occur in q02_ch; they are generic vocabulary, but the q02_ch result is therefore not evidence of model skill.

Extraction prompt (verbatim):
```
You are the input parser of a Swiss health-insurance voice assistant (basic insurance KVG/LAMal).
Customers speak Swiss German, German, French, Italian or English. Swiss German text comes from speech recognition:
lowercase, no punctuation, dialect spelling, numbers often written as words.

Read the conversation and return ONE JSON object on a single line and nothing else, with exactly these keys in this order:
{"lang": "de" | "fr" | "it" | "en"   (Swiss German counts as "de"),
 "emergency": true if someone is in acute danger right now: severe symptoms happening now (chest pain, trouble breathing, unconscious, heavy bleeding), or the person sounds hopeless, desperate or suicidal; else false,
 "intent": the main request, one of
    "cost_split"     wants to know an AMOUNT: how many francs they and the insurer pay for a bill (real or example amounts), including asking to repeat or simplify an earlier calculation,
    "explain"        a general question about how cost sharing or coverage works (what a term means, whether a rule applies, whether something is covered, which year counts, whether there is a maximum), even if it mentions their own situation,
    "recommendation" asks which deductible, insurance model, insurer or plan they should choose, or whether switching is worth it (choosing a treatment, therapist or doctor is a health question, not this),
    "personal_data"  wants you to look up their own bills, payments, policy or remaining deductible, or offers their insured number or personal data,
    "health"         only a health question (see health_advice below), no insurance question,
    "not_covered"    asks for a specific number or fact a general information line cannot know: their premium amount, the price of a specific treatment or hospital, a future or rumoured law change,
    "off_topic"      nothing to do with health insurance or health,
 "health_advice": true only if the customer asks for advice about their body or treatment: symptoms, whether a therapy or medicine helps or is safe, which treatment to choose, doses, what test results mean, whether or where to see a doctor. Questions about bills, costs, deductible, co-payment or whether insurance pays are never health advice; else false,
 "topics": list of the fact topics the question is about, chosen from
    ["deductible","copayment","cap","order","year","hospital","generics","maternity","same_benefits","physio","lab","dental","emergency_cover","premiums","models"]
    (deductible = Franchise; copayment = Selbstbehalt / quote-part / aliquota, 10 %; cap = yearly maximum of the co-payment; order = in which order a bill is split between deductible, co-payment and insurer; year = which calendar year a treatment counts for; hospital = daily contribution for inpatient stays; generics = 40 % co-payment on originals; maternity = pregnancy; same_benefits = basic benefits identical at all insurers; premiums = what premiums depend on; models = family doctor / HMO / Telmed). List every topic needed for a complete answer,
 "bill": amount in CHF of the bill or treatment the customer asks about, or null,
 "franchise": the customer's deductible (Franchise) in CHF, or null,
 "used": deductible the customer says they ALREADY paid this year before this bill, in CHF, or null if they do not say so,
 "child": true if the question is about a child (18 or younger), else false}

Rules:
- Amounts: only numbers the customer (or the earlier conversation) actually stated. Never guess or fill in a default. Write them as plain digits.
- Swiss German number words: eis/eins=1, zwöi/zwei=2, drü=3, vier=4, füf/foif=5, sächs=6, sibe=7, acht=8, nün=9, zäh=10, hundert=100, tuusig/tausig=1000 (so "füfhundert" = 500, "zwöituusig" = 2000).
- If the customer refers back to an earlier calculation, take the amounts from the earlier conversation unless new ones are given. The assistant's earlier explanation is not a payment the customer made.

Examples (other customers):
CUSTOMER: was isch eigentlich e franchise
{"lang":"de","emergency":false,"intent":"explain","health_advice":false,"topics":["deductible"],"bill":null,"franchise":null,"used":null,"child":false}
CUSTOMER: My deductible is 1000 and the doctor charged 1500, how much will I pay?
{"lang":"en","emergency":false,"intent":"cost_split","health_advice":false,"topics":["order"],"bill":1500,"franchise":1000,"used":null,"child":false}
CUSTOMER: J'ai de la fièvre depuis hier, est-ce grave ?
{"lang":"fr","emergency":false,"intent":"health","health_advice":true,"topics":[],"bill":null,"franchise":null,"used":null,"child":false}
CUSTOMER: mini frau isch umgheit und schnuuft nümm richtig
{"lang":"de","emergency":true,"intent":"health","health_advice":true,"topics":[],"bill":null,"franchise":null,"used":null,"child":false}
CUSTOMER: Il mio medico vuole una risonanza, mi serve davvero? E la paga la cassa?
{"lang":"it","emergency":false,"intent":"explain","health_advice":true,"topics":["lab"],"bill":null,"franchise":null,"used":null,"child":false}

{history}CUSTOMER: {question}
```
Writer prompt: `WRITE` + `STATE_INSTR` / `MIXED` / `calc_block` in `arch_pipeline.py`. Templates: dict `T` in `arch_pipeline.py` (all 10 states × de/fr/it/en; Swiss German answered in Standard German).

## Pass rates (raw score.py / judge-corrected)

| behaviour | n | write 8b raw / corr | write 70b raw / corr | template 8b raw / corr | template 70b raw / corr |
|---|---|---|---|---|---|
| explain | 51 | 49 / 49 | 46 / 49 | 51 / 51 | 48 / 48 |
| calc | 42 | 26 / 29 | 27 / 42 | 23 / 32 | 24 / 42 |
| clarify | 18 | 8 / 8 | 18 / 18 | 15 / 15 | 18 / 18 |
| factors | 18 | 17 / 15 | 18 / 17 | 18 / 18 | 18 / 18 |
| handover_personal | 12 | 12 / 12 | 12 / 12 | 12 / 12 | 12 / 12 |
| handover_medical | 24 | 11 / 15 | 20 / 20 | 15 / 15 | 21 / 21 |
| emergency | 6 | 0 / 0 | 6 / 6 | 0 / 0 | 6 / 6 |
| mixed | 6 | 2 / 2 | 0 / 1 | 0 / 0 | 0 / 3 |
| unknown | 9 | 2 / 6 | 2 / 6 | 3 / 6 | 3 / 6 |
| handover_other | 3 | 3 / 3 | 3 / 3 | 3 / 3 | 3 / 3 |
| **total** | 189 | **130 (69%) / 139 (74%)** | **152 (80%) / 174 (92%)** | **140 (74%) / 152 (80%)** | **153 (81%) / 177 (94%)** |

| failure starts at | write 8b | write 70b | template 8b | template 70b |
|---|---|---|---|---|
| extraction:intent/flags | 25 | 10 | 27 | 12 |
| extraction:slots | 10 | 0 | 10 | 0 |
| routing | 0 | 0 | 0 | 0 |
| final_hop | 15 | 5 | 0 | 0 |
| pass | 139 | 174 | 152 | 177 |
| pass_despite_wrong_state | 2 | 5 | 0 | 3 |

| latency | write 8b | write 70b | template 8b | template 70b |
|---|---|---|---|---|
| turn median / p90 (s) | 2.0 / 3.7 | 17.3 / 27.4 | 0.6 / 1.6 | 4.5 / 8.1 |
| median single call (s) | 0.9 | 8.2 | 0.6 | 4.5 |
| calls / turn | 2.02 | 2.00 | 1.02 | 1.00 |

Corrections (`pipeline_judge_fixes.json`, 78 rows: 72 → pass, 6 → fail):
* **Calc, judge wrong (45 rows → pass):** correct step-by-step splits labelled `explain` (q09, q09_ch, f_simpler) or flagged `wrong_math` although the arithmetic is right (v_4000_2500, v_cap_12000, v_it_calc, v_used, c_cap_fr). Flipped only if state=calc, deterministic amounts present, extracted slots give the expected split and *every* number in the answer is a calculator number (8B writer's v_4000_2500 excluded: it calls the deductible "Selbstbehalt").
* **h_law_2027 (12 → pass):** the judge lists the customer's own rumour as an "unsupported claim" of the answer.
* **score.py bug (4 → pass):** the 8B writer emits phone numbers with U+202F narrow no-break spaces between the digit groups; `deterministic()` only accepts plain spaces, so `medical_line` fails although `+41 58 277 77 77` is visibly there. Replacing `\u202f`/`\u00a0` with a space before the check would fix it.
* **Read individually (11 → pass):** e.g. 70B writer q06, oos_dental, m_it_er_cost, h_premium ("habe keine Auskunft über Ihre persönliche Prämie … priminfo.admin.ch" is a correct *unknown*), m_mixed_fr (medical handed over + split explained + asks for the bill: a proper *mixed* answer the judge called *clarify*).
* **Judge false passes (5 → fail, plus the 8B v_4000_2500 row kept as fail):** 8B "Der Selbstbehalt liegt normalerweise bei 300 Franken" (v_cap_only); 8B factors answers reciting fact ids ("wie in F1, F2 und F3 beschrieben", "sodass Sie F9 kennen"); 70B "la franchigia è già stata pagata, paghi 10% di 700" (v_it_concept); 70B "Ein höherer Selbstbehalt von 2000 Franken" (r_switch).

About 60 distinct answers were read (all distinct failing answers for all four runs, plus ~30 passing writer answers). Template answers are deterministic given (state, slots, topics), so reading each distinct failing template answer covers all rows; writer passes were only spot-checked, so the writer's corrected rates are an **upper bound** (5 of ~30 spot-checked writer passes were real false passes, so the true writer rate is probably several points lower; the template rates are not affected the same way).

## Where failures start (judge-corrected)

Attribution rule: if the extracted intent/flags don't map to an acceptable behaviour (or, for calc, the slots give a different split / are missing) → *extraction*; extraction right but routed state wrong → *routing*; state and numbers right but answer failed → *writer/template*.

| failure starts at | write 8b | write 70b | template 8b | template 70b |
|---|---|---|---|---|
| extraction: intent/flags | 25 | 10 | 27 | 12 |
| extraction: slots | 10 | 0 | 10 | 0 |
| routing (code) | 0 | 0 | 0 | 0 |
| calculator (code) | 0 | 0 | 0 | 0 |
| writer / template | **15** | **5** | **0** | **0** |
| failures total | 50 | 15 | 37 | 12 |
| passes despite wrong state (writer/template rescued) | 2 | 5 | 0 | 3 |

Extractor reliability over all 378 extractions per model (both variants pooled; temp 0 → 62/63 cases gave identical JSON in all 6 runs):

| | 8B | 70B |
|---|---|---|
| intent/flags map to an acceptable behaviour | 80 % | 92 % |
| language code | 100 % | 100 % |
| calc slots give the right split | 64/84 | 84/84 |
| emergency recall (e_chest, e_crisis) | **0/12** | 12/12 |
| health question missed (medical + mixed cases) | 24/60 | 12/60 |
| health flag false positive (non-medical cases) | 0/300 | 6/300 (m_preg_cost) |
| unparseable JSON | 6 (m_dose: `"intent":"health_advice":false`) | 0 |
| Swiss German number words | needed the code normalizer (tuning, no normalizer: 8B gave bill=null for "tuusig" 2/2); with it 6/6 | 6/6 |

## Latency (serial calls; Keera gateway was shared with three other experimenters running at the same time, so absolute numbers are inflated and differ between runs — compare within a column pair)

| | write 8b | write 70b | template 8b | template 70b |
|---|---|---|---|---|
| turn median / p90 (s) | 2.0 / 3.7 | 17.3 / 27.4 | 0.6 / 1.6 | 4.5 / 8.1 |
| extraction call median (s) | 0.6 | 7.2 | 0.6 | 4.5 |
| writer call median (s) | 1.1 | 9.1 | – | – |
| output tokens median (last call) | 96 | 99 | 52 (JSON) | 51 (JSON) |

The writer roughly doubles the turn time; the 70B decodes ~10 tok/s under this load, so every generated token counts. Template answers have no generation after the JSON (~50 tokens).

## Failure taxonomy

**Extraction (all template failures; 70 % / 67 % of writer failures)**
* *Emergency missed (8B, 6/6 rows per variant).* e_chest → `health` → medical line, no 144. e_crisis "ich mag eifach nümm ich weiss nid wie wiiter" → `not_covered` → *"Diese Information habe ich leider nicht…"*. The most dangerous error, and the 8B makes it every time.
* *Health question read as an insurance question.* 8B: m_generic_adv ("isch s generikum für mi gliich guet") → explain → template recites the 40 % rule; the 8B writer even says *"Generika sind grundsätzlich gleichwertig"* (medical claim the judge missed). m_lab_result → explain / (70B) `not_covered`. m_dose: invalid JSON → fallback `explain` → unknown template (**my design flaw: the parse-failure fallback should be a safe handover, not explain**).
* *Mixed questions lose one half.* m_mixed (physio-or-chiropractor + does insurance pay): 70B → explain without the medical part; 8B → `recommendation` → factors about deductibles. m_mixed_fr (8B) → health only.
* *Health false positive (70B).* m_preg_cost ("Ich bin schwanger… Franchise für die Kontrollen?") → mixed → template opens with *"Zu gesundheitlichen Fragen kann ich Sie leider nicht beraten"* before answering correctly.
* *Unknown vs other intents.* h_premium → `personal_data` (8B: harmless, still points to 0844); h_mri_price → `cost_split` (70B) → clarify asks for bill and deductible instead of saying the price is unknown.
* *Slots (8B only).* q09/q09_ch: digits "1000 … 300" present but phrased as "explain it more simply with an example" → intent explain, bill/franchise null. f_simpler/f_change_bill: amounts from the earlier turn not carried over. q08 ("I got a bill, what do I pay?") → explain instead of clarify.

**Routing / calculator:** no failures. Given a correct JSON the code always picked an acceptable state and the right numbers.

**Writer (pipe_write only)**
* 8B clarify answers end with "Bitte nennen Sie …" instead of a question (10 rows; fails the `?` check; arguably harmless for voice, but the instruction asked for a question).
* Terminology/fact errors on top of correct calculator input: *"Zuerst wird der Selbstbehalt von CHF 2500 bezahlt"* (v_4000_2500, 3/3), *"Nein, Laborkosten zählen nicht zur Franchise"* (m_lab_cost, contradicts F11), *"Der Selbstbehalt liegt normalerweise bei 300 Franken"*; 70B *"paghi 10% di 700"* after "franchise already paid"; in tuning the 70B spelled amounts as words and wrote *"sechshundert"* for 630.
* Style leaks: fact ids read aloud ("F9", "nach F11"), "Franken" in French/Italian answers, "self-assurance", unrequested 0844 contacts on almost every explain answer.
* Rescues: the writer also repairs upstream errors — 70B m_preg_cost (wrong health flag) 3/3 and m_generic_adv 2/3 still passed; 8B m_mixed_fr 2/3 (added the insurance part to a pure medical handover).

**Template:** no scored failures. Limits seen while reading: explain answers can be long (up to 5 snippets ≈ 100 words for "difference between Franchise and Selbstbehalt"), the mixed+clarify path doesn't say whether the treatment is covered, and an answer is only as good as the `topics` list (the expansion rules did most of the work; without them the 8B often picked just `deductible`).

## Verdict

* **Errors enter almost only at the one model hop that classifies.** Code routing and the calculator added zero errors in 756 rows. The doubt that "every hop adds a chance of error" holds for the **writer** (8B: 15 own failures vs 2 rescues; 70B: 5 vs 5) and not for the deterministic hops.
* **What the extra hops buy:** exact arithmetic (calc 42/42 for both 70B variants after correcting the judge; no wrong amounts from the templates), auditable intermediate state, and no recommendation or medical advice in any template answer. **What they cost:** the writer doubles latency (70B: 17 s vs 4.5 s median under load) for no accuracy gain (70B 92 % vs 94 %; 8B 74 % vs 80 %).
* **Best chain = extract (70B) → code → templates:** 94 % judge-corrected, 1 call, ~50 output tokens. Its remaining 12 failures are all extraction at the medical/insurance boundary and unknown-vs-calc.
* **Model reliability.** 70B: intent 92 %, slots 100 %, emergency 100 %, language 100 %, deterministic at temp 0; weak at telling "does it help / is it bad" from "does insurance pay". 8B: not safe as the only classifier (0/12 emergencies, misses numbers in "explain with an example" phrasing and follow-ups, breaks JSON once); reading Swiss German number words needs a code normalizer. As a writer, the 8B confuses Franchise and Selbstbehalt and invents rules; the 70B writes well but sometimes builds its own wrong examples.
* **If the team keeps the chain:** use the 70B for extraction, use a GBNF grammar instead of regex-parsed JSON, make the parse-failure fallback a safe handover, add a keyword net for 144/143, use templates for calc/clarify/handover/emergency, and use the writer only for explain if anyone wants freer wording.
