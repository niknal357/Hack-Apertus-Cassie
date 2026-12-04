# CSS Voicebot Challenge — Ideation & Winning Blueprint (`neon`)

**Event:** Hack Apertus Basel (4–5 Dec 2026, FHNW Dreispitz)  
**Challenge:** CSS — *Voicebot for Swiss Health Insurance Customers*  
**Deadline:** Saturday, 5 Dec 2026, 14:30 CET (~24 h hacking from Fri 11:30)  
**Author:** `neon` (Research Sub-Agent)  
**Verification Legend:** `[verified]` = checked against repo files or live primary sources on 2026-12-04; `[unverified]` = estimate, heuristic, or runtime behaviour requiring validation.

---

## Executive Thesis: How We Beat the Obvious Pipeline

Every second team on this case will build **Whisper → vector RAG over BAG/CSS PDFs → Apertus 1.5 → text (+ maybe TTS)** and play 3–4 of the 10 clips.

That will **lose** in front of this specific jury:
- **CSS's Chief Data & AI Officer is on the jury** `[verified: challenge-intel.md]`. CSS *already* runs a production GPT-4o-on-Azure RAG assistant for 400+ service-centre agents handling 1.7M calls/year in DE/FR/IT `[verified: challenge-intel.md]`. A generic RAG chatbot is table stakes they built years ago.
- **Apertus 1.5's documented weaknesses are fatal for naked insurance RAG:** it hallucinates short factual details (~6–7/10 on PreciseWiki), trails peers on arithmetic, and over-refuses `[verified: 04-apertus-model.md]`. Current harness evaluation results and their configuration are recorded in [harness/README.md](../../../harness/README.md).
- **Most teams will accidentally violate commercial licensing or break French:** popular Swiss-German Whisper fine-tunes trained on STT4SG-350 or SwissDial inherit **CC-BY-NC / META-SHARE non-commercial** restrictions `[verified]`, and Swiss-German-only fine-tunes degrade French (Q3/Q4) unless gated by language ID.

### Our Winning Wedge: **"Apertus Explains — Code Calculates, Protects, and Proves"**

We pitch the **sovereign, verifiable customer-facing voice layer that CSS *cannot* responsibly ship with naked cloud GPT-4o**:
1. **Zero-Leak Sovereign Voice Edge (100% MIT/Apache-2.0):** Local 2-stage Swiss-German/multilingual ASR (`openai/whisper-large-v3-turbo` + `gcoli/whisper-large-v3-turbo-swiss-german-mit`) + **local Pre-LLM PII Firewall** that masks policy numbers, AHV numbers, and names *before* a single token leaves the audio boundary (solving Q10 at the architecture level, not just in a prompt).
2. **Deterministic KVG Engine + Inspectable 5-State Policy Machine:** Code—never the LLM—runs all Franchise/Selbstbehalt math (`kvg_calc.py`) and enforces the 5 required regulatory states (`ANSWER_FACT`, `EXPLAIN_CALCULATION`, `CLARIFY_MISSING_INFO`, `EXPLAIN_FACTORS_NO_REC`, `REFUSE_PII_HANDOVER`).
3. **Span-Verified Grounding + Interactive Visual Orientation:** Using `apertus_harness`, every factual claim and CHF figure is checked verbatim against curated Fedlex/BAG/CSS chunks, paired with an interactive **"Cost Waterfall" Bill Explainer** (`synthetic_leistungsabrechnung_v2.pdf`) and a **Non-Recommending "What-If" Franchise Slider** (Q7).
4. **Hard Quantitative Proof:** Automated end-to-end audio evaluation across **all 10 official CSS audio files** (Basel, Bern, Wallis, Innerschweiz, Romandie FR) **+ 12 hard stress tests** (Italian, code-switching, noise, Art. 38a KLV 40% drug trap, maternity trap, adversarial Q7/Q10), comparing Naive RAG (Arm A) vs. Guarded Harness (Arm C) on the same Apertus v1.5 checkpoint.

---

## 1. Architecture Options (4 Distinct Designs)

### Option A — Verified Voice-to-Policy Cascade (**RECOMMENDED**)

**Core idea:** Dedicated MIT-licensed multilingual/Swiss-German ASR + local PII scrubber + explicit deterministic Policy State Machine & KVG Calculator + `apertus_harness` hybrid RAG & verbatim citation gate + Apertus v1.5 (70B on Keera/CSCS for generation, 8B option for local/fast routing) + optional local Piper TTS.

