# WebSocket protocol

Browser and Python service talk over one WebSocket at `/ws`. In the prototype (`./start.sh`) the browser's end is held by the Java backend ([`src/voicebot-api`](../../voicebot-api/README.md)), which passes every message on to the Python service unchanged and in order; the protocol is the same on both sides of it. Every message is a JSON object with a `type`. The TypeScript types are in `frontend/src/app/models/protocol.ts`; the server side is `Connection` (speech-to-text, engine switch) and the engines in `backend/main.py` (`Session`, the legacy engine) and `backend/bridge.py` (`HarnessEngine`).

This is **protocol v2**. It only adds messages and fields; a v1 client (one `audio` per utterance, no `final`) still works.

`GET /api/health` returns `{"status": "ok", "engine": "harness"|"legacy", "models": {…}, "claude": true|false, "apertus_base": "…", "stt": "…"}`. Through the Java backend the answer also has `"backend": "java"`, and it is `503` with `"status": "down"` while the Python service is not running.

The pipeline also exposes `GET /api/live` (200) and `GET /api/ready` (200 or 503, with individual checks and STT queue depth).

## Engines

The server has two engines behind one interface (`Engine` in `main.py`). The browser picks one with `config.engine`; the server default is the `ENGINE` variable (`harness` if unset).

