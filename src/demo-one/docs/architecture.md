# Architecture

## Parts

```mermaid
flowchart LR
  subgraph Browser["Browser (Ionic Angular)"]
    VAD["Speech detection<br/>Silero VAD"]
    VS["Voice session<br/>turns, captions, talk-over"]
    PB["Audio playback<br/>sentence queue"]
    UI["Orb, captions, picture cards"]
  end
  subgraph Backend["Python service (FastAPI, main.py)"]
    WS["WebSocket /ws<br/>one session per connection"]
    FAST["Fast layer<br/>instant phrase, routing"]
    DEEP["Deep layer<br/>answer, pictures"]
    CALC["Calculations in code"]
    KB["Knowledge base<br/>28 passages"]
  end
  STT["Speech-to-text<br/>Whisper, open weights, local"]
  TTS["Text-to-speech<br/>css-tts (Qwen3-TTS)"]
  LLM["Language model<br/>Apertus v1.5 8B / 70B<br/>or Claude (stand-in)"]

  VAD --> VS
  VS <--> WS
  VS --> PB
  VS --> UI
  WS --> FAST
  WS --> DEEP
  DEEP --> CALC
  DEEP --> KB
  WS --> STT
  WS --> TTS
  FAST --> LLM
  DEEP --> LLM
```

- **Browser:** captures the microphone, decides when an utterance starts and ends, sends it as a 16 kHz mono WAV, plays the answer sentence by sentence and draws the pictures. It never calls a model or a speech service itself.
- **Python service:** one file, `backend/main.py`. It also serves the built frontend, so one address is enough.
- **Text-to-speech:** both engines use the local css-tts voice (Qwen3-TTS), which speaks in the connection's dialect (`dialect.py`, `bridge.CssTTS`). The harness engine, the default, sends a call's sentences to css-tts one at a time, in order; a sentence css-tts cannot voice (down, busy or too slow) goes out as a caption only, with a log line, and no other voice stands in. `TTS=elevenlabs` gives the legacy engine the ElevenLabs voice instead.
- **Speech-to-text:** an open Whisper model that runs inside the Python service by default. `STT=elevenlabs` uses the ElevenLabs cloud instead.
- **Outside services:** text-to-speech and the language model. Only the Python service talks to them.

The CSS stack has a Java backend between browser and Python service. The prototype has it: [`src/voicebot-api`](../../voicebot-api/README.md) serves the page and passes the WebSocket on, and this service is the pipeline behind it (`./start.sh`). The picture below shows the service on its own, as the first demo ran it and as `DIRECT=1 ./start.sh` still does.

## One turn, step by step

```mermaid
sequenceDiagram
  participant U as Customer
  participant B as Browser
  participant S as Python service
  participant M as Models and speech

  U->>B: speaks
  B->>S: audio (WAV)
  S->>M: speech-to-text
  S-->>B: transcript
  par fast layer
    S->>M: small model: one thinking phrase
    S-->>B: say (layer fast) with audio
  and deep layer
    S->>M: small model: route the request (JSON)
    Note over S: check the amounts, calculate in code
    S-->>B: ui (calculation or comparison chart)
    S->>M: large model: spoken answer, streamed
    S-->>B: say (layer deep), one message per sentence
    S->>M: large model: propose a picture (only for plain answers)
    S-->>B: ui (picture), if one helps
  end
  S-->>B: done
```

1. **Listen.** The browser sends the utterance. The service transcribes it; the detected language becomes the answer language (German, French, Italian or English; Swiss German is answered in Standard German).
2. **Fast layer.** The small model produces one short phrase of someone thinking aloud ("Moment, da muss ich kurz überlegen."). It runs in parallel with everything else, so the customer hears something within about a second.
3. **Route.** The small model returns a JSON object with the action and any amounts it found.
4. **Calculate.** For a bill or a franchise comparison the numbers are computed in code and the picture is sent straight away, before the spoken answer.
5. **Answer.** The large model gets the persona, all passages, the action, today's deadlines and what the fast layer already said. Its output is streamed, cut into sentences, and each sentence is turned into speech and sent as soon as it is ready.
6. **Picture.** For a plain answer, a second call to the large model may propose one picture. It is filtered in code (see below) and often dropped: most answers need none.
7. **Done.** The turn is added to the conversation (the last 12 entries are sent to the models).

A new utterance, a tap or talking over the assistant cancels the running turn at once.

## Routing

| Action | When | What follows |
| --- | --- | --- |
| `smalltalk` | Greeting, thanks | Only the fast layer speaks |
| `answer` | A question about the topic | Answer from the sources; a picture if it helps |
| `calculate` | A bill amount and a franchise were named | Calculation in code, bar chart, spoken in finished sentences without the large model |
| `clarify` | An amount is missing or the question is unclear | Exactly one short question back |
| `compare` | "From which costs is which franchise worth it?" | Comparison in code, line chart, spoken in finished sentences without the large model |
| `recommendation` | "Which franchise should I take?" | No personal recommendation: neutral factors in fixed sentences, the comparison chart, a next step. Asked again: the comparison |
| `handover` | Personal data, an individual case, out of scope | Points to myCSS or CSS customer service |

The router is a small model, so code corrects it where it matters:

- `smalltalk` becomes `answer` when the utterance is longer than 8 words, mentions the topic or asks to see something. Otherwise the customer would hear "let me think" and then nothing.
- A question that compares franchise levels by cost is routed to `compare` by a pattern match even if the model said `answer`. A short "show me" right after a comparison shows the chart again.
- `calculate` without a bill amount and a franchise becomes `clarify`. `clarify` becomes `calculate` when both amounts were said, unless the customer does not know how much of the franchise is still open.
- Emergencies, changing the franchise and cost sharing in a pregnancy never reach the router: they get fixed sentences from `replies.py`.
- A franchise that does not exist ("3,5 Franken" from speech recognition) is asked about, never calculated with.
- The utterance is wrapped as "Route this customer utterance …". Without that the small model sometimes continued the conversation and returned no JSON.

