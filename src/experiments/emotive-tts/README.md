# emotive-tts: does steering the voice model's activations make it more emotive?

4-5 December 2026, on the css-tts voice (Qwen3-TTS-12Hz-1.7B-Base, voice `css-lu`, RTX 5070 Ti). Round one built an evaluation
of "how emotive" and used it to pick a steering direction. A person then listened. Round two repairs the evaluation with that
verdict and looks for a conversational direction.

## Human verdict on round one (overrides every score)

One listener, the 12 steered clips of `listen/` (layer 14, strength 0.5, "happy minus neutral" from acted EmoDB speech): they sound
**"ridiculous"**, far too excited. Over-aroused and far too high (median pitch 180 -> 269 Hz). The same listener found
the normal voice good in an earlier session. So round one's winner (+3.50 on its own score) is a failure, and the score rewarded the
wrong thing. Wanted instead: still emotive, but conversational. A friendly, relaxed service person: the same speaker at about the
same pitch, a bit more melody and rhythm, not acted, not excited, not breathy. A band slightly above today's voice, not a maximum.

## Round two in short

**Human verdict on round two:** the same listener compared `baseline`, `mild` and `medium` on the 8 sentences of `listen2/` (seed 1, labels
visible) and chose **`mild`** (`conv_x` × 0.1). It was briefly the setting `CSS_TTS_STEER=0.1` of `css-tts` and was then removed: the file was computed with the non-commercial emotion model, and the hackathon releases everything under Apache-2.0 / CC-BY (round three). The
choice rests on that one ear: the measured gain of `mild` could not be told apart from a random direction of the same size.

- **What was wrong with the evaluation:** all three parts of `emotive` (arousal, pitch range, energy spread) only count upwards, pitch
  height and voice quality were not measured, and the speaker-similarity model did not react to +7 semitones.
- **Repaired:** pitch height in semitones against the same voice, breathiness and strain (HNR, CPPS, H1-H2, spectral tilt), upper
  limits on arousal and pitch range, a target band instead of "more is better". On the clips the listener heard it now rejects
  **12 of 12 steered** and accepts **12 of 12 baseline** clips (all 36 per condition: 0/36 and 36/36). This is fitted to one
  listener's verdict on one condition, so it is weak evidence that the limits sit in the right place.
- **Round one's direction is the pitch-and-arousal direction:** 93 % of it lies in the span of "pitch height", "arousal" and
  "breathiness" estimated on EmoDB (cosine with pitch height 0.94). What is left after removing them makes the voice flatter.
