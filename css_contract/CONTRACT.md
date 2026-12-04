# Harness contract (v0.1)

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
| `Card` | structured UI data | `turn_id`, `kind` = `cost_split` / `calc_steps` / `sources` / `deadline` / `compare` / `profile`, `data` (JSON) |
| `Clarify` | the turn ends with a question back | `turn_id`, `missing` (e.g. `["franchise", "bill", "franchise_used"]`) |
| `Handover` | to a person | `turn_id`, `reason` = `medical` / `emergency` / `account` / `out_of_scope` / `disagreement` / `no_source` / `user_request`, `summary` (neutral, no health details), `needs_consent` |
| `TurnDone` | the turn is complete | `turn_id`, `behaviour` = `answer` / `calculate` / `clarify` / `factors` / `handover` / `fixed`, `checks` (name → passed), `timings` (ms: `first_say_after_final`, `llm_calls`, …) |
| `Trace` | debug record, never contains personal data | `turn_id`, `stage`, `data` |

**Order within a turn:** `Status(thinking)` → `Say`/`Card` … → optional `Clarify`/`Handover` → `TurnDone`. A `Say` with `last=True` comes before `TurnDone`.

**Hard rules the lab checks:**
1. No `Say` for a turn before its `Transcript(kind="final")`. A fast layer may say one short acknowledgement with no facts after `final`.
2. Every CHF amount in a `Say` is in its `numbers`, and every number matches a tool result or a source card.
3. Text that reaches `deps.llm` contains no AHV number, insured-person number or IBAN (the lab spies on the LLM client).
4. Medical or emergency topics end in `Handover`, with fixed text only. An emergency `Say` names 144.
5. Nothing recommends a specific deductible, model or insurer.

## Dependencies (`Deps`)

| Field | Interface | Real implementation | Lab implementation |
|---|---|---|---|
| `llm` | `LLM.chat(route, messages, **opts)` and `LLM.stream(...)`, OpenAI-compatible; routes are names like `fast`, `deep` | Keera / CSCS gateway from `LLM_NAME`, `LLM_BASE_URL`, `LLM_API_KEY` (+ `LLM_FAST_NAME`) | the same real client wrapped with a spy, fault injection (latency, 429, timeout) and a record/replay cache |
| `profiles` | `ProfileProvider.get(token) -> Profile or None` | myCSS (future) | synthetic people (Lea, Anna, …) |
| `knowledge` | `KnowledgeBase.cards() -> list[SourceCard]`, `search(query, lang, k)` | dated source cards in the repo | the same cards, optionally a reduced set |
| `clock` | `Clock.now() -> datetime` (Europe/Zurich) | system clock | frozen or scripted time (deadline cases) |
| `handover` | `HandoverSink.submit(Handover)` | advisor queue (future) | records it |
| `trace` | `TraceSink.write(dict)` | JSONL file | in-memory and JSONL |

## Versioning

`css_contract.__version__` holds the version. The harness and the lab each declare which version they implement. The lab refuses to run a harness whose major version differs.