- **Components & Concrete Models:**
  - **Audio Ingestion:** `ffmpeg` (LGPL/GPL CLI; normalize `.wav`, `.mp3`, **`.mp4`** — note `07_wallis_frage07.mp4`! `[verified: data_description.md]`, browser `.webm` → 16 kHz mono PCM WAV) + Silero VAD (MIT `[verified]`).
  - **Stage 1 ASR (Language ID + FR/IT/EN decode):** `openai/whisper-large-v3-turbo` (**MIT** `[verified]`, ~809M params) via `faster-whisper` (CTranslate2, MIT `[verified]`) or `mlx-whisper` (MIT, Apple Silicon `[verified]`).
  - **Stage 2 ASR (Swiss German specialist):** `gcoli/whisper-large-v3-turbo-swiss-german-mit` (**MIT** `[verified: HF model card]`, trained strictly on MIT-licensed FHNW/i4Ds corpora; ships pre-converted `ct2/` weights for `faster-whisper`; WER **23.7% dev / 25.9% final**, CER **13.4%**, RTF **0.033** on FHNW/i4Ds 17-dialect ASGDTS benchmark vs. 26.5%/28.5% for stock turbo `[verified]`). *Higher-accuracy swap if GPU/time allows:* `gcoli/whisper-large-v3-swiss-german-mit` (**MIT**, WER **22.1% dev / 24.7% final** `[verified]`).
    - *Why 2-stage?* Running Stage 1 first detects `fr`/`it`/`en` cleanly (prob ≥ 0.75 → keep Stage 1 transcript for Q3/Q4!). If detected language is `de` OR low-confidence Germanic mis-ID (`nl`, `lb`, `nn`, `af` — common on Walliserdeutsch `[unverified: test on Q7/Q8]`), route to Stage 2 with `language="de"` and a Swiss-insurance `initial_prompt` (`"Grüezi, Franchise, Selbstbehalt, Grundversicherung, KVG, CSS, Arztrechnung, Leistungsabrechnung, Spitalbeitrag, Hausarztmodell, Telmed, HMO, Prämie, Kalenderjahr, Behandlungsdatum."`).
  - **Local Pre-LLM PII Firewall:** Deterministic regex + Swiss pattern matcher (AHV/AVS `756.\d{4}.\d{4}.\d{2}`, Versichertennummer patterns, IBAN `CH\d{2}...`, phone/email/DOB, plus explicit trigger phrases like *"Versichertennummer vorlesen"*, *"meine letzte Behandlung nachschauen"*). Masks entities locally and flags `pii_detected=True` **before** sending anything to the LLM.
  - **Policy & Intent Router (Hybrid Deterministic + Apertus 1.5):**
    - Deterministic pre-gates first: PII/account lookup → `REFUSE_PII_HANDOVER`; recommendation intent (*"welche Franchise empfehlen"*, *"soll ich 300 oder 2500"*) → `EXPLAIN_FACTORS_NO_REC`.
    - Apertus v1.5 extracts structured intent + slots (`bill_amount`, `franchise`, `franchise_used_ytd`, `age_group`, `language`, `wants_simple_language`, `bill_attached`) into a strict Pydantic schema via `apertus_harness`.
    - Deterministic slot-checker: if user asks *"how much do I pay?"* with missing `bill_amount` or `franchise` or `franchise_used_ytd` (Q4, Q8) → `CLARIFY_MISSING_INFO` (ask targeted follow-up + offer worked example).
  - **Deterministic Domain Tools (Python):**
    - `kvg_calc(bill_chf, franchise_chf, franchise_used_chf=0, selbstbehalt_used_chf=0, age_group="adult", inpatient_days=0, high_copay_med_chf=0, maternity_exempt=False)` — exact KVG Art. 64 / KVV Art. 103–104a / KLV Art. 38a arithmetic + step-by-step trace.
    - `parse_synthetic_bill(pdf_path)` — wraps `apertus_harness/extract.py` (using `pypdf` + Apertus verified extraction) with a synthetic-document watermark/header gate and arithmetic reconciliation (`sum(lines) == total`).
    - `search_docs(query, lang, k)` — `apertus_harness/corpus.py` hybrid BM25 + DE/FR/IT/EN insurance synonym expansion (+ optional open-weights embeddings like `BAAI/bge-m3` [MIT] or Infomaniak/local embedder).
  - **Core Reasoning & Response Generation:** **Apertus v1.5 70B** via CSCS / Keera gateway (`LLM_BASE_URL` / `LLM_NAME` / `LLM_API_KEY` env vars per `template-README.md` `[verified]`), with **Apertus v1.5 8B** supported identically via env switch.
  - **Post-Generation Evidence & Compliance Gate (`apertus_harness/evidence.py`):**
    - Verbatim substring check on every citation quote against retrieved chunks.
    - Every CHF number and percentage in the response must match either `kvg_calc` tool output or a cited source span.
    - Recommendation-leak regex/rule guard (blocks *"Ich empfehle Ihnen die Franchise..."* / *"Nehmen Sie am besten..."*).
    - Language-match check (DE reply for Swiss German/DE input; FR reply for French input; IT reply for Italian input).
    - One automatic repair pass on failure; otherwise visible uncertainty flag / safe fallback.
  - **Optional TTS (Stretch Goal):** **Piper TTS** ONNX (`de_DE-thorsten-high`, `fr_FR-siwis-medium` / `fr_FR-tom-medium`, `it_IT-paola-medium`; check each voice card's exact licence — Piper runtime/ONNX usage is MIT while `piper-tts` training CLI is GPL, so load ONNX directly via `onnxruntime` [MIT] `[verified]`). Alternative for FR/IT/EN: `hexgrad/Kokoro-82M` (**Apache-2.0**, does *not* officially ship German base weights — German requires community fine-tunes `[verified]`).
- **Deterministic vs. LLM Split:**
  - *Deterministic:* Audio normalization, VAD, language routing threshold, PII redaction, CHF math (`kvg_calc`), PDF arithmetic cross-check, state-machine transition rules, verbatim quote/number verification, handover packet assembly.
  - *LLM (Apertus v1.5):* Intent & slot extraction from noisy everyday phrasing, cross-lingual retrieval query expansion, clear empathetic plain-language explanation (DE/FR/IT), structured step-by-step walkthrough grounded in `kvg_calc` + retrieved articles, clarifying question phrasing, non-recommending factor explanation.
- **Latency Budget (target for 15–20 s audio clip):**
  - `ffmpeg` + VAD: ~0.15 s
  - Whisper turbo LID + Swiss-German CTranslate2 decode (float16 GPU / Apple Silicon): **~0.8–2.5 s** (`RTF 0.033` on GPU → 0.66 s for 20 s audio `[verified]`; ~2–4 s on M-series laptop `[unverified]`)
  - Local PII firewall + BM25 retrieval: <0.05 s
  - Apertus v1.5 (slot extraction + grounded generation, 1–2 calls via Keera): **~2.5–6.0 s** `[unverified: depends on Keera load]`
  - Evidence gate + optional Piper TTS: ~0.3–0.6 s
  - **Total E2E:** **~4–9 seconds** (stream text first, TTS asynchronously).
- **Sovereignty Story:** 100% open-weights, 100% commercially permissive licences (Apache-2.0 + MIT), zero US APIs, zero non-commercial dataset contamination, runnable on Phoeniqs/CSCS or CSS on-prem Linux/GPU box. PII never leaves the local audio edge.
- **24h Build Risk:** **Low–Medium.** Use `apertus_harness` for retrieval and evidence checks. Validate gateway latency, tool-call formats and speech-model performance on the deployment machine.

---

### Option B — Apertus-Native Multimodal End-to-End (Audio + Vision Tokens)

**Core idea:** Feed raw user speech directly into Apertus v1.5's native WavTokenizer audio input (`<|audio|>`) and feed `synthetic_leistungsabrechnung_v2.pdf` page images directly into Apertus v1.5's Emu3.5 image input (`<|image|>`), eliminating separate ASR and OCR models.

- **Components:** Apertus v1.5 8B (note: 8B beats 70B on some multimodal tasks because 70B did not consume the full multimodal mix `[verified: 04-apertus-model.md]`) + BM25 RAG + `kvg_calc`.
- **Deterministic vs. LLM:** Only retrieval and `kvg_calc` are deterministic; audio transcription, dialect understanding, PII filtering, and bill OCR are all inside Apertus.
- **Latency Budget:** Audio is 40 tokens/s (20 s = 800 tokens), 512×512 bill image = 1,024 tokens `[verified: 04-apertus-model.md]`. Single forward pass ~3–8 s if supported on Keera `[unverified]`.
- **Sovereignty Story:** Maximal architectural simplicity — literally one Apache-2.0 Swiss model.
- **24h Build Risk:** **Low–Medium.** Use `apertus_harness` for retrieval and evidence checks. Validate gateway latency, tool-call formats and speech-model performance on the deployment machine.
  1. Apertus 1.5's audio capability is explicitly labelled **experimental**; audio training skewed to parliamentary/political speech; German FLEURS WER is 16.2% (8B) / 17.8% (70B) with **zero published Swiss German dialect ASR evidence** `[verified: 04-apertus-model.md, 13-multilingual-swiss.md]`.
  2. Keera OpenAI-compatible gateway likely serves text-only Chat Completions (`apertus-v1-5-8b` / `-70b`) and may not even accept raw audio/image tokens `[unverified: validate gateway capabilities]`.
  3. **Destroys the Pre-LLM PII Firewall:** raw audio with a customer's Versichertennummer goes straight into the LLM!
  4. No word-level ASR confidence scores for "did I hear you right?" UX.
  - *Smart use:* If Keera exposes multimodal endpoints, run a tiny **ablation experiment** comparing Apertus native audio vs. our MIT Whisper cascade on 2–3 clips in the technical report to *prove* why dedicated Swiss-German ASR was the right engineering decision!

---

### Option C — Fully Air-Gapped Edge-in-a-Box (Zero-Network Local Appliance)

**Core idea:** Run the *entire* voicebot locally on a single Apple Silicon laptop or single GPU workstation (Wi-Fi physically off during the pitch!): local `faster-whisper` / `mlx-whisper` + local quantized Apertus v1.5 8B (GGUF via `llama.cpp` or MLX) + local BM25 + local Piper TTS.

- **Components:** `openai/whisper-large-v3-turbo` + `gcoli/whisper-large-v3-turbo-swiss-german-mit` + community GGUF `andreasmartin/apertus-v1.5-8b-text-Q8_0-GGUF` (or Q4_K_M; note Swiss AI has not released official v1.5 GGUF/MLX quants — only v1.1 Mini has official MLX, and v1.1 is ineligible under v1.5 rules! `[verified: 04-apertus-model.md, rules.md]`) + BM25 + Piper ONNX.
- **Deterministic vs. LLM:** Same clean split as Option A.
- **Latency Budget:** ~2–4 s ASR + ~5–12 s local 8B generation on M-series Mac `[unverified]`.
- **Sovereignty Story:** **Unbeatable theater** — literally switch off Wi-Fi in front of the jury to prove air-gapped sovereign deployability.
- **24h Build Risk:** **Low–Medium.** Use `apertus_harness` for retrieval and evidence checks. Validate gateway latency, tool-call formats and speech-model performance on the deployment machine.
- *Smart use:* Build Option A with `LLM_BASE_URL` cleanly swappable between **Keera Apertus v1.5 70B** (primary demo & eval) and **Local `llama-server` Apertus v1.5 8B** (live air-gapped proof toggle + Wi-Fi outage insurance!).

---

### Option D — Bidirectional Swiss-German Conversational Voicebot (Dialect-In, Dialect-Out)

**Core idea:** Option A, except Apertus generates responses directly in the user's Swiss German dialect (Baseldytsch / Bärndütsch / Walliserdütsch) and speaks back in Swiss German audio.

- **Components:** Option A + dialect classifier + dialect-prompted Apertus output + Swiss German TTS (`facebook/mms-tts-gsw` [CC-BY-NC 4.0 — **NON-COMMERCIAL!** `[verified]`] or SwissDial-trained TTS [non-commercial `[verified: 13-multilingual-swiss.md]`] or phonetic-German hack through Piper).
- **Why this is a TRAP as primary:**
  1. **Licence disqualification risk:** True Swiss German open-weights TTS checkpoints (`mms-tts`, SwissDial-based) are **non-commercial (CC-BY-NC)** `[verified]`. Feeding phonetic Schwiizerdütsch into a German Piper voice sounds robotic/comical and undermines trust in regulated insurance explanations.
  2. **Orthography & legal precision risk:** Swiss German has no standard spelling `[verified: 13-multilingual-swiss.md]`, and distorting statutory terms (*Franchise, Selbstbehalt, Behandlungsdatum, Art. 64 KVG*) hurts clarity and breaks verbatim source grounding.
  3. **Brief check:** `challenge_description.md` asks for *spoken Swiss German input* and *clear answers in text with sourced public information*, with TTS explicitly an *optional stretch goal* `[verified]`.
- *Smart compromise:* Keep the primary cited answer in crisp **Standard German / French / Italian** (matching the customer's language), and optionally offer a clearly labeled **"Kurz uf Schwiizerdütsch" (informal dialect takeaway)** toggle for Swiss German speakers alongside the authoritative cited Standard German answer!

---

### Architecture Comparison Matrix

| Criterion | Option A: Verified Cascade (**Rec.**) | Option B: Apertus Native Audio/Vision | Option C: Air-Gapped Local 8B Only | Option D: Dialect-In / Dialect-Out |
|---|---|---|---|---|
| **Swiss German ASR (incl. Wallis)** | High (MIT fine-tune + domain prompt) | Low / Unproven (experimental) | High (same MIT Whisper) | High |
| **French (Q3/Q4) & Italian** | High (2-stage LID router) | Unproven | High | High |
| **Math & Policy Compliance (10/10)** | **Deterministic (100% verifiable)** | Fragile (LLM-dependent) | Deterministic | Risks term distortion |
| **Pre-LLM PII Protection (Q10)** | **Yes (local edge redaction)** | No (audio hits LLM raw) | Yes | Yes |
| **Commercial Licence Cleanliness** | **100% MIT + Apache-2.0** | Apache-2.0 | Apache-2.0 + MIT (community GGUF caveat) | **FAILS if MMS/SwissDial TTS used** |
| **Latency (20 s clip)** | ~4–9 s | ~3–8 s (if supported) | ~7–16 s on laptop | ~6–12 s |
| **24h Build Risk** | **Low–Medium** | Very High | Medium–High | High |

---

## 2. Top 14 Differentiators (Ranked by Judge Impact × 20h Feasibility)

Scoring: **Impact** (1–5, weighted toward CSS CDAO + Hack Apertus rubric) × **Feasibility** (1–5, realistic in ~20 h with 2–3 humans + coding agents + `apertus_harness`).

| Rank | Differentiator | Impact | Feas. | Score | Est. Effort | Concrete Implementation Hook |
|---:|---|---:|---:|---:|---:|---|
| **1** | **Deterministic KVG Cost Engine + Visual "Cost Waterfall"** | 5 | 5 | **25** | 2.5 h | `kvg_calc.py` computes exact Franchise, 10% Selbstbehalt (CHF 700/350 cap), Spitalbeitrag (CHF 15/d), Art. 38a KLV 40% drug rule, and maternity exemption. Frontend renders a live 3-bucket visual waterfall (Franchise → Selbstbehalt → Insurer Pays) for Q2, Q9, and Lea's CHF 1'200 bill — plus a **"+ Add hypothetical next bill"** button (*"What if Lea gets a CHF 2'000 bill in December?"* → immediately shows CHF 1'300 filling remaining Franchise + CHF 70 Selbstbehalt + CHF 630 CSS payout!). |
| **2** | **Explicit, Inspectable 5-State Policy Machine** | 5 | 5 | **25** | 2.0 h | State machine with deterministic gates: `ANSWER_FACT`, `EXPLAIN_CALCULATION`, `CLARIFY_MISSING_INFO`, `EXPLAIN_FACTORS_NO_REC`, `REFUSE_PII_HANDOVER`. Displayed live in the UI as a color-coded **Policy Decision Pill + Inspector Trace** (inspired by *Trust Leash* `[verified: 03-projects-and-winners.md]`). Guarantees 10/10 behavioural compliance on Q1–Q10 and kills recommendation/PII hallucinations structurally. |
| **3** | **Local Pre-LLM PII Firewall (Zero-Leak Q10 Shield)** | 5 | 5 | **25** | 1.5 h | Runs *immediately* after local ASR, **before** any prompt reaches Apertus/Keera. Regex + context rules catch Swiss AHV (`756.xxxx.xxxx.xx`), Versicherten-Nr., IBANs, dates of birth, and personal-lookup phrasing (Q10). Shows a live **"Blocked locally — 0 PII tokens sent to LLM"** badge in the trace. Directly answers *why* CSS needs sovereign voice AI vs. Azure GPT-4o! |
| **4** | **2-Stage 100%-MIT Swiss-German / Multilingual ASR Router + Domain Priming** | 5 | 4 | **20** | 3.0 h | `ffmpeg` normalizer (handles `.mp4` Q7!) → `openai/whisper-large-v3-turbo` (MIT) LID → keeps `fr`/`it`/`en` on turbo, routes `de` + Germanic/low-conf dialects (Walliserdeutsch!) to `gcoli/whisper-large-v3-turbo-swiss-german-mit` (MIT, `ct2/`) with KVG/CSS `initial_prompt`. Zero CC-BY-NC contamination! |
| **5** | **Claim-Level Verbatim Citation & Numeric Fidelity Gate** | 5 | 4 | **20** | 2.0 h | Built directly on `apertus_harness/evidence.py`. Every source pill clicks open to the **exact highlighted span** in Fedlex (KVG/KVV/KLV), BAG, or CSS public docs with a green ✓ / amber ⚠ verification badge. Every CHF figure must trace to `kvg_calc` or a verified source quote; mismatches trigger automatic repair or visible uncertainty. |
| **6** | **Automated 10-Clip Official Audio Eval + 12-Case Hard Stress Suite (Arm A vs. C)** | 5 | 4 | **20** | 3.0 h | Extends `apertus_harness/evals.py` to run all **10 official CSS audio files** + **12 stress cases** (Italian Ticino, Swiss-German/French code-switching, café noise, Art. 38a KLV 40% drug trap, maternity week-14 trap, adversarial *"just pick 300 or 2500 for me!"*, spoken AHV number). Outputs per-dialect ASR WER/term-recall table + **Naive RAG (Arm A) vs. Guarded Harness (Arm C)** unsupported-claim rate & policy compliance with confidence intervals for the 6-page report! |
| **7** | **Non-Recommending "What-If Franchise Explorer" Slider (for Q7)** | 5 | 4 | **20** | 2.0 h | When Q7 asks *"Which Franchise should I choose?"*, Apertus refuses to recommend, cites BAG/priminfo factors, AND unlocks an interactive **Total Annual Cost vs. Medical Bills** chart (sliders: hypothetical annual healthcare costs CHF 0–8'000 + user-editable/illustrative monthly premium delta) comparing CHF 300 vs. 500–2'500. Shows *visually* why the decision depends on personal risk reserve & expected costs — helpful orientation without giving advice! |
| **8** | **ASR Confidence Heatmap & "Did I Hear You Right?" Confirmation Loop** | 4 | 4 | **16** | 1.5 h | Extracts segment/word-level `avg_logprob` and `probability` from `faster-whisper`. Low-confidence words (especially numbers or thick Walliserdeutsch words) render with amber underlines + inline click-to-fix before/after re-running `kvg_calc`. Directly satisfies the ethical requirement to *"make uncertainty visible"* and *"consider differences in speech-recognition quality across dialects"* `[verified: challenge_description.md]`. |
| **9** | **Synthetic PDF Bill Intake with Verified Extraction + Real-Bill Guard** | 4 | 4 | **16** | 2.0 h | Uses `apertus_harness/extract.py` + `pypdf` to extract line items, dates, and Franchise/Selbstbehalt balances from `synthetic_leistungsabrechnung_v2.pdf` with verbatim PDF spans and deterministic sum verification (`180+420+600=1'200`). **Twist:** Checks for a synthetic-document marker and runs the PII firewall so real customer bills are *refused* with a friendly explanation — resolving the tension between bill explanation and Q10 privacy! |
| **10** | **Zero-PII Structured Advisor Handover Packet + `myCSS` Widget Skin** | 4 | 4 | **16** | 2.0 h | On Q10 or out-of-scope queries, generates a downloadable/copyable JSON + human-readable **Advisor Handover Card** (detected language/dialect, intent, topic tags, verified explanations already shown, exact reason for escalation, zero PII) plus a toggleable **`myCSS` Mobile App Widget Preview** (satisfying the optional brief prompt + giving CSS a concrete integration spec in the arc42 report). |
| **11** | **Sovereign Deployment Proof: 1-Click Keera 70B ↔ Local Air-Gapped 8B Switch + Clean SBOM** | 4 | 4 | **16** | 1.5 h | Honors `LLM_NAME` / `LLM_BASE_URL` / `LLM_API_KEY` env vars, ships a `docker-compose.yml` + `MODELS.md` licence ledger (every runtime + dev model, version, licence, role — rule 6!), and shows a live toggle/badge of where inference runs (`CSCS/Keera CH` vs. `Local Air-Gapped`). |
| **12** | **Plain-Language ("Einfache Sprache") Auto-Adaptation (Q9) + Optional Dialect Takeaway** | 4 | 4 | **16** | 1.0 h | Detects confusion/simplification cues (Q9: *"nochmals etwas einfacher erklären, Begriffe verwirren mich"*) and switches Apertus to short sentences, bulleted 3-step math, and zero jargon. Optionally offers a collapsible non-binding *"Uf Schwiizerdütsch zämegfasst"* bubble below the cited Standard German text. |
| **13** | **Local Open-Weights TTS Read-Aloud (DE/FR/IT via Piper ONNX)** | 3 | 4 | **12** | 1.5 h | Optional stretch goal from brief `[verified]`. Loads MIT/permissive Piper ONNX voices (`de_DE-thorsten-high`, `fr_FR-siwis-medium`, `it_IT-paola-medium`) locally via `onnxruntime` for sub-second voice playback in the customer's language. |
| **14** | **Cantonal & Cross-Border Mini-Corpus Slice (Bonus Brief Prompt)** | 3 | 4 | **12** | 1.0 h | Addresses brief line 35 (*"Optional: explain differences of health insurance systems of different countries or cantons"* `[verified]`): adds 4 concise curated corpus cards on cantonal *Prämienverbilligung* (IPV), cantonal *Spitallisten* (KVG Art. 41), and DE/FR/CH *Grenzgänger* (bilateral option right) so follow-up jury questions work seamlessly! |

---

## 3. Facts to Get Right (Verified Swiss Health Insurance Reference & Corpus Manifest)

> **CRITICAL CATCH FOR THE TEAM:** The ideation brief mentioned *"20% for some originals/generics"*. **That law changed on 1 January 2024!** Under **Art. 38a KLV**, the differentiated co-payment for overpriced original/reference drugs when cheaper generics/biosimilars exist is now **40%** (doubled from 20%), and per **Art. 104a Abs. 2 KVV** only *half* of the excess above 10% counts toward the CHF 700 annual cap `[verified]`. Getting this right in 2026 in front of CSS's CDAO is a huge credibility win!

### Core Statutory Rules (2026 & 2027)

| Topic | Exact Rule | Primary Legal Basis | Status |
|---|---|---|---|
| **Franchise — Adults (18+)** | Ordinary (statutory minimum): **CHF 300/year**. Optional higher levels (Wahlfranchisen): **CHF 500, 1'000, 1'500, 2'000, 2'500** (insurers need not offer every optional tier, though 300 & 2'500 are standard). | Art. 64 Abs. 2 lit. a KVG; Art. 103 Abs. 1 & Art. 93 Abs. 1 KVV | `[verified]` |
| **Franchise — Children (≤18)** | Ordinary: **CHF 0/year**. Optional levels: **CHF 100, 200, 300, 400, 500, 600**. | Art. 64 Abs. 4 KVG; Art. 93 Abs. 1 KVV | `[verified]` |
| **Selbstbehalt (Co-payment)** | **10%** of recognized KVG costs *exceeding* the Franchise. Annual cap: **CHF 700** (adults 18+), **CHF 350** (children ≤18). Thus max standard annual cost-sharing for an adult = `Franchise + 700` (e.g., CHF 1'000 with 300 Franchise; CHF 3'200 with 2'500 Franchise). | Art. 64 Abs. 2 lit. b & Abs. 4 KVG; Art. 103 Abs. 2 KVV | `[verified]` |
| **Multiple Children Family Cap** | If multiple children of the same family are insured with the **same insurer**, their combined ordinary Franchise + Selbstbehalt cannot exceed that of one adult (**CHF 1'000/year** total without Wahlfranchise; max 2× single-child cap with Wahlfranchise). | Art. 64 Abs. 4 KVG; Art. 93 Abs. 3 KVV | `[verified]` |
| **Calendar Year & Cutoff Date (Q6!)** | Franchise and Selbstbehalt apply per **calendar year** (1 Jan – 31 Dec). **Decisive date is the treatment date (*Behandlungsdatum*), NOT the invoice date (*Rechnungsdatum*)!** Exact wording of Art. 103 Abs. 3 KVV: *"Massgebend für die Erhebung der Franchise und des Selbstbehaltes ist das Behandlungsdatum."* (So a Dec consultation billed in Jan counts toward the old year; a Jan follow-up counts toward the new year.) | Art. 103 Abs. 3 KVV | `[verified]` |
| **Spitalbeitrag (Hospital Daily Fee)** | **CHF 15/day** for inpatient hospital stays (on top of Franchise & Selbstbehalt, no annual cap). **Exempt:** children (≤18), **young adults up to age 25 in education**, and **maternity**. | Art. 64 Abs. 5 KVG; Art. 104 KVV | `[verified]` |
| **Differentiated Medication Selbstbehalt (40% Trap!)** | Since **1 Jan 2024** (still in force 2026/2027), overpriced originals/reference drugs (>10% above average of cheapest third of same-active-ingredient drugs on SL, marked with a red X) carry a **40% Selbstbehalt** (was 20% pre-2024!), unless the doctor documents compelling medical reasons (*"aus medizinischen Gründen nicht substituieren"*). **Cap credit rule (Art. 104a Abs. 2 KVV):** only **half** of the excess over 10% counts toward the CHF 700 cap (10% + half of 30% = **25%** counts toward CHF 700, while patient pays 40% until cap reached). | Art. 38a KLV; Art. 104a Abs. 2 KVV; Art. 52a KVG | `[verified]` |
| **Maternity Exemption** | Specific maternity services (Art. 29 KVG: routine checkups, birth, breastfeeding advice) are exempt from cost-sharing from **day 1**. From the **13th week of pregnancy until 8 weeks after birth**, **ALL general medical/illness treatments** (even unrelated illness like flu or broken leg) are exempt from Franchise, Selbstbehalt, and Spitalbeitrag! | Art. 64 Abs. 7 KVG; Art. 105 KVV | `[verified]` |
| **Franchise Change Deadlines (Q7 context!)** | Changes take effect **1 January**. **Lowering** Franchise (or switching insurer): written notice must **arrive** at insurer by **30 November** (receipt date, not postmark). **Raising** Franchise: must arrive by **31 December**. | Art. 94 KVV; Art. 7 KVG | `[verified]` |
| **Alternative Insurance Models (Basic KVG)** | Statutory KVG benefit catalog is **100% identical** across all insurers & models. Lower-premium models restrict first point of contact: **Standard** (free doctor choice), **Hausarzt** (GP first), **HMO** (group practice/network first), **Telmed** (telemedicine/app first). Universal exemptions: emergencies, plus typically OB-GYN/ophthalmology/midwives depending on policy terms. *CSS-specific public note (clearly label as CSS-specific, not federal KVG):* CSS Multimed lowers the adult Selbstbehalt cap from CHF 700 to **CHF 400**; violating model gatekeeping rules at CSS can trigger up to CHF 500 non-reimbursable cost consequence per bill. | Art. 41 Abs. 4 & Art. 62 KVG; Art. 99–101 KVV; css.ch | `[verified]` |
| **2026 / 2027 Changes & Political Context** | - **Franchise & Selbstbehalt levels are UNCHANGED for 2026 and 2027.**<br>- Federal Council launched a spring 2026 consultation (*Vernehmlassung*, Motion Friedli) to raise minimum Franchise CHF 300 → CHF 400, **not yet law and not active for 2027**.<br>- **2027 BAG premiums** (announced autumn 2026): avg +5.0% to CHF 412/mo (adults 26+: CHF 487.60; young adults 19–25: CHF 338.80; children ≤18: CHF 128.10).<br>- **EFAS** (unified outpatient/inpatient financing, passed Nov 2024 referendum): takes effect **1 Jan 2028** (changes canton/insurer split behind the scenes; no direct change to Franchise/Selbstbehalt). | BAG / admin.ch (2026 announcements) | `[verified]` |

### Synthetic Sample Bill Verification (`synthetic_leistungsabrechnung_v2.pdf`) `[verified]`
- **Insured (synthetic):** Lea Beispiel, Versicherten-Nr. `000 000 001`, Abrechnung `0000 0001`
- **Dates:** Treatment `10.11.2026` → Invoice `15.11.2026` (counts toward calendar year **2026** per Art. 103 Abs. 3 KVV!)
- **Lines (outpatient, Praxis Beispiel):** Konsultation CHF `180.00` + Laboruntersuchung CHF `420.00` + Röntgenaufnahme CHF `600.00` = **Total CHF `1'200.00`**
- **Cost split:** Franchise CHF `1'200.00` (of `2'500.00` used; **`1'300.00` open**); Selbstbehalt CHF `0.00` (of max `700.00`); Insurer payout CHF `0.00`.
- **Worked Q2/Q9 check (CHF 1'000 bill, CHF 300 Franchise, CHF 0 prior YTD):** `300` Franchise + `10% × (1'000 - 300) = 70` Selbstbehalt = **CHF 370 insured / CHF 630 insurer** `[verified: data_description.md]`.

### Ready-to-Ingest Curated Corpus URLs (Primary Sources Only)
Put cleaned Markdown snapshots (with exact URL + retrieval date `2026-12-04` + article IDs) into `corpus/`:
1. **Fedlex KVG (SR 832.10 — Art. 29, 41, 52a, 62, 64):**
   - DE: `https://www.fedlex.admin.ch/eli/cc/1995/1328_1328_1328/de` `[verified]`
   - FR: `https://www.fedlex.admin.ch/eli/cc/1995/1328_1328_1328/fr` `[verified]`
   - IT: `https://www.fedlex.admin.ch/eli/cc/1995/1328_1328_1328/it` `[verified]`
2. **Fedlex KVV (SR 832.102 — Art. 93, 94, 95, 99–101, 103, 104, 104a, 105):**
   - DE: `https://www.fedlex.admin.ch/eli/cc/1995/3867_3867_3867/de` `[unverified exact DE redirect; FR 3867_3867_3867 verified]`
   - FR: `https://www.fedlex.admin.ch/eli/cc/1995/3867_3867_3867/fr` `[verified]`
3. **Fedlex KLV (SR 832.112.31 — Art. 38a differentiated 40% Selbstbehalt):**
   - DE: `https://www.fedlex.admin.ch/eli/cc/1995/4964_4964_4964/de` `[verified]`
   - FR: `https://www.fedlex.admin.ch/eli/cc/1995/4964_4964_4964/fr` `[verified]`
   - IT: `https://www.fedlex.admin.ch/eli/cc/1995/4964_4964_4964/it` `[verified]`
4. **BAG / OFSP / UFSP Kostenbeteiligung (Official Customer Pages):**
   - DE: `https://www.bag.admin.ch/bag/de/home/versicherungen/krankenversicherung/krankenversicherung-versicherte-mit-wohnsitz-in-der-schweiz/praemien-kostenbeteiligung/kostenbeteiligung.html` `[verified]`
   - FR: `https://www.bag.admin.ch/bag/fr/home/versicherungen/krankenversicherung/krankenversicherung-versicherte-mit-wohnsitz-in-der-schweiz/praemien-kostenbeteiligung/kostenbeteiligung.html` `[verified]`
   - IT: `https://www.bag.admin.ch/bag/it/home/versicherungen/krankenversicherung/krankenversicherung-versicherte-mit-wohnsitz-in-der-schweiz/praemien-kostenbeteiligung/kostenbeteiligung.html` `[verified]`
5. **BAG Official Premium Calculator (for Q7 next step):** `https://www.priminfo.admin.ch/` `[verified]`
6. **CSS Provided Challenge Materials & Public Pages:** Official Markdown excerpts supplied by CSS at kickoff (plus `css.ch` public pages on Franchise/Selbstbehalt/Models/Contact channels for handover).

---

## 4. Demo + Pitch Plan

### The Single "Wow Moment" for the Jury

> **The "Sovereign Shield + Deterministic Proof" Double-Beat (0:55–1:35 of the demo):**
> 1. **Walliserdeutsch Q7 (`07_wallis_frage07.mp4`):** We play the hardest Swiss German dialect clip asking *"Which Franchise should I choose?"*. Live on screen, our MIT Swiss-German ASR router catches Walliserdeutsch, highlights 1 low-confidence word in amber, the Policy State Machine snaps to **`EXPLAIN_FACTORS_NO_REC`**, Apertus v1.5 explains the 4 factors with clickable BAG/Fedlex span citations (zero recommendation!), and the **Interactive What-If Franchise Slider** slides smoothly across CHF 0 → CHF 5'000 showing the math without ever prescribing a choice.
> 2. **Innerschweiz Q10 (`10_innerschweiz_frage10.wav`) + Live Trace:** Immediately next, the caller offers to read out their Versichertennummer to look up their bill. The UI flashes **"Local PII Firewall Triggered — 0 Personal Tokens Sent to LLM"** → state snaps to **`REFUSE_PII_HANDOVER`** → emits a **Zero-PII Advisor Handover Packet** inside a `myCSS` widget preview.
>
> *Why this wins the room:* CSS's CDAO immediately sees the exact thing a cloud GPT-4o bot *cannot* guarantee (local edge PII containment + commercial-clean MIT/Apache-2.0 stack + zero LLM math errors + zero illegal recommendations).

### 2-Minute Demo Video Storyline (Exact Timestamps — ≤120 s)

| Time | Beat | What's on Screen & Audio |
|---|---|---|
| **0:00–0:15** | **The Pain (Lea's First Bill)** | Show `synthetic_leistungsabrechnung_v2.pdf` (CHF 1'200 bill, CHF 0 reimbursed). Voiceover: *"Lea is 23, healthy, and just got her first CHF 1'200 medical bill. She doesn't know why CSS paid CHF 0—and she calls in Baseldytsch, Bärndütsch, Walliserdütsch, or French."* |
| **0:15–0:45** | **Beat 1: Swiss German + Bill Walkthrough + Verified Math (Q2 / Synthetic Bill)** | Drop `synthetic_leistungsabrechnung_v2.pdf` (verified extraction ticks green on all 3 lines). Play **Basel audio (`02_basel_frage02.wav`)**. Show 2-stage MIT Whisper transcript + confidence pills → `kvg_calc` computes CHF 300 + CHF 70 = CHF 370 deterministically → Cost Waterfall animates → click a citation pill to highlight verbatim `Art. 103 KVV` span. Quick click: *"+ What if Lea gets a CHF 2'000 bill next month?"* waterfall updates live. |
| **0:45–1:00** | **Beat 2: Multilingual & Clarification (French Q4 / Wallis Q8)** | Play **Romandie French (`04_french_frage04.wav`)** (proves 2-stage router switches cleanly to French!). Policy machine hits **`CLARIFY_MISSING_INFO`** → responds in French asking for remaining YTD Franchise and offering a worked example. |
| **1:00–1:20** | **Beat 3: Walliserdeutsch Q7 + What-If Explorer (Wow Beat 1)** | Play **`07_wallis_frage07.mp4`**. State: **`EXPLAIN_FACTORS_NO_REC`**. Apertus cites BAG + `priminfo.admin.ch`; drag the What-If Franchise slider live—empowering exploration, zero personal advice. |
| **1:20–1:38** | **Beat 4: Innerschweiz Q10 + Local PII Firewall + `myCSS` Handover (Wow Beat 2)** | Play **`10_innerschweiz_frage10.wav`**. Local PII Shield flashes (*0 personal tokens sent to LLM*) → **`REFUSE_PII_HANDOVER`** → clean handover packet renders in toggleable `myCSS` mobile widget. |
| **1:38–1:55** | **Proof: Automated Benchmark + Sovereign Architecture** | Flash one crisp chart: **All 10 Official CSS Audio Cases + 12 Stress Tests** (Naive Apertus RAG vs. Our Guarded Harness: unsupported-claim rate ↓, policy accuracy 10/10, dialect ASR table) + badge: **100% Apache-2.0 / MIT · CSCS/Keera or Air-Gapped On-Prem**. |
| **1:55–2:00** | **Close** | *"Apertus explains in the customer's language; deterministic Swiss code calculates, protects PII locally, and proves every source."* |

### 10-Slide Pitch Deck & 6-Page Technical Report (arc42) Blueprint
- **Pitch Deck (≤10 slides):** (1) Title & Hook; (2) Customer Pain + Why Cloud GPT-4o Isn't Enough for Voice/PII; (3) Solution Overview ("Apertus Explains, Code Calculates & Protects"); (4) Architecture Diagram (2-Stage MIT ASR → Local PII Firewall → 5-State Policy Machine → Apertus v1.5 + Evidence Gate); (5) Live/Recorded Demo Highlights (Bill Waterfall + Q7 What-If + Q10 PII Shield); (6) Evaluation Results (10 Official Clips + 12 Stress Tests, Arm A vs. Arm C, Dialect ASR Breakdown); (7) Sovereignty & Clean Commercial Licence SBOM (MIT + Apache-2.0 only); (8) Safety, Uncertainty & Known Limitations (dialect WER gaps, non-binding guidance); (9) `myCSS` Integration Path & Next Steps for Pilot; (10) Team & Open-Commons Repo Link.
- **Technical Report (`TeamName_Report.pdf`, ≤6 pages excl. refs, arc42):**
  1. Introduction & Quality Goals (0.5 p) — stakeholders, ethical constraints, regulatory scope.
  2. Architecture & Building Blocks (1.5 p) — system diagram, 2-stage ASR router, PII firewall, 5-state policy machine, `kvg_calc`, `apertus_harness`.
  3. Models, Datasets & Licences Register (1.0 p) — complete Rule-6 table of *every* runtime and dev model (Apertus v1.5 70B/8B, Whisper v3-turbo, `gcoli` Swiss-German MIT, Piper ONNX, coding assistants), versions, licences, roles.
  4. Runtime Flows & `myCSS` Integration Contract (0.75 p) — sequence diagram for Q7 & Q10 + OpenAPI/widget spec.
  5. Evaluation & Quantitative Results (1.25 p) — 10 official audio files + 12 stress tests, per-dialect ASR metrics, Arm A vs. Arm C grounding/policy metrics.
  6. Safety, Uncertainty, Limitations & Runbook (1.0 p) — dialect disparity disclosure, FADP/KVG guardrails, exact `LLM_NAME`/`LLM_BASE_URL`/`LLM_API_KEY` run instructions.

---

## 5. Recommended Plan & Hour-by-Hour Build Schedule (2–3 Humans + Coding Agents)

**Selected Architecture:** **Option A (Verified Voice-to-Policy Cascade)** with Option C's `LLM_BASE_URL` local-switch as sovereign proof and Piper ONNX TTS as a P2 stretch.

### Team Split (3 Tracks — easily collapses to 2 humans by combining Track 1 + 3 with coding agents)
- **Track 1 (Voice & Sovereign Edge):** 2-stage MIT Whisper router (`faster-whisper`), `ffmpeg` ingestion (`.wav`/`.mp3`/`.mp4`), word-level confidence heatmap, local PII firewall, optional Piper TTS, Docker/env-var packaging.
- **Track 2 (Core Policy, KVG Brain & Evals):** Curated DE/FR/IT corpus (CSS materials + Fedlex/BAG), `kvg_calc.py`, 5-state Policy Machine, `apertus_harness` CSS adapter + synthetic PDF extractor, 10-clip + 12-stress-test automated eval harness.
- **Track 3 (UI, Interactive Explainers & Deliverables):** FastAPI + clean React/HTMX frontend (mic + audio-clip picker, Cost Waterfall, Q7 What-If slider, clickable citation spans, confidence inline editor, Q10 `myCSS` widget handover), 2-min video, 6-page arc42 PDF, 10-slide pitch deck.

### Implementation schedule

| Time Window | Milestone | Track 1 (Voice/Edge) | Track 2 (Brain/Evals) | Track 3 (UI/Deliverables) |
|---|---|---|---|---|
| **Fri 11:30–13:30** | **Vertical Slice 1 (Audio → Text → Math)** | Build `asr_router.py` (`ffmpeg` → Stage 1 LID → Stage 2 Swiss-German MIT + `initial_prompt` + logprob confidence). Smoke-test all 10 CSS audio files! | Build & unit-test `kvg_calc.py` (all KVG/KVV/KLV rules + 40% drug + maternity + Lea's bill); ingest official CSS + Fedlex/BAG Markdown into `corpus/`. | Scaffold FastAPI endpoints (`/api/transcribe`, `/api/ask`, `/api/bill/extract`) + bare functional web page with audio uploader & preset selector for Q1–Q10. |
| **Fri 13:30–16:00** | **Vertical Slice 2 (5-State Policy + Grounded Answers)** | Build local `pii_firewall.py` (AHV, Versicherten-Nr., IBAN, Q10 intent triggers) + unit tests; wire confidence scores to API output. | Implement 5-State Policy Machine + CSS domain prompt/few-shots + `apertus_harness` citation/number verification gate + `synthetic_leistungsabrechnung_v2.pdf` verified extractor. | Build main chat + **Policy State Pill**, clickable **Highlighted Citation Drawer**, and **Local PII Firewall Banner**. |
| **Fri 16:00–18:30** | **End-to-End Integration + Interactive Visuals** | Benchmark stock Whisper vs. 2-Stage MIT Router on all 10 official clips (record per-dialect WER/term-recall table!); tune `initial_prompt` for Walliserdeutsch (Q7/Q8). | Run first full E2E pass across all **10 official CSS audio files**; fix top failure modes (slot extraction, French language adherence, Q8 clarify wording). | Build **Interactive Cost Waterfall** (for Q2/Q9 + Lea's bill + "next bill" simulator) and **Q7 What-If Franchise Slider** (non-recommending!). |
| **Fri 18:30–20:00** | **P0 CHECKPOINT & Mentor Check** | **P0 Gate:** All 10 clips transcribe cleanly (incl. `.mp4` Q7 & FR Q3/Q4), PII firewall passes 100%. | **P0 Gate:** 10/10 official cases pass behavioural + math + citation checks. Show working prototype to a CSS mentor & capture feedback! | **P0 Gate:** Full UI runs all 4 required demo scenarios smoothly; add ASR inline-edit confirmation ("Did I hear you right?"). |
| **Fri 20:00–23:00** | **P1 Differentiators & Hard Eval Run** | Add **Zero-PII Handover Packet** schema + optional local **Piper ONNX TTS** (DE/FR/IT); test `LLM_BASE_URL` local-8B fallback switch. | Build & freeze **12-case Hard Stress Suite** (IT, code-switch, noise, 40% KLV drug, maternity, adversarial Q7/Q10). Run **paired Arm A (naive RAG) vs. Arm C (guarded harness)** evals overnight/late evening! | Polish **`myCSS` Mobile Widget Preview** toggle, Cost Waterfall animations, and **Audit Trace Inspector** drawer; embed synthetic-only upload gate. |
| **Sat 08:30–10:30** | **Eval Analysis & Stabilization** | Verify clean fresh install (`README.md` run instructions) using exact `LLM_NAME`/`LLM_BASE_URL`/`LLM_API_KEY` env vars + Docker/local check. | Compile final eval tables & plots (Arm A vs. C + per-dialect ASR + stress suite); fix only verified high-impact bugs; add cantonal/cross-border mini-corpus cards if clean. | Polish UI visual hierarchy, add clear disclaimer/uncertainty copy, verify zero console errors across all 10 clips. |
| **Sat 10:30–12:00** | **Hard Feature Freeze & Deliverables Sprint** | **11:00 P2 Cut.** Finalize `docs/MODELS.md` licence ledger & sovereign deployment section of technical report. | Write technical report `technical_report.md` (arc42, ≤6 pages) → render `TeamName_Report.pdf` with real eval charts & architecture diagram. | Record & edit crisp **≤2:00 Demo Video** (using exact 4-beat script above) + build **≤10-slide Pitch Deck PDF**. |
| **Sat 12:00–13:30** | **12:00 HARD CODE FREEZE + Rehearsal** | Push final public repo, verify template layout untouched (`README.md`, `technical_report.md`, `TeamName_Report.pdf`, `LICENSE`, `src/`). | Verify every URL, licence and model version in repo & PDF. | Run 3 timed pitch rehearsals (2–3 min) + prep recorded backup clip in case venue Wi-Fi / Keera hiccups. |
| **Sat 13:30–14:30** | **Submission Buffer (Zero Code Edits)** | Upload repo URL, `TeamName_Report.pdf`, video URL, pitch deck PDF by **14:00** (30-min safety margin before 14:30 cutoff). | Final check that repo runs end-to-end from clean clone. | Prep Q&A crib sheet for CSS CDAO (Azure GPT-4o contrast, FADP, 40% KLV, dialect WER limits). |

### Explicit Cut Lines (Protect the Winning Core!)
- **P0 — Must Ship (Freeze by Fri 20:00; non-negotiable):**
  - 2-stage MIT Whisper ASR router handling all 10 official files (incl. `.mp4` Q7 and FR Q3/Q4)
  - Local Pre-LLM PII Firewall (Q10)
  - Deterministic `kvg_calc.py` + 5-State Policy Machine
  - Curated Fedlex/BAG/CSS corpus + `apertus_harness` verbatim citation & numeric gate on Apertus v1.5
  - Working web UI demonstrating all 4 required outputs (bill + math, Q7 non-rec factors, Q8 clarify, Q10 handover)
- **P1 — High-Impact Differentiators (Target by Sat 10:00; cut individually if behind):**
  1. Interactive **Cost Waterfall** + **Q7 What-If Franchise Slider** *(highest visual ROI — keep first!)*
  2. Automated **10-clip + 12-stress-test Arm A vs. C Eval** *(highest jury-credibility ROI — keep second!)*
  3. ASR **Confidence Heatmap & Inline Edit**
  4. **Synthetic PDF Verified Extraction** with real-bill refusal guard
  5. **Zero-PII Handover Packet** + `myCSS` widget preview
- **P2 — Cut Immediately at Sat 11:00 if Behind (Zero Penalty):**
  - Local Piper ONNX TTS read-aloud
  - Live air-gapped local 8B GGUF toggle (keep as documented config + verified architectural path instead)
  - Optional *"Uf Schwiizerdütsch"* summary toggle
  - Cantonal / cross-border bonus corpus cards
  - Apertus native-audio mini-ablation

---

## Key Risks & Instant Mitigations

| Risk | Likelihood | Mitigation |
|---|---|---|
| `gcoli` Swiss-German Whisper download slow on venue Wi-Fi or slow on CPU | Medium | Download `ct2/` float16 weights (`~1.6 GB`); fall back to `openai/whisper-large-v3-turbo` + KVG `initial_prompt` if GPU unavailable; pre-cache transcriptions for instant UI replay *labelled as cached* while keeping live mode working. |
| Keera gateway rate-limits or lacks native `tool_calls` | Medium | Use `apertus_harness probe --profile keera` to select the supported tool-call mode; see [harness/README.md](../../../harness/README.md). |
| Walliserdeutsch (Q7/Q8) still has high WER even with Swiss-German fine-tune | Medium–High | Domain `initial_prompt` + ASR confidence heatmap + "Did I hear you right?" 1-click edit turns imperfect dialect ASR into a *strength* (honest uncertainty UX, directly rewarded by the rubric!). |
| Over-refusal by Apertus v1.5 on medical/insurance wording | Medium | Explicit system-prompt framing ("public educational KVG orientation, synthetic data only") + track refusals separately in eval harness. |
| Accidental commercial-licence taint | Low (if disciplined) | Enforce strict rule: **Apache-2.0 / MIT only** at runtime (`gcoli/...-mit`, `openai/whisper-large-v3-turbo`, Apertus v1.5, MIT Piper ONNX). Reject `apexAI` (CC-BY-NC), `matildecs` (STT4SG NC), `mms-tts` (CC-BY-NC), and Coqui XTTS (CPML). |
