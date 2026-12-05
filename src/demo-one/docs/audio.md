# Audio: listening, speaking, talking over

All of this runs in the browser. The code is in `frontend/src/app/services/`: `voice-session.service.ts`, `audio-playback.service.ts` and `echo-detector.ts`.

## Listening

Speech is detected in the browser with Silero VAD v5 (open weights, run with `onnxruntime-web` through `@ricky0123/vad-web`). It looks at the microphone in 32 ms frames and gives each a speech probability.

| Setting | Value |
| --- | --- |
| Speech starts above | 0.52 |
| Silence below | 0.35 |
| Shortest speech that counts | 280 ms |
| Kept before the first word | 300 ms |
| Shortest utterance sent | 300 ms |
| VAD's own end of speech | 1100 ms of silence (only cleans up; the turn is decided earlier, below) |

The microphone button mutes and unmutes. While muted nothing is analysed or sent.

## When a turn starts: snapshot, hold, commit

The browser decides the end of the caller's turn itself, frame by frame (`trackTurnTaking` in `voice-session.service.ts`). The idea: start thinking at the first pause, start talking only once the turn is confirmed.

| Step | When | Sent |
| --- | --- | --- |
| Snapshot | 300 ms of silence after at least 280 ms of speech | `audio` with `final: false`: the utterance so far, as 16 kHz mono WAV. The server transcribes it at once and the engine may start reading. Nothing is spoken |
| Hint | the snapshot's transcript is ready | the server sends `endpoint {hold_ms}`: 400 ms after a finished question, 900 ms after "und", "aber", "äh" or a number at the end |
| Commit | the silence reaches the hold: `hold_ms` if it has arrived, else 550 ms (300 to 1000 ms) | `commit`. The orb switches to thinking. If the caller said a little more after the snapshot, `audio` with `final: true` and the whole utterance instead |
| Resume | about 100 ms of speech after a snapshot, before the commit | `resume`; a new snapshot follows at the next pause |

If the caller goes on after the commit before any answer was spoken ("Mini Franchise isch 300 … und d Rächnig 1000"), the committed turn is interrupted and everything is sent again as one utterance. Once an answer sentence has arrived, speaking again is a new turn (or a talk-over, below).

On the M4 laptop the speech-to-text takes 1.5 to 2.3 s per question, so the `endpoint` hint usually arrives after the 550 ms default has already committed. On a GPU it arrives in time.

## Fillers

With the harness engine the server sends a pack of short dialect clips per session and dialect (`fillers`), as soon as css-tts has voiced it (in the background, once per dialect; not while css-tts is away): `ack` ("mhm", "jo"), `think`, `calc`, `handover`. For a caller who speaks English or French a pack in that language replaces it, until they speak German again. The browser decodes them once.

| Rule | Value |
| --- | --- |
| Acknowledgement | one `ack` clip 250 ms after the commit unless an answer sentence is already there or the caller is speaking again |
| More | only when the server sends `filler {kind}`, and only if nothing is playing and no answer sentence of the turn has arrived |
| Variety | never the same clip within 3 fillers |
| Caller speaks | a playing filler stops at once |
| Answer arrives | the sentence waits until the filler has ended |

Fillers are not answer text: no captions, not counted in `spoken_ms`, never reported as heard.

## Speaking

The server sends the answer one sentence at a time (`say`), each with its audio: WAV from css-tts in the connection's dialect, in English or in French, or MP3 from ElevenLabs (legacy engine with `TTS=elevenlabs`). The browser decodes them and plays them in order. The captions show `text`, what is spoken (dialect with the harness engine), timed from the length of each sentence's audio: every word gets its moment in proportion to its length, and the current word is highlighted. The Standard German `text_de` of the sentence being spoken is kept in `captionTextDe`. If a sentence arrives without audio (text-to-speech failed, or css-tts was down or busy), the captions still run.

For every sentence the browser reports `playback {turn, seq, kind}` when it starts, ends or is cut, so the engine knows what the caller really heard.

A `cancel` from the server stops the turn's audio at once; see [protocol.md](protocol.md#server-to-browser) for `from_seq` and `reason`.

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

One case keeps everything: the caller only paused, the turn was committed, and they go on while the "Mhm" is audible and no answer sentence has arrived. Once the echo guard accepts that speech, the committed turn is interrupted and the whole utterance is sent again as one (both halves, the part under the "Mhm" included), as in call mode. A sound shorter than about 280 ms never takes the committed turn back, and the echo of the "Mhm" does not count towards those 280 ms once a pause of 300 ms follows it. If the answer's first sentence arrives while the caller is going on, it waits (1.5 s at most) until the echo guard has decided. If the second half ends before the "Mhm" has been silent for the echo margin, it is still dropped and the first half is answered alone.