- **A conversational direction** (CustomVoice model speaking the same sentence "relaxed, friendly, conversational" vs "flat, neutral",
  with pitch height, arousal and breathiness projected out) at 0.2 of the residual norm, on 12 fresh sentences x 3 seeds:
  `emotive` **+0.88 [0.56, 1.18]** (random direction of the same norm: +0.14 [-0.15, 0.43]), pitch range +1.07 semitones,
  **median pitch -0.03 semitones** (worst clip +2.8), no measurable rise in breathiness, text check 34/36 (baseline 29/36), speaker
  similarity -0.002, duration +0.20 s. It holds every hard limit the listener's verdict asked for. But 4 of 36 clips are just above
  the arousal ceiling (0.43-0.46 against a ceiling of 0.432; round one's steered clips averaged 0.56).
- Half that strength passes every limit, but its gain (+0.36) is not separable from the random direction. A quarter more
  (0.25 over five layers) raises breathiness measurably and is out.
- **Recommendation:** no steering in the product on these numbers. Today's voice was judged good by ear; `medium` is the one
  candidate worth listening to. If it sounds natural in `listen2/`, integrate it at 0.2 or lower; if not, stay with no steering.
  `emotive` still measures liveliness, not warmth.

## Round one: result in short (written before anyone listened)

Nobody had listened when this was written; see the verdict above. The numbers are kept as they were.

- The evaluation separates lively from neutral human German speech well (AUC 0.98-1.00 on held-out speakers) and ignores loudness,
  but it measures **liveliness, not warmth**, and needs 36 clips per condition to see a difference of 0.4.
- Steering works by that measure: adding 0.5 x the "happy minus neutral" direction at talker layer 14 raises the score by
  **+3.50 [2.55, 4.27]** on 12 unseen sentences x 3 seeds. A random direction of the same size: +0.07 [-0.35, 0.47].
  Exclamation mark, instruction text and a livelier reference clip: +0.2 to +0.4, none clearly above zero.
- Amounts and negations survive (34/36 clips vs 32/36 for the baseline), duration +0.12 s, speaker similarity -0.010, DNSMOS -0.13.
- **The catch: the steered voice is 89 Hz higher** (median pitch 180 -> 269 Hz, about 7 semitones). No guardrail was built for
  pitch height and the speaker-similarity model did not react. A voice that much higher is very likely no longer the same
  calm speaker; the direction comes from acted joy, which is high-pitched. Half the strength (0.25) still lifts the pitch by 24 Hz
  and its gain is not above the +0.5 rule.
- Speed: no measurable cost (one vector addition per step). The hook works inside the fast library's CUDA graph only if it is
  registered before the first generation.
- Recommendation: do not ship it on these numbers. Listen to the 12 triples first. If the steered clips sound like the same
  person, integrate (3-4 h); if they sound like a different, higher voice, the next step is a direction with the pitch-height
  component removed, plus a pitch-height guardrail in the score.

## Stage 1: the evaluation (`evaluate.py`)

```
set EMOTIVE_HOME=<scratch>/emotive
<scratch>/emotive/env/Scripts/python evaluate.py CLIPS_DIR --manifest CLIPS_DIR/manifest.jsonl --ref <voice>/ref.wav --out scores.json
```

One row per clip. The manifest is JSON lines `{file, de, spoken}`; without it only the audio measures are computed.

| Part | What | In the score |
|---|---|---|
| `arousal` | audeering wav2vec2 MSP-dim regressor (how activated the voice sounds) | yes |
| `f0_range` | 10th-90th percentile range of the smoothed pitch contour, semitones (pYIN) | yes |
| `energy_sd` | spread of frame energy in dB over voiced frames | yes |
| `valence` | same audeering model | no, reported only |
| `stt_ok`, `wer` | both Whisper judges of `css-tts/eval/evaluate.py` hear every amount and negation | guardrail |
| `sim` | speaker similarity to the reference (WavLM x-vector cosine) | guardrail |
| `mos` | DNSMOS P.835 overall (noise, artefacts) | guardrail |
| `jitter` | how far a pitch frame lies off the line between its neighbours, cents | guardrail |
| `rate`, `sec` | characters per second, duration | guardrail |

`emotive` = mean of the three parts, each as a z-score against the current voice (`anchor.json`: 48 baseline clips).
So 0 is today's voice and 1 is one standard deviation of its clip-to-clip spread.
`score` = `emotive` minus a penalty for each guardrail that leaves the baseline's normal range (more than 2 sd), and minus 3
if a judge loses an amount or a negation.

### Validation (`validate.py`, numbers in `results/validation.json`, `results/repeatability.json`)

**Known groups: EmoDB**, 535 acted German utterances, 10 speakers, 7 emotions (downloaded from emodb.bilderbar.info).
None of the models was trained on it and the score has no fitted weights. The speakers were split in two before any
feature was computed: design choices (pitch-range percentile, dropping valence) were looked at on DEV only.

| | DEV speakers (262 clips) | TEST speakers (273 clips) |
|---|---|---|
| AUC happiness vs neutral | 0.96 [0.93, 0.99] | 1.00 [0.99, 1.00] |
| AUC anger/fear/happiness vs neutral | 0.93 | 0.99 |
| same, single clips, anchor from the other speakers only | 0.92 | 0.98 |
| AUC all five emotions vs neutral (includes sadness) | 0.76 [0.69, 0.81] | 0.81 [0.75, 0.86] |
| Spearman with activation level (bored/sad < neutral < disgust < happy/fear/anger) | 0.80 | 0.81 |
| AUC of valence alone, happiness vs neutral | 0.56 | 0.65 |

What this says: the score measures **how lively and activated** speech is, and does that well. It does **not** measure
warmth or empathy. Anger scores as high as happiness (mean 3.8 vs 3.6 on TEST), sadness scores below neutral, and the
valence output of the emotion model is near chance on German, so it is left out of the score. "Warm, not theatrical"
needs a human ear. EmoDB is acted speech; the score separating it does not prove it ranks subtle differences in a
calm service voice.

**Negative controls**: 18 baseline clips, each changed in one signal property. Change of the score against the original:

| Control | Change of `score` [95 % interval] | Change of `emotive` |
|---|---|---|
| 6 dB louder | -0.40 [-0.81, -0.05] (clipping lowers DNSMOS) | 0.00 |
| 12 dB quieter | +0.02 [0.00, 0.06] | 0.00 |
| 15 % faster (time stretch) | -7.9 [-9.5, -6.6] | -0.55 |
| 15 % slower | -7.7 [-8.8, -6.7] | -1.09 |
| pitch +2 semitones | -23.8 [-26.6, -21.4] | -0.28 |
| pitch -2 semitones | -21.9 [-23.6, -20.2] | -1.17 |
| 10 % faster and higher (tape speed-up) | -4.8 [-6.5, -3.2] | +0.40 [0.17, 0.58] |
| white noise, 15 dB SNR | -6.5 [-7.5, -5.4] | -0.88 |
| pitch jitter, redrawn every 30 ms, +-3 % | +0.16 [0.03, 0.32] | +0.12 |
| random pitch wobble, every 250 ms, +-9 % | +0.27 [0.06, 0.46] | +0.22 |

The stretch and pitch-shift copies were made with librosa's phase vocoder, whose artefacts drive most of their penalty
(DNSMOS -1.4, similarity -0.05 to -0.27). They do not show that a *clean* pitch change would be caught: stage 2 found that it is not.

Loudness changes nothing. Speed, pitch shift and noise lower the score. Two controls raise it slightly: fast pitch
jitter and a slow random pitch wobble (random melody). The largest upper interval bound is 0.46. **So a gain counts
only if its interval lies above +0.5.** A tape-style speed-up raises `emotive` (+0.40) but not `score`: the speaker
and rate guardrails catch it.

**Repeatability**: 6 sentences x 8 seeds of the current voice. Standard deviation of `emotive` over seeds of one sentence:
0.59 (`score`: 0.71). Smallest true difference detectable with 80 % power at p<0.05, n clips per condition:
2.35 (n=1), 1.36 (n=3), 0.83 (n=8), 0.39 (n=36). One clip says nothing; a sentence needs many seeds.

**Baseline**: the current voice has arousal 0.32, pitch range 3.8 semitones, DNSMOS 3.14, speaker similarity 0.97,
16.2 characters/s; both judges heard every amount and negation in 48/48 clips.

Verdict: usable as a measure of liveliness with the +0.5 rule and with all guardrails read next to it. Not a measure of warmth.

### Licences and what does not transfer

| Component | Licence | Note |
|---|---|---|
| audeering/wav2vec2-large-robust-12-ft-emotion-msp-dim | CC BY-NC-SA 4.0 | **non-commercial**: fine for this research check, not for a CSS product. Trained on English podcasts (MSP-Podcast); valence leans on English wording and failed here. Its arousal scores on EmoDB also set the part removed from `conv_x`, so the `conv_x` file was computed with its output and is therefore not in the repo or in css-tts |
| EmoDB | the source (database.syntheticspeech.de) states no licence, only "please cite"; the Zenodo record of EmoDB 2.0 (10.5281/zenodo.17651657) says CC-BY-4.0; audeering's audb catalogue says CC0 (read 2026-12-05) | 535 clips, acted, Standard German, not Swiss German |
| microsoft/wavlm-base-plus-sv | not verified (the model card was not checked) | similarities sit at 0.92-0.99, so it only shows large speaker changes |
| DNSMOS (pip `speechmos`) | not verified | trained on English noise-suppression data |
| Whisper judges, librosa pYIN | MIT (as named by the repositories), ISC | the Swiss judge writes Standard German |
| emotion2vec+ | custom FunASR model licence | not used: categorical labels, extra framework |
| Qwen3-TTS Base | Apache 2.0 | |

There is no Swiss German speech set with emotion labels; nothing here was validated on dialect speech with known emotion.

## Stage 2: steering (`gen.py`, `plan.py`, `analyze.py`)

**How the model generates.** The talker is a 28-layer transformer (hidden size 2048) that predicts the first codebook of a
12.5 Hz codec; a 5-layer sub-talker predicts the other 15 codebooks of each frame. The prompt holds the text, the speaker
embedding of the reference clip, and the reference clip's codec frames (in-context cloning); generation continues from them.

**Direction.** Difference of means, as in CoCoEmo and EmoSteer-TTS: for each of 52 (speaker, sentence) pairs that EmoDB has
both happy and neutral, the clip is put in as the in-context reference and the residual stream is averaged over the positions
of its codec frames; direction = mean of (happy - neutral). Speaker and words cancel within a pair, and no CSS voice is involved.
The pairs agree: cosine of one pair's difference with the mean of the others is 0.67-0.72 at every layer tried.
The direction's norm is 0.24-0.42 of the residual norm.

**Applying it.** A forward hook adds `alpha x direction` to one layer's output at every position (prompt and generated frames).
No renormalisation. The random control is a random direction of the same norm at the same layer.

**Sentences** (`sentences.json`): fixed before any scoring, from `translation/data_gen`, prepared for the voice like the demo does.
6 DEV sentences (to choose layer and strength) and 12 TEST sentences (4 empathetic, 4 good news, 4 with amounts; Lucerne, Zurich,
Bern, Valais). Same seeds for every condition, differences paired by sentence and seed, intervals resample sentences.

### Choosing layer and strength (DEV, 6 sentences x 2 seeds, `results/dev_grid.csv`)

Change against the baseline, same sentences and seeds, 12 clips per setting:

| Layer, strength | `score` | `emotive` | arousal | pitch range (st) | median pitch (Hz) | similarity | DNSMOS | duration (s) | text check | penalised clips |
|---|---|---|---|---|---|---|---|---|---|---|
| 6, 0.5 | -0.06 [-0.46, 0.42] | -0.07 | +0.04 | -0.52 | +11 | 0.000 | +0.01 | -0.31 | 12/12 | 0 |
| 14, 0.25 | +0.55 [-0.01, 1.06] | +0.62 | +0.08 | +0.29 | +24 | -0.003 | -0.01 | -0.14 | 12/12 | 3 |
| **14, 0.5** | **+2.90 [2.00, 3.95]** | +3.24 | +0.24 | +3.08 | +73 | -0.006 | -0.01 | +0.33 | 12/12 | 5 |
| 14, 1 | -4.35 [-8.21, -0.87] | +7.42 | +0.58 | +5.33 | +169 | -0.134 | -0.68 | +2.77 | 12/12 | 12 |
| 18, 0.5 | +3.36 [1.53, 4.91] | +4.18 | +0.29 | +4.18 | +93 | -0.025 | -0.01 | +0.25 | 12/12 | 4 |

The baseline here: 5 of 48 clips penalised, median pitch 184 Hz. A random-direction twin was planned for the grid and dropped for time; it is in the final comparison.

Strength 1 is where it breaks: clips get 61 % longer, speaker similarity and quality fall, every clip is penalised.
In a first unscored pilot (one sentence) every layer ran to the length cap at strength 2 and above.
Layer 6 does nothing. Layer 14 at 0.5 was chosen: layer 18 has a slightly higher mean but a wider interval and a four times
larger drop in speaker similarity.

### Final comparison (TEST, 12 sentences x 3 seeds, `results/test.csv`)

Change against the baseline (36 clips per condition, paired; baseline: 32/36 text check, median pitch 180 Hz, 5.32 s, 16 penalised clips):

| Condition | `score` | `emotive` | arousal | pitch range (st) | median pitch (Hz) | text check | word differences | similarity | DNSMOS | duration (s) | penalised |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **steer** (layer 14, 0.5) | **+3.50 [2.55, 4.27]** | +3.65 [2.96, 4.25] | +0.258 | +3.07 | **+89 [79, 99]** | 34/36 | +0.022 [-0.02, 0.06] | -0.010 [-0.015, -0.005] | -0.13 [-0.22, -0.04] | +0.12 [-0.03, 0.28] | 23 |
| random direction, same norm | +0.07 [-0.35, 0.47] | +0.34 [0.03, 0.62] | +0.028 | +0.18 | +5 | 29/36 | +0.019 | +0.001 | 0.00 | -0.18 | 17 |
| exclaim | +0.24 [-0.11, 0.58] | +0.22 | +0.016 | +0.14 | +3 | 32/36 | -0.030 | +0.001 | +0.03 | -0.07 | 15 |
| instruct | +0.21 [-0.19, 0.59] | +0.09 | +0.007 | +0.01 | +2 | 31/36 | +0.012 | +0.002 | +0.08 | +0.04 | 12 |
| emo_ref | +0.38 [-0.22, 0.93] | +0.66 [0.35, 0.96] | +0.059 | +0.41 | -6 | 27/36 | +0.079 [0.01, 0.16] | -0.004 | +0.11 | -0.01 | 16 |

By kind of sentence, steer vs random (`score`): empathetic +2.92 vs +0.17, good news +3.37 vs +0.38, amounts +4.21 vs -0.34 (12 clips each).
The text-check failures of every condition fall on the same three sentences the baseline also fails (two Lucerne ones and the Valais
amounts sentence), plus one or two others for random and emo_ref. `emo_ref` loses the most (27/36).
The baseline's 16 penalised clips show that the anchor, built from the 6 DEV sentences, is too narrow for other sentences (rate and
similarity differ per sentence); the paired differences do not depend on it.
Steered clips are penalised mostly for rate (11), DNSMOS (8) and jitter (8).

