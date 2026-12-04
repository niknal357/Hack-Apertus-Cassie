You are one of several independent architects for a Swiss German voice assistant built at Hack Apertus Basel (CSS health insurance challenge, demo on Sat 5 Dec 2026, 14:30). The team wants the reply to feel **as human and as fast as possible**: the caller should never wait in silence, and the first real word of the answer should come as early as physics allows. Your job: think hard about how to make the architecture below lightning fast and human, compare it with what is already built, and write a concrete proposal. Ideation and analysis only.

## Rules
- Repo checkout: /Users/benajaheger/.t3/worktrees/Apertus/t3-e9473afd-f410bfb9ea6be7dd . Read-only except for your one output file (below). Do NOT commit, push, switch or check out branches, stash, or edit other files. Read other branches with `git show origin/<branch>:<path>` and `git ls-tree -r --name-only origin/<branch>` (run `git fetch -q origin` first if a ref is missing).
- No model downloads, no training, no heavy local runs (the laptop is a 16 GB M4 Mac and is shared). Cheap reads, greps and tiny scripts are fine. Do not print or copy API keys from any `.env`.
- Ground claims in the code and in the measurements already in the repo; mark anything you estimate as an estimate.

## The new team architecture (whiteboard, photo at hackathon/ideation/realtime/whiteboard.jpg)
```
caller voice ── audio ──┬──▶ detect dialect / language ── probabilities ──┬──▶ translator
                        │                                                  └──▶ TTS
                        └──▶ STT ── Standard German text ──┬──▶ RAG ── text ──▶ Apertus v1.5 70B
                                                           ├──▶ request checker (medical / emergency)
                                                           └──▶ Apertus v1.5 70B
Apertus 70B ── Standard German text ──┬──▶ animations / visuals ──▶ user (screen)
                                      ├──▶ response checker
                                      └──▶ translator ── Swiss German ──▶ TTS ── audio ──▶ user
(A direct Standard German TTS path was drawn and crossed out: the caller only hears dialect.)
```

## Who builds which part (read these)
- **STT + TTS + browser audio: Sy101**, branch `origin/demo-one-local-stt` (also `origin/demo-one`, `origin/t3/privacy-filter`, `origin/t3/answer-fixes`). `demo-one/backend/main.py` (FastAPI WebSocket, local Whisper STT, ElevenLabs TTS as stand-in, fast "thinking phrase" layer + deep answer layer), `demo-one/docs/{architecture,audio,protocol}.md` (browser Silero VAD, end of speech after 750 ms below threshold, whole-utterance WAV upload, sentence-by-sentence MP3 playback, echo guard, talk-over detector).
- **Backend / answer core: Samuel Hitzinger**, branch `origin/css-harness` (`css_contract/CONTRACT.md`, `css_harness/README.md` + code, `css_deps/`, `harness_lab/`). Text in, text out: streaming transcript events → sanitize + rule checks → reader (one 70B call → JSON) + parallel check call → routing and arithmetic in code → prepared sentences or 70B writer → per-sentence checker → Say/Card events. Already starts the reader early when the caller pauses 250 ms.
- **Dialect detection: Samuel is working on it.** `origin/t3/c29d9263:experiments/dialect-id/README.md`: Apertus cannot classify dialect from audio; proposals = canton from the myCSS profile + UI picker, or a small head on the STT's Whisper encoder trained on STT4SG-350.
- **Request/response checks: niknal**, branch `origin/t3/medical-advice-guardrails` (merged into main as `experiments/arch-bench/`; see `results/guard_REPORT.md` for measured latencies: few-shot 8B input check 0.14/0.26 s, per-sentence 8B output check 0.12/0.21 s, 70B 1-token calls 0.39-1.42 s and worse when the gateway is busy). Also `origin/gen-ui-demo` (generative UI).
- **Translator + dialect voice runtime + UI: Benaja** (on `origin/main`). `translation/README.md`, `translation/runtime/README.md` (latency budget: ~3.7 s from idle to first dialect audio, filler clips at 0 ms, sentence N+1 translated while N plays), `translation/runtime/dialect_voice/` (chunker, translator Apertus v1.1 1.5B/4B + LoRA on MLX ≈ 0.25 s/sentence for 1.5B, number guard, Piper SwissDial TTS, pre-rendered fillers, SpeakJob pipeline with barge-in), `hackathon/ideation/translation/synthesis.md`. UI: `src/mycss-mock/` (Angular/Ionic voicebot element, orb, captions). STT/TTS licence benchmark: `origin/docs/stt-tts-commercial-benchmark:hackathon/partners/css/speech-benchmark/README.md` (Flix Swiss German Whisper for STT; Piper SwissDial is CC-BY-NC; Kyutai Pocket TTS as commercial option).
- Models: Apertus v1.5 70B and 8B through a hosted gateway (network round trips), Apertus v1.1 small models locally on the Mac. Translator training happens on teammates' GPUs.

## Write your proposal
Answer, with numbers wherever you can:
1. **Latency budget today**: walk one turn from the caller's last word to the first audible answer word, using the code as it is on these branches. Which steps are serial, which overlap, where the seconds go (VAD end-of-speech wait, upload, STT, early reads, 70B time-to-first-token, translator, TTS synthesis, network, playback start). Mark measured vs estimated.
2. **Target design**: the fastest architecture that still keeps the team's decisions (70B answers in Standard German, code calculates, checks stay, caller hears dialect). What runs in parallel, what is streamed, what is speculative, what is pre-computed, what moves local vs remote, what gets cut. Give the new budget per step and the expected time to first sound and to first real answer word.
3. **Human feel**: turn-taking (end-of-speech detection without long silence waits), instant acknowledgement/backchannel in the caller's dialect, filler choice by context, prosody, barge-in, not talking over the caller, how the screen (orb, captions, cards) covers waiting time, how to avoid robotic repetition.
4. **Comparison**: the whiteboard vs what is on the branches now. Mismatches, duplicated work (e.g. two STT paths, two fast layers, two check paths), and the minimal glue to connect Sy101's audio, Samuel's harness, niknal's checks, Benaja's translator/UI.
5. **Top 10 changes**, ranked by seconds saved per hour of work, each with owner branch, files, rough effort, and risk. Include what NOT to do.

Keep it concrete and skimmable (tables welcome), 1,200-2,000 words.
