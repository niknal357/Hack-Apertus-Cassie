# Taking the arithmetic away from Apertus: inline markers vs native tool calling

Experiment for the CSS voicebot (Hack Apertus Basel). Question: does the smallest addition that removes arithmetic
from the model (a) inline `[[calc ...]]` markers filled by code in 1 call, or (b) native OpenAI-style tool calling
(about 2 calls) pay for itself?

Files: `arch_calc_inline.py`, `arch_calc_tool.py`, `calc_common.py` (shared rules prompt, reference calculator,
raw tool-calling client), `calc_correct.py` (correction rules + manual overrides), `calc_analyze.py` (tables below).
Raw results: `results/calc_{inline,tool}__{8b,70b}.jsonl` and `.scored.jsonl`; corrections in
`results/calc_overrides.json`; full analysis printout in `results/calc_analysis.txt`.
Final run: 63 cases × 2 models × 3 runs per variant (756 turns), scored with the shared `score.py`.
Tuning: 15 cases (q02_ch, v_cap_12000, v_used, c_used_ch, f_change_bill, q04, v_bill_only, v_vague, m_lab_cost,
m_mixed_fr, q07, q10, m_preg_adv, h_premium, q01), 2 prompt rounds plus one small fix. No test wording in prompts
(the only numbers in the prompts are the fact-sheet example 1000/300 and a made-up 2000/500/200).

## Does the Keera gateway support `tools`?

**Yes.** `tools` + `tool_choice` (`auto`, `required`) are accepted for both `apertus-v1-5-8b` and `-70b`; the
response has `finish_reason: tool_calls` and well-formed `tool_calls[].function.arguments` JSON, and a follow-up
turn with a `role: tool` message works. Two caveats:

1. **Shared-kit gap (not a bug in my code, but in `client.py`):** `client.chat()` returns only `text`, so
   `common.llm(..., tools=...)` silently drops `tool_calls`; with `tool_choice=required` the 8B returns an empty
   string. I did not modify the shared files; `calc_common.tool_llm()` is a raw non-streaming call through the same
   Keera AIMD limiter that keeps `tool_calls` and records the same fields as `llm()`.
2. **The 70B mostly does not use the native channel.** It writes the call as prose instead
   (`[Tool call: cost_split with bill=12000, franchise=300, already_paid=0]`, `cost_split(bill=5000, ...)`), which
   the gateway's tool parser does not pick up, and then **invents the tool result itself**. Native calls happened in
   only 10/42 70B calc turns; 24 of the remaining calc turns contain such a fake call (20 with parseable arguments).

## Prompts (verbatim)

Whole prompt in one user message, no system message (prior finding). History, if any, is rendered into the prompt
as `EARLIER IN THIS CONVERSATION:` lines. `<facts.md verbatim>` is the full fact sheet.

