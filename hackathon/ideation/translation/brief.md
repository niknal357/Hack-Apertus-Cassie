# Brief: Standard German <-> Swiss German dialect translation module (ideation)

## Context
We are at Hack Apertus Basel (Fri 4.12.2026 12:30 now, submission Sat 5.12 14:30, feature freeze Sat 12:00). Team project: a CSS health-insurance voicebot (repo root: read `README.md`, `hackathon/partners/css/rules-and-voice-stack.md`, `hackathon/ideation/css/synthesis.md`). Pipeline:

caller speech (one of 8 Swiss German dialects, or French/other) -> STT -> **[translation dialect->Standard German?]** -> Apertus v1.5 70B (answer, in Standard German) -> **[translation Standard German -> caller's dialect, sentence by sentence, streamed]** -> Piper TTS voice for that dialect (`d41k4n/piper-swissdial`, 8 voices: AG, BE, BS, GR, LU, SG, VS, ZH, trained on ETH SwissDial; input is dialect text, espeak "de" phonemes) -> audio streamed to user.

The user wants a **very high quality, very fast** translation tool built on a **small Apertus model**, any dialect of the 8, both directions. Allowed: fine-tuning (LoRA or full), changing weights, prompt engineering, per-dialect grammar/lexicon instruction files, retrieval of examples, anything.

## Facts already established
- Hackathon rules: Apertus v1.5 (8B or 70B) must do the core task (understanding + explaining). Other open-weights models are allowed for *supporting* tasks at runtime (STT, TTS, embeddings...). Closed models only during development (data generation, coding, judging needs open weights for reproducibility).
- Available Apertus sizes on HF `swiss-ai`: v1.5 8B / 70B (+ base/SFT/DPO/RL variants), v1.1 0.5B / 1.5B / 4B (Instruct, with official MLX INT3/4/6 quants). v1.1 4B INT4 MLX is already cached locally.
- Dev hardware: one Apple M4 laptop, 16 GB unified RAM, 78 GB free disk, no NVIDIA GPU locally. Hosted Apertus 70B via Infomaniak (works, 1.7-4.7 s/answer) and an event gateway (Keera/CSCS: 8B and 70B). Unknown whether the event gives us training GPUs.
- STT: `gcoli/whisper-large-v3-turbo-swiss-german-mit` already transcribes Swiss German speech **directly into Standard German** (trained on STT4SG/SDS with Standard German targets). Stock Whisper turbo does the same, worse.
- Apertus 70B zero-shot writes generic Swiss German, not the requested dialect; with a rules block + one Bernese few-shot example it becomes clearly Bernese with a few slips.
- Piper SwissDial voices: ~0.3 s/sentence on CPU. Pronunciation depends on spelling (e.g. Bern "Franschiise" for "Franchise").
- Candidate data on HF (unverified licence/content): `buenavista62/swissdial_dataset_v1_1`, `Rezakakooee/swissdial_raw`, `statworx/swiss-dialects`, `i4ds/swiss-german-city-sentences_val`, `absolak/swiss-german-wiki-pairs`, `mischeiwiller/swiss-german-text`. Also known in literature: SwissDial (ETH, ~3k sentences x 8 dialects + Standard German, parallel), ArchiMob, NOAH, SwissCrawl, STT4SG-350, SDS-200, Swiss German Dictionary (Idiotikon / dialect lexicons).

## Questions to answer
1. **One model or two?** One bidirectional model (direction + dialect tag in prompt) vs. separate HG->dialect and dialect->HG models vs. one adapter per dialect (multi-LoRA hot-swap) vs. something else. Is the dialect->HG direction even needed given STT already outputs Standard German (think about typed dialect input, code-switching, French)?
2. **Which base model?** Apertus v1.1 0.5B / 1.5B / 4B vs. v1.5 8B (vs. a non-Apertus seq2seq like NLLB/mT5/ByT5 only as a baseline). Weigh rules compliance, latency per sentence on M4 and on a GPU server, trainability in the time we have, quality.
3. **Method:** LoRA SFT, full fine-tune, distillation from Apertus 70B / closed models (dev-time synthetic data generation is allowed), prompt + grammar files + retrieved few-shot examples, or a combination. How to make it dialect-faithful (SwissDial orthography matters, since Piper voices were trained on SwissDial spellings).
4. **Data plan:** which datasets, how to build parallel HG<->8-dialect pairs, how much synthetic data, domain adaptation to health-insurance vocabulary (Franchise, Selbstbehalt, Prämie, Leistungsabrechnung, numbers/CHF amounts), number handling (numbers must survive exactly; TTS needs them speakable).
5. **Streaming/latency design:** sentence segmentation of 70B streamed output, batching, caching, KV reuse, MLX vs llama.cpp vs vLLM, target latency budget per sentence.
6. **Evaluation:** metrics (chrF/BLEU vs SwissDial references per dialect, number-preservation rate, dialect-ID classifier accuracy to verify the right dialect was produced, round-trip via TTS->STT), held-out split, judge model (open weights for the jury), human check.
7. **A concrete 24-hour build plan** with fallbacks (what ships if fine-tuning fails).

## Output
Write your recommendation to the file named in your task (markdown, <= ~250 lines). Lead with the decision, then reasoning, then the plan. Mark claims `[verified]` (you checked a source, give the link) or `[unverified]`. Verify dataset licences and content where you can (HF API, dataset cards, papers). Do not edit any other file. Do not commit.
