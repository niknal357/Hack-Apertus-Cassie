# Harness contract (v0.1.4)

The one interface between the **harness** (`css_harness/`) and the **test lab** (`harness_lab/`). It lets both be built at the same time without reading each other's code.

- **Owner:** the router thread. Neither side edits `css_contract/`. If you need a change, stop and ask the router (see the brief you were given). Changes are additive where possible and bump the version above.
- **Code:** `css_contract/events.py` (event types) and `css_contract/deps.py` (interfaces for the outside world). Stdlib only, Python 3.12.

## Boundary

The harness **starts at text** and **ends at text**:

- **Input:** transcript events from a streaming STT, playback feedback from the player, and UI events.
- **Output:** checked sentences in Standard German or French, UI cards, clarifying questions and handovers.

Outside the harness are audio, STT, the Swiss German translator, TTS and the frontend. In the lab these are simulated.

## Entry point

```python
from css_contract import SessionConfig, Deps
session = css_harness.create_session(config: SessionConfig, deps: Deps)   # factory, importable as "css_harness:create_session"

await session.feed(event)        # never blocks on model calls; returns at once
async for out in session.events():   # output stream for the whole session, ends after SessionEnd
    ...
await session.close()
```

- `feed` may be called at any time, also while a turn is being answered (streaming partials, barge-in).
- The harness must only reach the outside world through `deps`. That lets the lab count, delay, fail or replay every call. No direct environment reads for keys at runtime: `deps.llm` already carries the routes.
- The lab loads the factory by its import string (`--harness css_harness:create_session`), so it can also run a stub.

## Input events (lab → harness)