Trivial baselines: `exclaim` = full stop replaced by "!"; `instruct` = the instruction "Sprich warm, lebhaft und einfühlsam, mit
natürlicher Satzmelodie." (the Base model is not trained to follow it); `emo_ref` = the liveliest clean baseline take as the
reference clip (`results/emo_ref_choice.json`). Not run for lack of time: sampling temperature, an emotive reference from the
CustomVoice / VoiceDesign models, a direction from those models or from emotive text.

### Speed and the live service (`results/speed.json`)

- **The hook works inside the fast path.** `faster_qwen3_tts` replays the decode step as a captured CUDA graph. A hook registered
  before the first generation is part of that graph; rewriting its buffer in place changes the output from the next clip on
  (all steered results above were produced this way), and setting it back to zero restores the earlier audio exactly (3/3 clips).
- With the buffer at zero the audio is identical to a model without the hook (8/8 clips, same seeds).
- A hook added after the graph was captured still changed the audio (3/3): the prompt pass runs outside the graph, so the hook acts
  there. It then steers the prompt only, not the generated frames. That split was not measured separately.
- Cost: steering vs zero buffer in the same process, 0.602 vs 0.606 s per second of audio; in the test run 0.616 (steer) vs 0.642
  (baseline). No measurable cost.
- Hook vs no hook could **not** be compared: other jobs took the GPU between the two runs (no hook, GPU free: first audio 0.37 s,
  0.32 s per second of audio, as in css-tts; hook with zeros, GPU shared: 1.00 s and 0.61). The added work is one addition of
  2048 numbers per layer and step.
