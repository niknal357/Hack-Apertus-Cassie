# STT + TTS benchmark on the CSS clips (2026-12-04)

**Constraint:** open weights **and a commercial licence**. Non-commercial (NC) models are listed for reference only.
Run on an M4 MacBook (16 GB) while other jobs were running, so treat timings as rough. Scripts: `run_hf.py`, `run_nemo.py`, `run_tts.py`, `score.py`.

## STT: the 10 challenge clips (`HackApertus/basel-css`)
The clips have no dialect transcripts, so each output is compared with the case's Standard German (or French) question from `data_description.md`.
- **Key facts:** amounts, insurance terms and words that flip the meaning ("erreicht").
- **Critical:** 300 and 1'000 in Q2 and Q9, 200 in Q4, "erreicht" in Q5, 10 % in Q3.
- **WER:** compared with a paraphrase, so it only ranks models against each other.

| Model | Licence | CH-DE key facts | Critical | CH-DE WER | FR key facts | Notes |
|---|---|---|---|---|---|---|
| **Flix-AI/flix-swissgerman-full** (Whisper large-v3) | **Apache-2.0** | **95 %** | 4/5 | 18 % | 100 % | **Best commercial option.** Only miss: Q5 "gereicht" instead of "erreicht". About 2–3 s per clip on the M4. |
| gcoli/whisper-large-v3-turbo-swiss-german-mit | MIT | 87 % | 3/5 | 23 % | 100 % | Fast (about 1 s per clip), but **Q9: 1'000 became "einhundert"** and Q5 became "schon recht". |
| openai/whisper-large-v3-turbo | MIT | 87 % | 3/5 | 25 % | 100 % | Q2: 300 lost, Q5 flipped. |
| nvidia/parakeet-tdt-0.6b-v3 | CC-BY-4.0 | 84 % | 3/5 | 27 % | 88 % | Fastest (under 1 s on CPU), weakest on dialect. |
| *Flurin17/cohere-transcribe-swiss-german* | *CC-BY-NC* | *100 %* | *5/5* | *17 %* | *62 %* | Best on dialect, but non-commercial and it breaks French. |
| *Flurin17/parakeet-tdt-0.6b-v3-swiss-german* | *CC-BY-NC* | *92 %* | *4/5* | *21 %* | *25 %* | French unusable. |
| *Flurin17/whisper-large-v3-turbo-swiss-german* | *CC-BY-NC* | *87 %* | *3/5* | *23 %* | *100 %* | |

Full table and every miss: `stt-scores.md`. Raw transcripts: `stt-results/`.

**Not tested:**
- **Stock Cohere Transcribe** (Apache-2.0) is gated on Hugging Face and needs a token. Its Swiss fine-tune scored best, so the stock model is the next one to test.
- **Voxtral Mini** (Apache-2.0) and **Nemotron Swiss** (67 GB) did not fit on disk or in memory.
- **Apertus v1.5 audio input** is gated, and the 8B model in bf16 needs about 16 GB.

## TTS: the same Bernese and Standard German explanation, numbers written as words
Round trip: each sample was synthesised, then transcribed back with gcoli. ✓ means 300, 1000, 70 and 370 all came back correctly.

| Model | Licence | Numbers (BE / DE) | Speed (M4) | Notes |
|---|---|---|---|---|
| **Kyutai Pocket TTS** `german_24l` | **CC-BY-4.0** | ✓ / ✓ | **0.36× real time, CPU** | 100M parameters, streaming, runs offline. **Cannot read digits:** "300" comes out as noise, so numbers must be written as words first. Voice cloning is gated. |
| **Qwen3-TTS 1.7B CustomVoice** | **Apache-2.0** | ✓ / ✓ | ~1.4× real time, MPS (needs a GPU in production) | Preset speakers plus a style instruction. Best base to fine-tune for real dialect: FHNW did a Züridüütsch fine-tune. |
| Qwen3-TTS 1.7B Base (voice clone) | Apache-2.0 | 1000 heard as "einhundert" / ✓ | ~1.6× real time | The miss may be the STT's fault: gcoli makes the same 1000→100 error on real speech. |
| Chatterbox Multilingual (clone) | MIT | 370 wrong / 370 wrong | 4–14× real time on MPS | These samples still had digits. Too slow on a Mac. |
| *Piper SwissDial* | *CC-BY-NC* | ✓ (earlier test) | 0.02× real time, CPU | The only model that speaks real dialect, but non-commercial. |

None of the commercially licensed models speaks real dialect yet: they read dialect spelling with a (Swiss) German voice. Listen to `tts-samples/` to judge the accent. The cloned-voice samples are not committed, because they clone a CSS test speaker.

## Recommendation (commercial-clean)
- **STT:** `Flix-AI/flix-swissgerman-full` (Apache-2.0). Keep the "Did I hear right?" readback of amounts and of "erreicht / nicht erreicht" before any calculation.
- **TTS:** **Pocket TTS** (CC-BY-4.0) for the runtime: CPU real time and every number right. Add a dialect number-to-words step before TTS. Upgrade path: fine-tune Pocket TTS or Qwen3-TTS (Apache-2.0) on commercially usable Swiss German audio (STT4SG-350 if its SwissNLP licence allows, or our own recordings). SwissDial and Piper SwissDial audio are non-commercial, and so is anything trained on them.
