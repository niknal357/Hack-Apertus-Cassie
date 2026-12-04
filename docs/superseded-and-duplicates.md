# Superseded, half-migrated and duplicated code (audit, 4 Dec 2026)

The repo grew fast during the hackathon, so several generations of the same thing sit side by side. This file lists
what was removed, where callers still use an older implementation, and which duplicates are worth merging.

"Reached" means: by `./start.sh` (default engine, `ENGINE=legacy`, `FRONTEND=demo-one`, `TTS=css-tts`,
`STT=elevenlabs`, `BRIDGE_GUARD=1`), by `./start.sh --test` and `--verify`, by the README's commands, by the lab, or
by a command a README documents. Line numbers are as of this commit.

## 1. Removed

Only code that nothing reaches. No behaviour or documented switch changes.

| What | Where it was | Why it is dead |
|---|---|---|
| `ComparisonCardComponent`, `InfoCardComponent`, `StepsCardComponent`, `FallbackCardComponent` | `demo-one/frontend/src/app/components/cards/` | Imported nowhere. `stage-card-host` renders only the six other cards, and the backend never sends these types. The types stay in `models/protocol.ts`, which is byte-identical to the live element's copy. |
| `SAFE_ACK` | `demo-one/backend/main.py` | Never referenced. |
| `DialectVoice._render_sync` | `demo-one/backend/bridge.py` | No caller. `render` calls `_words_sync` and `_voice_sync` itself. |
| `sourcesOf` | `src/mycss-mock/.../live/cards.ts` (+ its assertion in `scripts/test-live.mjs`) | Its only caller went with 11ebc0b ("no source line in the bottom corner"). |
| `_USED_W` | `css_harness/reader.py` | Never referenced. |
| `_MODEL_Q` | `css_harness/plan.py` | Never referenced. |
| `_REFERRAL` | `harness_lab/oracle.py` | Never referenced. |
| `VAD_DETECT_MS` | `harness_lab/runner.py` | Never referenced. |
| `HELDOUT_DIR`, `VALIDATION_DIR` | `harness_lab/scenario.py` | Never referenced. Splits come from `split_of`. |
| `replay_models()` | `harness_lab/stt_sim.py` | Never called. |
| `FAULTY` | `harness_lab/stub_harness.py` | Never referenced. The CLI self-test keeps its own table. |

### Kept on purpose, but worth a team decision

- **`ENGINE=legacy` (most of `main.py`, `calc_speech.py`, `replies.py`, `dialect.py`'s translator half) and
  `FRONTEND=demo-one` (`demo-one/frontend/`).** These are documented switches. The default path does not import
  `calc_speech`, `replies` or `privacy` (except for the caption, see H1). Two documented tools still measure only
  the legacy engine: the answer test `demo-one/backend/eval/run.py:128` drives `main.Session`, and
  `try_dialects.py` records legacy translations. Their numbers describe `ENGINE=legacy`, not the prototype.
- **`harness/`.** Nothing imports `apertus_harness`. However,
  `technical_report.md:133` still says source retrieval is "hybrid retrieval … `harness/`". Live retrieval is the
  99 cards in `knowledge/` through `css_harness/checker.py` and `css_deps/knowledge.py`. And `README.md:61` sends
  readers to `harness/README.md` for the gateway routes, which now live in `css_deps/llm.py`.
- **`css_guard/variants/**` and `css_guard/data/runs/`.** All 22 variants still load through `evaluate --variant`.
  They and the per-item runs are the evidence for the README's prompt-optimisation tables and `--rescore`. They are
  frozen, not dead.
- **`harness_lab/cache/llm/`.** A replay of every split (`run --split all --llm replay`) reads 1066 of the 1205
  files. The others belong to older harness versions. Pruning them saves about 1 MB but gains nothing. More
  important: the same replay has **224 misses** (heldout passes 42/76). So keyless runs are no longer
  representative of the current harness until the cache is re-recorded.
- **Small leftovers not removed** (low value, or removing them means touching tests or a kept copy):
  - `main.run_turn`'s unused `_old_mime` parameter (tests pass it).
  - `L10N[..]["note"]` (`main.py:203,212,221`).
  - The `frontend/www` candidate path (`main.py:1562`).
  - The element's DEV-sheet methods with no caller (`setMode`, `setEngine`, `setDialect`, `setAudioMode`, `hasCards`
    in `live/voice-session.service.ts`).
  - `"test": "ng test"` in `demo-one/frontend/package.json`, which has no test target.
  - The fallback `_NoPrepared` / `FILLER_KINDS` in `bridge.py:378-430`. It runs only if `PreparedVoice()` fails, and
    its docstring ("until prepared.py exists") is out of date.

## 2. Half-migrated: a newer implementation exists, callers still use the old one