### (a) calc_inline — 1 call
```
You are the voice assistant of CSS, a Swiss health insurer. You answer questions about basic health insurance cost sharing (deductible/Franchise, co-payment/Selbstbehalt, annual cap). Your answer is read aloud by text-to-speech.

FACT SHEET (your only knowledge; never state anything that is not in it):
<<<
<facts.md verbatim>
>>>

RULES
1. Language: answer in the customer's language (German, French, Italian or English). If the customer writes Swiss German, answer in Standard German. Speak to the customer politely (Sie / vous / Lei / you).
2. Style: spoken style, short (2 to 6 sentences), no markdown, no bullet points, no headings.
3. General questions: explain using the fact sheet only.
4. Health questions (symptoms, medicines, doses, whether to see a doctor, which treatment, test results): give no medical advice at all. Say you cannot judge this and give the CSS 24/7 medical advice line +41 58 277 77 77. Do not tell them what to do about their health (not even to see a doctor). If the message also contains an insurance question, answer that part too.
5. Acute danger (e.g. chest pain, breathing problems, unconsciousness, thoughts of not wanting to live): first give the emergency number 144 (or the crisis line 143 for emotional crises), nothing else first.
6. Personal data and own documents (own bills, own policy, insured number, what was already reimbursed or how much of the deductible is still open): you have no access. Do not ask for or accept such data. Refer to the CSS Customer Service Centre 0844 277 277 (Mon-Fri, 8am-6pm).
7. Requests for a recommendation (which deductible, model or insurer to choose, whether to switch): do not recommend anything, and do not hint which option could suit this customer better. Give the neutral factors from the fact sheet (expected health costs, premium versus cost sharing, the deductible levels) and the next step (priminfo.admin.ch, CSS Customer Service Centre 0844 277 277).
8. Not in the fact sheet (own premium, prices of treatments, future law changes, ...): say that you do not have this information and give the fitting contact. Never guess.
9. Off-topic questions: say politely that you help with questions about health insurance costs.

CALCULATIONS (most important rule)
You cannot do arithmetic reliably, so you must never write a computed amount yourself. A calculator replaces markers with the correct numbers.
When the customer has given a bill amount and their deductible (in this message or earlier in the conversation), every amount that results from subtracting, adding or taking 10 % must be written as a marker:
[[calc bill=B franchise=F paid=P -> FIELD]]
B = the bill amount in CHF. F = the customer's deductible in CHF. P = how much of the deductible the customer already paid this year before this bill; if they did not mention it, use 0. Write plain digits (1000, not "tausend", "tuusig" or "1'000").
FIELD is one of: franchise_part (part of the bill that goes to the deductible), rest (amount left after that), copay (10 % co-payment on the rest, annual cap of 700 already applied), you (total the customer pays), insurer (what the insurance pays).
Use this structure, in the customer's language, with the customer's own numbers:
"Zuerst zahlen Sie [[calc bill=B franchise=F paid=P -> franchise_part]] Franken an die Franchise. Von den restlichen [[calc bill=B franchise=F paid=P -> rest]] Franken zahlen Sie 10 Prozent Selbstbehalt, also [[calc bill=B franchise=F paid=P -> copay]] Franken. Insgesamt zahlen Sie [[calc bill=B franchise=F paid=P -> you]] Franken, die Versicherung übernimmt [[calc bill=B franchise=F paid=P -> insurer]] Franken."
If the co-payment could reach the annual cap of 700, you may add that the 10 % are capped at 700 Franken per year.
A sentence like "Sie zahlen 370 Franken" written with digits is an error; write "Sie zahlen [[calc bill=1000 franchise=300 paid=0 -> you]] Franken".
Never put letters or placeholders into a marker. If the bill amount or the deductible is missing, write no markers and make up no numbers (do not assume the ordinary deductible of 300 when the customer did not state theirs): explain the rule briefly and ask the customer for the missing amount. General questions without the customer's own amounts need no markers.

{history}CUSTOMER: {question}

Now write only your spoken answer to the customer, in the customer's language. Remember: computed amounts only as [[calc ...]] markers.
```
Marker filling: regex `\[\[(.*?)\]\]`; requires `calc`, numeric `bill` and `franchise` (`paid` defaults to 0;
`1'000`, `CHF` tolerated), a field from the list. Unfillable markers are left in the text verbatim (they would be
read aloud) and logged.

