# Audio: listening, speaking, talking over

All of this runs in the browser. The code is in `frontend/src/app/services/`: `voice-session.service.ts`, `audio-playback.service.ts` and `echo-detector.ts`.

## Listening

Speech is detected in the browser with Silero VAD v5 (open weights, run with `onnxruntime-web` through `@ricky0123/vad-web`). It looks at the microphone in 32 ms frames and gives each a speech probability.

| Setting | Value |
| --- | --- |
| Speech starts above | 0.52 |
| Speech ends below | 0.35, held for 750 ms |
| Shortest speech that counts | 280 ms |
| Kept before the first word | 300 ms |
| Shortest utterance sent | 300 ms |

When an utterance ends, it is encoded as 16 kHz mono WAV and sent to the server as one `audio` message. Nothing is streamed while the customer speaks.

The microphone button mutes and unmutes. While muted nothing is analysed or sent.

## Speaking

The server sends the answer one sentence at a time, each with its MP3. The browser decodes them and plays them in order. The captions are timed from the length of each sentence's audio: every word gets its moment in proportion to its length, and the current word is highlighted. If a sentence arrives without audio (text-to-speech failed), the captions still run.

The speaking rate is set on the server (`TTS_SPEED`, default 1.2, the fastest ElevenLabs allows).

## The two microphone modes

The browser can remove the assistant's own voice from the microphone (echo cancellation). On Android, asking for that switches the phone into call mode: the sound moves to call volume and call routing. So there are two modes, chosen in the DEV sheet under "Audio" and remembered per device:

| | `speaker` ("Lautsprecher normal") | `call` ("Anrufmodus") |
| --- | --- | --- |
| Default on | Phones | Laptops and PCs |
| Echo cancellation, noise suppression, gain control | Off | On (done by the browser) |
| Sound | Normal loudspeaker at media volume | Android: call volume and routing. Laptop: unchanged |
| Telling the two voices apart | Done by the app, see below | Done by the browser |
| Talking over the assistant | Works through the echo detector | Works directly |

A laptop has no call routing, and its far-field microphone needs the browser's filters, so it starts in `call`. In `speaker` mode one laptop never produced an utterance although its microphone delivered sound. The exact cause was not determined; the log lines below were added to find it.

A tap on the stage interrupts the assistant in every mode.

## Telling the assistant's voice from the customer's (speaker mode)

Without echo cancellation the microphone hears the assistant through the loudspeaker, and the speech detector reports it as speech. Two mechanisms deal with that.

### Echo guard

A speech segment that starts while the assistant is audible is marked as suspect. It becomes a customer utterance only if clear speech (probability at least 0.6 for about 100 ms) goes on after the assistant has been silent for longer than the echo margin. The echo margin is the device's output delay plus 300 ms. Only the part from that point on is kept, plus about 190 ms before it. A suspect segment that never clears is dropped as the assistant's own voice.

The same rule covers the intro: speech that begins while the AI notice is being read is kept from the moment the intro has died away.

### Talk-over detector

The echo guard only works in pauses. To let the customer cut in mid-sentence, `EchoDetector` compares what the microphone hears with what the app is playing:

1. **Learning.** Both signals are split into frequency bands between 300 Hz and 4 kHz. While the assistant speaks alone, the detector learns for each band how loud its own voice arrives at the microphone. The spoken intro is the first calibration (about 2 s are enough); it keeps adjusting afterwards.
2. **Suspicion.** A band in which the microphone is clearly louder than the echo can be, and louder than the room noise, can only come from someone in the room. Eight such bands together with detected speech for about 100 ms raise a suspicion.
3. **Mute and check.** The output is paused at once. After the echo has died away (echo margin plus 100 ms) the app listens: if speech continues above the room noise for about 130 ms, the customer really spoke. The answer is cut and the server is told what had been heard.
4. **False alarm.** If no voice follows, it was the assistant's own echo. The answer resumes 250 ms before the point where it stopped, so no syllable is lost, and the detector becomes stricter in the bands that misled it.

