# WebSocket protocol

Browser and Python service talk over one WebSocket at `/ws`. Every message is a JSON object with a `type`. The TypeScript types are in `frontend/src/app/models/protocol.ts`; the server side is `ws_endpoint` and `Session` in `backend/main.py`.

There is one more HTTP route: `GET /api/health` returns `{"status": "ok", "models": {…}, "claude": true|false, "apertus_base": "…"}`.

## Turns

The browser numbers the turns (`turn`, starting at 1). Every server message about a turn carries that number, so the browser can ignore late messages of a turn that was cut off. Sending a new `audio` or `text` message cancels the running turn.

A typical turn:

```
→ audio       {turn: 3, mime: "audio/wav", data: "<base64>"}
← status      {turn: 3, step: "listen", text: "…"}
← transcript  {turn: 3, text: "Ab wann lohnt sich welche Franchise?", lang: "de"}
← status      {turn: 3, step: "search", text: "Ich verstehe deine Frage …"}
← say         {turn: 3, layer: "fast", seq: 0, text: "Moment, da muss ich kurz überlegen.", audio: "<base64 mp3>"}
← status      {turn: 3, step: "calc", text: "Ich vergleiche die Franchisen …"}
← ui          {turn: 3, replace: true, cards: [{type: "line_chart", …}, {type: "sources", …}]}
← status      {turn: 3, step: "answer", text: "Ich formuliere die Antwort …"}
← say         {turn: 3, layer: "deep", seq: 1, text: "…", audio: "…"}
← say         {turn: 3, layer: "deep", seq: 2, text: "…", audio: "…"}
← done        {turn: 3}
```

## Browser to server

| Type | Fields | Meaning |
| --- | --- | --- |
| `config` | `mode`: `"claude"` or `"apertus"` | Chooses the engine for this connection. `claude` is ignored when no Anthropic key is set |
| `hello` | | Sent once after the start tap. The server answers with `intro` |
| `audio` | `turn`, `mime` (`"audio/wav"`), `data` (base64) | One utterance, 16 kHz mono WAV. Starts a turn |
| `text` | `turn`, `text` | A typed question (DEV sheet, tests). Starts a turn |
| `interrupt` | `turn`, `heard`, `spoken_ms` | The customer cut the answer of `turn` off. `heard` are the assistant's words that had been played, `spoken_ms` the time spoken. Cancels the turn; see [audio.md](audio.md#what-the-assistant-knows-after-a-cut) |
| `reset` | | Forgets the conversation |
| `client_log` | `message` | A diagnostic note, printed by the server with the time; see [audio.md](audio.md#reading-the-log) |

## Server to browser

| Type | Fields | Meaning |
| --- | --- | --- |
| `ready` | `modes`, `stt`, `tts`, `mode` | Sent on connect: the models of both engines, the speech services, the engine in use. Shown in the DEV sheet |
| `intro` | `text`, `audio` | The AI notice, spoken and shown after the start |
| `status` | `turn`, `step` (`listen`, `search`, `calc`, `answer`), `text` | What the assistant is doing, in the customer's language |
| `transcript` | `turn`, `text`, `lang` | What was understood |
| `say` | `turn`, `layer` (`fast` or `deep`), `seq`, `text`, `audio` | One spoken sentence. `audio` is base64 MP3, or `null` if text-to-speech failed. `seq` is 0 for the instant phrase and counts up for the answer |
| `ui` | `turn`, `replace`, `cards` | Pictures for the stage. `replace: true` replaces what is shown |
| `done` | `turn` | The turn is finished |
| `error` | `turn`, `message` | The turn failed; `done` follows |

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

```json
{
  "type": "key_facts", "title": "Selbstbehalt",
  "facts": [{"label": "Anteil", "value": "10 %"}, {"label": "Maximum pro Jahr", "value": "CHF 700"}]
}
```

### `sources`

One small line that names the publishers of the sources used, never a text card.

```json
{"type": "sources", "title": "Quellen", "items": [{"title": "CSS"}, {"title": "BAG"}]}
```

Titles and labels are produced in the customer's language (German, French or English).

## Adding a card type

1. Add its interface to `frontend/src/app/models/protocol.ts` and to the `StageCard` union.
2. Add a component under `frontend/src/app/components/cards/` and register it in `stage-card-host`.
3. Add the type to `RENDERABLE_CARD_TYPES` in `voice-session.service.ts`, otherwise the stage ignores it.
4. Build the card in `backend/main.py` from numbers computed in code, or extend `visual_cards` with a filter for what a model may propose.