The same rule covers the intro: speech that begins while the AI notice is being read is kept from the moment the intro has died away.

### Server echo check (second line)

Echo that gets past the browser is real speech, so the server's silence and speech gates let it through. The server therefore remembers every `say` and `intro` it sent with audio (the dialect text and its Standard German `text_de`) until 3 s after the browser reports the sentence `finished` or `interrupted` (or an `interrupt` of its turn), at most 60 s after sending; a `reset` forgets them. Audio is compared with what is remembered at the moment it arrives, not after its transcription. A transcript of at least `ECHO_MIN_WORDS` (6) words of which at least `ECHO_RATIO` (0.7) lie in runs of three or more consecutive words of those texts is treated as no speech: no caption, no answer, the turn ends with `done` as for noise. A turn is never compared with its own answer. The check errs on the caller's side, because a question that gets no answer is worse than an echo that gets one: short transcripts ("Ja", "Warum 300 Franken pro Jahr?") and questions that reuse words or amounts of the answer are kept, so a short tail of Cassie's sentence gets through too. A caller who repeats six or more of Cassie's words in a row within those 3 s is not answered. The log shows `turn N dropped as the assistant's own voice (echo 0.78)`, never the words. `ECHO_RATIO=1.01` switches the check off.

### Talk-over detector

The echo guard only works in pauses. To let the customer cut in mid-sentence, `EchoDetector` compares what the microphone hears with what the app is playing:

1. **Learning.** Both signals are split into frequency bands between 300 Hz and 4 kHz. While the assistant speaks alone, the detector learns for each band how loud its own voice arrives at the microphone. The spoken intro is the first calibration (about 2 s are enough); it keeps adjusting afterwards.
2. **Suspicion.** A band in which the microphone is clearly louder than the echo can be, and louder than the room noise, can only come from someone in the room. Eight such bands together with detected speech for about 100 ms raise a suspicion.
3. **Turn down and check.** The answer is turned down to 30 % (not stopped), so the caller still hears it. The volume is lowered before the detector's reference signal, so the detector keeps comparing with what is really played. Each 32 ms frame with speech (probability ≥ 0.6) and at least 6 bands above echo and noise counts as the caller's voice.
4. **Cut.** After 600 ms of the caller's voice (about two words) the answer is cut and the server is told what had been heard before the suspicion. A "mhm" or "ja" is shorter and never cuts.
5. **No cut.** If no voice comes for 400 ms, the answer goes back to full volume. If it was turned down for 300 ms or more, it goes back 250 ms, so no syllable is lost. Only a check with no voice at all (our own echo) makes the detector stricter in the bands that misled it; a short "mhm" is a real voice and is not sent as a turn.