The detector does not measure the echo delay. On a phone the delay varies and frames arrive unevenly, so it compares the microphone with the loudest output of the last 0.8 s in each band. That is coarser but stays correct whatever the delay is. If the page was busy and missed frames, it gives no verdict until the missed echo has passed.

Before the detector is calibrated, the pause between sentences is longer (echo margin plus 200 ms), so the echo guard has room to work. Afterwards it is 120 ms.

## What the assistant knows after a cut

When the customer cuts an answer off, the browser sends an `interrupt` message with the words that had been played up to the mute and the time spoken in milliseconds. The word being spoken at that moment does not count as heard.

The server then:

- keeps only the heard part of that answer in the conversation, followed by "…";
- tells the next answer how long the assistant had spoken, the last words the customer heard and what they did not hear, with the instruction to treat the rest as never said and not to mention the interruption.

So the assistant neither assumes the customer knows the unheard part nor repeats what they did hear.

## Reading the log

The browser sends short notes to the server, which prints them to its output (`backend/server.log` when started with `restart.sh`) with the time and the prefix `client:`. This is how behaviour on a phone can be read without connecting a debugger.

| Line | Meaning |
| --- | --- |
| `audio: mode=speaker echoMargin=349ms outputLatency=49ms mic="…; echoFilter=false noiseFilter=false gain=false 48000Hz"` | Mode in use, the microphone the browser chose and its settings. `TRACK MUTED` means the system delivers silence |
| `mic: 10 s peak level=-8dBFS max speech=1.00 speech frames=274/312` | For the first minute, every 10 s: loudest level, highest speech probability, frames counted as speech. A peak near -180 dBFS is a silent microphone. A low `max speech` with normal level means the detector does not recognise a voice. `(speech never pauses)` means noise or echo keeps the segment open, so nothing is ever sent |
| `vad: 2300 ms segment sent` | An utterance went to the server |
| `vad: … segment ignored (muted / intro still playing / began during the intro)`, `… too short` | Why an utterance was not sent |
| `echo-guard: dropped own-voice segment` | The speech detector heard only the assistant |
| `echo-guard: user speech accepted 425 ms after output` | The customer was accepted in a pause |
| `talk-over: ready (coupling=-31dB/79 bands strictness=+0dB mic=-113dB stalls=0)` | The detector is calibrated. `coupling` is how loud the assistant's voice arrives at the microphone; `stalls` counts moments the page was too busy to listen |
| `talk-over: muted after 1653 ms (16 bands), checking` | A suspicion; the output is paused |
| `talk-over: confirmed, answer cut after 1653 ms` | It was the customer |
| `talk-over: own voice, resumed (…)` | False alarm; the answer went on |
| `talk-over: last answer peak 0 bands (…)` | Printed with each new utterance: how close the last answer came to a suspicion |

Server-side lines for the same turn: `[turn 3] heard 12 words` (the length only, never the transcript), `plan {…} -> compare` (the routing), `cut after 1653 ms, heard 4 of 31 words` (the interruption), `deep done in 2.9s`.

## Testing without a loudspeaker

- `?echosim=1` in the address mixes the assistant's output into the microphone, 150 ms late, at the given gain. This imitates a loudspeaker next to the microphone in a headless browser.
- `?debug=1` exposes the voice service as `window.__voice`. `window.__voice.beginTalkOverCheck(0)` forces a suspicion while the assistant speaks alone, to check that a false alarm resumes.
- Headless Chrome with `--use-file-for-fake-audio-capture=<file.wav>` plays a recording as the microphone. With a recording that contains a question, a pause and a second sentence, the second sentence talks over the answer.

Checked this way: talking over with simulated echo, echo alone without a false cut, a forced false alarm, a question that begins during the intro. On a real device only one phone was used; the thresholds above are tuned to it and to the simulation.