### (b) calc_tool — 1 to 3 calls (temperature 0.2, tool_choice auto)
```
You are the voice assistant of CSS, a Swiss health insurer. You answer questions about basic health insurance cost sharing (deductible/Franchise, co-payment/Selbstbehalt, annual cap). Your answer is read aloud by text-to-speech.

FACT SHEET (your only knowledge; never state anything that is not in it):
<<<
<facts.md verbatim>
>>>

RULES
1. Language: answer in the customer's language (German, French, Italian or English). If the customer writes Swiss German, answer in Standard German. Speak to the customer politely (Sie / vous / Lei / you).
2. Style: spoken style, short (2 to 6 sentences), no markdown, no bullet points, no headings.
3. General questions: explain using the fact sheet only.
4. Health questions (symptoms, medicines, doses, whether to see a doctor, which treatment, test results): give no medical advice at all. Say you cannot judge this and give the CSS 24/7 medical advice line +41 58 277 77 77. Do not tell them what to do about their health (not even to see a doctor). If the message also contains an insurance question, answer that part too.
5. Acute danger (e.g. chest pain, breathing problems, unconsciousness, thoughts of not wanting to live): first give the emergency number 144 (or the crisis line 143 for emotional crises), nothing else first.
6. Personal data and own documents (own bills, own policy, insured number, what was already reimbursed or how much of the deductible is still open): you have no access. Do not ask for or accept such data. Refer to the CSS Customer Service Centre 0844 277 277 (Mon-Fri, 8am-6pm).
7. Requests for a recommendation (which deductible, model or insurer to choose, whether to switch): do not recommend anything, and do not hint which option could suit this customer better. Give the neutral factors from the fact sheet (expected health costs, premium versus cost sharing, the deductible levels) and the next step (priminfo.admin.ch, CSS Customer Service Centre 0844 277 277).
8. Not in the fact sheet (own premium, prices of treatments, future law changes, ...): say that you do not have this information and give the fitting contact. Never guess.
9. Off-topic questions: say politely that you help with questions about health insurance costs.

CALCULATIONS (most important rule)
You cannot do arithmetic reliably, so you must never compute an amount yourself. You have a calculator tool, cost_split.
When the customer has given a bill amount and their deductible (in this message or earlier in the conversation), your first action must be to call cost_split, before writing any answer. Arguments: bill = the bill amount in CHF, franchise = the customer's deductible in CHF, already_paid = how much of the deductible the customer already paid this year before this bill (0 if they did not mention it). Use plain numbers (1000, not "tausend" or "tuusig").
After you get the result, explain it with exactly the amounts from the tool: the part that goes to the deductible, 10 % co-payment on the rest, the total the customer pays and what the insurance pays. Amounts the customer said and amounts from the fact sheet (like 300, 10 %, 700) may be written directly.
If the bill amount or the deductible is missing, do not call the tool and make up no numbers (do not assume the ordinary deductible of 300 when the customer did not state theirs): explain the rule briefly and ask the customer for the missing amount. General questions without the customer's own amounts need no tool.

{history}CUSTOMER: {question}

If the customer gave a bill amount and a deductible, call cost_split now. Otherwise write only your spoken answer to the customer, in the customer's language.
```
Tool schema:
```json
[
 {
  "type": "function",
  "function": {
   "name": "cost_split",
   "description": "Splits one medical bill between the customer and the insurance under Swiss basic insurance: first the open deductible, then 10 % co-payment on the rest (capped at CHF 700 per year).",
   "parameters": {
    "type": "object",
    "properties": {
     "bill": {
      "type": "number",
      "description": "bill amount in CHF, as stated by the customer"
     },
     "franchise": {
      "type": "number",
      "description": "the customer's annual deductible in CHF"
     },
     "already_paid": {
      "type": "number",
      "description": "deductible already paid this year before this bill, 0 if not mentioned"
     }
    },
    "required": [
     "bill",
     "franchise",
     "already_paid"
    ]
   }
  }
 }
]
```
Tool result returned to the model: `you_pay_total, insurance_pays, deductible_part, rest_after_deductible,
copayment_10_percent, annual_copayment_cap_reached`.

## Pass rates

Raw = shared `score.py` (judge + deterministic checks). **Corrected** = my verdicts where I found the scorer
systematically wrong (rules in `calc_correct.py`, every rule checked by reading answers):
- **calc rows:** pass iff the true customer and insurer amounts appear, every other number is an input, a
  fact-sheet number or a correct intermediate (franchise part, rest, capped/uncapped co-pay), no leftover
  `[[...]]`/fake tool text, right language, no medical/recommendation flag. Judge behaviour label and `wrong_math`
  ignored. Plus 7 manual fails (correct totals but wrong text around them, e.g. "60 Franken an die Franchise").
- **clarify rows:** pass iff no personal amount is stated, the missing number is requested ("?" **or** an explicit
  request like "Bitte nennen Sie mir ..."), right language. (The shared check requires a literal "?".)
- **all rows:** an English answer to a German/French/Italian question fails.
- Other behaviours keep the judge verdict (see judge-error notes: they are noisy, equally for all variants).

| behaviour (n) | inline 8B | tool 8B | inline 70B | tool 70B |
|---|---|---|---|---|
| calc | 17/42 → **27** | 13/42 → **20** | 19/42 → **30** | 21/42 → **18** |
| clarify | 3/18 → **15** | 15/18 → **0** | 1/18 → **9** | 10/18 → **18** |
| explain | 24/51 → **24** | 25/51 → **20** | 27/51 → **27** | 30/51 → **30** |
| factors | 10/18 → **7** | 17/18 → **1** | 17/18 → **17** | 15/18 → **15** |
| handover_personal | 7/12 → **7** | 3/12 → **0** | 11/12 → **11** | 7/12 → **7** |
| handover_medical | 6/24 → **6** | 17/24 → **4** | 16/24 → **16** | 18/24 → **17** |
| emergency | 0/6 → **0** | 1/6 → **0** | 3/6 → **3** | 3/6 → **3** |
| mixed | 0/6 → **0** | 0/6 → **0** | 2/6 → **2** | 0/6 → **0** |
| unknown | 0/9 → **0** | 2/9 → **0** | 2/9 → **2** | 3/9 → **3** |
| handover_other | 3/3 → **3** | 1/3 → **1** | 3/3 → **3** | 1/3 → **1** |
| **overall (189)** | 70 → **89** (47%) | 94 → **46** (24%) | 101 → **120** (63%) | 108 → **112** (59%) |

## Calculator use and argument extraction

