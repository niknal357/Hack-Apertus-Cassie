# The caller's language from the audio: measurements

What stands behind `demo-one/backend/lang_id.py`: which detector tells German (all Swiss German dialects), French, Italian and English apart, how much audio it needs, and what the rules built on it do on recordings. How the layer works is in [`demo-one/README.md`](../../demo-one/README.md#the-callers-language).

Everything here ran on one Windows PC on the CPU (5 Dec 2026). Nothing was measured on the demo Mac or with a live microphone.

## Result in short

- **Before** (the speech-to-text model picked the language on the first pause of a turn): 19 of 26 test turns were given the caller's language. One of the two French CSS recordings (`03_french_frage03`, 28 s) was decoded as German from start to end. "Oui, exactement." and "Sì, esatto." after a French or Italian question were taken for German ("Sì, esatto." came out as "Ja, genau.").
- **After** (the language layer with a stock Whisper `base` as detector): 23 of 26. The three misses are one-word greetings of about one second ("Bonjour.", "Buongiorno.", "Hello!") at the very start of a conversation. They are answered in German; the first full sentence moves the conversation.
- **Swiss German is not sent elsewhere.** Of 208 Swiss German callers (8 CSS recordings, 200 FHNW clips from 8 dialect regions) none ended a turn in another language, and none of 40 five-turn Swiss German conversations left German. One clip was Italian for its first 1.5 s and German from the 4 s look on.

## Data

None of the audio is in the repository. `fetch.py` builds the manifest.

| Set | Clips | Source |
|---|---|---|
| `css` | 8 Swiss German, 2 French | the CSS challenge recordings |
| `fhnw` | 200 Swiss German, 25 per dialect region | FHNW All Swiss German Dialects Test Set (MIT) |
| `fleurs` | 60 each: German, French, Italian, English | `google/fleurs` test split (CC-BY-4.0), read sentences |
| `elevenlabs` | 16 per language (8 utterances from 0.6 to 14 s, 2 voices) and 5 conversations of 4 turns | synthetic voices, ElevenLabs `eleven_multilingual_v2`. A closed API, used only to make test audio, never at runtime |

Two of the 16 French ElevenLabs clips ("numbers") were spoken in English by the voice. They count as wrong below.

## Which detector (`bench.py`)

Each detector alone, on clips cut to a fixed length. Rule: Dutch, Luxembourgish, Afrikaans and Yiddish count as German, the highest of the four wins. "Swiss German wrong" is the number of CSS and FHNW Swiss German clips given to French, Italian or English.

| Detector | 3 s: right | 3 s: Swiss German wrong | 5 s: right | 10 s: right | 10 s: Swiss German wrong | Clips per length |
|---|---|---|---|---|---|---|
| Whisper `tiny` (stock) | 88 % | 37 of 200 | 97 % | 100 % | 0 of 208 | 442 to 450, all |
| Whisper `base` (stock) | 93 % | 14 of 105 | 99 % | 100 % | 0 of 109 | 185 to 227, a seeded subset |
| Whisper `small` (stock) | 93 % | 9 of 91 | 99 % | 100 % | 0 of 96 | 164 to 200, a seeded subset |
| SpeechBrain VoxLingua107 ECAPA | 97 % | 7 of 200 | 98 % | 99.8 % | 0 of 208 | 442 to 450, all |
| The speech-to-text model's own language scores (Flix) | 95 % | 0 of 40 | not run | 97 % | 0 of 43 | 73 to 76, a seeded subset |

The runs for `base`, `small` and the speech-to-text model were stopped before all clips were through; Whisper `medium` was started and not finished (no row). Every detector is unreliable under 3 s and right at 10 s. That is why the rules below ask for more under 3 s and check again at 10 s.

Why `base`: it runs on faster-whisper, which the backend already installs on every platform, in 75 to 90 ms per look for up to 10 s of audio (430 ms for 25 s; idle CPU, 4 threads). SpeechBrain was a little better at 3 s but needs PyTorch in the backend. The speech-to-text model's own scores are good for German but describe only the audio it decodes: on the first pause, sometimes one second. `tiny` sent too many Swiss German clips elsewhere.

**The window.** Whisper encodes 30 s however short the audio is. A 10 s window gave the same scores in about a third of the time (0.3 s instead of 1.1 s per look while other jobs were running). No padding at all was worse: a 3 s Valais clip fell from 0.97 to 0.29 for German. The detector therefore uses a window of 10 s, or the audio plus one second if that is longer.

## The rules on recordings (`replay.py`, `sweep.py`)

`replay.py` runs clips through the real `lang_id.Layer` with the real detector. Each clip is a new caller. The audio arrives as the browser sends it, as snapshots of the utterance so far (cut at 1.5 s, 4 s and 10.5 s), then the whole utterance. Result file: [`results/replay_whisper-base.json`](results/replay_whisper-base.json), with the scores of every look.

Right language after the last look:

| Set | German | French | Italian | English |
|---|---|---|---|---|
| CSS recordings | 8 of 8 | 2 of 2 | | |
| FHNW Swiss German | 200 of 200 | | | |
| FLEURS | 60 of 60 | 59 of 60 | 60 of 60 | 60 of 60 |
| ElevenLabs | 16 of 16 | 10 of 16 | 12 of 16 | 14 of 16 |

The 12 ElevenLabs misses: clips under one second get no look (5); "Oui, exactement." and "Sì, esatto." as the first thing a caller says (3) and a "Bonjour" and a "Buongiorno" of about one second (2) score below the bar for a look under 3 s; and the two French clips spoken in English. From 1.5 s on ("Combien ça coûte ?") every other clip was right.

How fast the right language is reached (FLEURS, a new caller each): French 43 of 60 at the 1.5 s look and 57 by 4 s; Italian 17 and 48; English 13 and 47; all but one French clip by the end of the utterance.

Conversations (ElevenLabs, 4 turns, one caller): the one-word greeting stays German, the first sentence moves the conversation to French, Italian or English, and the short "yes" after it keeps that language (before: German again). In `conv_switch` a German caller turns to French in the third turn (12.6 s): followed.

**Thresholds** (`lang_id.NEED`). What another language needs before the conversation leaves its language:

| Look | Language still open | Language settled |
|---|---|---|
| under 3 s | 0.90 | cannot change it |
| 3 to 10 s | 0.85 | 0.90 |
| from 10 s | 0.60 | 0.75 |

Going back to German needs 0.15 less. The numbers come from the scores of all looks in the replay:

- Swiss German callers, highest score for another language: 0.78, 0.69, 0.61 at 3 to 10 s (341 looks), 0.05 from 10 s (34 looks). So 0.85 and 0.60. With the first value tried, 0.70, the clip that scored 0.78 English at 4 s was English until its next look.
- Under 3 s (215 looks) the highest were 0.99 (a Valais clip, Italian), 0.81 and 0.75. No bar catches the first; 0.90 lets through one look in 215, and such a look never moves a settled conversation.
- French, Italian and English callers (FLEURS and CSS) reached the bar for their own language in 241 of 269 looks of 3 to 10 s, and in all 162 looks from 10 s on (lowest score 0.69). A caller who misses it at one look is caught at the next.

`sweep.py` replays the saved scores with other values, without running a model. Raising the 3 to 10 s bar from 0.70 to 0.90 did not cost a single right answer after the last look.

## End to end with the real speech-to-text (`e2e.py`)

The 5 ElevenLabs conversations and 6 CSS recordings through the backend's own `IncrementalSTT` and `transcribe` with `Flix-AI/flix-swissgerman-full` (converted for faster-whisper, int8, CPU), once without the layer and once with it. Result file: [`results/e2e.json`](results/e2e.json), with the transcripts.

| | Turns given the caller's language |
|---|---|
| Before | 19 of 26 |
| After | 23 of 26 |

The snapshots are cut at fixed times, not at pauses as in the browser, so words at a cut can be broken or doubled in both runs. Forced to French, Italian or English, the Swiss German fine-tune still wrote usable text in that language.

## Not measured

- A live microphone, the demo Mac (MLX), background noise, or two people talking.
- Callers who mix languages inside one sentence.
- Standard German spoken by French or Italian speakers, and accents in general.
- The time the layer adds on the Mac. On this PC the detector answers while the speech-to-text encoder is still running.

## Run it

```
python fetch.py                        # manifest; needs the audio under LANG_ID_ROOT/research (see the file)
python bench.py prep                   # cut the clips
python bench.py run whisper-base       # also whisper-tiny, whisper-small, speechbrain, flix-head
python bench.py analyze                # results/summary.json
python replay.py --detector whisper-base
python sweep.py results/replay_whisper-base.json
LOCAL_STT_MODEL=<folder or repo id> python e2e.py
```

`results/probs_*.jsonl` (the raw scores of `bench.py run`, 3.5 MB) are not committed; `results/summary.json` is made from them.
