- Best untested direct-fit model: [gcoli/whisper-large-v3-swiss-german-mit](https://huggingface.co/gcoli/whisper-large-v3-swiss-german-mit); its card documents an MIT training-data chain.
- Test [Cohere Transcribe](https://huggingface.co/CohereLabs/cohere-transcribe-03-2026), [Qwen3-ASR](https://huggingface.co/Qwen/Qwen3-ASR-1.7B), [Voxtral Realtime](https://huggingface.co/mistralai/Voxtral-Mini-4B-Realtime-2602), and [Granite TurboCTC](https://huggingface.co/ibm-granite/granite-speech-5.0-470m-turboctc) next.
- No open checkpoint publishes results across all eight caller regions or on CSS call audio; stock German models are not proven to normalize Swiss dialect.
- Exclude SwissDial-trained CC-BY-NC models unless CSS gets separate rights; treat undocumented data and model cards as uncleared.
- Use VAD, French/German language routing, Swiss German transcription, and a controlled Standard German normalization step.

# Swiss German speech-to-text models for CSS

**Research date: 4 December 2026.** This is a public-source survey, not a legal opinion. It covers open-weight models and public Swiss German checkpoints found with [Hugging Face’s swiss-german tag](https://huggingface.co/models?other=swiss-german), [schweizerdeutsch tag](https://huggingface.co/models?other=schweizerdeutsch), and searches for swiss-german, swissgerman, Swiss German Whisper, and Schweizerdeutsch. HF search is mutable and can miss untagged or private repositories. The inventory lists the public IDs surfaced in this search.

## Recommendation in brief

1. The team’s 10-clip CSS test is the most relevant current evidence. It favors the already-tested Flix model, but is too small to settle model choice.
2. The gcoli large-v3 MIT model is the clearest next Whisper test. The tested gcoli turbo sibling scored lower, and the large-v3 card documents MIT SPC and Zurich council training data.
3. New multilingual models add French support, language ID, or streaming. None has published scores on the named Swiss German test sets.
4. Model license and training-data rights are separate. Several cards say Apache or MIT while using restricted, private, or undisclosed Swiss data.
5. For production, detect speech, route French and Swiss German, then normalize German output. Check names, amounts, dates, and insurance terms separately.

## Team’s CSS test

These results come from the task context. They are key-fact accuracy on 10 real clips, not WER and not a public benchmark.

| Model | Result | License / note |
|---|---:|---|
| [Flix-AI/flix-swissgerman-full](https://huggingface.co/Flix-AI/flix-swissgerman-full) | 95% key facts | Apache-2.0 model card; training-source rights are not itemized enough to call the full data chain clear. |
| [gcoli/whisper-large-v3-turbo-swiss-german-mit](https://huggingface.co/gcoli/whisper-large-v3-turbo-swiss-german-mit) | 87% | MIT card and declared MIT corpora. |
| [openai/whisper-large-v3-turbo](https://huggingface.co/openai/whisper-large-v3-turbo) | 87% | MIT weights; not dialect fine-tuned. |
| [nvidia/parakeet-tdt-0.6b-v3](https://huggingface.co/nvidia/parakeet-tdt-0.6b-v3) | 84% | CC-BY-4.0; German is supported, Swiss dialect is not a published target. |
| Flurin17 fine-tunes | Up to 100% | The cited Swiss Whisper fine-tunes are CC-BY-NC-4.0. Do not use commercially without separate rights. |

## Swiss data and published results

These test sets differ in speakers, recording conditions, spelling, and train/test splits. WER and BLEU from different papers are not a clean ranking.

| Set or result | Coverage | Rights and published result |
|---|---|---|
| [STT4SG-350](https://arxiv.org/abs/2305.18855) | About 343 hours of dialect speech with regional labels. | SwissNLP lists research use by default; commercial use needs a separate agreement. The paper’s XLS-R 1B baseline reports WER 14.0 / BLEU 74.7. |
| [SDS-200](https://arxiv.org/abs/2205.09501) | About 200 hours of Swiss German audio with Standard German text. | SwissNLP offers commercial use under separate terms. The XLS-R baseline reports WER 18.2 / BLEU 69.6. |
| [SPC / Swiss Parliaments Corpus](https://cs.technik.fhnw.ch/i4ds-datasets) | Public parliamentary speech; the SPC collection is about 293 hours. | MIT according to i4DS. XLS-R baseline reports WER 30.2 / BLEU 54.9. |
| [SPC_R](https://huggingface.co/datasets/i4ds/spc_r) | Extended parliamentary collection, about 555 hours. | CC-BY-4.0. The [Apex Whisper card](https://huggingface.co/apexAI-Switzerland/whisper-large-v3-swissgerman) reports WER 13.31 / CER 6.66 / BLEU 81.28 on its SPC_R test. This is formal speech, not phone audio. |
| [SwissDial](https://arxiv.org/abs/2103.11401) | Eight regional varieties, including the relevant regions. | Research-only by default; commercial use requires permission. A [2024 Whisper-large-v3 study](https://aclanthology.org/2024.vardial-1.3.pdf) reports macro results around WER 25% / BLEU 57 on SwissDial. |
| 2025 Whisper-Large-v2 system | A Swisstext paper evaluates a fine-tuned Whisper system on the three main Swiss sets. | The [paper](https://aclanthology.org/2025.swisstext-1.pdf#page=75) reports SPC WER 20.98 / BLEU 68.34; SDS-200 WER 16.70 / BLEU 72.69; STT4SG-350 WER 12.11 / BLEU 78.08. The [SOTA2 entry](https://www.sota2.com/research/sota/automatic-speech-recognition-on-stt4sg-350-test) flags concerns with the evaluation setup and model availability. Treat these numbers as contested. |

The STT4SG paper’s XLS-R result also reports WER 20.7 / BLEU 66.0 on ASGDTS. The [2024 VarDial Whisper study](https://aclanthology.org/2024.vardial-1.3.pdf) says Grisons speech was easiest for Whisper and Walser speech hardest. Neither result predicts performance on insurer calls.

### Recent ASGDTS comparisons

These are model-card results on ASGDTS, not on STT4SG-350, SDS-200, SPC, or SwissDial. Most are uploader-reported. Cards use different versions and decoding setups, so compare cautiously.

| Checkpoint | Card-reported WER | Caveat |
|---|---:|---|
| [Cohere stock](https://huggingface.co/CohereLabs/cohere-transcribe-03-2026) | 28.02 | Reported in Flurin’s comparison, not a Swiss benchmark paper. |
| [Cohere Swiss fine-tune](https://huggingface.co/Flurin17/cohere-transcribe-swiss-german) | 20.77 | CC-BY-NC-4.0. |
| [Parakeet stock](https://huggingface.co/nvidia/parakeet-tdt-0.6b-v3) | 36.16 | Third-party comparison. |
| [Parakeet Swiss fine-tune](https://huggingface.co/Flurin17/parakeet-tdt-0.6b-v3-swiss-german) | 21.99 | CC-BY-NC-4.0. |
| [Nemotron Swiss fine-tune](https://huggingface.co/Flurin17/nemotron-3.5-transcribe-swiss-german) | 17.40 | CC-BY-NC-4.0; large model. |
| [Flix full](https://huggingface.co/Flix-AI/flix-swissgerman-full) | 22.02 common script; card reports 25.60 | Different score versions / scripts. |
| [gcoli large-v3 MIT](https://huggingface.co/gcoli/whisper-large-v3-swiss-german-mit) | 22.1 dev / 24.7 held-out | Speaker-disjoint split per card. |
| [gcoli turbo MIT](https://huggingface.co/gcoli/whisper-large-v3-turbo-swiss-german-mit) | 24.95 | Third-party common-script comparison. |
| [OpenAI large-v3](https://huggingface.co/openai/whisper-large-v3) | 23.96 | Third-party common-script comparison. |
| [OpenAI large-v3-turbo](https://huggingface.co/openai/whisper-large-v3-turbo) | 26.43 | Third-party common-script comparison. |

Comparison sources are [Cohere Swiss](https://huggingface.co/Flurin17/cohere-transcribe-swiss-german), [Parakeet Swiss](https://huggingface.co/Flurin17/parakeet-tdt-0.6b-v3-swiss-german), and [Nemotron Swiss](https://huggingface.co/Flurin17/nemotron-3.5-transcribe-swiss-german). Reproduce the same split, normalization, and decoder before using these for selection.

## Swiss German Whisper fine-tunes on Hugging Face

The table separates the weight license from training-data rights. “Unknown” means the public card does not support a commercial clearance decision. A permissive weight license does not override data restrictions.

| HF checkpoint | Weight license and base | Training data; NC / rights status | Swiss scores and notes |
|---|---|---|---|
| [Flix-AI/flix-swissgerman-full](https://huggingface.co/Flix-AI/flix-swissgerman-full) | Apache-2.0; Whisper large-v3, about 1.55B. | Card says 1,367 hours from broadcast subtitles, parliamentary proceedings, YouTube, and Swiss films. Sources and rights are not fully itemized. No NC tag stated, but do not call the full chain clear. | Card WER 25.60 / cWER 13.8 on ASGDTS; Standard German output. Team test: 95% key facts. |
| [Flix-AI/flix-swissgerman-lora](https://huggingface.co/Flix-AI/flix-swissgerman-lora) | Apache-2.0; LoRA for Whisper large-v3. | Same provenance caveat as Flix full. | No Swiss score found on card. |
| [gcoli/whisper-large-v3-swiss-german-mit](https://huggingface.co/gcoli/whisper-large-v3-swiss-german-mit) | MIT; Whisper large-v3, about 1.55B. | SPC v2 and Gemeinderat Zürich Audio Corpus, both MIT. Card says no SwissDial. Pseudo-labels use Apache-2.0 Whisper. No NC data stated; clearest commercial-use chain found. | ASGDTS WER 22.1 dev / 24.7 held-out; Standard German target text. |
| [gcoli/whisper-large-v3-turbo-swiss-german-mit](https://huggingface.co/gcoli/whisper-large-v3-turbo-swiss-german-mit) | MIT; Whisper large-v3-turbo, about 0.8B. | Same stated MIT SPC and Gemeinderat corpus chain. | ASGDTS WER 24.95 in third-party comparison; user test 87%. |
| [PhilippeFuhrioso/whisper-large-v3-swiss-german-spc](https://huggingface.co/PhilippeFuhrioso/whisper-large-v3-swiss-german-spc) | MIT as declared on card; Whisper large-v3, about 1.55B. | Swiss Parliament Corpus, MIT. No NC data stated. | Card WER 22.62 / CER 14.13 on SPC. Split details limited. |
| [PhilippeFuhrioso/whisper-large-v2-swiss-german-spc](https://huggingface.co/PhilippeFuhrioso/whisper-large-v2-swiss-german-spc) | Apache-2.0 stated by uploader; Whisper large-v2, about 1.55B. | SPC, MIT. No NC data stated. | Card WER about 22 / CER 14 on SPC. Recheck license metadata before deployment. |
| [matildecs/whisper-large-stt4sg](https://huggingface.co/matildecs/whisper-large-stt4sg) | Apache-2.0 tag; Whisper large-v2, about 1.55B. | Training source unclear. The name suggests STT4SG, which is research-only by default; treat as uncleared until exact split and rights are confirmed. | Card WER 15.54 on an unspecified validation split. |
| [apexAI-Switzerland/whisper-large-v3-swissgerman](https://huggingface.co/apexAI-Switzerland/whisper-large-v3-swissgerman) | CC-BY-NC-4.0; Whisper large-v3, about 1.55B; gated. | SPC_R (CC-BY-4.0) and VoxPopuli German. Data is not shown as NC, but the model itself prohibits commercial use. | SPC_R test WER 13.31 / CER 6.66 / BLEU 81.28. Formal parliamentary speech. |
| [nizarmichaud/whisper-tiny-swiss-german](https://huggingface.co/nizarmichaud/whisper-tiny-swiss-german) | MIT tag; Whisper tiny-v3, about 38M. | SwissDial-ZH, research-only / commercially restricted. Weight tag does not clear the data. | Card WER around 37 on a small split. |
| [ss0ffii/whisper-small-german-swiss](https://huggingface.co/ss0ffii/whisper-small-german-swiss) | Apache-2.0 tag; Whisper small, about 244M; gated. | SwissDial-ZH; research-only / commercially restricted. Not cleared. | No reliable Swiss score found. |
| [Flurin17/whisper-large-v3-peft-swiss-german](https://huggingface.co/Flurin17/whisper-large-v3-peft-swiss-german) | Whisper large-v3, about 1.55B; model license unclear. | SwissDial dialect data; commercial use restricted. Treat as NC / research-only. | Card WER 14.27 on a split not sufficiently described. |
| [Flurin17/whisper-large-v3-turbo-swiss-german](https://huggingface.co/Flurin17/whisper-large-v3-turbo-swiss-german) | CC-BY-NC-4.0; Whisper large-v3-turbo, about 0.8B. | Card provenance partly private or unclear; model explicitly NC regardless. | ASGDTS WER 21.89 per card. |
| [kuma-rtin/whisper_swissdial-spc](https://huggingface.co/kuma-rtin/whisper_swissdial-spc) | Apache-2.0 tag; Whisper base, about 74M. | SwissDial plus SPC. SwissDial is restricted; Apache tag does not clear it. | Card BLEU 40.04 on SPC test and 31.0 on an ASGDTS Zurich subset. |
| [notebotIE/whisper-large-v2-swiss-german](https://huggingface.co/notebotIE/whisper-large-v2-swiss-german) | Apache-2.0 tag; Whisper large-v2, about 1.55B. | Card lists a Zurich split but does not establish source rights. Likely SwissDial-derived; treat as restricted until confirmed. | Card WER 0.1577 on a SwissDial-labelled test; split unclear. |
| [nizarmichaud/whisper-large-v3-turbo-swissgerman](https://huggingface.co/nizarmichaud/whisper-large-v3-turbo-swissgerman) | MIT tag; Whisper large-v3-turbo. | Uploader says it was taken down due to dataset licenses. MIT tag does not clear its data. | Do not use without written clarification. |

### Additional HF Whisper repositories surfaced

These IDs have too little public provenance or licensing detail for a commercial decision. “Not stated” means the visible card did not establish a license or commercially usable dataset. NC status is unknown unless noted.

| HF ID | Base / likely family | License and data status |
|---|---|---|
| [Jimmyyy2000/whisper-small-german-swiss](https://huggingface.co/Jimmyyy2000/whisper-small-german-swiss) | Whisper small by repo name. | License and data not stated; NC status unknown. |
| [dmproton0412/whisper-small-german-swiss](https://huggingface.co/dmproton0412/whisper-small-german-swiss) | Whisper small by repo name. | License and data not stated; NC status unknown. |
| [fabst/openai-whisper-tiny-swiss-german](https://huggingface.co/fabst/openai-whisper-tiny-swiss-german) | Whisper tiny. | License and data not stated; NC status unknown. |
| [fabst/openai-whisper-tiny-swiss-german-1714335603](https://huggingface.co/fabst/openai-whisper-tiny-swiss-german-1714335603), [1714483336](https://huggingface.co/fabst/openai-whisper-tiny-swiss-german-1714483336), [1714486045](https://huggingface.co/fabst/openai-whisper-tiny-swiss-german-1714486045), [1714664531](https://huggingface.co/fabst/openai-whisper-tiny-swiss-german-1714664531), [1715332772](https://huggingface.co/fabst/openai-whisper-tiny-swiss-german-1715332772) | Timestamped Whisper tiny checkpoints. | Each card lacks adequate license and data details; NC status unknown. |
| [Goranmk20/whisper-fine-tuning-swisslib](https://huggingface.co/Goranmk20/whisper-fine-tuning-swisslib) and [Goranmk20/whisper-fine-tuning-swisslib-data1](https://huggingface.co/Goranmk20/whisper-fine-tuning-swisslib-data1) | Whisper fine-tunes. | License and training data not stated; NC status unknown. |
| [jempf/whisper-v3-swiss-german](https://huggingface.co/jempf/whisper-v3-swiss-german) | Whisper v3 by repo name. | License and data not stated; NC status unknown. |
| [jempf/whisper-large-swiss](https://huggingface.co/jempf/whisper-large-swiss) | Large model; card does not establish a standard Whisper fine-tune. | License and dataset unclear; card WER is not enough to qualify it. |
| [antoniobrica/whisper-large-v3-turbo-swiss-german-finetuned](https://huggingface.co/antoniobrica/whisper-large-v3-turbo-swiss-german-finetuned) and [antoniobrica/whisper-large-v3-turbo-swiss-german-finetuned-v3](https://huggingface.co/antoniobrica/whisper-large-v3-turbo-swiss-german-finetuned-v3) | Whisper large-v3-turbo. | License and data source unclear; NC status unknown. |
| [stojchevamarija/whisper-large-v3-turbo-swiss-german-finetuned](https://huggingface.co/stojchevamarija/whisper-large-v3-turbo-swiss-german-finetuned), [stojchevamarija/whisper-large-v3-turbo-swiss-german-finetuned-trained-on-all-datasets](https://huggingface.co/stojchevamarija/whisper-large-v3-turbo-swiss-german-finetuned-trained-on-all-datasets), [stojchevamarija/whisper-large-v3-turbo-swiss-german-finetuning](https://huggingface.co/stojchevamarija/whisper-large-v3-turbo-swiss-german-finetuning), [stojchevamarija/whisper-large-v3-turbo-swiss-german-larger-corpus](https://huggingface.co/stojchevamarija/whisper-large-v3-turbo-swiss-german-larger-corpus), [stojchevamarija/whisper-large-v3-turbo-swiss-german-test](https://huggingface.co/stojchevamarija/whisper-large-v3-turbo-swiss-german-test) | Whisper large-v3-turbo. | Each repo lacks enough license and source data information; not commercially cleared. |
| [thomashoshii/whisper-large-turbo-swissgerman-nizarmichaud](https://huggingface.co/thomashoshii/whisper-large-turbo-swissgerman-nizarmichaud) | Mirror / derivative of Nizarmichaud turbo. | Inherits source dataset restrictions; do not infer rights from mirror metadata. |
| [thomashoshii/whisper-large-v3-turbo-swiss-german-Flurin17](https://huggingface.co/thomashoshii/whisper-large-v3-turbo-swiss-german-Flurin17) | Mirror / derivative of Flurin17. | Inherits Flurin17’s CC-BY-NC restriction. |
| [vaclavpechtor/whisper-lora-swiss-fire](https://huggingface.co/vaclavpechtor/whisper-lora-swiss-fire) | Whisper LoRA. | License and data source unclear; NC status unknown. |

### Conversions are not new fine-tunes

Rights follow the parent checkpoint, even when a conversion card has different metadata.

- Flurin17-based NC conversions include [BabaStardust MLX](https://huggingface.co/BabaStardust/whisper-large-v3-turbo-swiss-german-MLX), [Benjam1nP CT2 int8](https://huggingface.co/Benjam1nP/whisper-large-v3-turbo-swiss-german-ct2-int8), [Cenix102 GGML](https://huggingface.co/Cenix102/whisper-large-v3-turbo-swiss-german-ggml), [OSTswiss CT2](https://huggingface.co/OSTswiss/whisper-large-v3-turbo-swiss-german-ct2), [nebi CT2](https://huggingface.co/nebi/whisper-large-v3-turbo-swiss-german-ct2), [onnx-community ONNX](https://huggingface.co/onnx-community/whisper-large-v3-turbo-swiss-german-ONNX), and [jlnslv CoreML](https://huggingface.co/jlnslv/whisper-large-v3-turbo-swiss-german-coreml). They inherit the parent’s NC status.
- Clean gcoli MIT conversions include [large-v3 CoreML](https://huggingface.co/gcoli/whisper-large-v3-swiss-german-mit-coreml), [large-v3 MLX Q8](https://huggingface.co/gcoli/whisper-large-v3-swiss-german-mit-mlx-q8), and [turbo CoreML](https://huggingface.co/gcoli/whisper-large-v3-turbo-swiss-german-mit-coreml). They inherit the MIT parent’s declared SPC / Zurich council chain.
- Flix conversions include [WhisperKit](https://huggingface.co/spert/flix-swissgerman-whisperkit), [CT2](https://huggingface.co/malaxy/flix-swissgerman-ct2), and [GGUF](https://huggingface.co/unveroleone/flix-swissgerman-full-gguf). They inherit Flix’s Apache weights and its data-provenance caveat.
- Some gcoli-named conversions, including [gcoli/whisper-large-v3-swiss-german-coreml](https://huggingface.co/gcoli/whisper-large-v3-swiss-german-coreml) and [gcoli/whisper-large-v3-swiss-german-mlx-q8](https://huggingface.co/gcoli/whisper-large-v3-swiss-german-mlx-q8), come from a separate SwissDial PEFT model, not the MIT-suffixed model. Their cards indicate SwissDial restrictions.

## Other open-weight candidates

“Swiss score: none found” means no published WER or BLEU was found for STT4SG-350, SDS-200, SPC, or SwissDial. It does not mean poor performance. Hardware notes are estimates from model size and official runtime guidance.

| Model and exact license | Size; languages; streaming | Compute estimate | Swiss results; training-data rights; Standard German output |
|---|---|---|---|
| [CohereLabs/cohere-transcribe-03-2026](https://huggingface.co/CohereLabs/cohere-transcribe-03-2026) — [Apache-2.0](https://www.apache.org/licenses/LICENSE-2.0). | 2B; 14 languages incl. German/French; offline, not native live streaming. HF gated by repository conditions. | MPS may work through Transformers. CPU batch possible but likely slow; GPU preferred. | No Swiss score. The card describes large curated audio data but not a full source-by-source rights audit. Weight license allows commercial use; review gate terms and data provenance. German output supported; Swiss normalization untested. |
| [mistralai/Voxtral-Mini-3B-2507](https://huggingface.co/mistralai/Voxtral-Mini-3B-2507) — [Apache-2.0](https://www.apache.org/licenses/LICENSE-2.0). | 3B; 8 languages incl. German/French; offline, up to 30 minutes; no streaming. | About 9.5 GB GPU RAM BF16/FP16 per card. MPS can be attempted; CPU realtime is unlikely. | No Swiss score. Data sources not itemized for a complete audit. Transcribes source language; Swiss dialect normalization untested. |
| [mistralai/Voxtral-Small-24B-2507](https://huggingface.co/mistralai/Voxtral-Small-24B-2507) — [Apache-2.0](https://www.apache.org/licenses/LICENSE-2.0). | 24B; 8 languages incl. German/French; offline. | About 55 GB GPU RAM BF16/FP16; not a Mac / CPU trial model unless quantized. | No Swiss score. Same data-rights caveat as Voxtral Mini. |
| [mistralai/Voxtral-Mini-4B-Realtime-2602](https://huggingface.co/mistralai/Voxtral-Mini-4B-Realtime-2602) — [Apache-2.0](https://www.apache.org/licenses/LICENSE-2.0). | 4B; 13 languages incl. German/French; native streaming with configurable delay. | Card reports real-time throughput on minimal hardware; 4-bit [MLX conversion](https://huggingface.co/mlx-community/Voxtral-Mini-4B-Realtime-2602-4bit) is the practical Mac route. CPU not recommended. | No Swiss score. Card reports FLEURS German WER 6.19 at 480 ms and average WER 8.72; not Swiss German. Data audit incomplete. Dialect normalization untested. |
| [nvidia/parakeet-tdt-0.6b-v3](https://huggingface.co/nvidia/parakeet-tdt-0.6b-v3) — [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/). | 0.6B; 25 European languages incl. German/French; batch/offline, no native streaming. | Fast on GPU; card targets A100-class GPUs for long full-attention audio. Short CPU/MPS batches may run, but real-time is unassured. | No Swiss score. Uses Granary data; source/license audit incomplete here. German output exists; Swiss normalization untested. Team result: 84%. |
| [nvidia/canary-1b](https://huggingface.co/nvidia/canary-1b) and [canary-1b-v2](https://huggingface.co/nvidia/canary-1b-v2) — [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/). | About 1B each; German/French; offline ASR and speech translation; no live streaming. | GPU recommended; short CPU audio may run but real-time is not assured. | No Swiss score. Training corpora are public / multilingual, but not source-by-source cleared here. German transcription does not establish dialect normalization. |
| [nvidia/nemotron-3.5-asr-streaming-0.6b](https://huggingface.co/nvidia/nemotron-3.5-asr-streaming-0.6b) — [OpenMDW-1.1](https://openmdw.ai/license/1-1/). | 0.6B; German and French locales; native streaming RNNT. | Designed for GPU / NeMo and Transformers. CPU and Mac MPS realtime are unverified. | No Swiss score. Custom commercial license; review its terms. Outputs German text but does not normalize Swiss speech. |
| [nvidia/NVIDIA-Nemotron-3.5-Transcribe-30B-A4B](https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Transcribe-30B-A4B) — [OpenMDW-1.1](https://openmdw.ai/license/1-1/). | 34B in HF file metadata (30B/A4B family name); 40 languages incl. German/French; long-form transcription, translation, LID and diarization; offline. | Large GPU required; not practical on CPU or ordinary Mac. | No Swiss score. NVIDIA says datasets were reviewed and notes personal data in training. Commercial use follows custom license. German output supported; dialect normalization untested. |
| [kyutai/stt-1b-en_fr](https://huggingface.co/kyutai/stt-1b-en_fr) — [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/). | 1B; English/French only; streaming. | GPU preferred; CPU realtime unassured. | Not a German recognizer. Could route French callers only. No Swiss score. |
| [kyutai/stt-2.6b-en](https://huggingface.co/kyutai/stt-2.6b-en) — [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/). | 2.6B; English only; streaming. | GPU preferred. | Not suitable for German/French calls. |
| [ibm-granite/granite-speech-5.0-470m-turboctc](https://huggingface.co/ibm-granite/granite-speech-5.0-470m-turboctc) — [Apache-2.0](https://www.apache.org/licenses/LICENSE-2.0). | 470M; English, French, German, Spanish, Portuguese, Italian, Japanese; chunked CTC; live streaming not clearly documented. | Designed for laptop/edge. CPU should be practical for batch; test MPS and streaming behavior. | No Swiss score. Card lists public corpora and synthetic data; source rights still need project audit. German transcript, no Swiss normalization proof. |
| [ibm-granite/granite-speech-5.0-2b](https://huggingface.co/ibm-granite/granite-speech-5.0-2b) — [Apache-2.0](https://www.apache.org/licenses/LICENSE-2.0). | 2B; German/French plus other languages; ASR and speech translation; offline. | MPS likely usable with current Transformers; CPU possible but slower. | No Swiss score. IBM lists public and synthetic audio; no NC restriction stated, though source audit is needed. Standard German supported; Swiss German unvalidated. |
| [ibm-granite/granite-speech-4.1-2b](https://huggingface.co/ibm-granite/granite-speech-4.1-2b), [4.1-2b-plus](https://huggingface.co/ibm-granite/granite-speech-4.1-2b-plus), [4.1-2b-nar](https://huggingface.co/ibm-granite/granite-speech-4.1-2b-nar) — [Apache-2.0](https://www.apache.org/licenses/LICENSE-2.0). | 2B each; multilingual German/French; offline. Plus adds diarization/timestamps; NAR targets lower latency. | GPU preferred; CPU quantization possible. | No Swiss scores. Public training sources described, rights need review. Prefer 5.0 for new trials. |
| [ibm-granite/granite-speech-3.3-2b](https://huggingface.co/ibm-granite/granite-speech-3.3-2b) and [3.3-8b](https://huggingface.co/ibm-granite/granite-speech-3.3-8b) — [Apache-2.0](https://www.apache.org/licenses/LICENSE-2.0). | 2B / 8B; German/French in multilingual revision; offline. | 2B may run on MPS/GPU; 8B requires more memory. | No Swiss scores. Prefer Granite 5.0 for new trials. |
| [microsoft/Phi-4-multimodal-instruct](https://huggingface.co/microsoft/Phi-4-multimodal-instruct) — [MIT](https://opensource.org/license/mit). | 5.6B; German/French audio; general multimodal instruction model, not streaming ASR. | GPU or high-memory Apple Silicon; CPU slow. | No Swiss score. Training includes public, internal, and synthetic data; full audit not public. Prompted transcription is possible, but dialect-to-Standard German is unproven. |
| [microsoft/VibeVoice-ASR-HF](https://huggingface.co/microsoft/VibeVoice-ASR-HF) — [MIT](https://opensource.org/license/mit). | 8B; 51 languages; long audio up to 60 minutes, timestamps, speakers, hotwords; no live streaming. | GPU or high-memory Apple Silicon; CPU likely slow. HF lists 8B BF16. | No Swiss score. Card lacks full training data rights inventory. Mean WER 7.77 on unrelated public sets; no Swiss result. German transcript output, dialect normalization untested. |
| [Qwen/Qwen3-ASR-1.7B](https://huggingface.co/Qwen/Qwen3-ASR-1.7B) and [Qwen/Qwen3-ASR-0.6B](https://huggingface.co/Qwen/Qwen3-ASR-0.6B) — [Apache-2.0](https://www.apache.org/licenses/LICENSE-2.0). | 1.7B / 0.6B; 52 languages and dialects incl. German/French; unified offline / streaming and language ID. | 0.6B more viable on CPU; 1.7B best on GPU or M-series MLX. | No Swiss score. Training data is not fully itemized for rights audit. Outputs German transcript; Swiss dialect normalization untested. |
| [Qwen/Qwen3-Omni-30B-A3B-Instruct](https://huggingface.co/Qwen/Qwen3-Omni-30B-A3B-Instruct) — [Apache-2.0](https://www.apache.org/licenses/LICENSE-2.0). | 30B total / 3B active; multilingual audio; general multimodal model with streaming. | Large GPU required; not practical on CPU or ordinary Mac. | No Swiss score. Training audit incomplete. Overkill as an ASR baseline. |
| [facebook/mms-1b-all](https://huggingface.co/facebook/mms-1b-all) — [CC-BY-NC-4.0](https://creativecommons.org/licenses/by-nc/4.0/). | 1B; over 1,100 languages including German/French; offline CTC. | GPU recommended; CPU possible but slower. | Exclude commercially. Not a Swiss-to-Standard German model. |
| [facebook/omniASR-CTC-1B](https://huggingface.co/facebook/omniASR-CTC-1B) — [Apache-2.0](https://www.apache.org/licenses/LICENSE-2.0). Family also includes 300M, 3B, and 7B CTC / LLM checkpoints. | 1B CTC; over 1,600 languages; German/French; offline CTC. | Card estimates about 3 GiB inference VRAM for 1B BF16 on A100; 300M is lighter. | No Swiss score. Card links a public Omnilingual corpus; source licenses need review. No Swiss German gsw code found in published list. German transcript, no dialect conversion. |
| [moonshine-ai/moonshine-streaming-tiny-de](https://huggingface.co/moonshine-ai/moonshine-streaming-tiny-de) and [moonshine-ai/moonshine-streaming-small-de](https://huggingface.co/moonshine-ai/moonshine-streaming-small-de) — [MIT](https://opensource.org/license/mit). | About 34M / 123M; German only; streaming on-device checkpoints. | CPU, ONNX, CoreML, and Apple Silicon are intended runtimes. | No Swiss result. Published German WER is from non-Swiss data; Swiss dialect accuracy is unknown. |
| [facebook/seamless-m4t-v2-large](https://huggingface.co/facebook/seamless-m4t-v2-large) and [seamless-m4t-large](https://huggingface.co/facebook/seamless-m4t-large) — [CC-BY-NC-4.0](https://creativecommons.org/licenses/by-nc/4.0/). | About 2.3B; multilingual speech recognition / translation; no native live streaming. | Large GPU recommended. | Exclude commercially under stated license. No Swiss result. |
| [swiss-ai/Apertus-v1.5-8B](https://huggingface.co/swiss-ai/Apertus-v1.5-8B) and [Apertus-v1.5-70B](https://huggingface.co/swiss-ai/Apertus-v1.5-70B) — [Apache-2.0](https://www.apache.org/licenses/LICENSE-2.0). | 8B / 70B; Swiss multimodal model with audio input and text output; not dedicated ASR or streaming. | 8B may run on high-memory M-series or GPU; CPU slow. 70B needs multi-GPU or substantial quantized memory. | No Swiss ASR score. The [Apertus report](https://raw.githubusercontent.com/swiss-ai/apertus-tech-report/main/Apertus_Tech_Report.pdf) describes an open-data-oriented training process. Audio prompts exist, but no transcription accuracy is published. Sovereign, local, experimental. |

### Models found, but not qualifying

| Model / provider | Reason |
|---|---|
| [Flurin17/cohere-transcribe-swiss-german](https://huggingface.co/Flurin17/cohere-transcribe-swiss-german) | CC-BY-NC-4.0 weights. Card says 377 hours of training, including SPC v2, Zurich council audio, and private data. |
| [Flurin17/parakeet-tdt-0.6b-v3-swiss-german](https://huggingface.co/Flurin17/parakeet-tdt-0.6b-v3-swiss-german) | CC-BY-NC-4.0 weights; training includes private / teacher-labeled data. |
| [Flurin17/nemotron-3.5-transcribe-swiss-german](https://huggingface.co/Flurin17/nemotron-3.5-transcribe-swiss-german) | CC-BY-NC-4.0; 30B-class model with high hardware cost. |
| [FHNW STT4SG demo](https://stt4sg.fhnw.ch/) | Useful research demo; no commercial model release found. |
| [Spitch](https://spitch.ai/case-study/virtual-assistant-complements-the-baloise-customer-service-offering/) | Commercial platform with on-prem / cloud claims. No open weights, public license, or comparable Swiss benchmark found. |
| [Suisse Speech](https://suisse-speech.ch/docs/speech-to-text/) and [Swisscribe](https://swisscribe.ch/en) | Swiss-hosted or Swiss-focused APIs may be useful service baselines, but no open weights were found. |
| Swisscom | No public commercial Swiss German weights found. A [SwissText paper](https://arxiv.org/abs/2106.08126) reports earlier private work. |

## Five untested models to benchmark next

These are the most useful next experiments under the hard rules. First obtain Cohere access. Use the same speaker-disjoint CSS clips. Report key-fact accuracy and WER; keep raw outputs.

### 1. gcoli large-v3 MIT

Exact ID: [gcoli/whisper-large-v3-swiss-german-mit](https://huggingface.co/gcoli/whisper-large-v3-swiss-german-mit). The card documents MIT SPC and Zurich council data. It directly maps dialect audio to Standard German. It is distinct from the already-tested turbo sibling.

Mac MPS with Transformers:

    python -m pip install -U torch transformers accelerate soundfile
    python -c 'from transformers import pipeline; p=pipeline("automatic-speech-recognition", model="gcoli/whisper-large-v3-swiss-german-mit", device="mps"); print(p("call.wav", generate_kwargs={"language":"german","task":"transcribe"})["text"])'

For CPU, set device="cpu". Use float32 if the model or device has dtype errors. Large-v3 is about 1.55B parameters. CPU batch is possible but may be too slow for live calls.

### 2. Cohere Transcribe

Exact ID: [CohereLabs/cohere-transcribe-03-2026](https://huggingface.co/CohereLabs/cohere-transcribe-03-2026). It is a 2B Apache model for 14 languages including German and French. HF access requires acceptance of repository conditions. The model card provides Transformers instructions using trust_remote_code=True.

    python -m pip install -U torch transformers accelerate soundfile
    python -c 'from transformers import pipeline; p=pipeline("automatic-speech-recognition", model="CohereLabs/cohere-transcribe-03-2026", trust_remote_code=True, device="mps"); print(p("call.wav")["text"])'

Use device="cpu" for a CPU batch trial. MPS support depends on current Transformers and the remote code. If MPS fails, use CPU or Linux CUDA. Keep CSS audio local.

### 3. Qwen3-ASR 1.7B

Exact ID: [Qwen/Qwen3-ASR-1.7B](https://huggingface.co/Qwen/Qwen3-ASR-1.7B). Apache-2.0. It supports language ID and offline / streaming German and French recognition. Its training data is not fully itemized. Swiss normalization is unproven.

For Apple Silicon, use the community [MLX Qwen3-ASR port](https://github.com/moona3k/mlx-qwen3-asr) and its current install and CLI instructions. For official local Python, the [Qwen3-ASR repository](https://github.com/QwenLM/Qwen3-ASR) documents the qwen-asr package:

    python -m pip install -U qwen-asr
    python -c 'from qwen_asr import Qwen3ASRModel; m=Qwen3ASRModel.from_pretrained("Qwen/Qwen3-ASR-1.7B", device_map="cpu"); r=m.transcribe(audio="call.wav", language="German"); print(r[0].text)'

The 0.6B sibling needs less memory. Confirm CPU support and speed with the current package. CPU real-time is not promised.

### 4. Voxtral Mini 4B Realtime

Exact ID: [mistralai/Voxtral-Mini-4B-Realtime-2602](https://huggingface.co/mistralai/Voxtral-Mini-4B-Realtime-2602). Apache-2.0. It supports German and French with native streaming. Its card reports German FLEURS WER 6.19 at 480 ms delay, but no Swiss score.

For M-series Mac, use the [MLX 4-bit conversion](https://huggingface.co/mlx-community/Voxtral-Mini-4B-Realtime-2602-4bit):

    python -m pip install -U "mlx-audio[stt]"
    python -c 'from mlx_audio.stt.utils import load; m=load("mlx-community/Voxtral-Mini-4B-Realtime-2602-4bit"); print(m.generate("call.wav").text)'

For streaming, follow the MLX card’s current example. CPU is not recommended. Mistral’s [official card](https://huggingface.co/mistralai/Voxtral-Mini-4B-Realtime-2602) has Transformers and vLLM instructions.

### 5. IBM Granite Speech 5.0 TurboCTC

Exact ID: [ibm-granite/granite-speech-5.0-470m-turboctc](https://huggingface.co/ibm-granite/granite-speech-5.0-470m-turboctc). Apache-2.0. German and French were added in October 2026. Its 470M CTC model is a practical CPU / laptop baseline. It supports chunked batch transcription; native two-way streaming is not clearly documented.

MPS or CPU with Transformers:

    python -m pip install -U "transformers>=5.16.0" accelerate soundfile
    python -c 'from transformers import pipeline; p=pipeline("automatic-speech-recognition", model="ibm-granite/granite-speech-5.0-470m-turboctc", device="mps"); print(p("call.wav")["text"])'

Set device="cpu" for CPU. The card also describes 30-second chunking in its audio.cpp path. Compare its standard German results against real Swiss calls.

**Close sixth: NVIDIA streaming.** [nvidia/nemotron-3.5-asr-streaming-0.6b](https://huggingface.co/nvidia/nemotron-3.5-asr-streaming-0.6b) is a good server latency test. It supports German and French and is a 0.6B streaming RNNT. Its license is [OpenMDW-1.1](https://openmdw.ai/license/1-1/), a custom commercial license. Use NeMo or Transformers on Linux / NVIDIA GPU. Mac MPS and CPU real-time are unverified.

## VAD, endpointing, French detection, and dialect ID

| Need | Open option | License / use |
|---|---|---|
| Voice activity detection | [Silero VAD](https://github.com/snakers4/silero-vad) | MIT; CPU and ONNX runtimes. Good first choice for self-hosted prototype. |
| Lightweight VAD | [py-webrtcvad](https://github.com/wiseman/py-webrtcvad) | Python wrapper is MIT; embedded WebRTC code has its own BSD-style license in the [repository license file](https://github.com/wiseman/py-webrtcvad/blob/master/LICENSE). |
| German / French LID | Qwen3-ASR includes language ID. [SpeechBrain VoxLingua107 ECAPA](https://huggingface.co/speechbrain/lang-id-voxlingua107-ecapa) is Apache-2.0 and covers German/French. | Neither is a Swiss regional classifier. Qwen weights are Apache-2.0. |
| Swiss region ID research | [ZHAW’s 2024 SwissText study](https://aclanthology.org/2024.swisstext-1.18.pdf) uses phoneme n-grams and reports macro F1 around 0.88 when aggregating speech by speaker. | Research result; no commercial inference weights found. |
| Dialect ID HF experiments | [leuef3/swissdial_200_all](https://huggingface.co/leuef3/swissdial_200_all), [wav2vec2-base-swissdial_200_all](https://huggingface.co/leuef3/wav2vec2-base-swissdial_200_all), [mms-1b-swissdial_500_all](https://huggingface.co/leuef3/mms-1b-swissdial_500_all), [mms-300m-swissdial_200_all](https://huggingface.co/leuef3/mms-300m-swissdial_200_all), [wav2vec2-large-mms-1b-swissgerman-colab](https://huggingface.co/leuef3/wav2vec2-large-mms-1b-swissgerman-colab), [wav2vec2-large-mms-1b-swissgerman-leuef3](https://huggingface.co/leuef3/wav2vec2-large-mms-1b-swissgerman-leuef3). | Cards do not show clear commercial licenses. SwissDial data is research-only / restricted. Do not use for CSS without rights. |

### Practical call pipeline

- Start with Silero VAD. Keep short leading and trailing pads so consonants and final words are not cut.
- Use a configurable silence hangover for endpointing. 500–800 ms is a reasonable engineering starting point, not a published Swiss optimum. Test interruptions and pauses.
- Run short-utterance LID. Route French to French-capable ASR and Swiss German to dialect-capable ASR. If CSS wants all output in German, translate French separately.
- Keep raw ASR text. Normalize Swiss dialect into Standard German with constrained rules or a reviewed model. Preserve names, policy terms, phone numbers, dates, and amounts unless evidence supports a correction.
- Save transcripts and timestamps. Compare key-fact accuracy, WER, and errors in names/numbers for AG, BE, BS, GR, LU, SG, VS, and ZH separately.

These pipeline steps are recommendations, not published benchmark findings. Evaluate them on recorded examples with consent and appropriate data handling.

## Commercial-use reading guide

1. **Weight license:** Apache-2.0, MIT, CC-BY-4.0, and OpenMDW-1.1 can allow commercial deployment subject to their terms. CC-BY requires attribution. OpenMDW is custom; review it before shipping.
2. **Dataset license:** A permissive model card does not make SwissDial, STT4SG, private data, or original audio free for commercial reuse. Get the relevant data agreement.
3. **Gated downloads:** A model can be open weight but gated. Cohere requires acceptance of repository conditions. Gate access does not grant rights beyond those terms.
4. **Model behavior:** German support does not prove Swiss German accuracy or Standard German normalization. CSS call tests are necessary.

## Source index

- [SwissNLP dataset list](https://swissnlp.org/home/activities/datasets/)
- [i4DS / FHNW dataset list](https://cs.technik.fhnw.ch/i4ds-datasets)
- [STT4SG-350 paper](https://arxiv.org/abs/2305.18855)
- [SDS-200 paper](https://arxiv.org/abs/2205.09501)
- [SwissDial paper](https://arxiv.org/abs/2103.11401)
- [Swiss German Whisper dialect analysis](https://aclanthology.org/2024.vardial-1.3.pdf)
- [2025 Swisstext proceedings](https://aclanthology.org/2025.swisstext-1.pdf)
- [STT4SG leaderboard and evaluation warning](https://www.sota2.com/research/sota/automatic-speech-recognition-on-stt4sg-350-test)