The same check runs when the caller starts speaking in a pause between answer sentences, and in call mode (where the browser's echo filter removes the echo, so speech alone counts). While the server is still working and nothing plays, speaking cuts the turn at once.

The detector does not measure the echo delay. On a phone the delay varies and frames arrive unevenly, so it compares the microphone with the loudest output of the last 0.8 s in each band. That is coarser but stays correct whatever the delay is. If the page was busy and missed frames, it gives no verdict until the missed echo has passed.

Before the detector is calibrated, the pause between sentences is longer (echo margin plus 200 ms), so the echo guard has room to work. Afterwards it is 120 ms.

| Setting | Value |
| --- | --- |
| Volume while checking | 30 % |
| Voice that cuts | 600 ms |
| Voice frame | speech ≥ 0.6 and ≥ 6 bands above echo and noise (speaker mode) |
| Back to full volume | after 400 ms without voice |
| Repeat after a check | 250 ms, if turned down for ≥ 300 ms |

## What the assistant knows after a cut

When the customer cuts an answer off, the browser sends an `interrupt` message with the words that had been played at full volume (the words of the `say` texts: dialect with the harness engine) and the time spoken in milliseconds (fillers not counted). The word being spoken at that moment does not count as heard. A `playback {kind: "interrupted"}` for the cut sentence goes with it.

The legacy engine then:

- keeps only the heard part of that answer in the conversation, followed by "…";
- tells the next answer how long the assistant had spoken, the last words the customer heard and what they did not hear, with the instruction to treat the rest as never said and not to mention the interruption.

So the assistant neither assumes the customer knows the unheard part nor repeats what they did hear.

## Reading the log

The browser sends short notes to the server, which prints them to its output (`backend/server.log` when started with `restart.sh`) with the time and the prefix `client:`. This is how behaviour on a phone can be read without connecting a debugger.

| Line | Meaning |
| --- | --- |
| `audio: mode=speaker echoMargin=349ms outputLatency=49ms mic="…; echoFilter=false noiseFilter=false gain=false 48000Hz"` | Mode in use, the microphone the browser chose and its settings. `TRACK MUTED` means the system delivers silence |
| `mic: 10 s peak level=-8dBFS max speech=1.00 speech frames=274/312` | For the first minute, every 10 s: loudest level, highest speech probability, frames counted as speech. A peak near -180 dBFS is a silent microphone. A low `max speech` with normal level means the detector does not recognise a voice. `(speech never pauses)` means noise or echo keeps the segment open, so nothing is ever sent |
| `vad: 2300 ms segment sent` | An utterance went to the server whole (`audio final: true`, no snapshot was taken) |
| `vad: 6240 ms turn 1 committed after 550 ms` | A snapshot was confirmed after the hold (`commit`) |
| `turn: caller went on after the commit of turn 3, one utterance` | The caller spoke on before any answer: the turn is sent again whole |
| `fillers: ack=2 think=3` | The filler pack arrived and was decoded |
| `filler: ack be-mhm for turn 1` | A filler was played |
| `vad: … segment ignored (muted / intro still playing / began during the intro)`, `… too short` | Why an utterance was not sent |
| `echo-guard: dropped own-voice segment` | The speech detector heard only the assistant |
| `echo-guard: user speech accepted 425 ms after output` | The customer was accepted in a pause |
| `talk-over: ready (coupling=-31dB/79 bands strictness=+0dB mic=-113dB stalls=0)` | The detector is calibrated. `coupling` is how loud the assistant's voice arrives at the microphone; `stalls` counts moments the page was too busy to listen |
| `talk-over: ducked after 1653 ms (16 bands), checking` | A suspicion; the output is turned down to 30 % |
| `talk-over: confirmed (608 ms of voice), answer cut after 1653 ms` | It was the customer |
| `talk-over: own voice, back to full volume (…)` | False alarm (echo); the answer went on |
| `talk-over: backchannel (220 ms), back to full volume` | A short "mhm" or "ja"; the answer went on |
| `talk-over: last answer peak 0 bands (…)` | Printed with each new utterance: how close the last answer came to a suspicion |

Server-side lines for the same turn: `[turn 3] heard 12 words` (the length only, never the transcript), `plan {…} -> compare` (the routing), `cut after 1653 ms, heard 4 of 31 words` (the interruption), `deep done in 2.9s`.

## Testing without a loudspeaker

- `?echosim=1` in the address mixes the assistant's output into the microphone, 150 ms late, at the given gain. This imitates a loudspeaker next to the microphone in a headless browser.
- `?debug=1` exposes the voice service as `window.__voice`. `window.__voice.beginTalkOverCheck(0)` forces a suspicion while the assistant speaks alone, to check that a false alarm goes back to full volume.
- `?engine=harness&dialect=zh` in the address picks the engine and dialect (also in the DEV sheet).
- Headless Chrome on a Mac reads the fake microphone file only with `--disable-features=AudioServiceSandbox,AudioServiceOutOfProcess`; without it the microphone is silent (-180 dBFS).
- Headless Chrome with `--use-file-for-fake-audio-capture=<file.wav>` plays a recording as the microphone. With a recording that contains a question, a pause and a second sentence, the second sentence talks over the answer.

Checked this way: talking over with simulated echo, echo alone without a false cut, a forced false alarm, a question that begins during the intro. On a real device only one phone was used; the thresholds above are tuned to it and to the simulation.

Protocol v2 (4 Dec 2026), checked in headless Chrome with a fake microphone (two synthetic dialect questions, one with a 0.45 s pause inside), Flix on MLX and a stub engine, in speaker and call mode: snapshot, resume at the inner pause, second snapshot, commit after 550 ms, `ack` filler 200 ms later (a different clip on the next turn), answer, `playback` reports; in speaker mode the second question talked over the answer, which was turned down and cut after 608 ms of voice. Not yet checked on a phone, and not with the real harness engine.
