# Dialect translator: architecture decision (2026-12-04)

Inputs: [brief.md](brief.md), [astra.md](astra.md), [neon.md](neon.md), our own measurements on the M4 (16 GB). Astra and Neon worked independently from the same brief.

## Decision

**One small Apertus model with one shared LoRA adapter, both directions, all 8 dialects**, selected by a short system prompt (`Übersetze ins Berndeutsch.` / `Übersetze ins Hochdeutsche.`). Base: Apertus v1.1 **1.5B** and **4B** Instruct (official MLX INT4). We train both on the same data and ship whichever is fastest **at equal quality** on the held-out sets.

```
caller audio ─▶ VAD ─▶ Swiss German Whisper (gcoli) ─▶ Standard German text ──────────────┐
   │                                                                                     ▼
   └─▶ instant filler clip (pre-rendered Piper WAV, per dialect, 0 ms)         Apertus v1.5 70B (streams Standard German)
                                                                                         │
       Piper SwissDial voice ◀─ number guard + pronunciation map ◀─ translator (1.5B/4B + LoRA) ◀─ sentence chunker
```

## Why

| Question | Call | Reason |
|---|---|---|
| One model or two? | **One**, bidirectional | Both agents agree. Two models double RAM, training and eval. Cross-dialect transfer helps the thin dialects (GR, VS, LU). One resident model in RAM next to Whisper + Piper. |
| One adapter per dialect? | **No** | GR has ~120 real pairs, VS ~400: per-dialect adapters overfit and add swap latency. Revisit only if one dialect shows negative transfer. |
| Dialect → Standard German on the voice path? | **No, skip it** | The Swiss German Whisper fine-tune already outputs Standard German. A second hop adds 0.3–0.8 s per turn for nothing. The reverse direction stays in the same adapter (~25 % of training) for **typed** dialect input and as a fallback. |
| Which size? | **1.5B and 4B, decide by eval** | Measured on the M4: 1.5B ≈ 0.25 s/sentence, 4B ≈ 0.75–0.9 s. Zero-shot both fail (1.5B echoes German, 4B drifts into Romansh, 6 of 8 dialect prompts give identical output), so fine-tuning is required either way. LoRA training: 1.5B ≈ 0.5 it/s, 4B ≈ 0.2 it/s (batch 4). |
| v1.5 8B? | No (local) | 17 GB of weights; doesn't train on 16 GB, too slow for per-sentence calls. Rules: translation is a supporting task, so v1.1 open weights are allowed; v1.5 70B keeps the core task. |
| Numbers | **Deterministic guard** | Digits must be copied exactly. Check the multiset of numbers (source vs output); on mismatch retry with placeholders, then fall back to the reviewed template / the Standard German sentence. Calculation sentences come from reviewed templates (core bot), not free translation. |
| Latency hiding | **Pre-rendered fillers** | User idea, both agents agree. Fixed phrases per dialect ("Momänt, ich luege das grad aa") rendered once with Piper, played right after end of speech; context-aware pick by keywords once the transcript is in. No model call needed. |

## Data

| Source | Use | Licence |
|---|---|---|
| `absolak/swiss-german-wiki-pairs` (89k, 17k dialect-labelled; German side machine-generated) | train both directions; never as reference for scoring | CC BY-SA 4.0 |
| `i4ds/swiss-german-city-sentences_val` (960, all 8 dialects) | train + held-out test | not stated, confirm |
| Synthetic CSS-domain + conversational pairs (shared German sources × 8 dialects, Claude dev-time, per-dialect profile cards) | train; filtered by number check + dialect-ID | own, disclose (rule 2/6) |
| ETH SwissDial v1.1 (2.5k × 8, the Piper voices' own spelling) | gold train + test if access arrives | CC BY-NC 4.0, requested |
| NTREX-128 BE/ZH (1,997 human lines) | external test only | CC BY-SA 4.0 |

Astra's caution stands: synthetic dialect text may be generic. We test it instead of assuming: adapter A = real data only, adapter B = real + synthetic, compared on human-reference test sets (city, NTREX, SwissDial) with chrF++, number preservation and a char-n-gram dialect-ID classifier.

## Evaluation gates

- chrF++ per dialect, macro and worst dialect, vs zero-shot and 70B few-shot baselines.
- Number preservation: 100 % after guard, raw rate reported.
- Dialect-ID: output classified as the requested dialect (flags "generic Swiss German").
- Round trip: dialect text → Piper → Whisper → numbers and meaning intact.
- Latency: p50/p95 per sentence, warm, with Whisper + Piper resident.
- Native listener check at the venue for BE, BS, VS, LU (the official clip dialects).

## Fallbacks

1. Adapter worse than prompting → 4B + dialect profile card + 2 retrieved examples.
2. A dialect fails its gate → reviewed templates for that dialect + Standard German text on screen.
3. Local model too slow under load → 70B few-shot per sentence (~1.5 s), templates for numbers.