| Engine | What answers | What the caller hears |
| --- | --- | --- |
| `legacy` | The small model says a short thinking phrase, the large model answers from the knowledge base; amounts in code | German spoken in the connection's dialect, English, French and Italian by css-tts (WAV). With `TTS=elevenlabs`: Standard German, French, Italian or English (ElevenLabs, MP3) |
| `harness` | `css_harness` (Samuel's harness) through `bridge.py`; the 70B works in Standard German, code calculates, checks run | German only in dialect: prepared dialect sentences or translated ones, css-tts voice (WAV), captions only for a sentence css-tts cannot voice. English and French as written, by css-tts only |

If the harness cannot start, the server sends `error` with code `engine_unavailable` and closes with 1011. Set `ENGINE_FALLBACK=legacy` to have the legacy engine take over.

The Java handshake supplies `X-Voicebot-Call-Id` for log correlation and can supply `X-Voicebot-Profile-Token` for the caller. This token overrides the browser's profile, including later config updates. With `ALLOW_CLIENT_CONTROLS=0` the server chooses the engine, mode and profile. The dialect stays selectable.

A malformed message produces an `invalid_message` error. Eight consecutive malformed messages close the connection with 1003. Rendering the `hello` response runs in the background while the server continues receiving messages.

## Turns

The browser numbers the turns (`turn`, starting at 1). Every server message about a turn carries that number, so the browser can ignore late messages of a turn that was cut off.

**Think early, speak late.** At about 300 ms of silence the browser sends what the caller said so far as a snapshot (`audio` with `final: false`). The server transcribes it and the engine may start reading, but nothing is spoken. When the silence lasts the commit hold (the server's `endpoint.hold_ms`, else 550 ms), the browser sends `commit` and the engine answers.

A typical turn with the harness engine:

```
→ audio       {turn: 3, mime: "audio/wav", data: "<base64>", final: false}   300 ms of silence
← transcript  {turn: 3, text: "Ab wann lohnt sich welche Franchise?", lang: "de", final: false}
← endpoint    {turn: 3, hold_ms: 400}
→ commit      {turn: 3}                                                      hold reached, caller silent
   (browser plays a dialect "mhm" from the filler pack 250 ms later unless a `say` is already there or the caller speaks again)
← status      {turn: 3, step: "search", text: "…"}
← ui          {turn: 3, replace: true, cards: [{type: "line_chart", …}, {type: "sources", …}]}
← say         {turn: 3, layer: "deep", seq: 1, text: "<dialect>", text_de: "<Standard German>", mime: "audio/wav", audio: "…"}
→ playback    {turn: 3, seq: 1, kind: "started"}
← say         {turn: 3, layer: "deep", seq: 2, text: "…", text_de: "…", mime: "audio/wav", audio: "…", last: true}
→ playback    {turn: 3, seq: 1, kind: "finished"}
← done        {turn: 3}
```

If the caller goes on after a snapshot, the browser sends `resume`, and at the next pause a new snapshot of the whole utterance (same `turn`). If the caller said only a little after the last snapshot (too short for `resume`), the browser sends `audio` with `final: true` and the whole utterance instead of `commit`.

## Browser to server

| Type | Fields | Meaning |
| --- | --- | --- |
| `config` | `mode` (`claude` / `apertus`), `engine?` (`legacy` / `harness`), `dialect?` (`ag be bs gr lu sg vs zh`), `profile_token?`, `consent?` (bool), `playback?` (bool) | Engine, caller dialect and myCSS demo profile for this connection (`profile_token`: the name of a synthetic customer logs them in, `null` logs out, and either starts the conversation anew; left out, the server's `PROFILE` applies). Sent on every connect and on every change. The server answers `ready`; a harness engine sends `fillers` once css-tts has voiced them (see `fillers`). A new dialect keeps the conversation (`set_dialect`) |
| | | `consent` is the logged-in customer's answer to "Darf ich mir merken, wie ich Ihnen am besten erkläre?" (harness engine). Off until it is sent as `true`, ignored for an anonymous caller, and off again when the profile changes. Without it nothing is read from or written to the customer's stored learning profile; `false` after a yes deletes what was stored |
| | | `playback: true` says the browser reports when each `say` really starts and ends (`playback` messages). The harness engine then makes no estimate of its own from the time it sent a sentence, from the first sentence on: the browser may keep a sentence back while the caller goes on after a commit (see the rules below). The myCSS voice agent always sends it. Without it the engine estimates until the first `playback` message arrives, as before. A `config` without `dialect` leaves the dialect to the server (harness engine, `backend/personal.py`): the logged-in customer's own from the profile, else `DIALECT`. The page has no control for the dialect or the detail level |
| `hello` | | Sent once after the start tap. The server answers with `intro` |
| `audio` | `turn`, `mime` (`audio/wav`), `data` (base64, 16 kHz mono 16-bit WAV), `final?` (default `true`) | `final: false`: speculative snapshot of the utterance so far. The server transcribes it; the engine may read, **nothing is spoken before `commit`**. `final: true`: the whole utterance, the turn runs. At capacity it can displace a queued uncommitted snapshot. A newer `audio` drops a transcription that is still running |
| `commit` | `turn` | The turn is confirmed and the last snapshot was the whole utterance. The server gives the queued snapshot final priority and waits for its transcript, then the engine answers. A failed recognition sends `stt_failed` and `done`. A snapshot dropped from a full queue sends `busy` and `done` at commit |
| `resume` | `turn` | The caller spoke again after a snapshot: drop the speculative work. A later `audio` of the same turn replaces it |
| `text` | `turn`, `text` | A typed question (DEV sheet, tests). Starts a turn |
| `interrupt` | `turn`, `heard`, `spoken_ms`, `reason?` | The caller cut the answer of `turn` off. `heard` are the words of the `say` texts that had been played at full volume (dialect with the harness engine), `spoken_ms` the time spoken (fillers not counted). `reason`: `voice` (talked over, the default), `tap`, `text` (a typed message) or `merge` (the caller went on after a commit). Cancels the turn; see [audio.md](audio.md#what-the-assistant-knows-after-a-cut) |
| `playback` | `turn`, `seq`, `kind` (`started`, `finished`, `interrupted`), `heard?` | When a `say` really started, ended or was cut in the browser. The harness engine uses it to know what the caller heard; the legacy engine ignores it |
| `reset` | | Forgets the conversation |
| `client_log` | `message` | A diagnostic note, printed by the server with the time; see [audio.md](audio.md#reading-the-log) |

## Server to browser

| Type | Fields | Meaning |
| --- | --- | --- |
| `ready` | `modes`, `stt`, `tts`, `mode`, `engine`, `engines`, `dialect` | Sent on connect and after every `config`: the models, the speech services, the engine and dialect in use. Shown in the DEV sheet |
| `fillers` | `dialect`, `clips: {kind: [{id, text, mime, audio}]}` | The dialect filler pack (harness engine only). css-tts voices it in the background, once per dialect and process: the first caller of a dialect gets it some seconds after `ready`, later ones at once, and nobody while css-tts is away. After a dialect change an empty pack comes at once (the browser must drop the other dialect's clips) and the new one when it is voiced. It is also sent when the answers change between German, English and French. `dialect` is `en` or `fr` for those packs, which are empty when css-tts cannot speak the language. Kinds: `ack` ("mhm", "jo", at most 0.6 s), `think` ("Momänt, ich lueg"), `calc` ("Ich rechne das schnäll"), `handover`. The browser decodes it once |
| `intro` | `text`, `spoken`, `audio` | The greeting, spoken and shown after the start: who is speaking (Cassie, an AI assistant of CSS) and the question that opens the conversation. `text` is its first sentence alone; `spoken` is the very words the sound says (the question included, and in dialect where the voice speaks dialect), which the myCSS voice agent shows as captions |
| `transcript` | `turn`, `text`, `lang`, `final?` | What was understood. The myCSS voice agent does not show it: its captions carry the assistant's words only. Personal numbers are removed in any case: the harness identifier filter (`css_harness.sanitize`), including IBANs and birth dates after a cue word, with the call's state when the engine has a `caption`. Also sent for snapshots (`final: false`) |
| `endpoint` | `turn`, `hold_ms` | Suggested commit hold after a snapshot's transcript: 400 after a finished question, 900 when the sentence seems to go on ("und", "aber", "äh", a number at the end), else 550 |
| `status` | `turn`, `step` (`listen`, `search`, `calc`, `answer`), `text` | What the assistant is doing, in the customer's language (screen only) |
| `filler` | `turn`, `kind` | Play a filler of this kind now, if nothing is playing and no `say` of the turn has arrived |
| `say` | `turn`, `layer` (`fast` / `deep`), `seq`, `text`, `text_de?`, `mime` (`audio/wav` / `audio/mpeg`), `audio`, `last?` | One spoken sentence. `text` is what is spoken (dialect with the harness engine) and drives the captions; `text_de` is the Standard German behind it. `audio` is base64, or `null` if text-to-speech failed or has no voice for the language (captions still run). `seq` is 0 for the legacy instant phrase and counts up for the answer |
| `cancel` | `turn`, `from_seq?`, `reason?` | Stop the turn's audio now. `reason: "late_guard"` (a late safety flag): drop queued sentences with `seq >= from_seq`, but **play** sentences of the turn that arrive after the cancel (the handover). No reason: drop everything of the turn, also what arrives later |
| `ui` | `turn`, `replace`, `cards` | Pictures for the stage. `replace: true` replaces what is shown |
| `done` | `turn` | The turn is finished |
| `dialect_heard` | `turn`, `dialect`, `previous`, `confidence`, `switch` (`auto`) | Only with `DIALECT_ID=1`: the voice now speaks `dialect`, the dialect heard most in the caller's German turns of this conversation (any of the 8), instead of `previous`. Already switched on the server, from the next sentence on, in the same conversation: nothing to ask. Sent while or after the turn is answered, each time the dialect heard most changes. The myCSS voice agent keeps it as its dialect (not saved), so a later `config` does not switch back |
| `error` | `turn`, `message`, `code?` | A turn failure is followed by `done`. Connection-level errors carry `turn: null`. Pipeline codes include `invalid_message`, `engine_unavailable`, `stt_failed` and `busy`. |

## Rules in the browser

| Rule | Value |
| --- | --- |
| Snapshot | at 300 ms of silence, once the utterance has at least 280 ms of speech |
| Commit hold | `endpoint.hold_ms` if it has arrived, else 550 ms; never below 300 or above 1000 ms |
| Resume | about 100 ms of speech after a snapshot |
| Ack filler | one `ack` clip 250 ms after the commit (`ACK_WAIT_MS`) unless a `say` is already there or the caller is speaking again (one or two frames of speech at that moment: it looks again 64 ms later, up to 4 times); the answer comes >= 1 s after the commit, so waiting longer only adds silence. At most one per turn unless the server sends `filler` |
| Filler variety | never the same clip id within 3 fillers |
| Filler vs caller | a filler stops the moment the caller speaks; a `say` waits until a playing filler ends |
| Caller goes on after a commit, before any `say` | the committed turn is interrupted (`heard` empty, `spoken_ms` 0) and the caller's audio is sent again as one utterance (new turn). Also in speaker mode while the ack filler is audible: there the echo guard first waits until the filler has been silent for the echo margin, then the whole utterance is sent, not only the part after that point. The turn is taken back only once the new speech counts as an utterance (about 280 ms): a shorter sound leaves the committed turn as it is |
| `say` or `ui` while the caller goes on after the commit | the turn's messages wait in the browser, in order, until that speech is decided: merged (they are dropped with the turn), or the caller silent for 300 ms (they play); 1.5 s at most. One or two frames of new speech already count as going on. An `error` of the turn waits behind them; an `error` without a turn drops them. No server `filler` plays meanwhile |
| `done` or `cancel` before any `say` | the turn is over: no ack for it, and what the caller says next is a new turn, not merged with it |

## Pictures (cards)

Every card has a `type` and usually a `title`. The stage shows these types; any other type is ignored, because the screen shows pictures and never text.

### `cost_split`

Who pays which part of a bill. All amounts come from the calculation in code.

```json
{
  "type": "cost_split", "title": "Wer zahlt was?", "total": 1000, "currency": "CHF",
  "parts": [
    {"label": "Franchise", "amount": 300, "kind": "franchise"},
    {"label": "Selbstbehalt 10 %", "amount": 70, "kind": "copay"},
    {"label": "CSS übernimmt", "amount": 630, "kind": "insurer"}
  ],
  "note": "Du zahlst: CHF 370.00"
}
```

`kind` is one of `franchise`, `copay`, `insurer`, `other` and selects the colour.

### `progress`

How much of the franchise and of the yearly co-payment maximum is used after the bill.

```json
{
  "type": "progress", "title": "Dein Stand im Jahr",
  "items": [
    {"label": "Franchise", "value": 300, "max": 300, "unit": "CHF"},
    {"label": "Selbstbehalt (max.)", "value": 70, "max": 700, "unit": "CHF"}
  ]
}
```

### `line_chart`

Lines over a numeric x axis. Used for the franchise comparison. This is the card the backend sends for the default levels.

```json
{
  "type": "line_chart", "title": "Welche Franchise lohnt sich?",
  "x_label": "Gesundheitskosten pro Jahr", "y_label": "Deine Kosten pro Jahr", "unit": "CHF",
  "x": [0, 300, 500, 1000, 1500, 2000, 2010, 2500, 3000, 3500, 4000, 4500, 5000],
  "series": [
    {"label": "Franchise 300", "values": [1540, 1840, 1860, 1910, 1960, 2010, 2011, 2060, 2110, 2160, 2210, 2260, 2310]},
    {"label": "Franchise 1500", "values": [700, 1000, 1200, 1700, 2200, 2250, 2251, 2300, 2350, 2400, 2450, 2500, 2550]},
    {"label": "Franchise 2500", "values": [0, 300, 500, 1000, 1500, 2000, 2010, 2500, 2550, 2600, 2650, 2700, 2750]}
  ],
  "markers": [{"x": 2010, "label": "CHF 2'010"}],
  "note": "Kostenbeteiligung plus Mehrprämie, bei maximalem Prämienrabatt (70 %)"
}
```

- `x` is ascending but not evenly spaced: it contains the points where a line bends.
- Each `series.values` has one value per entry of `x`.
- `markers` are vertical lines with a label, used for break-even points.

### `flow`

Two to four steps in an order, for example franchise, then co-payment, then the insurer. Proposed by the model and filtered in code; the example shows the format.
A node may name its pictogram (`icon`, one of the orb's pictogram names); without it the `kind` picks one. `"arrows": false`
on the card means the nodes stand side by side and are not steps.

The harness engine also sends pictures for an answer that explains a rule and has no calculation to show: `topic_cards`
in `bridge.py` picks them by the source cards the answer rests on (a `flow`, or `key_facts` with one fact and an `icon`).
A picture goes out with the sentence that says its number or its words (a `ui` without `replace`, just before that
`say`), so no amount is shown that was not said; for a caller who asks about a child the adults' amounts are left out.
The source cards are those each sentence cites (`Say.source_ids`) and those of the `sources` card, which the harness
sends once the answer is written; the harness's own list of facts for a rule (`key_facts` from `card_visual`) is sent
only where the rule has no topic picture.
When a turn carries a `handover` card, the screen shows the telephone only.

```json
{
  "type": "flow", "title": "Wer zahlt wann?",
  "nodes": [
    {"label": "Franchise", "value": "CHF 300", "kind": "franchise"},
    {"label": "Selbstbehalt", "value": "10 %", "kind": "copay"},
    {"label": "CSS", "value": "", "kind": "insurer"}
  ]
}
```

### `key_facts`

Two to four figures with a short label. Proposed by the model and filtered in code; the example shows the format.
The card may name a pictogram (`icon`) that the myCSS voice agent draws above the first figure.

```json
{
  "type": "key_facts", "title": "Selbstbehalt",
  "facts": [{"label": "Anteil", "value": "10 %"}, {"label": "Maximum pro Jahr", "value": "CHF 700"}]
}
```

### `sources`

One small line that names the sources used, never a text card. Each item may carry the `url` of the page the
source can be read on (http or https); the screen then shows its name as a link to that page. An item without a
`url` (a file in the repository, a source with no page) is shown as its name only.

```json
{"type": "sources", "title": "Quellen", "items": [
  {"title": "KVG Art. 64", "url": "https://www.fedlex.admin.ch/eli/cc/1995/1328_1328_1328/de"},
  {"title": "BAG", "url": "https://www.bag.admin.ch/de/krankenversicherung-wahlfranchisen"}
]}
```

Titles and labels are produced in the customer's language (German, French or English).

## Adding a card type

1. Add its interface to `frontend/src/app/models/protocol.ts` and to the `StageCard` union.
2. Add a component under `frontend/src/app/components/cards/` and register it in `stage-card-host`.
3. Add the type to `RENDERABLE_CARD_TYPES` in `voice-session.service.ts`, otherwise the stage ignores it.
4. Build the card in `backend/main.py` from numbers computed in code, or extend `visual_cards` with a filter for what a model may propose.