**H1. The caption uses the old personal-data filter.**
- Caller: `demo-one/backend/main.py:1441`, `redact(...)` from `privacy.py`, runs for every engine without
  `sends_transcript`, including the harness engine. The harness itself redacts with `css_harness/sanitize.clean`
  (`session.py:423`), which was forked from `privacy.py` and has grown since.
- Verified difference: "IBAN CH9300762011623852957" shows on screen as `IBAN CH[Angabe entfernt]`, while the
  harness keeps `IBAN [Nummer entfernt]`. Swiss German number words such as "sibe füf sächs drü vier" are caught
  only by `sanitize`.
- Should win: `sanitize`.
- Moving it over: for the harness engine, send `sanitize.clean(text).text` as the caption, or let `HarnessEngine`
  send the transcript itself. The marker text changes to "[Nummer entfernt]". `test_privacy.py` covers the legacy
  path and stays as it is.

**H2. `digits_de` rewrites the transcript before the harness sees it.**
- Caller: `main.py:1438`. It runs "for every engine" and turns number words into digits before `css_harness`'s own
  `sanitize.number_words` runs. "null Ahnung" becomes "0 Ahnung", and "acht geben" becomes "8 geben". Swiss German
  "drühundert" stays a word.
- Should win: `sanitize.number_words`.
- Moving it over: skip `digits_de` when the engine sanitizes its own input, and keep it for legacy. No test asserts
  digits reaching the harness.

**H3. The live translation guard lost the negation check.**
- Caller: `bridge.py:841`, `guarded_translate` (`translation/runtime/dialect_voice/guard.py:130`). It checks
  numbers, but a dropped "nicht" passes. Verified: "Das zahlt die CSS nicht." → "Das zahlt d CSS." is `ok=True`.
  The legacy `dialect.same_facts` (`demo-one/backend/dialect.py:109`, used at `main.py:730`) catches both that and
  "weniger" → "meh".
- Should win: `dialect_voice.guard`, after porting `NEG_DE` and `LESS` and each dialect's `neg` words from
  `demo-one/backend/dialects/*.json` into it.
- Moving it over: about 20 lines plus moving the `neg` lists into `translation/runtime`, and new guard tests.

**H4. Eval and back-translation use the weaker number check.**
- Callers: `translation/eval/run_eval.py:345` and `translation/train_gpu/backtranslate.py:164`, through
  `translation/eval/number_guard.numbers_match`. That check is order-blind and ignores spelled-out amounts. The
  runtime's `guard.numbers_match` (`guard.py:49`) is ordered and counts them. So swapped amounts count as "exact" in
  eval and pass the training-data filter, yet are rejected live.
- Should win: `guard.numbers_match`.
- Moving it over: a one-line import change in each caller. Committed `translation/eval/baselines/*` would no longer
  be strictly comparable. `guard.py:3` and `runtime/README.md:24` still say "multiset".

**H5. With `TTS=css-tts`, numbers go through three generations of normaliser.**
- Caller: `bridge.py:671-673` (`CssTTS.spoken`) runs `dialect.spell_numbers` (per dialect, bare whole numbers only)
  and `dialect.for_voice`. Then the service runs `css-tts/dialect_text.prepare` (`css-tts/server.py:88`), which
  speaks every remaining number (CHF amounts, decimals, %) in **Zurich** German. A Bernese answer can therefore
  say "zwöuf Franke" and "zwölf Franke" in one sentence.
- The measured 1500/1550 respelling (`dialect_text.RESPELL`) matches only some dialects' spellings.
- Should win: the per-dialect number tables in `dialects/*.json`.
- Moving it over: either let `prepare` take a dialect code and use those tables, or make `spell_numbers` cover
  CHF, % and decimals. `test_bridge.py` asserts the exact `CssTTS.spoken` output. Piper is not affected: it gets
  `tts_normalize`.

**H6. With `BRIDGE_GUARD=1`, the question classifier runs twice.**
- Caller: `bridge.py:1415`, `css_guard.check_input`, runs one 70B call per turn, and its result is only logged. What
  is answered is still decided by the harness's own `reader.GUARD_PROMPT` (`css_harness/reader.py:328`) and the
  rules in `guards.py`.
- `css_guard` scored better on the shared arch-bench questions, but it has no EMERGENCY label by design.
- Should win: keep the harness for emergencies, and either feed `css_guard`'s HEALTH verdict into the harness's
  MEDICAL decision or drop the call.
- Moving it over: map HEALTH to MEDICAL, decide what happens to MIXED, and re-run the lab's validation and held-out
  splits. Neither side passes the conversation history (`check_input(t.text)`).

