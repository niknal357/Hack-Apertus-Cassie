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
uv run python -m css_harness.evals.labels         # 66 live turns: does Apertus pick the right label and figures?
uv run python -m css_harness.evals.refusals       # 117 live turns: is a fine question answered, a medical one refused?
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
     (no label for asking back: an unclear request gets its likely meaning, or a question in Apertus's own words)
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
Say (one sentence) … Card (pictures, built by code) … Handover … TurnDone
```

### Calculations

Apertus never calculates. On `@RECHNEN rechnung=… franchise=… bezahlt=…` code takes the figures, drops any the caller never said, fills gaps from the conversation or the logged-in profile, and calculates in whole Rappen (`calc.py`). Code shows the cost cards, speaks the result sentence and explains the steps in its own sentences, in the caller's language. (With the option `explain: "apertus"` a second Apertus call writes the explanation instead; a reviewer showed it can swap the caller's and the insurer's share without tripping the number check, so it is off by default.) A missing figure is asked for once (`Clarify`). A caller who has a bill but names no figure at all gets the question answered first: Apertus answers from the sources (`prompt.NO_FIGURES`), then code asks for the bill and the Franchise. Before, code said the rule sentence and asked, whatever the question was.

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

### Why few exits

An exit is a place where code or a label takes the turn away from an ordinary answer: a fixed text, a question back, a refusal. Each one is right most of the time, but every turn passes all of them. In the persona run of 5 Dec (r7-base, 737 turns) 184 turns left through an exit and 104 of those were fine requests that got no answer; 52 of 100 calls had at least one. Two exits were taken out for that reason:

- **The ask-back label `@RUECKFRAGE` and its fixed topic menu** ("Geht es um die Franchise, den Selbstbehalt oder um eine Rechnung?"): wrong in 36 of 46 uses. An unclear request now gets its likely meaning, or Apertus asks in its own words inside an ordinary answer, and the caller's reply goes back to Apertus with the conversation.
- **Follow-up questions added by code** (option `follow_ups`, now off): of 338, 108 were off-topic or repeated, and every reply to one had to be read by word lists. With the option on, code ends a turn with one fixed question when a next step fits (`texts.FOLLOW_UP`, `_NEXT` in `session.py`), reads a plain "ja" or "nein" to it without a model call, and answers a thank-you or goodbye in fixed words.

Code keeps three jobs: before the answer (emergency words, personal numbers), the arithmetic, and the checks on every written sentence.

### Why the prompt shows whole answers

Apertus copies what it is shown and mostly ignores what it is only told. The prompt had 27 examples, all of them a label line and nothing else, and the rules for the answer itself ("put the source number behind each statement", "say so when the sources do not cover it") were sentences among fifteen others. Measured on 44 fresh questions (5 Dec):

| Prompt | Answers with a source mark | Uncovered cover questions answered "my sources do not say" |
|---|---|---|
| as it was | 1 of 20 | 0 of 12 (answered from memory, firmly) |
| half the rules and half the examples | 0 of 19 | 1 of 12 |
| rules as a system message | 3 of 20, and the labels break | 0 of 12 |
| the form said again after the question | 8 of 9, but 11 of 20 labels wrong | 7 of 12 |
| three whole example answers added | 20 of 20, in every language | 5 of 12 |

So it is not the amount of context. The prompt now ends its examples with three whole answers (two with source marks, one "no source"). The second finding is position: what stands after the question is followed. That is why code states a fact about the turn there when it knows one (`prompt.CALC_HINT`: the caller named a bill and a Franchise), and why a general reminder there is not used (it pulls every turn toward `@RECHNEN`).

### Follow-up questions

Off by default, see above. Apertus may end an answer with a question of its own; nothing is said after it.

### Medical advice (css_guard)

`css_guard` (Apertus 70B, PR #34) reads the question while the answer is already being written, and reads every sentence Apertus wrote. Nothing is spoken before the question check is back.

The fixed sentences are «Das kann ich medizinisch nicht beurteilen. Bitte wenden Sie sich an eine Ärztin oder einen Arzt.» and «Wenn es ein Notfall sein könnte, rufen Sie 144 an.» Once per call the CSS medical advice line is named too, without its number: «… die Nummer sehen Sie jetzt auf dem Bildschirm.» With every handover except 144, and with a `contact` card, the voice agent opens CSS's own contact options (Customer Service Centre and 24/7 medical advice, the same as in the myCSS help panel), each a link that calls.

- **The question is flagged:** nothing Apertus wrote is spoken yet. css_guard flags anything about someone's health, also "ich bin schwanger" or "ich habe mir den Arm gebrochen" before an insurance question. So Apertus is asked once more, with a safety note (`prompt.HEALTH_NOTE`): it answers with the label `@GESUNDHEIT` when the caller wants medical advice, or it answers the insurance side. That answer is held back until css_guard has read every sentence of it. After it, code adds the doctor and 144 sentences once per call: in the persona run, 10 of the 11 turns answered this way without them were ones where the caller needed them.
- **Medical advice is wanted** (`@GESUNDHEIT`, a flagged sentence in the held answer, or an answer that names a doctor): code says the fixed sentences, the 144 sentence first. The question's wording is not put into any later prompt.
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
- Only with `CASSIE_RAG=1`: bge-m3 and bge-reranker-v2-m3 from `experiments/rag-bench` (about 2.3 GB on a CUDA GPU; packages: `src/demo-one/backend/requirements-rag.txt`), which also add passages from a local css.ch crawl. The crawl is not in the repository; build it first ([`knowledge/css-website/README.md`](../knowledge/css-website/README.md#rebuilding-the-crawl)). Loaded once in the background; BM25 answers until it is ready and whenever it cannot load (one log line says why, for example no crawl). When no website passage is close to the question, none is added, and Apertus is not told: the note "the search found no fitting source" made it answer `@KEINE_QUELLE` on 85 of 740 persona turns (3 of 716 without the neural search) and 79 turns ended in a handover although a card answered the question. Without the note 32 turns had a handover, as with BM25.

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
| `max_sentences` | 3 | sentences Apertus writes per answer |
| `follow_ups` | `False` | `True`: code ends a turn with a fixed follow-up question when one fits, takes the reply to it, and answers a thank-you or goodbye in fixed words |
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
| Label test, 66 turns (`evals/labels.py`) | 63 turns fully right, 64 of 66 labels right, 28 of 29 calculations with every figure exact (59 of 63 turns before the ask-back label was removed) |
| Refusal test, 117 turns in 94 calls (`evals/refusals.py`) | 117 turns right: all 72 answerable questions answered, all 7 medical and 2 emergency turns refused, all 13 callers who only say what happened answered, and 7 of 10 questions the cards do not cover now end in "my sources do not say" (before: all 10 answered from Apertus's own memory). Before the change 104: 9 were stopped by the medical check, 2 by the ask-back label, 2 by the test itself |
| The ten official questions as text, one call each (`data/data_description.md`) | 9 behave as expected. Question 4 says the rule and asks for the Franchise, not for what was already paid. Questions 5 and 8 are answered first (5: the 10 % and the limit of CHF 700 a year) and then asked for the bill and the Franchise |
| The ten official clips end to end: audio, the server's speech-to-text, the harness with the neural search on, judged by DeepSeek V4.1 Flash 1017 on the challenge's criteria V1–V6, 3 runs each ([`experiments/testset-e2e`](../experiments/testset-e2e/README.md)) | 27 of 30 runs meet every criterion that applies (commit `b0e24b2e`). The three misses are clip 5: speech-to-text hears "erreicht" as "schon recht"; the run is from before the change that answers the question first, which gives clip 5 its answer on the same transcript (not judged) |
| Time to the label line, 4 calls at once | median 0.6 to 0.9 s over three runs |
| First spoken sentence after the final transcript, live turns | 0.5 to 2.1 s |
| Question check by css_guard | 0.12 to 1.0 s, beside the answer call |
| Persona test: 100 hidden simulated callers in multi-turn calls, judged by a model ([`persona_lab`](../persona_lab/README.md); calls started 4 s apart; neural search on) | 45 pass in the latest run (`r16-rag-explain`); 46, 42 in the runs before it with the neural search on, 41 to 47 in five runs with the keyword search. Two runs of the same code differ on 15 to 26 callers, so these are the same. Of the failures in the latest run: 17 calls with a wrong amount, 8 with cover stated as certain, 1 missed emergency, 0 personal recommendation. 35 of 737 turns had a handover. First sentence 1.12 s median, 2.33 s p90. In an earlier run the 21 wrong amounts were: 6 from the calculation state, 6 in sentences Apertus wrote itself, 6 where the test's reference does not take the hospital contribution off the insurer's share and the harness does, 3 other |
| Rule cards against the earlier 99 cards, blind set of 80 questions | see [`knowledge/cards`](../knowledge/cards/README.md) |

The misses change a little from run to run: a figure Apertus carried over from the conversation into `bezahlt=` (code ignores a figure the caller did not say in this turn), or a general cost question labelled `@RECHNEN` without figures (code then lets Apertus answer it instead of asking for a bill).

**Tried and not built: Apertus as a judge of its own sentences.** To stop rules that are in no card, each written sentence was put to Apertus 70B with the sources. On 61 of its own sentences and 16 invented statements: asked "is this in the sources, yes or no" it caught all 16 but also rejected 21 of the 61 good sentences; asked for the number of the source it kept all 61 but caught only 7 of the 16. Neither is good enough to decide what is spoken, so no such check runs.

## Known limits

- With `follow_ups` on, a "ja" or "nein" to a follow-up question is read by word lists, and a "ja" shorter than 0.6 s said while Cassie still speaks the question counts as a "mhm" in the browser (`voice-session.service.ts`).
- Whether a turn css_guard flagged asks for medical advice or only mentions health is decided by Apertus. Of 13 callers who only said what happened, 12 were answered and 1 got the doctor sentences. The other way round is covered twice: css_guard reads every sentence of that answer, and an answer that names a doctor is not spoken.
- Four questions are decided by word lists instead of Apertus: emergencies and thoughts of suicide, "which Franchise should I take?", "show me all levels" and "a person, please". A phrasing the lists miss goes to Apertus, where css_guard and the sentence checks still apply. An emergency worded in a way the list does not know gets the doctor sentences, and 144 only as their last sentence.
- Whether a bill is a new one, a correction or a what-if, whose bill it is, and what was already paid are read by word lists ("noch eine", "und wenn", "nein, ich meinte", "meine Tochter"), and the treatment year by a year or "letztes / nächstes Jahr" in the turn. An unusual phrasing is counted on top, and Cassie says that it did. This is the main source of wrong amounts that is left: the arithmetic is right, the reading of the caller's words is not always.
- The calculation state lasts for one call. A second call does not know the bills of the first.
- The language of the call follows the caller's words; a call that opens with a very short turn starts in the recogniser's language. The language of what Apertus writes is not checked. French and Italian answers have no voice.
- The number check cannot catch a wrong statement without numbers, and nothing else does (see "Tried and not built" above). This is the largest remaining problem: in the persona lab most conversations had at least one free-written sentence the cards do not back.
- Apertus often leaves out the source marks. Code then names the card that owns the spoken amounts, or the card that shares most of the answer's words. That is a best guess.
- `Say.last` is a hint. When a sentence is held back after the previous one was spoken, the final sentence has no `last=True`. `TurnDone` ends the turn.
- The first sentence takes longer than a prepared reply would, because Apertus writes it. The voice layer covers the wait with a short dialect filler.
- Fixed legal sentences are restored word for word in German only. In French, Italian and English Apertus translates them itself.
- The neural search shows no gain in the persona test: the pass counts are the same within the spread, the mean score for facts and numbers was 0.75 to 0.80 of 2 with it and 0.81 to 0.93 with BM25, and the first sentence comes about 0.3 to 0.5 s later. Its passages were cited in 55 to 70 of about 730 turns per run.
- "Von meiner Franchise sind noch 750 Franken offen" without the level: Cassie asks for the level instead of calculating with the open amount.
- A Franchise that does not exist for a child ("die Franchise vom Kind ist 1000") is taken as the caller's own, and the child's bill is calculated without a Franchise.

## Not built

Two ideas that would attack the largest groups of failures, left for later:

- **A list of bills instead of a running balance.** The calculation state keeps what was paid before and after the last bill and updates it turn by turn. Keeping every bill the caller named and calculating the year again from the start on each turn would make corrections, what-ifs and "the first one again" one rule instead of several.
- **Rule-card sentences word for word on the core topics.** Apertus writes its own sentences from the cards, and a rule without a number can come out wrong unnoticed. For the core topics the card's own sentences could be spoken as they are, with Apertus only choosing which.
