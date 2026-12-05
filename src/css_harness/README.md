# css_harness

The part of Cassie between speech recognition and the dialect translator. Recognised text goes in; checked Standard German sentences (or French, Italian, English) and screen cards come out.

**Apertus v1.5 70B writes the answers. Code does everything around it:** it removes personal numbers, looks up the knowledge, calculates, checks every sentence before it is spoken, and builds every picture.

> Each prompt is a single user message with no system prompt of our own, because Apertus follows its built-in system prompt better. It was measured in [local-model-harness](https://github.com/SamuelHitzinger/local-model-harness) (branch `harness-foundation`, `5fc4588`).

## Use

```python
from css_contract import SessionConfig
from css_harness import create_session

session = create_session(SessionConfig(lang="de"), deps)   # deps: css_contract.Deps
await session.feed(event)                                  # returns at once
async for out in session.events(): ...
```

```sh
# a quick chat against the gateway (keys from LLM_API_KEY or ~/.config/swissai/)
uv run python -m css_harness.lab "Was ist eine Franchise?" "Rechnung 1000, Franchise 300, was zahle ich?"
uv run python -m css_harness.lab --profile lea "Wie viel von meiner Franchise ist noch offen?"

uv run --group dev pytest css_harness -q          # 391 tests, no model, a few seconds
uv run python -m css_harness.evals.labels         # 63 live turns: does Apertus pick the right label and figures?
```

Apertus always runs on the gateway (Keera). Nothing here loads a language model locally.

## One turn

```
caller's words (final transcript)
   │
   ├─ code: remove insured numbers, AHV numbers, IBAN, phone, e-mail; number words → digits   (sanitize.py)
   ├─ code: pick the language; "mhm" while Cassie speaks is no new question                    (guards.py)
   ├─ code: emergency words → the 144 sentence and a 144 card at once, no model                (guards.py)
   │        thoughts of suicide, also said indirectly → the helpline 143 first, then 144
   ├─ code: "I want to talk to a person" → the handover; the screen shows CSS's contacts, no model (guards.py)
   ├─ code: a plain "ja" / "nein" to the question Cassie's last turn ended with, a thank-you   (guards.py)
   │        or a goodbye → the offered step or fixed words, no model
   ├─ code: "which Franchise should I take?" → the prepared reply, word for word, no model     (guards.py)
   ├─ code: "show me all Franchise levels" → the same bill at every level as a table, no model (guards.py)
   ├─ code: look up the knowledge: 7 pinned rule cards + 3 found by search                     (knowledge.py)
   │
   ▼
Apertus 70B, one streamed call                                                                 (prompt.py)
   its first line is a label:
     @ANTWORT          it goes on and writes the answer
     @RECHNEN …        a bill is to be calculated: the stream is cut, code takes over
     @KEINE_QUELLE     an insurance question the sources do not cover: it says so; code adds the CSS contact
     @ANDERES_THEMA    not about health insurance: one friendly sentence, no handover
     @RUECKFRAGE       it cannot tell what the caller wants to know: one short question back
   │                                         ┌─ beside it: css_guard reads the question
   ▼                                         ▼
each sentence, before it is spoken                                                             (checker.py)
   ├─ every number must come from a source, the calculation, the caller or the profile
   ├─ no personal recommendation, no binding promise ("you will get CHF … back")
   ├─ no question to the caller about their health or about who they are
   ├─ a label never reaches the caller; a sentence said in the last turns is not said again
   ├─ CSS's phone numbers are never said: the sentence points to the screen (Card `contact`)
   ├─ a near-copy of a fixed legal sentence is replaced by the exact wording
   └─ css_guard reads it: no medical advice
   │
   ▼
code: one follow-up question in fixed words, when a next step fits                             (session.py `_offer`)
   │
   ▼
Say (one sentence) … Card (pictures, built by code) … Handover … TurnDone
```

### Calculations

Apertus never calculates. On `@RECHNEN rechnung=… franchise=… bezahlt=…` code takes the figures, drops any the caller never said, fills gaps from the conversation or the logged-in profile, and calculates in whole Rappen (`calc.py`). Code shows the cost cards, speaks the result sentence and explains the steps in its own sentences, in the caller's language. (With the option `explain: "apertus"` a second Apertus call writes the explanation instead; a reviewer showed it can swap the caller's and the insurer's share without tripping the number check, so it is off by default.) A missing figure is asked for once (`Clarify`).

- The Franchise did not come: Cassie takes the ordinary one (300) and says so. A Franchise that does not exist ("400") gets the list of levels.
- The amount came, but not as a usable number: Cassie asks once more in other words.
- There is no amount to be had ("das weiss ich nicht"), or the caller has no bill at all ("was kostet ein Tag im Spital?"): Apertus answers the question from the sources, without calculating.

The session keeps **one book per person and treatment year**: what was paid before each bill and after it. An adult's and a child's bills, and this year's and next year's, never mix, and the profile's amounts count for their own year only.

- A new bill in a later turn is counted on top of the real bills before it, and Cassie says so.
- A correction ("nein, 1200") takes the place of the bill it corrects.
- A "what if" ("und wenn die Rechnung 2000 wäre?") is calculated from the same starting point and does not count afterwards: the next real bill, and "how much of my Franchise is left?", ignore it.
- A bill that was calculated before can be looked at again without being counted twice. A figure of the last calculation that the caller quotes ("warum 370 Franken?") is a question about it, not a new bill.
- Several bills named in one turn are added up (the label says `rechnung=120+80+400`), and Cassie says so.
- A calculation the caller never heard, because they were still talking, is taken back; the whole question is read again.
- A child named in any turn stays the person the call is about, until the caller speaks of themselves or names a Franchise only an adult can have.
- Another Franchise than the caller's own is a what-if. It starts from nothing paid.
- "Used up" is read with its negation ("noch nicht erreicht") and with a part ("500 von 2500 aufgebraucht").
- A follow-up question without new figures ("warum so viel?") is answered by Apertus from the finished calculation. Nothing is calculated again.
- The caller can say how much Selbstbehalt they already paid this year (`selbstbehalt=`), so the cap of 700 (350 for a child) is applied to what is left.
- Hospital "days" count without the discharge day, and Cassie says that. "Nights" count as said. Days named a turn before the bill belong to it.
- Medicines with 40 %, dentist, glasses and supplementary insurance do not go through the formula: Apertus explains the rule without an amount.
- For a logged-in caller the profile's amounts are used when the Franchise matches, and questions about "my" open amounts show the state after the bill.

### Follow-up questions

Cassie ends a turn with one question when a next step fits, so that the call goes on from the caller's reply. **Code picks and words it; Apertus never writes one.** Tried first on the live 70B: told to ask "when it is natural", Apertus asked in 0 of 7 answers; made to end every answer with a question, it asked in about half and once offered a step no source covers. So each question is a fixed sentence (`texts.FOLLOW_UP`) with an action behind it, and a "ja" or "nein" to it is read without a model call. Two of the actions are explanations, which Apertus then writes from the cards.

| After | Cassie asks | A "ja" |
|---|---|---|
| the Franchise was explained | Möchten Sie wissen, wie es nach der Franchise mit dem Selbstbehalt weitergeht? | Apertus explains it from the cards |
| Selbstbehalt, the order, the hospital contribution, bills | Soll ich für eine Rechnung von Ihnen ausrechnen, was Sie selbst zahlen? | Cassie asks for the bill, and for the Franchise unless it is known |
| changing the Franchise | Möchten Sie wissen, bis wann Sie Ihre Franchise ändern können? | Apertus answers it from the deadline card |
| the deadline | Soll ich Ihnen die Franchise-Stufen an einer Beispielrechnung zeigen? | the `compare` card |
| a bill was calculated from zero (nothing paid before, no hospital stay) | Soll ich dieselbe Rechnung für alle Franchise-Stufen zeigen? | the `compare` card |
| a logged-in caller's own amounts | Haben Sie eine Rechnung, die ich damit ausrechnen soll? | Cassie asks for the bill |
| anything else | Haben Sie dazu noch eine Frage? / Kann ich Ihnen sonst noch etwas erklären? | "Gern. Was möchten Sie wissen?" |

- **Which one:** the rule card behind the answer decides (`_NEXT` in `session.py`). That card is often a best guess, so it counts only when Apertus named it first or the caller's own words name its topic. Each question is asked once per call, and only while it is news (no Selbstbehalt offer once it was explained, no calculation offer once a bill was calculated).
- **When not:** after an emergency, a health question, a handover, a refusal, "no source", another topic, or a card that sends the caller elsewhere; when the turn already ends with a question; when the caller wants it short or asked to hear something again; in the answer right after a "nein"; and never again after two.
- **The reply:** the question is open for the caller's next turn, and only if they heard at least 85 % of it, because its subject comes late in the sentence (a question cut off before that is not open, and may be asked again). A plain "ja" runs the action. A plain "nein" gets "Alles klar. Wenn Sie noch eine Frage haben, bin ich für Sie da." Both are whole-utterance word lists: "ja, danke" is a yes; "ja, aber wie ist das im Spital?" is a question, answered by Apertus and searched together with what Cassie asked. A "ja" said while the question is nearly spoken is the answer to it, not a "mhm". A question Apertus wrote itself at the end of an answer is not an offer: nothing is said after it, and the reply to it, also a plain "nein", goes back to Apertus.
- **Unclear requests:** when Apertus cannot tell what is meant ("Kann ich noch wechseln?": the Franchise, the model or the insurer?), it answers with the label `@RUECKFRAGE` and one question that names the possible meanings (`Clarify` with `missing=("topic",)`). The reply goes back to Apertus with that question, and it may not ask a second time in a row. If the request also touched on health, the doctor and 144 sentences follow the question. A missing amount stays the calculation's own question.
- **Thank-you and goodbye** ("danke, das wars") get "Gern geschehen. Auf Wiederhören." without a model call.
- So that answer and question stay within four sentences, Apertus writes at most three.

### Medical advice (css_guard)

`css_guard` (Apertus 70B, PR #34) reads the question while the answer is already being written, and reads every sentence Apertus wrote. Nothing is spoken before the question check is back.

The fixed sentences are «Das kann ich medizinisch nicht beurteilen. Bitte wenden Sie sich an eine Ärztin oder einen Arzt.» and «Wenn es ein Notfall sein könnte, rufen Sie 144 an.» Once per call the CSS medical advice line is named too, without its number: «… die Nummer sehen Sie jetzt auf dem Bildschirm.» With every handover except 144, and with a `contact` card, the voice agent opens CSS's own contact options (Customer Service Centre and 24/7 medical advice, the same as in the myCSS help panel), each a link that calls.

- **A health question is flagged:** nothing Apertus wrote is spoken. Code says the fixed sentences, the 144 sentence first. The question's wording is not put into any later prompt.
- **A cost question that also touches on health is flagged** ("ich hatte Rückenschmerzen, zahlt die Kasse das Röntgen?"): it is an insurance question. Apertus answers it, css_guard reads every sentence, and code adds the doctor sentences and the 144 sentence once per call. Whether a flagged question is about costs is decided by a word list (bill, pay, cover, Franchise, insurer …).
- **A sentence of the answer is flagged:** the answer stops and Apertus gets one more call with **the reason only**, never the flagged text. It closes in one or two sentences that continue what was already said. Code then always adds the fixed sentences. The closing is checked too; a flagged closing is dropped and only the fixed sentences are spoken.
- **A sentence is flagged, but the question was clearly not about health** (css_guard's score for the question below 0.3): only that sentence is left out and the answer goes on. In the persona lab the full medical reply with 144 came on a premium question and a calendar-year question; that is what this rule stops. Option `flagged_sentence: "close"` turns it off.
- A short request about how Cassie speaks ("nochmal bitte, langsamer", "auf Italienisch") is not put to css_guard. A turn css_guard stopped is not given to it as context for the next question.
- Words of despair in a question about money ("ich weiss nicht mehr weiter mit den Rechnungen"): the question is answered, and the helpline 143 is named once.

### Listening while speaking

- The host reports what was played (`Playback`). On barge-in, only the sentences the caller heard go into the history, marked as interrupted.
- A very short utterance while Cassie speaks ("mhm", "ja", "okay") does not cancel anything and calls no model. It is kept in the history.
- A caller who pauses mid-question and goes on before hearing anything gets one answer to the whole question.

### Learning profile

How a caller likes things explained: `simple`, `short`, `long`, `examples`, `visuals`, and which terms were already explained. Preferences only, never a label for the person. `short` and `simple` also limit the answer to 2 or 3 sentences.

- During the call, code sets them from plain cues ("einfacher bitte", "ein Beispiel", "kürzer").
- After the call, for a logged-in caller who agreed, one Apertus call proposes changes as JSON, each with the caller's own words as a quote. Code takes a preference only when that quote is really in what the caller said, and saves them (`deps.profiles.save_preferences`). When consent is withdrawn, `delete_preferences` removes them at once.
- Anonymous callers: within the call only.
- From the membership data the prompt gets the Franchise, the amounts paid this year and the model. Nothing medical exists in the profile.

## Files

| File | Lines | What |
|---|---|---|
| `session.py` | 1,545 | the turn loop: events in, events out, barge-in, guard, calculation and its state, profile |
| `prompt.py` | 225 | every prompt, and reading the label line |
| `knowledge.py` | 200 | rule cards (`knowledge/cards`), BM25 search, optional neural search |
| `checker.py` | 215 | sentence splitter, number check, recommendation and promise check, fixed wording |
| `visuals.py` | 115 | every card, from structured data |
| `calc.py` | 125 | Franchise, Selbstbehalt, cap and hospital contribution in whole Rappen |
| `sanitize.py` | 320 | personal numbers out, number words to digits |
| `guards.py` | 320 | emergency and crisis words, backchannels, language, requests for a person, a recommendation or a table, preference cues |
| `texts.py` | 320 | the fixed sentences in de / fr / it / en |
| `lab.py` | 185 | adapter for the persona lab, and the command-line chat |

About 3,100 lines without tests. The previous harness had 3,700.

## Knowledge

The 53 rule cards in [`knowledge/cards`](../knowledge/cards/README.md) own every amount, date and fixed legal text. Seven core cards are in every prompt, in the same order, so the gateway caches that prefix (2,560 prompt tokens measured as cached). Three more come from search.

- Default search: BM25 over words and character 4-grams. Standard library, under a millisecond.
- Only with `CASSIE_RAG=1`: bge-m3 and bge-reranker-v2-m3 from `experiments/rag-bench` (about 2.3 GB on a CUDA GPU; packages: `src/demo-one/backend/requirements-rag.txt`), which also add passages from a local css.ch crawl. The crawl is not in the repository; build it first ([`knowledge/css-website/README.md`](../knowledge/css-website/README.md#rebuilding-the-crawl)). Loaded once in the background; BM25 answers until it is ready and whenever it cannot load (one log line says why, for example no crawl).

## Pictures

Code builds every card from structured data. Apertus never writes one.

| When | Card |
|---|---|
| a bill was calculated | `cost_split` and `calc_steps` |
| Apertus cited a card that declares a picture | `key_facts`, or an example `cost_split` |
| the deadline card was cited | `deadline` |
| "which Franchise should I take?", "show me all levels" | `compare`: the same bill at every level, no ranking |
| emergency words | `key_facts` with 144 (and 143 for thoughts of suicide) |
| a logged-in caller asked about their own amounts | `profile` |
| sources stand behind the answer | `sources` |

## Options (`SessionConfig.options`)

| Option | Default | Meaning |
|---|---|---|
| `route` | `deep` | `deps.llm` route of Apertus 70B |
| `guard` | `True` | css_guard on the question and on every written sentence |
| `max_sentences` | 3 | sentences Apertus writes per answer; a follow-up question may follow |
| `follow_ups` | `True` | end a turn with a follow-up question when one fits, take the reply to it, and answer a thank-you or goodbye in fixed words. Apertus's own question back (`@RUECKFRAGE`) works without it |
| `max_tokens` | 230 | per Apertus call |
| `cards_k` | 3 | rule cards added by search |
| `history_turns` | 6 | earlier turns in the prompt |
| `example_bill` | 2000 | bill for the `compare` card when the caller gave none |
| `warm` | `True` | open the gateway connection and load the retriever at session start |
| `explain` | `code` | who explains a calculation's steps: code's sentences, or `apertus` |
| `name_source` | `True` | say once per call and publisher where an answer comes from ("Die Quelle dazu ist das Bundesamt für Gesundheit.") |
| `flagged_sentence` | `drop` | a flagged sentence in the answer to a question that was clearly not about health is left out; `close` ends the answer with the doctor and 144 sentences |
| `clean_below` | 0.3 | css_guard's score below which a question counts as clearly not about health |

## Measured (5 Dec 2026, Apertus 70B on Keera, BM25 search)

| What | Result |
|---|---|
| Label test, 63 turns (`evals/labels.py`) | 59 turns fully right, 61 labels right, 25 of 27 calculations with every figure exact. The 53 turns of the earlier test all keep their label. Of the 10 new turns, 5 clear short questions are all answered and 3 of 5 unclear requests get a question back |
| Time to the label line, 4 calls at once | median 0.6 to 0.9 s over three runs |
| First spoken sentence after the final transcript, live turns | 0.5 to 2.1 s |
| Question check by css_guard | 0.12 to 1.0 s, beside the answer call |
| Persona test: 100 hidden simulated callers in multi-turn calls, judged by a model ([`persona_lab`](../persona_lab/README.md); calls started 4 s apart) | 47 pass (36, 48, 46 and 42 in the runs before). Of the failures: 14 calls with a wrong amount (7 from the calculation state, 7 in sentences Apertus wrote), 8 with cover stated as certain, 1 without the helpline 143. First sentence 1.06 s median, 2.35 s p90 |
| Rule cards against the earlier 99 cards, blind set of 80 questions | see [`knowledge/cards`](../knowledge/cards/README.md) |

The misses change a little from run to run: a figure Apertus carried over from the conversation into `bezahlt=` (code ignores a figure the caller did not say in this turn), or a general cost question labelled `@RECHNEN` without figures (code then lets Apertus answer it instead of asking for a bill).

**Tried and not built: Apertus as a judge of its own sentences.** To stop rules that are in no card, each written sentence was put to Apertus 70B with the sources. On 61 of its own sentences and 16 invented statements: asked "is this in the sources, yes or no" it caught all 16 but also rejected 21 of the 61 good sentences; asked for the number of the source it kept all 61 but caught only 7 of the 16. Neither is good enough to decide what is spoken, so no such check runs.

## Known limits

- A follow-up question exists for the core topics only (Franchise, Selbstbehalt, bills, changing the Franchise). After any other answer Cassie asks whether anything is still open, twice per call at most, and after that her answers end without a question.
- A "ja" or "nein" to a follow-up question is read by word lists. A reply they do not know ("von mir aus") goes to Apertus with the conversation so far, Cassie's question included, and Apertus decides what it means.
- In the browser, a "ja" shorter than 0.6 s said while Cassie is still speaking the question counts as a "mhm" and is not sent (`voice-session.service.ts`). The caller has to say it again after the question.
- Apertus asks back only when it is sure the request is unclear: of 5 unclear requests in the label test it asked back on 3 and answered the other 2.
- Four questions are decided by word lists instead of Apertus: emergencies and thoughts of suicide, "which Franchise should I take?", "show me all levels" and "a person, please". A phrasing the lists miss goes to Apertus, where css_guard and the sentence checks still apply. An emergency worded in a way the list does not know gets the doctor sentences, and 144 only as their last sentence.
- Whether a bill is a new one, a correction or a what-if, whose bill it is, and what was already paid are read by word lists ("noch eine", "und wenn", "nein, ich meinte", "meine Tochter"), and the treatment year by a year or "letztes / nächstes Jahr" in the turn. An unusual phrasing is counted on top, and Cassie says that it did. This is the main source of wrong amounts that is left: the arithmetic is right, the reading of the caller's words is not always.
- The calculation state lasts for one call. A second call does not know the bills of the first.
- The language of the call follows the caller's words; a call that opens with a very short turn starts in the recogniser's language. The language of what Apertus writes is not checked. French and Italian answers have no voice.
- The number check cannot catch a wrong statement without numbers, and nothing else does (see "Tried and not built" above). This is the largest remaining problem: in the persona lab most conversations had at least one free-written sentence the cards do not back.
- Apertus often leaves out the source marks. Code then names the card that owns the spoken amounts, or the card that shares most of the answer's words. That is a best guess.
- `Say.last` is a hint. When a sentence is held back after the previous one was spoken, the final sentence has no `last=True`. `TurnDone` ends the turn.
- The first sentence takes longer than a prepared reply would, because Apertus writes it. The voice layer covers the wait with a short dialect filler.
- Fixed legal sentences are restored word for word in German only. In French, Italian and English Apertus translates them itself.
- The neural search was built and falls back cleanly, but its gain over BM25 for these cards is not measured on enough questions to quote.
- "Von meiner Franchise sind noch 750 Franken offen" without the level: Cassie asks for the level instead of calculating with the open amount.
- A Franchise that does not exist for a child ("die Franchise vom Kind ist 1000") is taken as the caller's own, and the child's bill is calculated without a Franchise.

The persona test ran before the rules of the last day were added (the emergency rules taken over from the earlier engine, the education and maternity rules, the sentence on what counts toward the Franchise), so its numbers do not include them.

## Not built

Two ideas that would attack the largest groups of failures, left for later:

- **A list of bills instead of a running balance.** The calculation state keeps what was paid before and after the last bill and updates it turn by turn. Keeping every bill the caller named and calculating the year again from the start on each turn would make corrections, what-ifs and "the first one again" one rule instead of several.
- **Rule-card sentences word for word on the core topics.** Apertus writes its own sentences from the cards, and a rule without a number can come out wrong unnoticed. For the core topics the card's own sentences could be spoken as they are, with Apertus only choosing which.