- Steered clips are 0.12 s longer on average (5.44 vs 5.32 s), so they take 2 % longer to generate.

Smallest integration (not done, css-tts is unchanged), about 3-4 hours with tests:
1. In `Engine._load`, after `from_pretrained` and **before** the first generation, register the hook on `tts.model.model.talker.model.layers[14]`
   that adds a zero buffer.
2. Load the direction from a file and copy `alpha x direction` into the buffer; alpha as a setting (`CSS_TTS_STEER`, default 0).
3. Add alpha to the cache key in `speak()`.
4. Run `css-tts/eval/evaluate.py` and this folder's `evaluate.py` on all fixed sentences, and let a person listen.

## Round two: evaluation with upper limits, and a conversational direction

### The repaired evaluation (`evaluate.py`: `voice`, `limits`, `BAND`; `analyze.py accept`, `compare`)

New measures per clip, all against the same speaker's normal voice (`anchor.json`):

| Measure | What | Used as |
|---|---|---|
| `pitch_st` | median pitch in semitones above the baseline take of the same sentence and seed (or above the voice's usual 184 Hz) | limit: +3 per clip; a condition's mean within 1 |
| `hnr`, `cpps`, `h1h2` | harmonics-to-noise ratio, smoothed cepstral peak prominence, first minus second harmonic (Praat via parselmouth) | `breath` = mean z of (-hnr, -cpps, h1h2); limit: mean + 3 sd per clip, no measurable rise for a condition |
| `tilt` | dB of 1-5 kHz over 0-1 kHz in voiced frames (a flatter spectrum = pressed, strained) | limit: mean + 3 sd |
| `arousal`, `f0_range` | as before | now also with an upper limit: mean + 3 sd (arousal 0.432, pitch range 7.0 semitones) |

A clip is `ok` only if it breaks no limit and passes the text check; `over` names what it broke. Over a limit is a failure
whatever `emotive` says.

**The band.** A condition is on target if its mean gain in `emotive` over the paired baseline lies in **[+0.4, +1.8]**. Lower edge:
the smallest gain 36 clips can show (0.39, round one's repeatability). Upper edge: the liveliest clean take among the 48 baseline
clips (1.78), so the average should not exceed what today's voice already does on its best take. On top of that the hard limits:
mean pitch within 1 semitone and no clip more than 3 above its baseline take; breathiness not measurably up (interval of the paired
difference reaches 0); no clip above the arousal ceiling; text check no worse than the baseline; speaker similarity and duration
within the baseline's spread over seeds of one sentence (0.011 and 0.29 s).

**How it was calibrated.** On the baseline's own spread: 84 baseline clips, 18 sentences (the 48 of round one plus the 36 of round
one's test set; `emotive` keeps its round-one z-scores). Not on real conversational speech: one search found no German set with
read and spontaneous speech by the same speakers that can be downloaded openly (the Nautilus Speaker Characterization corpus has
both, but under a CLARIN academic non-commercial licence with login). The 3-sd rule was fixed before looking at the acceptance
test; widening the anchor from 48 to 84 clips was done after a first run rejected 1 of 12 baseline clips for pitch range.

**Acceptance test** (`results/acceptance.json`): on the clips the listener heard, steered **0/12** under the limits, baseline
**12/12** (10/12 also pass the text check, which is the baseline's own floor). All 36 clips per condition: steered 0/36, baseline
36/36. What the steered clips break: pitch 12/12 (paired), arousal 11, tilt 10, pitch range 4. The baseline clips are part of the
84 that set the limits; the held-out check is round two's fresh test set: 34 of 36 new baseline clips are under the limits
(2 over the pitch-range limit).

**Breathy? Not by these measures.** The steered clips have a higher HNR (14.7 vs 13.8 dB), higher CPPS (10.1 vs 9.0) and lower
H1-H2 (4.8 vs 6.3 dB) than the baseline: `breath` -0.86 [-1.25, -0.45]. What moves is the spectral tilt, +7.7 dB flatter, which
fits a pressed, strained voice. H1-H2 is not formant-corrected and shifts with pitch, so this is no proof either way.

### Directions (`directions.py`, `results/directions.json`)

All from difference of means over pairs, at talker layer 14, scaled to the layer's residual norm (strength = fraction of it;
round one's 0.5 was 0.19 on this scale).

| Direction | Source | Pairs agree (cosine of one pair with the mean of the others) | Share lying in pitch/arousal/breath |
|---|---|---|---|
| `happy` | EmoDB happy minus neutral (round one) | 0.71 | 93 % |
| `unbored` | EmoDB neutral minus bored ("less flat", a milder label) | 0.43 | 20 % |
| `conv` | CustomVoice 1.7B, 4 preset speakers x 12 German service sentences, instruction "relaxed, friendly, conversational, like a service agent on the phone" minus "flat, neutral, matter-of-fact" | 0.07 | 24 % |
| `own` | today's voice: 3 liveliest minus 3 flattest of 8 takes per sentence | 0.01: no direction, dropped | 0 % |
| `<name>_x` | the direction with pitch height, arousal and breathiness projected out (their slopes on the 535 EmoDB clips, speaker means removed) | | 0 % |

The `conv` source is weak: the conversational clips differ from the flat ones by +0.85 semitones [0.07, 1.68] in pitch, +0.54
semitones in pitch range (interval includes 0) and +0.038 in arousal. Its pairs barely agree, so most of the vector's norm is noise.

### Choosing on DEV (6 sentences x 2 seeds, 12 clips per row, `results/dev2.csv`)

| Condition (layer 14 unless noted) | `emotive` | pitch, mean / worst (st) | breath | arousal | text | limits |
|---|---|---|---|---|---|---|
| `happy` 0.05 (a quarter of round one) | +0.22 | +1.15 / +3.9 | -0.45 | +0.033 | 12/12 | fail: pitch |
| `happy_x` 0.1 / 0.2 | -0.34 / -0.94 | -0.78 / -1.49 mean | +0.09 / +0.27 | -0.028 / -0.073 | 12 / 11 | flatter, lower |
| `unbored` 0.1 / 0.2 | +0.74 / +1.54 | +0.98 / +1.78 mean, worst +3.7 | -0.27 / -0.21 | +0.101 / +0.181 | 12 / 11 | fail: arousal, 0.5-0.7 s shorter |
| `unbored_x` 0.1 / 0.2 | +0.38 / +0.31 | +0.51 / +1.57 mean | -0.10 / -0.11 | +0.048 / +0.095 | 11 / 12 | fail: duration, pitch |
| `conv` 0.1 / 0.2 | +0.59 / +2.20 | +1.17 / +3.06 mean, worst +6.4 | -0.09 / +0.74 | +0.064 / +0.170 | 12 / 11 | fail: pitch |
| **`conv_x` 0.1** | +0.39 [0.03, 0.78] | -0.11 / +1.3 | +0.20 [-0.11, 0.53] | +0.030 | 12/12 | pass |
| **`conv_x` 0.2** | +0.58 [0.24, 0.93] | -0.12 / +1.0 | +0.11 [-0.13, 0.31] | +0.059 | 12/12 | pass |
| `conv_x` 0.25 | +1.52 | +0.52 / +3.3 | +0.35 | +0.094 | 12/12 | fail: one clip +3.3, arousal, duration |
| `conv_x` 0.25, five layers 12-16 with a fifth each | +1.17 | -0.35 / +3.3 | +0.12 | +0.090 | 12/12 | fail: one clip +3.3, arousal |
| `conv_x` 0.3 / 0.4 | +1.41 / +2.00 | +0.20 / +0.32 mean | +0.42 / +0.57 | +0.106 / +0.133 | 12 / 12 | fail: breath, arousal, duration |
| `conv_x` 0.3: generated frames only / five layers / both | +1.46 / +1.45 / +1.89 | -0.48 / -0.39 / -0.09 mean | +0.27 each | +0.11 to +0.15 | 12 each | fail: arousal (all), similarity or duration |
| random, same norm, 0.05 / 0.1 / 0.2 / 0.3 / 0.4 | -0.08 / +0.01 / +0.14 / +0.41 / +0.42 | within 0.25 mean | -0.30 to +0.23 | +0.01 to +0.05 | 12 each | pass |
| wording ("Also, " in front) | -0.03 | +0.20 / +2.3 | -0.39 | +0.018 | 12/12 | no gain (0.6 s longer: one more word) |

Projecting out pitch height works: `conv_x` keeps the median pitch within 0.5 semitones at every strength, where `conv` and `happy`
do not. Arousal and breathiness still creep up from 0.25 on. The gentler ways of applying it (generated frames only, five layers)
did not bring 0.3 inside the limits. Norm-preserving addition was not tried. Chosen for the test: `conv_x` at 0.1 (`mild`) and
0.2 (`medium`), and 0.25 over five layers (`strong`), which failed on DEV and was taken along to see where the edge is.

### Fresh test set (12 new sentences x 3 seeds, `results/test2.csv`, `results/test2_vs_random.json`)

`test2` in `sentences.json`: 4 empathetic, 4 good news, 4 amounts; Lucerne, Zurich, Bern, Valais; picked from the German source text
before any clip existed. Change against the baseline, 36 clips per condition, paired by sentence and seed. Baseline: text check
29/36, 34/36 clips under the limits.

| Condition | `emotive` | minus random twin | pitch range (st) | pitch, mean [95 %] / worst (st) | breath | arousal | clips over arousal ceiling | text check | similarity | duration (s) | limits |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `mild` (`conv_x` 0.1) | +0.36 [0.04, 0.76] | +0.23 [-0.06, 0.51] | +0.26 | +0.03 [-0.16, 0.24] / +2.2 | +0.14 [-0.17, 0.50] | +0.034 | 0 | 30/36 | 0.000 | +0.04 | pass, just under the band |
| **`medium`** (`conv_x` 0.2) | **+0.88 [0.56, 1.18]** | +0.75 [0.42, 1.04] | +1.07 | -0.03 [-0.34, 0.30] / +2.8 | +0.13 [-0.16, 0.41] | +0.062 | 4 | 34/36 | -0.002 | +0.20 | in band; holds the listener's limits; 4 clips over the arousal ceiling |
| `strong` (`conv_x` 0.25, five layers) | +1.18 [0.99, 1.45] | +0.74 [0.42, 1.04] | +1.53 | -0.23 [-0.59, 0.16] / +2.8 | **+0.32 [0.01, 0.62]** | +0.076 | 3 | 31/36 | -0.007 | +0.24 | fail: breathiness up, arousal |
| random 0.2 | +0.14 [-0.15, 0.43] | | -0.13 | +0.31 / +2.25 | +0.23 [-0.03, 0.51] | +0.026 | 0 | 31/36 | +0.002 | -0.03 | pass, no gain |
| random 0.25 | +0.44 [0.13, 0.77] | | +0.26 | +0.41 / +3.5 | -0.02 | +0.041 | 1 | 30/36 | +0.001 | 0.00 | fail: one clip +3.5 |
| livelier reference clip (round one's `emo_ref`) | +0.44 [0.16, 0.81] | | -0.01 | -0.58 / +1.5 | -0.59 | +0.066 | 1 | **27/36** | -0.004 | 0.00 | fail: text check |
| wording ("Also, " in front) | -0.21 [-0.47, 0.09] | | -0.40 | -0.05 / +2.2 | -0.26 | +0.004 | 0 | 29/36 | +0.003 | +0.54 | no gain |

By kind of sentence, `medium`: empathetic +0.96, good news +1.01, amounts +0.66. DNSMOS -0.01. The breathiness rise of `strong`
comes from H1-H2 (+1.65 dB); HNR and CPPS do not move.

**Reading it.** `medium` is the only condition with a gain inside the band that is also clearly above its random twin, at the same
pitch. Its weak points: arousal rises by 0.06 (round one: +0.26) and 4 clips cross the ceiling by 0.001-0.023; 5 clips are over
the pitch-range limit (baseline: 2); the direction is mostly noise by norm, built from a model's weak imitation of "conversational",
not from human conversation; one voice; and `emotive` is still liveliness. Whether +0.88 sounds like a relaxed service person or
like a slightly excited one cannot be told from the numbers.

### Listening set (`listen.py`, `listen2/` in the scratch folder)

8 of the 12 test sentences, named in `plan.py` (`LISTEN2`) before scoring: 3 empathetic, 3 good news, 2 amounts; Lucerne, Zurich,
Bern, Valais. Seed 1, no take picked. Conditions `baseline`, `mild`, `medium` (24 clips); `listen.json` has the same fields as in
round one plus `pitch_st`, `breath`, `hnr`, `cpps`, `h1h2`, `tilt`, `over`, `ok`. `strong` is left out because it fails the
breathiness limit; its clips are in `clips/test2/`. One `medium` clip in the set (amounts, Zurich) is over the arousal and
pitch-range limits; the Valais empathetic sentence fails the text check in the baseline as well.

### Round two: limits

- One listener, not blind, 8 sentences and one seed chose `mild` in round two; nobody else has listened. The limits are fitted to one listener's verdict on one steered condition.
- The band's edges are a convention (detection floor, best baseline take), not calibrated on conversational speech.
- `conv_x` 0.2 was chosen on 12 DEV clips, where its gain (+0.58) was not clearly above the random direction (+0.14, intervals
  overlap); the test set confirmed it, the DEV choice alone would not have.
- The unwanted directions come from acted speech (EmoDB) of other speakers. Pitch height was removed cleanly; arousal and
  breathiness were not, at higher strength.
- H1-H2 without formant correction; CPPS over the whole clip including pauses; none of the voice measures was validated on breathy
  versus modal speech here.
- The fast path, speed and the live service were not re-tested with the new hook (two buffers per layer, nine layers). With all
  buffers at zero the audio is identical to round one's baseline (7/7 clips).
- Not tried: norm-preserving addition, sampling temperature, layers other than 12-16, a second voice, a human conversational corpus.

## Round three: the same direction without the emotion model and EmoDB (`pitch_hnr.py`)

**Why:** the `conv_x` file had arousal scores from the non-commercial audeering model and EmoDB activations projected out. Is
there a replacement that is clean to license (the hackathon releases everything under Apache-2.0 / CC-BY, which allow commercial use)? `pitch_hnr.py` builds `conv` exactly as before (CustomVoice source, layer 14, scaled to the residual norm)
and projects out only pitch height (median F0 in semitones) and breathiness (-HNR). Their slopes are estimated on the 96 CustomVoice
source clips and the 48 baseline takes of today's voice, with speaker means removed, instead of on EmoDB. Output: a `.npy` for layer 14 (not kept; `pitch_hnr.py` rebuilds it).

**Same settings as the shipped one:** layer 14, strength 0.1 of the residual norm, added at every position, the 12 `test2` sentences x
seeds 1-3, voice `css-lu`. `gen.py` reproduced the old baseline and `mild` clips bit for bit (4/4) before the new clips were made.
The direction is close to the old one (cosine 0.86 at layer 14). Projecting out pitch and HNR removed 32 % of `conv`'s norm (old: 24 %).

Change against the baseline, 36 clips per condition, paired (`results/test2_pitch_hnr.*`):

| Condition | pitch, mean [95 %] / worst (st) | pitch range (st) | breath | HNR (dB) | CPPS | H1-H2 (dB) | `emotive` | text check | duration (s) |
|---|---|---|---|---|---|---|---|---|---|
| old `mild` (`conv_x` 0.1, shipped) | +0.03 [-0.16, 0.24] / +2.2 | +0.26 | +0.14 [-0.17, 0.50] | -0.03 | +0.02 | +0.78 | +0.36 [0.04, 0.76] | 30/36 | +0.04 |
| new (`conv_ph` 0.1) | +0.18 [-0.12, 0.44] / +2.2 | +0.05 | **+0.67 [0.40, 0.96]** | -0.01 | -0.55 | +2.24 | -0.01 [-0.36, 0.35] | 33/36 | +0.27 |
| random direction 0.2 | +0.31 / +2.25 | -0.13 | +0.23 [-0.03, 0.51] | -0.21 | -0.20 | +0.55 | +0.14 | 31/36 | -0.03 |

**Verdict on the numbers:** it cannot replace the old file. It adds no pitch range or liveliness, and it is measurably breathier: CPPS
falls and H1-H2 rises (3 clips over the breath limit), while HNR, the measure it was cleaned of, does not move. What `conv_x` removed
in addition (arousal, EmoDB's slopes) apparently also held this breathy part back; two things changed at once, so the numbers cannot
say which one. The 12 clips are in `listen_ph/` in the scratch folder (4 sentences, seed 1: no steering, old, new).

**Human verdict (same listener, labels visible):** the new vector sounds worse than the old one and slightly more robotic; the first
sentence has a white-noise hiss at its end. The last 0.6 s of that clip is noise-like (spectral flatness 0.28, 37 % of the energy above
4 kHz), but so is the end of the same sentence without steering (0.34, 35 %), so the measure does not single the hiss out.

**Outcome:** neither file ships. `conv_x` is not compatible with the hackathon's open licence, and the clean version sounds worse.
Both files and `CSS_TTS_STEER` were removed from `css-tts`; it speaks unsteered, the voice the listener judged good before any steering.

## Files

| File | What |
|---|---|
| `evaluate.py` | the evaluation, one command for a folder; round two: `voice`, `limits`, `BAND` |
| `validate.py` | known groups, negative controls |
| `analyze.py` | anchor, repeatability, paired comparison with intervals; round two: hard limits per condition, `accept` |
| `directions.py` | round two: directions from per-clip activations, unwanted parts projected out (CPU) |
| `pitch_hnr.py` | round three: `conv` with only pitch height and HNR projected out, no EmoDB, no emotion model (CPU) |
| `gen.py` | own model copy with the hook; directions, generation, speed test (runs with the css-tts python, read only); round two: `acts`, `custom`, several layers, generated frames only |
| `plan.py`, `sentences.json` | sentences and job lists |
| `listen.py` | builds the listening set (`listen/` round one, `listen2/` round two) |
| `anchor.json` | mean and spread of the current voice's measures (numbers only) |
| `results/` | round one: `validation.json`, `repeatability.json`, `dev_grid.*`, `test.*`, `speed.json`, `emo_ref_choice.json`; round two: `acceptance.json`, `directions.json`, `dev2.*`, `test2.*`, `test2_vs_random.json` |

Clips, the direction file (`vec/emodb.pt`, from EmoDB only), models, EmoDB and the environment are in the scratch folder, not in the repo.

Environment: `uv venv --python 3.12 env`, then `torch==2.11.0` (cu128 index), `transformers==5.15.1 librosa soundfile scikit-learn scipy
faster-whisper jiwer onnxruntime speechmos nvidia-cublas-cu12 nvidia-cudnn-cu12 praat-parselmouth`; the two models from Hugging Face into `$EMOTIVE_HOME/models/`.

## Round one: limits

- No human listened (when this was written; see the verdict at the top). Whether +3.5 means "warmer" or "a higher, acted voice" is open; the pitch rise suggests the second.
- The score has no pitch-height guardrail and its speaker-similarity measure missed a 7-semitone rise. Add `f0_median` against
  the reference before using the score again. This was found after the test set was scored, so the score was not changed.
- One voice (`css-lu`), 12 test sentences, 3 seeds, one direction source (acted EmoDB joy), one layer at a time.
- DEV grid: 2 seeds, no random twin; layer 10 and 22 only in the unscored pilot.
- Speed was measured while other jobs used the same GPU; see the note above.
- The direction and a 25-clip pilot were generated while the validation features were still being computed. No steered clip was
  scored before the validation passed.
- The Whisper judges fail 4 of 36 baseline clips on the test sentences, so the text check has a floor of its own there.

## Sources

- CoCoEmo: Composable and Controllable Human-Like Emotional TTS via Activation Steering, arXiv 2602.03420 (difference of means between paired emotional and neutral activations in the language-model stage; middle layers; rescaling after adding)
- EmoSteer-TTS: Fine-Grained and Training-Free Emotion-Controllable TTS via Activation Steering, arXiv 2508.03543 (large strength makes speech unintelligible)
- EmoShift, arXiv 2601.22873 (learned steering vectors; not used)
- audeering wav2vec2 MSP-dim model card, huggingface.co/audeering/wav2vec2-large-robust-12-ft-emotion-msp-dim
- EmoDB: Burkhardt et al., A database of German emotional speech, Interspeech 2005
