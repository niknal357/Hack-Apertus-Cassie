# Swiss German ↔ Standard German Translation Module — Recommendation (Neon)

## Decision (TL;DR)

Ship **one single bidirectional, 8-dialect QLoRA adapter on [`swiss-ai/Apertus-v1.1-4B-Instruct-MLX-INT4`](https://huggingface.co/swiss-ai/Apertus-v1.1-4B-Instruct-MLX-INT4)** (Apache-2.0, **2.49 GB**, already cached locally `[verified]`) running locally via **`mlx-lm` with per-dialect KV-cached system prefixes**, paired with **deterministic number-preservation + per-dialect Piper pronunciation guardrails**.

- **Direction:** Primarily `DE → {AG, BE, BS, GR, LU, SG, VS, ZH}` for sentence-streamed TTS output, plus `GSW → DE` (~15% of training mix) for typed dialect input, code-switching, and round-trip demo. **French bypasses translation completely** (routed straight through Apertus v1.5 70B in French).
- **Speed target:** **~0.8–1.0 s/sentence** translate + **~0.3 s** Piper TTS = **~1.1–1.3 s** time-to-first-audio after 70B sentence 1, and **~0 s inter-sentence gap** via async pipelining. Stretch test **`Apertus-v1.1-1.5B-Instruct-MLX-INT4`** (1.04 GB, ~0.4–0.5 s/sentence) once 4B is proven; adopt 1.5B only if within ≤2 chrF++ of 4B.
- **Compliance:** Core CSS understanding/explanation stays on **Apertus v1.5 70B/8B** (Rule 1). Dialect translation is a supporting task running on **Apertus v1.1 4B** (open-weights, Apache-2.0, on-prem capable — Rules 3 & 5 `[verified]` via [rules-and-voice-stack.md](file:///Users/benajaheger/.t3/worktrees/Apertus/t3-e9473afd-f410bfb9ea6be7dd/hackathon/partners/css/rules-and-voice-stack.md)).
- **Critical data warning:** `buenavista62/swissdial_dataset_v1_1` and `Rezakakooee/swissdial_raw` on HF are **empty repos** (`.gitattributes` only) `[verified]`. Request official ETH SwissDial v1.1 immediately, but **do not block on it**: build today from `absolak/swiss-german-wiki-pairs` + `i4ds/swiss-german-city-sentences_val` + native-vetted synthetic CSS/conversational distillation.

---

## 1. Architecture: One Model vs. Two vs. Multi-LoRA

**Choose one unified bidirectional, multi-dialect LoRA adapter** conditioned on compact control tags (`<dir>DE2GSW</dir><dialect>BE</dialect>`) + a ~180-token per-dialect grammar/orthography card.

| Option | Pros | Cons | Verdict |
|---|---|---|---|
| **1 unified LoRA (DE↔8 dialects)** | Cross-dialect transfer helps sparse dialects (GR, LU, VS); **1 model in RAM (~3.2 GB)**; instant dialect switch via cached KV prefix; simple train/deploy | Slight capacity sharing across 8 dialects (mitigated by `r=16` + dialect card) | **Winner** |
| 2 models (DE→GSW + GSW→DE) | Isolated capacity | 2× RAM (~6.4 GB on 16 GB M4 leaves almost none for Whisper + Piper + OS); 2× training time | Reject |
| 8 per-dialect LoRAs (hot-swap) | Dedicated per-dialect weights | Weak dialects (GR has only 8 labeled wiki rows!) overfit badly; adapter load/fuse latency on switch | Reject |

**Is `GSW → DE` actually needed?**
- **Not on the voice happy path:** `gcoli/whisper-large-v3-turbo-swiss-german-mit` already translates spoken Swiss German directly to Standard German, and stock Whisper handles French (see the voice implementation guidance in `rules-and-voice-stack.md`).
- **Yes as a cheap secondary skill (15% of training mix):** Handles (1) typed Swiss German in chat / live judge testing, (2) residual dialect words/code-switching leaking through STT, and (3) the user's requested bidirectional tool. Because `absolak/swiss-german-wiki-pairs` gives 88,977 real `gsw→de` pairs for free, adding `GSW→DE` costs almost zero extra effort.

---

## 2. Base Model Selection

| Candidate | Size (Disk / RAM) | Multilingual IF / Avg | M4 16 GB Speed (30 tok) | Trainable on M4? | Verdict |
|---|---|---|---|---|---|
| **`Apertus-v1.1-4B-Instruct-MLX-INT4`** | **2.49 GB** / ~3.2 GB `[verified]` | **0.550 / 0.473** `[verified]` | ~30–40 tok/s → **~0.8–1.0 s** `[unverified]`* | **Yes** (`mlx_lm.lora`, ~5–6 GB RAM) `[verified]` | **Primary** |
| **`Apertus-v1.1-1.5B-Instruct-MLX-INT4`** | **1.04 GB** / ~1.5 GB `[verified]` | 0.434 / 0.382 `[verified]` | ~65–85 tok/s → **~0.4–0.5 s** `[unverified]`* | **Yes** (~3 GB RAM, ~2× faster) | **Speed candidate** |
| `Apertus-v1.1-0.5B-Instruct-MLX-INT4` | 0.31 GB `[verified]` | 0.328 / 0.318 `[verified]` | ~150+ tok/s | Yes | Too weak on 8-dialect grammar |
| `Apertus-v1.5-8B` (gated auto, BF16 17.6 GB / GGUF Q4 4.8 GB) | 4.8–17.6 GB `[verified]` | Stronger, 262k ctx | ~15–20 tok/s on M4 (tight RAM) | Only on event GPU | Use **only** if event gives A100/H100 |
| `facebook/nllb-200-distilled-600M` / `google/byt5-base` | ~1.2–2.4 GB | N/A | Fast on GPU | Requires PyTorch FT | **Baseline only**: NLLB-200 lacks `gsw_Latn` (`als_Latn` is Tosk Albanian `[verified]`) & is CC-BY-NC-4.0; no 8-dialect control |

*Speed estimates derived from Apple M4's verified **120 GB/s** unified memory bandwidth (`120 / 2.49 GB ≈ 48 tok/s` ceiling for 4B INT4; `120 / 1.04 GB ≈ 115 tok/s` for 1.5B INT4) `[verified HW, unverified actual tok/s — measure at Hour 1]`. Benchmark scores from [`swiss-ai/Apertus-v1.1-4B-Instruct`](https://huggingface.co/swiss-ai/Apertus-v1.1-4B-Instruct) card `[verified]`.

**Why `Apertus-v1.1-4B-Instruct-MLX-INT4` wins now:**
1. Already downloaded in `~/.cache/huggingface/hub/` `[verified]`; uses QAD (quantization-aware distillation) with 4-bit weights and 6-bit `embed_tokens`/`lm_head` `[verified, config.json]`.
2. **Native `mlx-lm` support verified** in [`ml-explore/mlx-lm/mlx_lm/models/apertus/layers.py`](https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/models/apertus/layers.py), including custom `XieLU` activation and standard linear projections (`self_attn.{q,k,v,o}_proj`, `mlp.{up,down}_proj` — note: **no `gate_proj`** because xIELU is non-gated) `[verified]`.
3. Fits comfortably on 16 GB M4 alongside `gcoli` Whisper (~1.6 GB) and Piper (~64 MB/voice).

---

## 3. Adaptation Method & Dialect/Piper Faithfulness

Combine **4 complementary layers** rather than betting everything on one:

1. **QLoRA SFT via `mlx_lm.lora`:**
   - Base: `swiss-ai/Apertus-v1.1-4B-Instruct-MLX-INT4`; `rank=16`, `scale=32`, `num_layers=24`, target keys `["self_attn.q_proj", "self_attn.k_proj", "self_attn.v_proj", "self_attn.o_proj", "mlp.up_proj", "mlp.down_proj"]`, `batch_size=2`, `grad_accumulation_steps=4`, `lr=1e-4` cosine, `max_seq_length=512`, `mask_prompt=true` (loss on target translation tokens only!).
   - Memory: ~4.5–6 GB peak on M4 16 GB; throughput ~200–350 tok/s → **~12k short sentence pairs (~1.2M tokens, 2 epochs) train in ~45–90 min** `[unverified — confirm iter/s on 100-step smoke test]`. If event GPUs are available, run BF16 LoRA on `Apertus-v1.1-4B-Instruct` or `Apertus-v1.5-8B` via TRL/PEFT in ~10 min and quantize to MLX INT4.
2. **Compact Per-Dialect Grammar & Orthography Cards (~180 tokens, KV-cached):**
   - One card per dialect (`AG, BE, BS, GR, LU, SG, VS, ZH`) encoding shibboleths: pronoun politeness (`Si/Ihne/Öich` vs `du`), verb plurals (1-form `-e/-ed` West vs `-et/-ed` East), l-vocalization (`Milch→Miuch` in BE/LU vs `Milch` in ZH/BS), vowel shifts (`Jahr/Johr`, `nid/nit/nöd/nit`, `und/ond`, `gsii/gsee`), and Wallis/BS/GR markers (`isch/ischt`, `Chind/Kind`, `üü/ii`).
   - Used **both** in the teacher synthesis prompt and as the fixed KV-cached prefix at inference.
3. **SwissDial / Piper Orthography Alignment (`espeak "de"` aware):**
   - All 8 [`d41k4n/piper-swissdial`](https://huggingface.co/d41k4n/piper-swissdial) voices (`de_CH-swissdial_{ag,be,bs,gr,lu,sg,vs,zh}-medium`, CC-BY-NC-4.0) use **`espeak` voice `"de"`** fine-tuned on ETH SwissDial v1.1 spellings `[verified, onnx.json]`.
   - Keep **two clean output forms** from a deterministic post-processor:
     - **Display dialect text:** Readable Swiss German (`"Franchise"`, `"CHF 1'200"`).
     - **TTS-normalized dialect text (sent only to Piper):** Per-dialect pronunciation map fixing French loanwords & abbreviations before espeak (e.g., `Franchise → Franschiise` (see the voice implementation guidance in `rules-and-voice-stack.md`), `Selbstbehalt → Sälbschtbehalt`, `CHF 1'200 → 1200 Franke`, `10 % → 10 Prozänt`, `KVG → K-V-G`).
4. **Deterministic Number & Structure Guardrail (100% guarantee):**
   - Extract normalized numbers (`300`, `1200`, `10%`, `370`, `630`) from the Standard German source and the translated sentence.
   - If the numeric multiset mismatches: (a) 1 greedy retry with numbers wrapped as `<N1>` placeholders and reinserted post-decode, else (b) fall back to deterministic per-dialect calculation template (for billing numbers) or Standard German + warning flag.
   - **Why digits work in Piper:** ETH SwissDial paper (`arXiv:2103.11401`) notes dialect transcripts keep numeric characters `[verified]`, but spoken number preservation requires evaluation in each voice. Strip Swiss apostrophes (`1'200 → 1200`) and expand `CHF` → `Franke` before Piper.

---

## 4. Data Plan (Verified HF Audit + Synthesis Mix)

### Verified Dataset Audit (checked 2026-12-04 via HF API)

| Dataset | Rows | Licence | Parallel? | Dialect Labels | Use in Plan |
|---|---|---|---|---|---|
| [`buenavista62/swissdial_dataset_v1_1`](https://huggingface.co/datasets/buenavista62/swissdial_dataset_v1_1) | **0 (empty)** `[verified]` | cc-by-nc-4.0 | — | — | **Skip** (only `.gitattributes` + 33B README) |
| [`Rezakakooee/swissdial_raw`](https://huggingface.co/datasets/Rezakakooee/swissdial_raw) | **0 (empty)** `[verified]` | none | — | — | **Skip** (only `.gitattributes`) |
| **Official ETH SwissDial v1.1** ([Jotform](https://form.jotform.com/223344961502048), [arXiv:2103.11401](https://arxiv.org/abs/2103.11401)) | ~2.7k–10.5k/dialect `[verified]` | CC-BY-NC / research | **Yes (DE + 8 dialects)** | Exact 8 (`ag..zh`) | **Request at T+0**; if approved in time, becomes gold train+eval anchor |
| [`absolak/swiss-german-wiki-pairs`](https://huggingface.co/datasets/absolak/swiss-german-wiki-pairs) | **88,977** `[verified]` | **CC-BY-SA-4.0** | Yes (real `gsw`, DeepSeek v3.2 `de`) | **17,083 labeled**: BS 9,015, ZH 4,170, BE 940, SG/Ost 833, AG 605, VS 527, LU 198, GR 8 (+ sub-dialects) | **Core real-human base** (cap ≤600/dialect for `DE→GSW`; sample 2k for `GSW→DE`). **Never** use `de_text` as MT eval reference |
| [`i4ds/swiss-german-city-sentences_val`](https://huggingface.co/datasets/i4ds/swiss-german-city-sentences_val) | **960** `[verified]` | Unspecified | **Yes (DE + CH + audio)** | **Exact 8**: zh 230, ag 221, be 161, bs 131, sg 122, lu 48, gr 40, vs 7 | **Conversational anchor + held-out eval split** (20% stratified held out) |
| [`statworx/swiss-dialects`](https://huggingface.co/datasets/statworx/swiss-dialects) (ArchiMob) | **4,743** `[verified]` | CC-BY-NC-4.0 | No (monolingual) | Balanced 4: BE 1,191, BS 1,199, LU 1,176, ZH 1,177 | **Train dialect-ID classifier** (evaluator) |
| [`mischeiwiller/gsw-eval`](https://huggingface.co/datasets/mischeiwiller/gsw-eval) | 200 LID + 334 Tatoeba `[verified]` | CC-BY-SA-4.0 | 334 real `gsw↔de` | Binary `gsw` vs `de` | **Sanity eval** (real human `gsw↔de` & LID) |
| [`mischeiwiller/swiss-german-text`](https://huggingface.co/datasets/mischeiwiller/swiss-german-text) | 103,462 `[verified]` | CC-BY-SA-4.0 | Only 334 aligned | `region="unknown"`, includes Alsatian | **Skip** (non-Swiss Alemannic noise) |
| [`Kenshiii/swiss-german-dialect`](https://huggingface.co/datasets/Kenshiii/swiss-german-dialect) | 100 `[verified]` | MIT | No | None (mostly DE forum text) | **Skip** |

### Synthetic Distillation + Final Training Mix (~14,000 examples)
Rule 2 explicitly allows closed models during development (disclose under Rule 6). Because `absolak` is encyclopedic and GR/LU/VS are sparse, synthesize **4,800 conversational + CSS-domain pairs** (600/dialect × 8 dialects) with a frontier model (Claude/Gemini) prompted with: (a) the dialect grammar card, (b) 10 real examples from `i4ds`/`absolak` (or SwissDial if unlocked) for that dialect, and (c) strict rules for polite customer-service register (`Si`/`Öich`), KVG terminology (`Franchise`, `Selbstbehalt`, `Prämie`, `Leistungsabrechnung`, `Grundversicherung`, `Krankenkasse`), exact CHF amounts/percentages, clarifying questions, and handover responses. Filter out any pair failing numeric-match or dialect-ID confidence checks.

- **50% (~7,000 rows) Synthetic CSS + everyday dialogue (`DE → 8 dialects`, balanced 875/dialect)** — includes ~30% multi-number billing sentences and ~20% short conversational turns.
- **35% (~4,900 rows) Real human parallel (`DE → dialect`)** — if SwissDial arrives, take 600/dialect from SwissDial; otherwise balanced subsample from `absolak` (capped at 600/dialect + mapped sub-dialects for LU/VS/AG) + 80% of `i4ds`.
- **15% (~2,100 rows) Reverse `GSW → DE`** — 1,400 diverse `absolak` rows + 700 synthetic noisy/typed CSS dialect inputs (incl. code-switched French/German loanwords and sloppy spelling).
- **Licence disclosure:** Training with `absolak` makes the LoRA adapter CC-BY-SA-4.0; adding SwissDial makes it CC-BY-NC-4.0 (allowed by Basel rules if disclosed; also keep a 100%-synthetic-only LoRA config documented as the commercial-clean path).

---

## 5. Streaming & Latency Architecture

```
Apertus v1.5 70B (SSE stream, Standard German)
  ──▶ Sentence Chunker (flush on [.!?] ignoring Art./Abs./Fr./CHF/z.B./1./1'200.50)
        ──▶ Phrase/Template Cache Hit? ──(yes, 0 ms)──▶ Piper Worker
        ──(no)──▶ MLX Translator Worker (Apertus-v1.1-4B-INT4 + LoRA, per-dialect KV cache)
                    ──▶ Number Guardrail + Piper Pronunciation Map (<2 ms)
                          ──▶ Piper ONNX CPU Worker (~0.3 s) ──▶ Streaming Audio Out
```

- **Why `mlx-lm` over `llama.cpp` / `vLLM`:** On the M4 laptop, `mlx-lm` runs the already-cached official `MLX-INT4` checkpoint natively on Apple Metal with **`make_prompt_cache` KV prefix reuse** — pre-computing the ~180-token dialect rules prefix once per dialect so each sentence only prefills ~25–35 source tokens (~50–80 ms). Use `llama.cpp` (also supports Apertus `xIELU` `[verified]`) only for non-Mac CPU/Linux portability; use `vLLM` (supports Apertus `xIELU` + FP8/NVFP4A16 `[verified]`) only if an NVIDIA GPU server is provided.
- **Hiding latency:** Sentence 1 streams out of 70B in ~0.8–1.2 s → translated in ~0.8–1.0 s → Piper TTS in ~0.3 s → **audio starts ~2.0–2.5 s after STT finishes**. Because speaking sentence 1 takes 2.5–4.0 s, sentences 2..N translate and synthesize completely in the background (**0 ms user-perceived delay** between sentences).
- **Zero-latency filler cache:** Pre-synthesize 3–4 short acknowledgements per dialect ("E Momänt bitte, ich luege das grad aa…") to play immediately while 70B generates sentence 1.

---

## 6. Evaluation Protocol (Reproducible, Open-Weights Only)

1. **Held-out splits (strictly zero overlap with train):**
   - **General 8-dialect set:** 20% stratified `i4ds` (192 rows) + held-out SwissDial (200 × 8 = 1,600 rows if unlocked; else 50 held-out/dialect from `absolak` for `GSW→DE` & `DE→GSW` + `mischeiwiller/gsw-eval` 334 Tatoeba pairs).
   - **CSS Domain Eval Set (gold):** 40 insurance sentences × 8 dialects = 320 pairs (with numbers, CHF, Franchise, Selbstbehalt, Q1–Q10 phrasings), native-speaker reviewed for the 4 CSS audio dialects (**BE, BS, VS, LU**) + ZH at the venue.
2. **Five automated + human metrics:**
   - **`chrF++` (primary) & `BLEU`** (`sacrebleu`) per dialect — `chrF++` is standard for Swiss German because non-standardized orthography unfairly penalizes token-level BLEU `[verified, literature]`.
   - **Number & Currency Preservation Rate (%):** Exact multiset match of numeric tokens (report raw model vs. post-guardrail; target **100%** guarded, **≥98%** raw).
   - **Dialect-ID Accuracy (4-way & 8-way):** Train a deterministic **char 3–6 gram TF-IDF + LogisticRegression** classifier (classic VarDial GDI baseline, trains in <10 s, zero GPU, 100% reproducible) on `statworx/swiss-dialects` (4-way BE/BS/LU/ZH) + `absolak`/`i4ds`/SwissDial (8-way), plus `mischeiwiller/gsw-eval` binary `gsw`-vs-`de` check. Proves the model outputs the *requested* dialect rather than generic Swiss German!
   - **Audio Round-Trip Intelligibility:** Translated dialect → Piper TTS → `gcoli` Whisper STT → `chrF++` & Number Preservation vs. original Standard German source. Directly validates Piper pronunciation!
   - **Open-Weights LLM Judge (Rule 4 compliant):** **Apertus v1.5 70B** scoring 1–5 on Meaning Fidelity, Dialect Authenticity, Politeness (`Si`), and Number Accuracy — plus **venue human check** (3–5 native Swiss speakers rating 10 blind A/B pairs: Zero-shot vs. Few-shot 70B vs. Our LoRA 4B).
3. **Scoreboard baselines:** (1) `Apertus-v1.1-4B` zero-shot, (2) `Apertus-v1.1-4B` + dialect card + 3-shot, (3) `Apertus-v1.5-70B` + dialect card + 1-shot, (4) **QLoRA `Apertus-v1.1-4B` (ours)**, (5) optional QLoRA `Apertus-v1.1-1.5B`.

---

## 7. Concrete 24-Hour Build Plan & Fallbacks

Timeline from **Fri 12:30** → **Feature Freeze Sat 12:00** → **Submit Sat 14:30** (parallelized with the main CSS voicebot track; translator does not block P0 text bot):

| Window | Milestone | Concrete Deliverable |
|---|---|---|
| **Fri 12:30–13:30** | **T0: Setup + SwissDial request + Speed smoke test** | Submit ETH SwissDial Jotform; `pip install "mlx-lm[train]" sacrebleu scikit-learn`; benchmark `Apertus-v1.1-4B-Instruct-MLX-INT4` tok/s + 50-step `mlx_lm.lora` smoke test on M4; draft 8 dialect cards (~180 tok each) + Piper pronunciation maps. |
| **Fri 13:30–16:00** | **T1: Data + Eval Harness (BEFORE training)** | Download `absolak`, `i4ds`, `statworx`, `gsw-eval` (+ SwissDial if approved). Train char n-gram Dialect-ID classifier. Generate 4,800 synthetic CSS/dialogue pairs (filtered for number preservation & dialect ID). Build held-out eval set + run Baselines 1–3 (`4B 0-shot`, `4B 3-shot`, `70B 1-shot`). |
| **Fri 16:00–19:00** | **T2: QLoRA Training Run 1 (`Apertus-v1.1-4B`)** | Train unified bidirectional LoRA (`r=16`, 24 layers, ~14k rows, ~1–1.5 h on M4). Run full 5-metric eval + Piper→Whisper round-trip on BE/BS/VS/LU. |
| **Fri 19:00–21:30** | **T3: Error Analysis + Native Check + Run 2** | Have 2–3 native Swiss speakers at the venue listen to Piper outputs & fix dialect-card/pronunciation slips (`Franschiise`, `Sälbschtbehalt`, etc.). Fix worst 2 dialects (likely GR/VS/LU) with targeted synthetic data + quick Run 2 (~45 min). |
| **Fri 21:30–Sat 09:00** | **T4: Streaming Integration + Optional 1.5B Run** | Wire sentence chunker + KV-cached `mlx-lm` worker + number guardrail + Piper async queue into voicebot. Overnight/early-Sat: train `Apertus-v1.1-1.5B-Instruct-MLX-INT4` LoRA on the same data and compare speed vs. chrF++. |
| **Sat 09:00–12:00** | **T5: Final Eval Table + Demo Polish (Freeze 12:00)** | Lock best model (4B vs 1.5B); run final scoreboard across all 8 dialects + round-trip audio + blind native A/B check; record audio samples & licence/model disclosure table for report. |

### Fallback Ladder (Guaranteed Shippable at Every Stage)
1. **If `mlx_lm.lora` OOMs or diverges on M4:** Drop to `num_layers=12, rank=8, batch_size=1, grad_accum=8` or train `Apertus-v1.1-1.5B-Instruct-MLX-INT4` (~3 GB RAM).
2. **If fine-tuning quality lags 70B few-shot by Fri 21:00:** Ship **Tier-2 Fallback**: `Apertus-v1.1-4B-Instruct-MLX-INT4` with **KV-cached dialect card + BM25-retrieved 5-shot examples** from our 4,800 synthetic + real pool (zero training risk, still fast locally) + deterministic calculation templates.
3. **If local 4B quality is still unacceptable for a dialect (e.g., Wallis/GR):** Ship **Tier-3 Fallback**: call **Apertus v1.5 70B** (Infomaniak/Keera) sentence-by-sentence with dialect card + retrieved 3-shot examples (~1.5 s/sentence), plus deterministic native-reviewed templates for all numeric calculation lines and authoritative Standard German text on screen.