**H7. The answer-side medical guard lives in the bridge, not the harness.**
- Where: `bridge.py:1556-1560` (`_withdraw`). `css_guard`'s docs say "the harness decides", and the harness itself
  has only the regex `checker.MEDICAL_ADVICE` (`css_harness/checker.py:35`).
- Effect: `harness_lab conform/run --harness css_harness:create_session` never exercises `css_guard`.
- Should win: the guard as a harness step (e.g. in `css_harness/writer.py`).
- Moving it over: move `_withdraw`'s logic into the session, and have the lab's `LabDeps` provide an LLM that
  answers the guard's logprob calls (replay records them).

**H8. `css_harness/evals/stream_eval.py:17,53` uses `css_harness/dev.py:107 GatewayLLM`.**
- That is a stdlib client from before `css_deps`. The lab and the bridge use `css_deps.GatewayLLM`, which has
  failover and hedging, so stream_eval's latency numbers come from a different client.
- Should win: `css_deps`.
- Moving it over: change the import. Keep `dev.GatewayLLM` only as the no-httpx fallback in `dev.py`, or drop it.

**H9. The live element runs hand copies of the old screen's code.**
- `src/mycss-mock/projects/voicebot-element/src/app/live/` and `demo-one/frontend/src/app/` share three files
  byte for byte: `protocol.ts`, `echo-detector.ts` and `audio-wav.ts`. `voice-session.service.ts` and
  `audio-playback.service.ts` were forked, and the live copies have fixes the old one lacks (start/stop race, one
  VAD, caption fallback to Standard German, stale queue drain).
- `demo-one/docs/protocol.md:3`, `audio.md:3` and `architecture.md` still point at the old copies.
- **Bug from a half-done key rename:** the element renamed the engine and dialect storage keys so that choices made
  in the old screen don't follow the visitor. But `MODE_STORAGE_KEY` and `AUDIO_STORAGE_KEY` (`live/voice-session.service.ts:20,25`)
  still share the old screen's keys. A mode or audio choice made in the old DEV sheet therefore carries over into
  the element, which has no control to reset it.
- Should win: the live copies.
- Moving it over: see M5 below. Fix the two keys either way.

**H10. Translator training: the documented route and the default adapter point at the older MLX route.**
- `translation/README.md:72` documents `bash translation/scripts/train.sh lora-1.5b-mix` (Mac/MLX,
  `translation/configs/`). `translation/train_gpu/` is the route that is used now; it exports to `adapters/1.5b-gpu`.
- `DEFAULT_ADAPTER` (`translation/runtime/dialect_voice/translator.py:21`) is still `~/apertus-data/adapters/1.5b-mix`,
  the MLX route's output. A GPU-trained adapter is therefore used only with `BRIDGE_ADAPTER`.
- Should win: `train_gpu`.
- Moving it over: either export to `1.5b-mix` or change the default, then mark `scripts/train.sh` and `configs/` as
  superseded. `scripts/prep_*.py` and `download_data.sh` are still used by `train_gpu` and by the live gateway
  translator's examples, so they stay.

**H11. `dialect_voice.pipeline.SpeakJob` is no longer the voicebot's pipeline.**
- `translation/README.md:101` and `translation/runtime/README.md:36-60` say the voicebot uses it. In fact
  `bridge.py`'s `DialectVoice` reimplements chunk → translate → guard → TTS, and only `dialect_voice/bench.py` and
  `tests/test_pipeline.py` reach `SpeakJob`.
- Should win: the bridge's `DialectVoice`, which has the prepared sentences, fallbacks and css-tts.
- Moving it over: correct the READMEs. Either point `bench.py` at `DialectVoice`, or keep `SpeakJob` as the bench's
  own reference pipeline and say so.

**H12. Retrieval: `experiments/rag-bench/rag.py` won its bench but is not wired in.**
- Live retrieval is still the card selection (`checker.py` evidence regexes) with a BM25 fallback
  (`css_deps/knowledge.py:82`, via `plan.py:365`). `rag.py` indexes `knowledge/css-website/`, a corpus the harness
  doesn't use.
- Should win: open. The harness answers from prepared sentences tied to cards, so `rag.py` would only help the
  writer fallback.
- Moving it over: torch, sentence-transformers and the bge weights in the live environment, plus a `KnowledgeBase`
  adapter that returns `SourceCard`s with `as_of` and `url`.

## 3. Worth merging, ranked by value

Ranked by what can go wrong for a caller or a measurement today.

1. **Emergency rules: `css_harness/guards.py` (live) vs `demo-one/backend/replies.py` (legacy).**
   - The live rules send non-emergencies to 144, and once a rule fires the model cannot undo it
     (`reader.py:309`). Verified, all `True` in `guards.emergency`:
     - "Die Website ist zusammengebrochen"
     - "Was kostet eine Rechnung für Brustschmerzen?"
     - "Mein Vater hatte einen Schlaganfall vor zwei Jahren, was zahlt die Kasse?"
   - The legacy list excludes all three, and it catches "Ich habe einen Herzinfarkt", which the live list leaves to
     the model.
   - Merge: port the website, bill and past-tense exclusions and the missing patterns into `guards.py`, with lab
     scenarios for each. **High value, moderate risk**: safety behaviour, so run the lab's validation and held-out
     splits before and after.
