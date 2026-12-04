# Fast voice: build plan (integration branch `t3/fast-voice`)

Implements the ranked changes in [`hackathon/ideation/realtime/synthesis.md`](../hackathon/ideation/realtime/synthesis.md) on one branch that already contains `main` (translator, UI, arch-bench checks), Samuel's `css-harness` and Sy101's newest demo-one (`t3/answer-fixes`). Each worker owns a set of files and builds on its own branch `t3/fast-voice-<letter>`; the integrator merges them.

## Goal

- First sound (a dialect acknowledgement) ≈ 0.45 s after the caller's last word.
- First real answer word ≈ 2 s on prepared or calculated answers, +1 s when the 70B writes the answer.
- The caller hears only dialect. The 70B answers in Standard German, code calculates, the checks stay.
- TTS is sentence-wise: one sentence in, its full audio out, sent as soon as it is ready (the next sentence is translated and synthesised while this one plays).

## Who owns which files

| Worker | Owns | Does |
|---|---|---|
| A, harness | `css_harness/`, `css_deps/`, `css_contract/` (additive only, bump the version) | stream writer sentences; fast check path; gateway warm-up/keep-alive; Standard German ack off; Infomaniak gateway |
| B, audio | `demo-one/backend/main.py`, `demo-one/frontend/**`, `demo-one/docs/{protocol,audio}.md` | one-pass STT + warm-up + Mac backend; speculative snapshot, commit, adaptive hold; filler playback in the browser; WAV `say`; barge-in tweaks; engine switch `ENGINE=harness` |
| C, bridge | `demo-one/backend/bridge.py`, `demo-one/backend/test_bridge.py`, `demo-one/backend/requirements-harness.txt` | `HarnessEngine`: demo-one protocol ⇄ `css_harness` session ⇄ dialect voice |
| D, dialect assets | `translation/runtime/dialect_voice/prepared.py`, `translation/runtime/dialect_voice/prepared_data/`, `translation/runtime/dialect_voice/fillers.py`, `translation/scripts/render_prepared.py`, tests under `translation/runtime/tests/` | every prepared harness sentence in 8 dialects + WAV cache; filler kinds |

Nobody edits files another worker owns. If you need a change there, write it in your final report.

## Protocol v2 (additive; the old messages keep working)

Browser → server

| Type | Fields | Meaning |
|---|---|---|
| `config` | `mode`, `engine?` (`"harness"` / `"legacy"`), `dialect?` (`ag be bs gr lu sg vs zh`) | engine and caller dialect for the session; the server answers `ready` (with `engine`, `dialect`) and then `fillers` |
| `audio` | `turn`, `mime`, `data`, `final?` (default `true`) | `final: false` = speculative snapshot of the utterance so far, taken at ~300 ms of silence. The server transcribes it and lets the engine start reading. **Nothing is spoken before commit.** |
| `commit` | `turn` | the turn is confirmed and the last snapshot was complete (no speech after it) |
| `resume` | `turn` | the caller started speaking again after a snapshot; drop speculative work. A later `audio` (snapshot or final) for the same turn supersedes it |
| `interrupt` | `turn`, `heard`, `spoken_ms` | unchanged; `heard` = the dialect words actually played |

If the caller spoke after the last snapshot, the browser sends `audio {final: true}` with the whole utterance instead of `commit`.

Server → browser

| Type | Fields | Meaning |
|---|---|---|
| `fillers` | `dialect`, `clips: {kind: [{id, text, mime, audio}]}` | sent once after `ready` and after a dialect change. Kinds: `ack` (≤ 0.6 s, "mhm", "jo"), `think` ("Momänt, ich lueg"), `calc` ("Ich rechne das schnäll"), `handover` |
| `endpoint` | `turn`, `hold_ms` | suggested commit hold after a snapshot's transcript: ~400 after a complete question, ~900 after "und", "aber", "oder", "äh" or a number at the end |
| `filler` | `turn`, `kind` | play this kind now if nothing is playing and no `say` of the turn has arrived |
| `say` | `turn`, `layer`, `seq`, `text` (dialect, what is spoken), `text_de?` (Standard German, authoritative caption), `mime` (`audio/wav` or `audio/mpeg`), `audio`, `last?` | one sentence |
| `cancel` | `turn` | stop the turn's audio now (harness `Cancel`, late safety flag) |
| `ui`, `status`, `transcript`, `done`, `error` | unchanged | |

Browser rules: commit hold = `hold_ms` if it has arrived, else 550 ms (max 1000). At commit, if no `say` arrives within 600 ms, play one `ack` clip, never the same id within 3 turns; at most one filler per turn unless the server sends `filler`. Stop a filler at once if the caller speaks. A `say` that arrives while a filler plays waits for it to end.

## Engine interface (B calls it, C implements it; the legacy `Session` gets the same methods)

```python
class Engine(Protocol):
    async def start(self) -> None                      # after config: warm models/gateway, send fillers
    async def on_transcript(self, turn: int, text: str, lang: str, final: bool) -> None
    async def on_commit(self, turn: int) -> None       # last speculative transcript is final
    async def on_resume(self, turn: int) -> None
    async def on_text(self, turn: int, text: str) -> None          # typed question (DEV sheet, tests)
    async def on_interrupt(self, msg: dict) -> None
    async def reset(self) -> None
    async def close(self) -> None
```

The engine sends messages through `send(**msg)` (the demo-one `Session.send` signature).

## Prepared dialect sentences (D provides, C uses)

```python
from dialect_voice.prepared import PreparedVoice
pv = PreparedVoice("be")                 # loads prepared_data/be.json (+ WAV cache if rendered)
hit = pv.lookup("Ihre Franchise beträgt 300 Franken.")   # exact or template match, numbers re-filled
# -> Prepared(text="Iri Franchise isch 300 Franke.", wav=Path | None, source="fixed:..." ) or None
pv.filler_pack()                         # {kind: [(id, text, wav_bytes)]}
```

Miss → live path: translator (LoRA adapter if present, else 70B few-shot over the gateway) → number guard → Piper.

## Rules for every worker

- Work only in your own worktree; commit to `t3/fast-voice-<letter>` and push that branch. No PRs, no merges into other branches, never push to `main`.
- Keys: the Infomaniak 70B key and product id are in `/Users/benajaheger/Documents/museum of failures/Apertus/.env` (`INFOMANIAK_API_KEY`, `INFOMANIAK_PRODUCT_ID`). OpenAI-compatible base: `https://api.infomaniak.com/2/ai/<product_id>/openai/v1`, model `swiss-ai/Apertus-v1.5-70B` (list `/models` for others). Load them into the process environment; never print, log or commit them.
- The laptop is a shared 16 GB M4: no training, one STT model loaded at a time, keep runs short. Small downloads (an STT model, Piper voices) are fine.
- Existing tests must keep passing (`css_harness/tests`, `harness_lab` tests, `demo-one/backend/test_*.py`, `translation/runtime/tests`). Add tests for what you change.
- Comment the code for teammates; plain English, no marketing words.