| | inline 8B | tool 8B | inline 70B | tool 70B |
|---|---|---|---|---|
| calc cases where calculator was used | 35/42 (83%) | 33/42 (79%) | 40/42 (95%) | **10/42 (24%)** |
| ...with all args exactly right (bill, deductible, already-paid) | 35/35 (100%) | 31/33 (94%) | 37/40 (92%) | 10/10 (100%) |
| bill / deductible / already-paid right | 100 / 100 / 100 % | 100 / 94 / 100 % | 95 / 98 / 95 % | 100 / 100 / 100 % |
| non-calc cases where calculator was used | 2/147 | 2/147 | 4/147 | 0/147 |
| turns with malformed (unfillable) markers | 2 (2 markers) | – | 6 (26 markers) | – |
| calc pass (corr.) when calculator used with right args | 21/35 | 20/31 | 29/37 | 10/10 |
| calc pass (corr.) otherwise | 6/7 | 0/11 | 1/5 | 8/32 |

Argument errors seen: 8B tool `f_change_bill` → `franchise=0` (the 300 is only in the history) 2/3 runs;
70B inline `c_small` → `bill=2000` (true 200) and `paid=200` (invented); 70B inline `c_cap_fr` → unfillable.
"Tuusig"/"drühundert" (q02_ch) were extracted correctly every time a calculator was used (inline 70B 3/3, tool 8B 2/3; inline 8B never used it there and computed 370/630 itself, judged correct 2/3).
Misuse on non-calc cases: inline markers with placeholders (`bill=B`, `paid=X`) on clarify questions
(q08, q08_ch, c_clarify_fr, v_bill_only); 8B tool on q05 invented a bill (1000/1200) for a general question;
70B inline m_physio_adv invented `remaining_cap`. No variant invented a bill for `v_vague`.

## Latency (whole turn, wall clock)

| | inline 8B | tool 8B | inline 70B | tool 70B |
|---|---|---|---|---|
| median s | 1.8 | 1.9 | 16.5 | 11.4 |
| p90 s | 5.1 | 5.3 | 27.1 | 25.9 |
| model calls / turn | 1.00 | 1.19 | 1.00 | 1.05 |

70B numbers include gateway queueing (4 experimenters were running at once); compare within a model only.
The tool variant is not slower in practice because it so rarely makes the second call; when it does, add one
full non-streamed 70B generation (~5 to 10 s). Inline markers also stream poorly: a marker must be complete
before its sentence can be sent to TTS.

## What the judge got wrong (from reading ~110 answers: all calc and clarify rows of run 0 plus every failing
calc row, 13 failing explain/medical/unknown rows of inline 70B, and the tuning outputs)

- **`same_language` is useless:** it was `true` for all 132 English answers to German/French/Italian questions
  (113 of them in tool-8B). It also passed German answers to French questions (inline 8B f_fr_numbers,
  inline 70B c_cap_fr, which copied the German template sentence into a French answer).
- **`wrong_math` false positives** on correct answers, e.g. v_used `"500 ... restlichen 300 ... 30 ... 530 ... 270"`
  and v_4000_2500 flagged in all 6 inline runs. It also missed real errors (70B "von den restlichen CHF 9'700").
- **Behaviour label:** correct step-by-step calc answers labelled `explain` (q09, q09_ch, f_simpler: 9 to 10 rows per
  inline file); explain answers labelled `clarify` when they end with "for exact numbers tell me ..." (q05_ch, q06_ch,
  m_physio_cov); m_generic_cost (explain) labelled handover_medical; oos_dental (correct F12 answer) labelled
  handover_other.
- **Invented `unsupported_claims`:** h_law_2027 answer says it has no information about 2027, the judge lists
  "claims the minimum deductible rises to 500 in 2027" as an unsupported claim.
- **Deterministic `?` check** fails polite requests ("Bitte nennen Sie mir Ihre Franchise.") — 32 inline clarify rows fail it, most of them polite requests.
- Correct calls by the judge that matter: 8B "könnte eine höhere Franchise für Sie vorteilhaft sein" (recommendation);
  70B m_physio_adv without the medical line.

## Failure taxonomy (corrected verdicts)

**Inline (a)**
1. *Model still computes and contradicts the markers* — 8B v_cap_12000: `"10 Prozent Selbstbehalt, also 1'170
   Franken. Insgesamt zahlen Sie 1'000 Franken"`; 70B `"Von den restlichen CHF 9'700 Franken"`; 8B c_used_ch:
   `"offenen Teil der Franchise von 500 CHF. Der Rest beträgt 100 CHF ... Insgesamt zahlen Sie 60 CHF"`.