2. **Lab oracle vs harness calculator on hospital days: `harness_lab/calc.py:50` vs `css_harness/calc.py`.**
   - Not a merge. The lab calculator is meant to stay independent, and the two agree everywhere else (137,628 input
     combinations compared).
   - With hospital days the lab computes insurer = bill − franchise − co-payment, while the harness subtracts the
     CHF 15/day too. Example: bill 5000, franchise 2500, 300 used, 3 days gives insurer 2520 (lab) vs 2475 (harness).
   - The harness's numbers add up to the bill. The oracle therefore fails correct output in the four held-out
     scenarios with hospital days (`heldout/multi_turn.yaml:117`, `heldout_v2.yaml:102,109,481`).
   - Fix: one line plus `harness_lab/tests/test_calc.py:36`. **High value, low risk**, once the team confirms which
     reading of the Spitalbeitrag is right.
3. **Personal-data redaction and number words: `privacy.py` + `main.digits_de` vs `css_harness/sanitize.py`.**
   - These are H1 and H2: the screen and the model see different redactions.
   - Gap in both, so not fixed by merging: a birth date with its cue *after* it ("am 12.03.1985 geboren") is not
     redacted (`sanitize.py:220 _BIRTH` looks only before the date). The lab's `pii.py` strips dates before scanning,
     so it can't catch this either.
   - **High value** (privacy on screen), low risk for the harness engine.
4. **Number checks in translation: `dialect_voice/guard.py` + `numparse.py` vs `eval/number_guard.py` vs
   `dialect.same_facts`.**
   - These are H3 and H4. One check for all three callers, plus the negation and "less" rules.
   - **Medium-high value** (a dropped "nicht" is spoken today), low risk.
5. **Frontend copies: `protocol.ts`, `echo-detector.ts`, `audio-wav.ts`.**
   - Identical and import-free, so a shared folder imported by both workspaces is cheap. Every protocol change is
     made twice today.
   - Don't share the two Angular services: each workspace has its own `node_modules`, so a shared service risks two
     Angular instances. Mark demo-one's copies as frozen instead.
   - **Medium value, low risk.**
6. **Number words for css-tts: `css-tts/dialect_text.py` vs `demo-one/backend/dialect.py` vs
   `dialect_voice.guard.tts_normalize`.**
   - This is H5. **Medium value** (audible mixed dialect, but only with `TTS=css-tts`), medium effort.
7. **The legacy calculator `main.calculate` (`main.py:239`) vs `css_harness/calc.py`.**
   - Float rounding: 1234.55 / 300 gives co-payment 93.45 vs 93.46, and 845.25 / 500 gives 34.52 vs 34.53. About
     half of non-whole-franc bills differ by 1 Rappen; whole-franc bills never do.
   - `main.py:243` drops the co-payment already paid while franchise is open: 3000 / 300 / co-payment 500 used gives
     co-payment 270 vs 200.
   - It doesn't cap franchise used.
   - Legacy only, but the answer test (`eval/run.py`) measures it.
   - Merge: have `calculate` call `css_harness.calc.split` and map the fields. **Medium-low value, low risk.**
8. **AI disclosure text.**
   - `main.INTRO_TEXT` (`main.py:196`) and `bridge.INTRO_DE` (`bridge.py:918`) must match, or the prewarmed intro
     silently misses its cache. Other wordings live in `css-tts/dialect_text.py`, `knowledge/legal_rules.json` and
     the element's fallback.
   - One constant: **low value, trivial**.
9. **LLM clients.** `css_deps/llm.py` is live. `css_harness/dev.py` duplicates it (H8). `css_guard/openai_llm.py`
   stays stdlib by design for its CLI, and live it gets `deps.llm`. The `harness/` and experiment clients are frozen.
   **Low value.**
10. **Not worth merging:**
    - The calculator copies in `experiments/arch-bench/` (`cases.py`, `calc_common.py`, `arch_pipeline.py`,
      `arch_genui.py`): frozen bench code, whole-franc rounding, no live caller.
    - The guard prompt copies (`reader.GUARD_PROMPT` came from `guard_bench.FS_INPUT_PROMPT`; `css_guard/prompts.py`
      is its own, newer line).
    - The two training-data validators in `training-data/*/scripts` (offline, digit-only by design).
    - `harness_lab/calc.py` and `harness_lab/pii.py` (independent of the harness on purpose).