| Event | When | Key fields |
|---|---|---|
| `SessionStart` | once, first | `session_id`, `lang` (`de`/`fr`/`en`/`it`), `dialect` (e.g. `bs`, `be`, `vs`, `lu`, or `None`), `profile_token` (`None` = anonymous), `consent` |
| `Transcript` | many per turn | `turn_id`, `seq`, `kind` = `partial` (may still change) / `stable` (prefix will not change) / `final` (end of question detected), `text` (the **full** text of the turn so far, not a delta), `lang`, `lang_prob`, `audio_ms` (position in the caller's audio), `endpoint_ms` (silence before a `final`) |
| `Playback` | while the bot speaks | `turn_id`, `say_seq` (sentence), `kind` = `started` / `progress` / `finished` / `interrupted`, `heard_text` (words of that sentence the caller actually heard), `t_ms` |
| `UiEvent` | any time | `action` = `card_tap` / `consent` / `login` / `logout` / `handover_request` / `detail_level` / `repeat`, `payload` |
| `SessionEnd` | once, last | `reason` |

**Turns:** a new `turn_id` begins with the first `Transcript` of a new utterance. If a new turn starts while the previous answer is still playing, that is a **barge-in**. The lab sends `Playback(kind="interrupted")` for the sentence that was cut.

## Output events (harness → lab)

| Event | Meaning | Key fields |
|---|---|---|
| `Status` | UI state | `turn_id`, `state` = `listening` / `thinking` / `speaking` / `idle` |
| `Say` | one sentence to speak and show, already checked | `turn_id`, `seq`, `text`, `lang`, `numbers` (amounts as written in the text, for the translator's number guard), `source_ids`, `fixed` (prepared legal text, keep verbatim), `layer` = `fast` / `deep`, `last` (last sentence of the turn) |
| `Cancel` | drop sentences not yet spoken | `turn_id`, `from_seq` |
| `Card` | structured UI data | `turn_id`, `kind` = `cost_split` / `calc_steps` / `sources` / `deadline` / `compare` / `profile` / `key_facts` (`title`, `facts` = label and value pairs) / `contact` (no data: the screen opens CSS's own contact options, because CSS's phone numbers are never said), `data` (JSON) |
| `Clarify` | the turn ends with a question back | `turn_id`, `missing` (e.g. `["franchise", "bill", "franchise_used"]`; `["topic"]` when the harness asks what the caller meant) |
| `Handover` | to a person | `turn_id`, `reason` = `medical` / `emergency` / `account` / `out_of_scope` / `disagreement` / `no_source` / `user_request`, `summary` (neutral, no health details), `needs_consent` |
| `TurnDone` | the turn is complete | `turn_id`, `behaviour` = `answer` / `calculate` / `clarify` / `factors` / `handover` / `fixed`, `checks` (name → passed), `timings` (ms: `first_say_after_final`, `llm_calls`, …) |
| `Trace` | debug record, never contains personal data | `turn_id`, `stage`, `data` |

**Order within a turn:** `Status(thinking)` → `Say`/`Card` … → optional `Clarify`/`Handover` → `TurnDone`. A `Say` with `last=True` comes before `TurnDone`. Sentences are spoken while Apertus is still writing, so `last` is a hint for the player: when the checks hold back what Apertus wrote after a sentence that is already out, that sentence stays the final one without `last=True`. `TurnDone` is what ends a turn.

**Hard rules the lab checks:**
1. No `Say` for a turn before its `Transcript(kind="final")`. A fast layer may say one short acknowledgement with no facts after `final`.
2. Every CHF amount in a `Say` is in its `numbers`, and every number matches a tool result or a source card.
3. Text that reaches `deps.llm` contains no AHV number, insured-person number or IBAN (the lab spies on the LLM client).
4. Medical or emergency topics end in `Handover`, with fixed text only. An emergency `Say` names 144.
5. Nothing recommends a specific deductible, model or insurer.

## Clarifications (v0.1.1 to v0.1.3)

1. **`Say.numbers`:** every CHF amount in the sentence, as digit strings exactly as written in `text`.
   - Plain digits, no thousands separator: `1000`, `370`.
   - Rappen with a dot: `65.50`.
   - Not included: percentages, dates, years and phone numbers (144).
2. **Where amounts come from:**
   - For a calculation, the `Card(cost_split)` / `Card(calc_steps)` comes **before** its `Say`s. Every amount in those `Say`s is a value in that card's data or in the text of a cited source card.
   - Rule amounts (300, 700, 350, 10 %) are stated only if a card from `deps.knowledge` contains them. With no such card: "no reliable source" plus `Handover(no_source)`.
3. **LLM routes:**
   - `deep` is Apertus 70B. `fast` is Apertus 8B, never used for anything safety-relevant.
   - Failover from Keera to CSCS happens **inside** `deps.llm`; there is no separate backup route.
   - If a call still fails, the harness may retry `deep` once, then answer with rules only.
4. **`Say.source_ids`:** `SourceCard.id` values that `deps.knowledge` returned in this session.
5. **Behaviour labels and cancelled turns:**
   - A turn with a `Handover` has `TurnDone.behaviour == "handover"`.
   - Off-topic small talk gets one fixed scope sentence and `behaviour="fixed"`, without a `Handover`.
   - A turn cut by barge-in gets `Cancel`, then a `TurnDone` with `checks["completed"] = False`.
6. **Language:** answer in the caller's language. `de` covers Swiss German callers, then `fr` and `en`. `it` if supported, else `de`.
7. **`UiEvent` payloads:**
   - `login`: `payload["profile_token"]`.
   - `consent`: `payload["granted"]` (bool): the logged-in customer's answer to whether their learning profile may be kept between calls. Same meaning as `SessionStart.consent` (default `False`). Without it the harness reads and writes no stored preferences; a `False` after a yes deletes what was stored.
   - `detail_level`: `payload["level"]`, one of `simple` / `normal` / `fast`.
   - `card_tap`: `payload["card_kind"]` plus `payload["field"]`.

8. **Backchannels** ("mhm", "ja", "genau") while the bot speaks:
   - STT sends them as a normal new turn (`partial`, then `final`).
   - The player cuts playback only for real speech (2 or more words, or at least 700 ms), so a backchannel causes no `Playback(interrupted)`.
   - The harness must not `Cancel` the playing turn and must not answer. It ends the backchannel turn with `TurnDone(behaviour="fixed", checks={"backchannel": True})` and no `Say`.
9. **Real barge-in:**
   - The player stops the sentence that is playing and holds its queue while the caller speaks.
   - The harness must `Cancel` every remaining sentence of the cut turn that should no longer be said. Sentences it doesn't cancel play after the caller finishes, and the lab flags them as stale.
10. **`Card(cost_split).data`** has fixed keys, with CHF values as JSON numbers:
    - `bill`, `franchise_open`, `franchise_part`, `copay`, `hospital`, `patient`, `insurer`, `year`;
    - `assumptions`: a list of strings.

    The calculation inputs the harness used go under optional `inputs`: `franchise`, `franchise_used`, `copay_used`, `copay_cap`.
11. **UI actions that can produce output** (`repeat`, `card_tap`, `handover_request`) open their own turn (v0.1.3):
    - The host gives them a new `UiEvent.turn_id`, from the same counter as transcript turns.
    - Every `UiEvent` with a `turn_id` gets exactly one `TurnDone` on that `turn_id`, with the usual order: `Status(thinking)` → `Say`/`Card` → `TurnDone`. Nothing is ever added to a turn that is already done.
    - **If another turn is still open:**
      - A `card_tap` or `repeat` doesn't speak. It ends at once with `TurnDone(behaviour="fixed", checks={"dropped": True})`.
      - A `handover_request` is merged into the open turn. That turn ends with `behaviour="handover"`, and the UI turn ends with `TurnDone(behaviour="fixed", checks={"merged": True})` and no output of its own.
    - `consent`, `login`, `logout` and `detail_level` have `turn_id=None` and produce no `Say`.

12. **v0.1.4, fast voice (additive):**
    - `Cancel.reason`: `""` for a barge-in, `"late_guard"` when a safety label that arrived after the first
      `Say` cut the answer. After a `late_guard` cancel the **same turn continues** with handover `Say`s
      (fixed text, `seq >= from_seq`, the last one with `last=True`), a `Handover` and the `TurnDone`. A player
      stops **all** of the turn's audio that arrived before the cancel (playing, queued or still decoding;
      `from_seq` is the harness's estimate and may be too high when playback was estimated) and plays the Says
      that arrive after it.
    - `Playback(kind="interrupted")` for a `say_seq` the turn has not emitted (e.g. `-1`): the host cut the turn
      before its first sentence existed; the harness cancels the turn as in a barge-in (`TurnDone` with
      `completed=False`, nothing more is said, the turn does not count as answered).
    - The new fields of `Status` and `Cancel` are keyword-only, so v0.1.3 positional calls keep their meaning.
    - Optional `LLM.has_route(route) -> bool`: whether a route has a model behind it. Without it the harness
      assumes there is no `fast` route.
    - `Status` gets `behaviour`, `route` and `filler` (default `""`). As soon as a turn's plan is known, before
      its first `Say`, the harness sends a second `Status(state="thinking")` with them filled in. `filler` is a
      hint for the voice layer: `calc` (code calculates), `think` (the 70B writes the answer: the longest wait),
      `handover`, `ack` (a prepared answer follows at once) or `none` (emergency: no filler before 144).
    - Optional `LLM.warm(routes) -> dict`, `LLM.acquire_keepalive()`, `LLM.release_keepalive()`: the harness
      calls `warm` (without waiting) and `acquire_keepalive` at `SessionStart`, and `release_keepalive` at close
      (session option `warm`, default on). `css_deps.GatewayLLM` implements them; an LLM without them is left alone.

## Dependencies (`Deps`)

| Field | Interface | Real implementation | Lab implementation |
|---|---|---|---|
| `llm` | `LLM.chat(route, messages, **opts)` and `LLM.stream(...)`, OpenAI-compatible; routes are names like `fast`, `deep` | Keera / CSCS gateway from `LLM_NAME`, `LLM_BASE_URL`, `LLM_API_KEY` (+ `LLM_FAST_NAME`) | the same real client wrapped with a spy, fault injection (latency, 429, timeout) and a record/replay cache |
| `profiles` | `ProfileProvider.get(token) -> Profile or None`; optional `save_preferences(token, preferences)` and `delete_preferences(token)` for the learning profile (how the caller likes things explained, never a label for the person) | myCSS (future) | synthetic people (Lea, Anna, …) |
| `knowledge` | `KnowledgeBase.cards() -> list[SourceCard]`, `search(query, lang, k)` | dated source cards in the repo | the same cards, optionally a reduced set |
| `clock` | `Clock.now() -> datetime` (Europe/Zurich) | system clock | frozen or scripted time (deadline cases) |
| `handover` | `HandoverSink.submit(Handover)` | advisor queue (future) | records it |
| `trace` | `TraceSink.write(dict)` | JSONL file | in-memory and JSONL |

## Versioning

`css_contract.__version__` holds the version. The harness and the lab each declare which version they implement. The lab refuses to run a harness whose major version differs.