## Calculations

Both live in `backend/main.py` and use no model.

**A bill** (`calculate`): the customer pays the part of the bill that still falls under the franchise, then 10 % of the rest as co-payment, up to the yearly maximum of CHF 700 (CHF 350 for children). The insurer pays the remainder. Example: bill CHF 1000, franchise CHF 300, nothing used yet → CHF 300 + CHF 70 = CHF 370.

**Franchise comparison** (`compare_franchises`): for each franchise level,

```
yearly cost = extra premium compared with the highest level
            + min(health costs, franchise)
            + min(10 % of the rest, 700)
```

- Default levels are 300, 1500 and 2500; up to four adult levels the customer names are used instead.
- If the customer names their own yearly premium difference, it is used. Otherwise the legal maximum discount is assumed: 70 % of the difference to the ordinary franchise (passage `kb-praemie-02`). That is the most favourable case for a high franchise, and the chart says so.
- The cheapest level is found for every franc of yearly health costs from 0 to 12'000; the change-over points are rounded to CHF 10. With the default levels the break-even is about CHF 2'010.
- The result is spoken in finished sentences from `calc_speech.py`. Given the same facts as a table or as plain sentences, the 70B model still said them the wrong way round.

## Pictures

There are two sources:

1. **From a calculation.** `calc_cards` builds the bill bar and two progress meters; `compare_cards` builds the line chart. Every number comes from the calculation.
2. **Proposed by the model.** For a plain answer the large model may propose one of: a worked example (bill and franchise, then calculated in code), a flow of two to four steps, or two to four key figures.

A proposal is filtered by `visual_cards` before it reaches the screen:

- A figure that does not appear in the knowledge base is dropped; in a flow it discards the whole picture.
- A worked example must use a real franchise level and a round bill amount; its numbers are then calculated in code.
- Labels are cut to a few words. The screen is not a second text field, so text cards are not shown at all.
- Only one picture per answer, plus a small line that names the publishers of the sources (BAG, CSS).

If the customer explicitly asks to see something and the model proposes nothing usable, the worked example (CHF 1000 bill, CHF 300 franchise) is shown.

## Rules enforced in code

The persona prompt carries the rules for the answer (only facts from the sources, no arithmetic, no personal recommendation, no medical advice, no personal data, one clarifying question at a time). The full list is in [`hackathon/partners/css/legal-rules.md`](../../../docs/hackathon/partners/css/legal-rules.md). Prompts can be ignored by a model, so these checks run in code as well:

| Rule | Where |
| --- | --- |
| An amount used in a calculation must have been said by the customer in this conversation; anything else the router "found" is dropped | `deep_layer`, `spoken_numbers` |
| Arithmetic is never left to a model, and neither is speaking the result | `calculate`, `compare_franchises`, `calc_speech.py` |
| An emergency gets 144 (or 143 in a crisis) first and no talk about costs. The small model checks every turn, the large one confirms, keywords are the safety net | `Session.alarm`, `replies.emergency` |
| What is still possible for changing the franchise comes from today's date | `replies.change_reply`, `replies.deadlines` |
| Figures in pictures must exist in the knowledge base | `_amount`, `visual_cards` |
| The instant phrase may not state facts or numbers, promise a lookup, ask for personal data, or run long; otherwise a fixed phrase is said instead | `fast_layer`, `RISKY_ACK`, `THINKING` |
| The instant phrase is not repeated within a conversation | `fast_layer` |
| The synthetic sample bill ("Lea") is only given to the model when the customer talks about it, so it cannot be mistaken for the customer's own bill | `deep_layer`, `SAMPLE_REF` |
| After the customer cut an answer off, the unheard part is removed from the conversation | `note_interrupt`, see [audio.md](audio.md#what-the-assistant-knows-after-a-cut) |
| The AI notice is spoken and shown at every start | `hello` / `intro` messages |

What is **not** checked in code: whether each spoken sentence is supported by the sources. That relies on the prompt.

## Knowledge base

`backend/knowledge/passages.json` holds 28 short passages written on 4 Dec 2026 from public sources (BAG, CSS, ch.ch, FMH, fedlex), each with id, language, title, publisher, link and the year its figures apply to. All passages are placed in the prompt on every turn; there is no retrieval step. This fits because the topic is narrow and the passages are short.

## Model access

`llm_stream` and `llm_text` hide the difference between the two modes. Apertus is called through an OpenAI-compatible chat endpoint (`LLM_BASE_URL`), Claude through the Anthropic SDK. Each mode has a `fast` and a `deep` model. The mode is chosen per connection with the `config` message.

## Frontend structure

| Part | File | Job |
| --- | --- | --- |
| Voice session | `services/voice-session.service.ts` | WebSocket, microphone and speech detection, turns, captions, talk-over, state for the screen (Angular signals) |
| Audio playback | `services/audio-playback.service.ts` | Decodes each sentence, plays them in order, can pause and resume, knows how much was played |
| Echo detector | `services/echo-detector.ts` | Tells the customer's voice from the assistant's own voice in the microphone |
| App shell | `app.ts`, `app.html`, `app.scss` | Screen layout, intro sequence, start screen |
| Components | `components/` | Orb, caption strip, picture cards, DEV sheet |
| Types | `models/protocol.ts` | Message and card types shared with the backend by convention |
