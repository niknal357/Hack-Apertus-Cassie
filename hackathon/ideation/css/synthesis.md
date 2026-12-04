# CSS voicebot: design synthesis

Inputs: [neon-ideas.md](neon-ideas.md), [astra-ideas.md](astra-ideas.md), [../../partners/css/kickoff-notes.md](../../partners/css/kickoff-notes.md), [../../partners/css/rules-and-voice-stack.md](../../partners/css/rules-and-voice-stack.md). Neon and Astra worked independently from the same brief.

## Where both agree (treat as decided)
1. **Architecture "Apertus understands and explains, code calculates and gates."** Local Whisper → Apertus v1.5 structured read (intent + typed slots) → deterministic policy router + KVG calculator → Apertus grounded answer from calculator output + a small dated source set → claim and number check → text (+ optional TTS).
2. **No LLM arithmetic.** `kvg_calc`: deductible applied = min(bill, remaining D); co-payment = min(remaining cap, 10 % × rest); insurer = rest. Integer rappen.
3. **Explicit, visible policy states**: answer / explain-calculation / clarify / factors-without-recommendation / personal-data handover.
4. **Personal data stops locally** before anything reaches the model (Q10). Show it.
5. **Evaluation as a feature**: all 10 official clips + ~12 own harder variants, plain RAG vs our guarded flow, with denominators and one honest remaining failure.
6. **Apertus native audio (v1.5 is multimodal, audio is experimental)**: not the main path. At most a small comparison for the report.
7. **Text-to-speech is optional.** The brief asks for text answers; speech output is a stretch goal.

## Where they differ, and the call
| Topic | Neon | Astra | Call |
|---|---|---|---|
| Apertus size | 70B on Keera for answers, 8B local fallback | 8B everywhere, 70B only for comparison | **70B for the answer, 8B for the structured read** if Keera latency allows (measure Fri); otherwise 8B only. Keep `LLM_NAME` switchable. |
| ASR | Two-stage language detection and transcription | Evaluate speech-model alternatives | Compare critical-number and polarity accuracy on the official clips; preserve a caller confirmation step. |
| Main wow moment | What-if slider and data shield | Let the customer correct a misheard number | Demonstrate explicit number confirmation, a transparent calculation and a personal-data handover. |
| Dialect output | Trap as primary; optional "Uf Schwiizerdütsch" summary | Text only, native-reviewed dialect for a few turns | **Text in Standard German/French with sources stays authoritative**, plus spoken reply in the caller's dialect via an optional open-weights voice as a P1 differentiator, clearly labelled non-commercial weights. |
| Licence stance | Strict MIT/Apache only at runtime | Allow, but flag non-commercial | Default stack MIT/Apache; the dialect voice is an **optional, labelled** module with a commercial-clean fallback (Standard German Piper voice). |

## Unique ideas worth keeping
- **Astra, Q7 deadline trap:** on 4 Dec the deadline to *lower* the franchise for 2027 (30 Nov) has passed; raising is still possible until 31 Dec. A good answer mentions this with the BAG source. Strong credibility point with the jury.
- **Astra, teach-back:** after the explanation, give the caller a fresh bill and let them predict the split before revealing it. This tests CSS's own stated hypothesis ("does a spoken dialogue help people understand?"). Run it on 4–6 volunteers at the venue and report the count.
- **Astra, "next bill" on the sample PDF:** Lea has CHF 1'300 franchise open; a next CHF 1'400 bill → she pays 1'310, insurer 90. Shows the threshold crossing.
- **Astra, two taps per number:** tap CHF 70 → "10 % × (1'000 − 300)"; tap 10 % → dated KVG/BAG sentence.
- **Neon, 40 % drug co-payment trap** (since 2024, not 20 %; only 25 points count toward the CHF 700 cap). Astra confirms. Use as a stress case.
- **Neon, cost waterfall + what-if explorer** for Q7: shows how total annual cost depends on actual costs for each franchise level, without picking one.
- **Neon, myCSS widget mockup + zero-personal-data handover card.**
- **Both, 2027 maternity change** (exemption from day one of pregnancy from 1 Jan 2027) and **vaccinations exempt from the franchise since 2026**: held-out cases that must leave the ordinary calculator.

## Calculator test vectors for `kvg_calc`
| Case | Bill | Remaining franchise | Remaining cap | Patient | Insurer |
|---|---:|---:|---:|---:|---:|
| Q2/Q9 | 1'000 | 300 | 700 | 370 | 630 |
| Bill v1 (Anna, D=500) | 1'200 | 500 | 700 | 570 | 630 |
| Bill v2 (Lea, D=2'500) | 1'200 | 2'500 | 700 | 1'200 | 0 |
| Lea's next bill | 1'400 | 1'300 | 700 | 1'310 | 90 |
| Q4 example | 200 | 50 | 700 | 65 | 135 |
| Cap almost reached | 200 | 0 | 5 | 5 | 195 |
| Exact boundary | 1'300 | 1'300 | 700 | 1'300 | 0 |

## Recommended plan (one paragraph)
Build Option A ("correctable conversation + bill ledger"). P0 by Fri 20:00: ASR on all 10 clips, structured read with Apertus, policy router, `kvg_calc`, ~15 dated source cards DE/FR, the four required outputs (bill calculation, Q7 factors, Q8 clarify, Q10 handover), number readback + repair. P1 by Sat 10:00: bill view with "next bill", tap-to-trace numbers, eval scoreboard (10 official + 12 own), dialect voice reply, teach-back with volunteers. P2 (cut first): myCSS mockup, what-if slider, local air-gapped 8B toggle, Italian, native-audio comparison. Feature freeze Sat 12:00, submit by 14:30 (official deadline, see `partners/css/event-info-and-mycss-integration.md`).

## Questions for the CSS mentors
1. The brief promised public CSS/BAG excerpts and guidance on citing sources: where are they?
2. The live judging uses "5 to 6 voice calls": our mic in the room, or their recordings? Which dialects?
3. Is a spoken reply in dialect valued, or is text enough?
4. Do the Basel model rules match the Notion page (open-weights TTS allowed, e.g. non-commercial-licensed voices)?
5. Can we test with a few CSS staff as teach-back volunteers?