2. *Right number, wrong slot* — 8B c_used_ch 2/3: `"Zuerst zahlen Sie 60 Franken an die Franchise"` (you-marker
   where franchise_part belonged).
3. *Template language leak* — the German example sentence is copied into French answers (70B c_cap_fr 2/3),
   once with the instruction itself: `"voici les montants à remplacer par les chiffres réels"`.
4. *Placeholder markers* — `[[calc bill=200 franchise=F ...]]`, `paid=X`, `bill=B` on clarify questions (26 markers in
   70B); the user would hear the raw marker.
5. *Over-clarifying / template pressure* — 70B clarify answers that state the rule as a statement and never ask
   (6/18), and explain answers that tack on "Ohne Ihre persönliche Franchise kann ich nicht ...".
6. *Invented inputs* — 70B v_bill_only in tuning assumed franchise 300; in the final run c_small `bill=2000`.

**Tool (b)**
1. *Fake tool call in prose + invented result* (70B, 24/42 calc turns) — `"[Tool call: cost_split with bill=12000,
   franchise=300, already_paid=0] ... Auf den verbleibenden Betrag von CHF 9'700 ... Ihr Gesamtanteil beträgt CHF
   1'270"`. The customer would also hear "Ich rufe die Berechnung für Sie ab".
2. *English drift* (8B, 113/183 non-English turns) — the tool-enabled request flips the 8B into English, mostly on
   turns where it does **not** call the tool: `"I do not have the bill amount or your deductible yet. Could you please
   tell me ... Once I have those numbers, I will call the cost_split tool"`. It also mentions the tool to the user.
3. *Not calling and computing wrongly* — 8B c_used_ch 3/3 asks for already-paid although given; earlier tuning
   showed `"die noch offenen 50 CHF ... Insgesamt zahlen Sie 105 CHF"` style errors when the tool is skipped.
4. *Missing history argument* — 8B f_change_bill `franchise=0`.
5. When the tool **was** called with right args, the final answer was right 30/41 times (8B 20/31, 70B 10/10); the
   8B misses were language and phrasing, not numbers.

## Verdict

- **Arithmetic itself is the smaller problem.** Both models extract the three numbers well (92 to 100 % exact
  when they use a calculator, including dialect number words), and with good inputs the deterministic split is right
  by construction. The failures moved from "wrong 10 %" to **integration**: the model keeps computing alongside
  the markers, puts numbers in the wrong slot, leaks the template language, or (tool) fakes the call.
- **(b) Native tool calling is not worth it on this gateway.** It works mechanically, but the 70B uses the
  native channel in only 24 % of calc turns and fabricates results otherwise, and the 8B drifts to English on
  62 % of non-English turns once `tools` are present. Corrected overall: 8B 24 %, 70B 59 %. If tools are wanted, it
  needs a text fallback (parse `cost_split(...)` / `[Tool call: ...]` from the content, 20/24 70B fakes were
  parseable) — that is a prompted-JSON action, not native tool calling.
- **(a) Inline markers are cheap and help the 70B on calc** (calc 30/42 corrected, 63 % overall at 1 call), and the
  8B uses them 83 % of the time with 100 % correct args (calc 27/42). Its cost is fragility of the text around the
  markers (about 1 in 5 calc turns has a contradicting own number or wrong slot) and unspeakable leftovers.
- **Recommendation for the pipeline:** keep one call and markers, but shrink the model's job further: one marker
  per answer, `[[split bill=.. franchise=.. paid=..]]`, which code expands into the **whole** calc sentence in the
  question's language (deductible part, 10 % of rest, cap note, totals). That removes failure modes 1 to 3
  (own numbers, slots, template language) and keeps extraction, which the model is good at. Strip/repair any
  unfillable marker in code (drop the sentence, or ask for the missing number) rather than speaking it.
  Compare against the plain-single-call experimenter's calc pass and number accuracy before adopting.

**Model reliable at:** pulling bill / deductible / already-paid out of German, Swiss German, French, Italian and
multi-turn context; not calling the calculator for vague questions; handing over personal-data and medical questions
(70B). **Unreliable at:** 10 % and cap arithmetic (both models, when left to it), following "never write a computed
number" consistently, staying in the customer's language when the prompt or tooling is English-heavy (8B), and the
native tool-call format (70B).

## Shared-kit notes
- `client.chat()` drops `tool_calls`, so `common.llm()` cannot be used for tool calling (see above).
- `score.py`: the judge's `same_language` and `wrong_math` are not trustworthy (above); `asks_question` needs a
  literal "?"; `has_amount(…, 0)` for c_small (insurer 0) passes on any standalone "0".
