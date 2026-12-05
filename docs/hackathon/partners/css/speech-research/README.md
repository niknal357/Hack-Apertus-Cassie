# Swiss German speech: data, licences and models (2026-12-04)

This is web research by five agents, one report each. It is not legal advice. Measured results on the CSS clips are in [`../speech-benchmark/`](../../../../../src/experiments/speech-benchmark/README.md).

| Report | Question |
|---|---|
| [A: SRF legal + corpora](A-srf-legal-and-corpora.md) | Can SRF/SRG podcasts be used as training data? |
| [B: SRF podcast catalogue](B-srf-podcast-catalogue.md) | How much dialect audio does SRF have, per region? The feed metadata is in `B-files/`. |
| [C: Datasets + licences](C-datasets-licences.md) | Which Swiss German speech datasets can be used commercially? |
| [D: STT models](D-stt-models.md) | Every open STT candidate, and which to test next. |
| [E: TTS models](E-tts-models.md) | Every open TTS candidate, and a plan for a voice per dialect. |

## Findings

- **SRF podcasts: do not train on them without written consent from SRG.**
  - SRF's robots.txt says that using its content for AI training or fine-tuning needs prior written consent. Using it for retrieval (RAG), with attribution, is allowed.
  - The SRG terms of use allow only private, non-commercial use, and the SRG API is for research only.
  - Contact: partnermanagement@srgssr.ch.
  - An SRG archive contribution to Apertus was reported in August 2026 but was still under legal review.
- **There is little SRF dialect audio, and none of it has transcripts.**
  - Dini Mundart – Schnabelweid has about 47 hours, the older Dini Mundart feed another 28, and Zytlupe about 5.
  - Wallis and Graubünden are thin.
- **Very little data is clean for commercial use.**
  - FHNW's Bern and Zürich parliament audio is MIT. FHNW's All Swiss German Dialects test set is MIT too, for evaluation only.
  - STT4SG-350 and SDS-200 need a commercial licence from SwissNLP, on request.
  - SwissDial, the only set covering all 8 regions, is research-only.
  - Common Voice "gsw" is Alsatian, not Swiss.
  - Recording our own 80–160 hours would cost an estimated CHF 8,000–22,000.
- **STT: check where the models' training data came from.**
  - Flix-AI is Apache-2.0, but its 1,367 hours include broadcast subtitles and Swiss films, and the rights to these are not itemised.
  - `gcoli/whisper-large-v3-swiss-german-mit` documents an MIT data chain, which makes it the cleanest candidate. Test it next.
  - Next after that: Cohere Transcribe (gated), Qwen3-ASR 1.7B, Voxtral Mini 4B Realtime and Granite Speech 5.0 TurboCTC, all Apache-2.0.
- **TTS:**
  - Fine-tune Qwen3-TTS 1.7B Base (Apache-2.0) with one adapter per region.
  - Record a pilot of 3–5 clean hours per region, then 10–20 hours per region for a production voice. These are estimates.
  - MOSS-TTS v1.5, dots.tts and VoxCPM2 (all Apache-2.0) are alternatives worth comparing.
  - Do not ship XTTS-v2, Fish S2-Pro, the pretrained F5 weights, VibeVoice, MMS or Higgs TTS 3 under their current terms.

## Open follow-ups

- Benchmark `gcoli/whisper-large-v3-swiss-german-mit`, Qwen3-ASR, Voxtral Realtime and Granite on the CSS clips. This needs a GPU machine, or a Hugging Face token for Cohere.
- Ask SwissNLP for the terms of a commercial STT4SG-350 / SDS-200 licence, and check that it covers TTS and derived models.
- Ask SRG (partnermanagement@srgssr.ch) whether archive audio could be licensed.
- These reports were not cross-reviewed. Verify licences at the source before relying on them.
