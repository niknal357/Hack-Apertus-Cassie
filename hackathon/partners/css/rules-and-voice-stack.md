# CSS: model rules, dataset, and voice implementation guidance

## Official model and infrastructure rules (Basel)
Source: https://hackapertus.notion.site/basel-challenges-model-requirements (read via Notion's public API; verbatim):

1. **Apertus at the core.** Apertus v1.5 (8B or 70B) must perform the core AI task of the solution, as defined in the challenge description (for example, the classification itself). Fine-tuned or adapted versions of Apertus count as Apertus. A solution in which another model performs the core task does not meet this rule.
2. **Development.** Any tools and models may be used to build the solution, including closed models and coding assistants.
3. **Final solution.** At runtime, the solution may use only Apertus and, for supporting tasks, other open-weights models (for example embeddings, OCR, speech-to-text or reranking). Open-weights means the weights are publicly downloadable and can be self-hosted. Closed models and proprietary AI APIs are not allowed at runtime.
4. **Evaluation.** Other open-weights models may be used as automatic judges during evaluation, so that the jury can reproduce the results.
5. **Infrastructure.** The final solution must be deployable in one of the three target architectures (on-premise, air-gapped or sovereign Swiss cloud).
6. **Disclosure.** The technical report lists every model used, in development and at runtime, with its version and its role.

Submissions that break rules 1, 3, 5 or 6 are not eligible for awards.

### What this means for the voicebot
| Component | Allowed at runtime? |
|---|---|
| Apertus v1.5 8B/70B (intent, routing, answer writing) | Required: it must do the core task |
| Open-weights STT (Whisper and its fine-tunes) | Yes, as a supporting task |
| Open-weights TTS (Piper, Chatterbox, XTTS, …) | Yes, as a supporting task (the rule's list is "for example") |
| **ElevenLabs STT/TTS** | **No at runtime** (closed, proprietary API). Allowed during **development** (rule 2) |
| GPT/Claude/Gemini | Development only (coding, test-data generation, as judges only if open-weights → no) |

ElevenLabs is an event sponsor (free Creator tier for 1 month, available from 4.12 via their Discord coupon bot). Legitimate uses: generate **extra synthetic test calls** (dialect-ish voices, noise, more phrasings) to grow the eval set, and narrate/produce the demo video. Must be disclosed in the report (rule 6). Do not use ElevenLabs output to train a runtime model without checking ElevenLabs' terms.

Licence note: "open-weights" ≠ commercially usable. CC-BY-NC weights (e.g. the SwissDial Piper voices) are allowed by the rule but must be flagged in the report as non-commercial; give a commercial-clean fallback.

## Supplied CSS materials (github.com/HackApertus/basel-css)
- **10 spoken test questions**, wav + mp3 each, 14–28 s, **3.3 min of audio in total**. 2 each: Basel, Bern, Wallis, Innerschweiz Swiss German, and Romandie French. 5 speakers, consent given.
- `data_description.md`: for each case, the question in Standard German (and French), plus the expected behaviour: 6 answer/calculate, 2 clarify (Q4, Q8), 1 recommendation request (Q7), 1 personal-data/handover (Q10).
- 10 `.txt` transcript files: **empty templates** ("bitte ausfüllen"), so no dialect ground truth.
- **2 synthetic bills (Leistungsabrechnung)**, same 3 lines (Konsultation 180, Labor 420, Röntgen 600 = CHF 1'200):
  - v1 "Anna": franchise 500 → Franchise 500 (lab line split 320/100) + Selbstbehalt 70 → pays **570**, insurer **630**.
  - v2 "Lea": franchise 2'500 → all 1'200 on franchise, 1'300 still open, Selbstbehalt 0/700, insurer 0.
- Promised in the brief but **not in the repo**: excerpts of public CSS/BAG information and guidance on citing sources and handling uncertainty. Use public CSS, BAG, Fedlex and priminfo sources for the knowledge corpus.
- Kickoff: the 10 recordings may be **duplicated and reused** to build a bigger dataset.

## Voice implementation guidance

Use open-weights speech recognition and evaluate critical amounts, negation and language handling on the CSS test set. Confirm uncertain numbers with the caller before calculating. For measured comparisons, consult the component benchmark documentation.

For dialect output, give the translator explicit dialect examples, preserve all amounts and keep the sourced Standard German text available. The Bernese pronunciation map renders `Franchise` as `Franschiise` at the speech-synthesis boundary. Native-speaker review is needed for dialect quality.

## Commercial-licence decision (2026-12-04, supersedes the Piper decision below)
The team requires **open weights with a commercial licence**, so CC-BY-NC models (Piper SwissDial, the Flurin17 STT fine-tunes) are out of the runtime.
Benchmark on the 10 CSS clips: [`speech-benchmark/`](speech-benchmark/README.md).
- **STT:** `Flix-AI/flix-swissgerman-full` (Apache-2.0). It got 95 % of the dialect key facts, the most of any commercially licensed model, and French is intact. Keep the readback of numbers and polarity.
- **TTS:** Kyutai **Pocket TTS** `german_24l` (CC-BY-4.0). It runs in real time on a CPU and gets every number right, but numbers must be written out as words first. Upgrade path: fine-tune Pocket TTS or Qwen3-TTS (Apache-2.0) on commercially usable Swiss German audio.
- Piper SwissDial stays useful for internal demos and listening comparisons only. Anything trained on its audio inherits CC-BY-NC.

## (Superseded) TTS decision (2026-12-04): Piper SwissDial
**Runtime TTS = [`d41k4n/piper-swissdial`](https://huggingface.co/d41k4n/piper-swissdial)**: the only ready-made open-weights TTS covering all 8 SwissDial dialects. Input is dialect text from Apertus.

| Dialect | Voice file (`de/de_CH/<voice>/medium/`) |
|---|---|
| Aargau | `de_CH-swissdial_ag-medium.onnx` |
| Bern | `de_CH-swissdial_be-medium.onnx` |
| Basel | `de_CH-swissdial_bs-medium.onnx` |
| Graubünden | `de_CH-swissdial_gr-medium.onnx` |
| Luzern / Innerschweiz | `de_CH-swissdial_lu-medium.onnx` |
| St. Gallen | `de_CH-swissdial_sg-medium.onnx` |
| Wallis | `de_CH-swissdial_vs-medium.onnx` |
| Zürich | `de_CH-swissdial_zh-medium.onnx` |

- **Licence: CC-BY-NC-4.0.** Allowed by the hackathon rules (open weights, self-hostable), but must be flagged as non-commercial in the technical report (rule 6).
- **Alternatives considered (none has released Swiss German weights):** Kyutai Pocket TTS (CC BY 4.0, Standard German, ~100M params, CPU), Qwen3-TTS (Apache-2.0; FHNW showed a Züridüütsch fine-tune), Chatterbox (MIT), XTTS-v2 (non-commercial; ZHAW Interspeech 2025 paper, weights not released). These are the fine-tune path for a commercially clean production voice: SwissDial is research-only, so train on STT4SG-350 (check its SwissNLP licence) or own recordings.
