"""HarnessEngine: demo-one's WebSocket session <-> Samuel's harness (`css_harness`) <-> Benaja's dialect voice.

The 70B and the harness work in Standard German. The caller hears only dialect. This module sits between
demo-one's `Session` (browser, STT) and the harness session, and turns every checked Standard German
sentence (`Say`) into one dialect sentence with audio.

    browser ── audio/commit/resume/interrupt ──▶ main.py (STT) ──▶ HarnessEngine.on_* ──▶ harness.feed(...)
    browser ◀── ui / status / filler / say / cancel / done ── HarnessEngine._pump ◀── harness.events()

How main.py uses it (worker B, `ENGINE=harness`):

    from bridge import create_engine
    engine = create_engine(session.send, {"dialect": "bs"})   # after the `config` message
    await engine.start()                                        # warms gateway + voice, sends `fillers`
    await engine.on_transcript(turn, text, lang, final=False)   # speculative snapshot transcript
    await engine.on_commit(turn)                                # the snapshot was the whole utterance
    ...

Input mapping (browser/STT -> harness `css_contract` events)
-------------------------------------------------------------
| Engine call                         | Harness event                                                    |
|-------------------------------------|------------------------------------------------------------------|
| `on_transcript(final=False)`        | nothing: the snapshot text is kept for the commit (an early read per pause would cost 2 model calls each and save no time) |
| `on_commit(turn)`                   | `Transcript(kind="final")` with the last snapshot's text. No transcript arrived for the turn (speech-to-text failed): nothing for the harness; the browser gets `error {turn, code: "stt_failed", message}` and `done` |
| `on_transcript(final=True)`         | `Transcript(kind="final")`                                       |
| `on_text(turn, text)`               | `Transcript(kind="final")` (typed question)                      |
| `on_resume(turn)`                   | nothing: the contract has no "drop" event. The harness keys its early read on the text; at `final` it only reuses the read if the final text is the same, else it reads again. We only stop our filler timer. |
| `on_interrupt({turn, heard})`       | `Playback(finished)` for every sentence heard in full, `Playback(interrupted, heard_text=...)` for the cut sentence. `heard` holds dialect words; we map them back to the Standard German sentence proportionally by word count. |
| (our own estimate)                  | `Playback(started/finished)` at the estimated play time of each `say` (from the WAV length). Without them the harness would think old sentences are still playing after the first interrupt and treat a short "ja" as a backchannel. |

Output mapping (harness -> browser, see demo-one/docs/protocol.md)
-------------------------------------------------------------------
| Harness event        | Browser message                                                             |
|----------------------|-----------------------------------------------------------------------------|
| `Status(state)`      | `status {turn, step, text}`: listening -> listen, thinking -> search (calc once the route is a calculation), speaking -> answer; idle is dropped |
| `Trace(stage="read")`| no message; its `route` picks the filler kind (calculate -> `calc`, handover/medical/account -> `handover`, emergency -> none, else `think`) |
| `Card`               | `ui {turn, replace, cards}`, mapped as in the card table below; `replace` is true for the turn's first `ui` |
| `Say`                | `say {turn, layer, seq, text (dialect), text_de, mime: "audio/wav", audio, last}`, after prepared lookup or translation + number guard + css-tts (`audio: null` when css-tts gave none: caption only). Sent strictly in `seq` order; sentence N+1 is translated and synthesised while N is sent and played. The audio is not kept after it was sent |
| `Say(layer="fast", fixed)` | the harness's Standard German "one moment": never spoken; becomes `filler {turn, kind}` |
| `Clarify`            | nothing extra: the question back is already in the `Say`s                    |
| `Handover`           | `ui` with a `handover` card (not rendered by the stage yet); if the turn sent no `say`, a dialect "I'll connect you" clip |
| `Cancel`             | `cancel {turn}`; unsent sentences of the turn are dropped                    |
| `TurnDone`           | `done {turn}` once every `say` of the turn has been sent                     |
| (1.0 s after commit, no `say` yet) | `filler {turn, kind}`                                         |

Card mapping (harness `Card.kind` -> demo-one card `type`)
----------------------------------------------------------
| Harness card | demo-one card(s) | Fields |
|---|---|---|
| `cost_split` | `cost_split` + `progress` | total = bill; parts = franchise_part (franchise), copay (copay), hospital (other, if > 0), insurer (insurer); note = "Sie zahlen: CHF patient"; progress = franchise used after the bill / franchise, co-payment used after / cap |
| `calc_steps` | `flow` | nodes Franchise -> Selbstbehalt -> (Spitalbeitrag) -> CSS with the step values |
| `sources` | `sources` | one short item per source: "KVG Art. 64", "KVV Art. 103" (from the title), else its publisher "BAG", "CSS" (from the address), with the `url` of its page where the source has one |
| `deadline` | `key_facts` | lower franchise: notice by 30.11.; higher franchise: notice by 31.12. |
| `compare` | `line_chart` | x = franchise levels; series "Sie zahlen" (patient) and "CSS übernimmt" (insurer) for the same bill |
| `profile` | `progress` | franchise used / franchise, co-payment used / cap, for the profile's year |
| anything else | passed through as `{type: kind, ...data}` | the stage ignores unknown types |

Dialect voice per `Say` (`DialectVoice.render`)
----------------------------------------------
1. `PreparedVoice(dialect).lookup(text_de)` (worker D, `dialect_voice/prepared.py`): reviewed dialect text. A stub
   returns None until D's module exists.
2. Miss: the translators in this order, each one only where it is set up:
   - `ServerTranslator`: the team's fine-tuned translator (Apertus 8B + LoRA) behind llama.cpp's llama-server at
     `TRANSLATOR_URL` (weights and prompt format: translation/models/manifest.json; `TRANSLATOR_SERVE=1 ./start.sh`
     fetches the weights and starts the server);
   - `LocalTranslator`: Apertus 1.5B + LoRA `~/apertus-data/adapters/1.5b-mix` on mlx, Mac only;
   - `GatewayTranslator`: the 70B over the gateway with 3 few-shot pairs from the training data (same prompt as
     `translation/eval/run_eval.py --api --fewshot 3`; a missing pool file is said once, loudly, in the log).
   All run through `dialect_voice.guard.guarded_translate` (number and negation guard, untranslated German). A
   guard fallback (it returns the Standard German source), an echo, or no answer within the sentence's time counts
   as a failure, and the next translator is asked.
3. `CssTTS` -> WAV, the sentences of one call one at a time and in order (`SpeakQueue`). css-tts busy, failing or
   away: that sentence goes out as caption only (`audio: null`); there is no other voice.
4. Every translator failed: a prepared dialect sentence ("das zeig ich Ihne uf em Bildschirm") is spoken once
   per turn; the Standard German sentence is still shown as caption (`text_de`). Standard German audio is
   never produced.
English and Italian answers: css-tts speaks the sentence as written (Italian in its Italian voice), English with English
fillers. While it is away, and in French turns (no voice of ours yet), the `say` carries the text and `audio: null`. The
harness has no Italian texts yet, so an Italian caller gets its German answer the same way, as a caption: a Swiss
German voice would not help them. French and Italian callers get no fillers.

Environment knobs (all optional): `BRIDGE_TRANSLATOR` = auto | server | local | api (default auto: every one
that is set up, in the order above; the others: that one alone), `TRANSLATOR_URL` and `TRANSLATOR_MODEL` (see
`ServerTranslator`),
`BRIDGE_FILLER_AFTER_S` (1.0), `BRIDGE_TRACE` (JSONL trace path),
`APERTUS_ENV_FILE` (.env with INFOMANIAK_API_KEY / INFOMANIAK_PRODUCT_ID). Keys are never printed or logged.
`BRIDGE_GATEWAY` = env | infomaniak (default env): which gateway answers first, for the harness and for the
gateway translator alike. `env` is the endpoint named by `LLM_BASE_URL` / `LLM_API_KEY` / `LLM_NAME` (the names
of the hackathon template); the other one is the failover. `BRIDGE_ADAPTER`: folder of the local translator's
LoRA weights (default `~/apertus-data/adapters/1.5b-mix`). The team's css-tts service on `TTS_URL` speaks,
see `CssTTS`; any other `TTS` leaves the harness engine without a voice (it does not start; `TTS=elevenlabs` is for
the legacy engine). `TTS_TIMEOUT_S` (12): how long one css-tts request may take; `TTS_AWAY_AFTER` (2): failed
requests in a row before css-tts is not asked for a while (captions only meanwhile); `TTS_BUSY_WAIT_S` (6): how long
a sentence asks again while css-tts answers "busy" (it generates one at a time).

Many callers at once: one slow caller never holds up another. The sentences of one call are translated in
order (a lock per call); `BRIDGE_TRANSLATE_CONC` (16) live translations run at once in the whole process and
each sentence gets `BRIDGE_TRANSLATE_BUDGET_S` (6) for all its tries, then the prepared "see the screen"
sentence is spoken. Prepared sentences (the emergency, handover and legal texts among them) never wait for a
translator. Blocking work has its own bounded thread pools (`BRIDGE_VOICE_CONC` 16 for css-tts requests),
never asyncio's default one. `VOICEBOT_NO_DOTENV=1`: no `.env` of the
checkout is read (deployed: keys come from the process environment). `readiness()` is for the pipeline's
`/api/ready`.
"""
from __future__ import annotations

import asyncio
import base64
import io
import json
import os
import re
from urllib.parse import urlsplit
import sys
import threading
import time
import uuid
import wave
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Awaitable, Callable

import httpx

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]  # src/: the code
TOP = REPO.parent  # the repository root
for _p in (REPO, REPO / "translation" / "runtime"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))
if str(HERE) not in sys.path:
    sys.path.append(str(HERE))  # dialect.py (the voice spellings for css-tts), next to this file

from css_contract import (  # noqa: E402
    Cancel, Card, Clarify, Handover, Playback, Say, SessionConfig, SessionEnd, SessionStart, Status, Trace,
    Transcript, TurnDone,
)

TTS = os.environ.get("TTS", "").strip().lower() or "css-tts"  # the css-tts service speaks (see CssTTS); anything else: no harness voice
TTS_URL = os.environ.get("TTS_URL", "http://127.0.0.1:8020").rstrip("/")

DIALECTS = ("ag", "be", "bs", "gr", "lu", "sg", "vs", "zh")
DEFAULT_DIALECT = "bs"
INFOMANIAK_BASE = "https://api.infomaniak.com/2/ai/{pid}/openai/v1"
INFOMANIAK_MODEL = "swiss-ai/Apertus-v1.5-70B"
FILLER_AFTER_S = float(os.environ.get("BRIDGE_FILLER_AFTER_S", "1.0"))
# An answer cut short counts as a sign that the caller wants brief answers (personal.py) only after this much of it
# was heard: a cut in the first second is the caller starting a little early, or the loudspeaker's echo.
CUT_COUNTS_MS = 1000
SEND = Callable[..., Awaitable[None]]


def log(*a: Any) -> None:
    """Server log. Never the caller's words, never keys."""
    print(time.strftime("%H:%M:%S"), "[bridge]", *a, flush=True)


def _env_number(name: str, default: float, low: float) -> float:
    try:
        return max(low, float(os.environ.get(name, "").strip() or default))
    except ValueError:
        return default


# ====================================================================== threads for blocking work
# Blocking work never goes to asyncio's default executor (main.py's speech-to-text runs there, and a full one
# stalls every caller). Each kind has its own bounded pool, so a slow service only fills its own.
TRANSLATE_CONC = int(_env_number("BRIDGE_TRANSLATE_CONC", 16, 1))        # live translations at once, whole process
TRANSLATE_BUDGET_S = _env_number("BRIDGE_TRANSLATE_BUDGET_S", 6.0, 0.1)  # one sentence, all tries and endpoints
TTS_TIMEOUT_S = _env_number("TTS_TIMEOUT_S", 12.0, 0.5)                  # one css-tts request
TTS_AWAY_AFTER = int(_env_number("TTS_AWAY_AFTER", 2, 1))                # failures in a row before css-tts counts as away
TTS_BUSY_WAIT_S = _env_number("TTS_BUSY_WAIT_S", 6.0, 0.0)               # how long a sentence asks a busy css-tts again
TTS_SLOW_AWAY_AFTER = int(_env_number("TTS_SLOW_AWAY_AFTER", 3, 1))      # read timeouts in a row: a hung css-tts is away
_TRANSLATE_POOL = ThreadPoolExecutor(TRANSLATE_CONC + 2, "bridge-translate")  # gateway translator; +2: keep-alive, warm-up
_VOICE_POOL = ThreadPoolExecutor(int(_env_number("BRIDGE_VOICE_CONC", 16, 1)), "bridge-voice")  # css-tts requests
_LOCAL_POOL = ThreadPoolExecutor(1, "bridge-local")        # the local translator (MLX): one sentence at a time
# the translator server (`ServerTranslator`) has its own threads: a hanging server never takes the gateway's
_SERVER_POOL = ThreadPoolExecutor(TRANSLATE_CONC + 2, "bridge-server")
_PREPARED_POOL = ThreadPoolExecutor(2, "bridge-prepared")  # prepared tables: nothing slow runs here
_WARM_POOL = ThreadPoolExecutor(2, "bridge-warm")          # loading models at a call's start; may take long

_SLOTS: tuple[Any, asyncio.Semaphore] | None = None
_BUDGET = threading.local()  # .deadline (monotonic): when the translation running in this thread has to be done


async def _in(pool: ThreadPoolExecutor, fn: Callable[..., Any], *args: Any) -> Any:
    """Run blocking `fn` in `pool`."""
    return await asyncio.get_running_loop().run_in_executor(pool, fn, *args)


def _translate_slots() -> asyncio.Semaphore:
    """The process-wide limit on live translations (`BRIDGE_TRANSLATE_CONC`), for the running event loop."""
    global _SLOTS
    loop = asyncio.get_running_loop()
    if _SLOTS is None or _SLOTS[0] is not loop:
        _SLOTS = (loop, asyncio.Semaphore(TRANSLATE_CONC))
    return _SLOTS[1]


def _time_left() -> float | None:
    """Seconds this thread's translation may still take, or None when nobody set a limit."""
    deadline = getattr(_BUDGET, "deadline", None)
    return None if deadline is None else deadline - time.monotonic()


def no_dotenv() -> bool:
    """`VOICEBOT_NO_DOTENV=1` (deployed): keys come from the process environment, never from a checkout's `.env`."""
    return os.environ.get("VOICEBOT_NO_DOTENV", "").strip().lower() in ("1", "true", "on", "yes")


# ====================================================================== keys and harness deps

def _env_files() -> list[Path]:
    out = []
    if os.environ.get("APERTUS_ENV_FILE"):
        out.append(Path(os.environ["APERTUS_ENV_FILE"]))
    if no_dotenv():
        return out  # only a file named on purpose: no walk through the checkout or the main worktree
    out += [TOP / ".env", REPO / ".env", HERE.parent / ".env", HERE / ".env"]
    git = TOP / ".git"
    if git.is_file():  # a git worktree: the main checkout holds the .env
        m = re.match(r"gitdir:\s*(.+)", git.read_text(encoding="utf-8").strip())
        if m:
            out.append(Path(m.group(1)).resolve().parents[2] / ".env")
    return out


def _read_env(path: Path) -> dict[str, str]:
    env: dict[str, str] = {}
    try:
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip().strip('"').strip("'")
    except OSError:
        pass
    return env


def infomaniak_settings() -> tuple[str, str, str] | None:
    """(base_url, key, model) for the Infomaniak gateway, or None. The process env wins over .env files;
    os.environ is not changed, so the legacy engine's settings stay as they are."""
    env: dict[str, str] = {}
    for p in reversed(_env_files()):
        env.update(_read_env(p))
    env.update({k: v for k, v in os.environ.items() if k.startswith("INFOMANIAK_")})
    key, pid = env.get("INFOMANIAK_API_KEY"), env.get("INFOMANIAK_PRODUCT_ID")
    if not key or not pid:
        return None
    return INFOMANIAK_BASE.format(pid=pid), key, env.get("INFOMANIAK_MODEL", INFOMANIAK_MODEL)


def llm_env_settings() -> tuple[str, str, str] | None:
    """(base_url, key, model) of the endpoint named by `LLM_BASE_URL` / `LLM_API_KEY` / `LLM_NAME` (the names the
    hackathon template asks for), or None. Read from the process env only: main.py has loaded demo-one/.env
    into it, and a default that nobody set (main.py's local address) is not an endpoint to count on."""
    base, key = os.environ.get("LLM_BASE_URL", "").strip(), os.environ.get("LLM_API_KEY", "").strip()
    if not base or not key:
        return None
    return base.rstrip("/"), key, os.environ.get("LLM_NAME", "").strip() or "apertus-v1-5-70b"


def gateway_first() -> str:
    """`BRIDGE_GATEWAY`: "env" (default) puts the `LLM_*` endpoint first and Infomaniak behind it as the
    failover; "infomaniak" is the order of the latency measurements in ARCHITECTURE.md (Infomaniak first)."""
    v = os.environ.get("BRIDGE_GATEWAY", "env").strip().lower()
    return v if v in ("env", "infomaniak") else "env"


def translator_settings() -> list[tuple[str, str, str]]:
    """The endpoints the gateway translator may use, in the same order as the harness's gateways."""
    env, inf = llm_env_settings(), infomaniak_settings()
    order = [env, inf] if gateway_first() == "env" else [inf, env]
    out: list[tuple[str, str, str]] = []
    for s in order:
        if s is not None and not any(s[0].rstrip("/") == x[0].rstrip("/") for x in out):
            out.append(s)
    return out


def order_gateways(inf_gw: Any, rest: list[Any], env_base: str | None, first: str) -> list[Any]:
    """Failover order. `rest` is `css_deps.default_gateways()` (the `LLM_*` endpoint first when one is set, then
    Keera, then CSCS); `inf_gw` the Infomaniak gateway or None. One entry per endpoint, so the rate-limit
    cooldown is shared and a failover never retries the same endpoint."""
    if inf_gw is None:
        return list(rest)
    inf_base = inf_gw.base_url.rstrip("/")
    if first == "env" and env_base and env_base.rstrip("/") == inf_base:
        return list(rest)  # LLM_* names Infomaniak itself: that entry, with the key and models given there
    rest = [g for g in rest if g.base_url.rstrip("/") != inf_base]
    if first == "env" and env_base and rest and rest[0].base_url.rstrip("/") == env_base.rstrip("/"):
        return [rest[0], inf_gw, *rest[1:]]
    return [inf_gw, *rest]


_DEPS: Any = None


def build_deps() -> Any:
    """Real `css_contract.Deps` (one per process): gateway LLM (the `LLM_*` endpoint first, Infomaniak behind
    it, then whatever else `css_deps` finds: Keera, CSCS; `BRIDGE_GATEWAY=infomaniak` puts Infomaniak first),
    source cards from `knowledge/`, synthetic profiles, Zurich clock, JSONL trace (masked, outside the repo)."""
    global _DEPS
    if _DEPS is not None:
        return _DEPS
    from css_contract import Deps
    from css_deps import GatewayLLM, JsonKnowledgeBase, JsonlTrace, JsonProfileStore, LogHandoverSink, SystemClock
    from css_deps.llm import Gateway, default_gateways

    inf_gw = None
    inf = infomaniak_settings()
    if inf:
        base, key, model = inf
        # Infomaniak has no Apertus 8B. The "fast" route is only niknal's 8B request check; left empty, the
        # harness uses the 70B check alone there (no second 70B call per turn on the team's shared rate limit).
        # LLM_FAST_NAME names a model of the LLM_* endpoint: sent here, every check would first fail on
        # Infomaniak and then fail over (measured 4 Dec: 2 attempts per 8B call).
        fast = os.environ.get("INFOMANIAK_FAST_MODEL", "").strip()
        inf_gw = Gateway("infomaniak", base.rstrip("/"), lambda k=key: k, {"deep": model, "fast": fast})
    env = llm_env_settings()
    # the process env only, as `llm_env_settings` reads it: a .env in the folder the server happens to be started
    # from must not give the harness an endpoint the translator does not know
    gws = order_gateways(inf_gw, default_gateways(dict(os.environ)), env[0] if env else None, gateway_first())
    for g in gws:  # LLM_BASE_URL without LLM_NAME: the model the translator and main.py assume, not "skip this endpoint"
        if env and g.base_url.rstrip("/") == env[0] and not g.models.get("deep"):
            g.models["deep"] = env[2]
    log("gateways:", " -> ".join(g.name for g in gws))
    trace = JsonlTrace(os.environ.get("BRIDGE_TRACE", str(Path.home() / "apertus-data" / "runs" / "harness-trace.jsonl")))
    _DEPS = Deps(llm=GatewayLLM(gateways=gws), profiles=JsonProfileStore(), knowledge=JsonKnowledgeBase(),
                 clock=SystemClock(), handover=LogHandoverSink(trace), trace=trace)
    if os.environ.get("BRIDGE_LEARNING", "1") != "0":  # what a customer picked or asked for is kept for their next call
        from css_deps.learning import JsonLearningStore
        _DEPS.profiles.learning = JsonLearningStore()
    return _DEPS


# ====================================================================== card mapping

_T = {
    "de": dict(split="Wer zahlt was?", fr="Franchise", co="Selbstbehalt 10 %", hosp="Spitalbeitrag", ins="CSS übernimmt",
               you="Sie zahlen", prog="Ihr Stand im Jahr", cap="Selbstbehalt (max.)", flow="So wird gerechnet",
               src="Quellen", dl="Franchise wechseln", lower="Tiefere Franchise: Mitteilung bis",
               higher="Höhere Franchise: Mitteilung bis", cmp="Gleiche Rechnung, jede Franchise", cmp_x="Franchise",
               cmp_y="CHF", ho="Weiter zu einer Person"),
    "fr": dict(split="Qui paie quoi ?", fr="Franchise", co="Quote-part 10 %", hosp="Contribution hospitalière",
               ins="La CSS prend en charge", you="Vous payez", prog="Votre situation de l'année", cap="Quote-part (max.)",
               flow="Le calcul", src="Sources", dl="Changer de franchise", lower="Franchise plus basse : avis jusqu'au",
               higher="Franchise plus haute : avis jusqu'au", cmp="Même facture, chaque franchise", cmp_x="Franchise",
               cmp_y="CHF", ho="Transfert à une personne"),
    "en": dict(split="Who pays what?", fr="Deductible", co="Co-payment 10 %", hosp="Hospital contribution",
               ins="CSS pays", you="You pay", prog="Your year so far", cap="Co-payment (max.)", flow="How it is calculated",
               src="Sources", dl="Changing the deductible", lower="Lower deductible: notice by",
               higher="Higher deductible: notice by", cmp="Same bill, each deductible", cmp_x="Deductible", cmp_y="CHF",
               ho="Passing you to a person"),
}

# Pictures for answers that explain a rule (they carry sources but no calculation). Two things decide: the source
# cards the answer rests on give the topics, and of a topic's pictures only those are shown whose number or words
# Cassie has said in this answer. So a picture never shows an amount she did not say (the harness lets her say only
# numbers that stand in the cards she cites), and it comes with the sentence it belongs to.
_TOPIC_OF = {
    "fact-F1": ("deductible",), "kb-franchise-01": ("deductible",), "kb-franchise-02": ("deductible",),
    "kb-franchise-03": ("deductible",), "kb-fr-franchise-01": ("deductible", "copay"),
    "fact-F2": ("copay",), "kb-selbstbehalt-01": ("copay",), "kb-reihenfolge-02": ("copay",),
    "fact-F3": ("cap",),
    "fact-F4": ("order",), "kb-reihenfolge-01": ("order",), "kb-fr-ordre-01": ("order",), "lr-calc-rule": ("order",),
    "fact-F5": ("year",), "kb-jahr-01": ("year",),
    "fact-F6": ("hospital",), "lr-hospital-15": ("hospital",), "kb-spitalbeitrag-01": ("hospital",),
    "kb-fr-hopital-01": ("hospital",),
    "fact-F7": ("medicines",), "lr-medicines-40": ("medicines",), "kb-medikamente-01": ("medicines",),
    "fact-F8": ("maternity",), "lr-maternity-2027": ("maternity",), "kb-mutterschaft-01": ("maternity",),
    "fact-F15": ("models",),
    "contact-C1": ("contact",),
    # the rule cards of css_harness (knowledge/cards/cards.json)
    "core-franchise": ("deductible",), "core-selbstbehalt": ("copay",), "core-reihenfolge": ("order",),
    "core-kalenderjahr": ("year",), "core-spitalbeitrag": ("hospital",),
    "rule-maximum-pro-jahr": ("cap",), "rule-kinder-familie": ("cap",), "rule-impfungen": ("copay",),
    "rule-medikamente-40": ("medicines",), "rule-mutterschaft": ("maternity",),
    "rule-modelle": ("models",), "css-modell-regeln": ("models",), "css-hausarzt": ("models",),
    "css-hmo": ("models",), "css-telmed": ("models",), "css-standardmodell": ("models",),
    "css-kontakt": ("contact",),
}
_PICT = {
    "de": dict(order="Erst Franchise, dann Selbstbehalt", ded="Ordentliche Franchise, Erwachsene", co="Selbstbehalt nach der Franchise",
               cap="Selbstbehalt höchstens, Erwachsene", capc="Selbstbehalt höchstens, Kinder", treat="Tag der Behandlung",
               counts="bestimmt das Jahr", year="Das Behandlungsdatum zählt", hosp="Spitalbeitrag pro Tag",
               med="Selbstbehalt bei gewissen Medikamenten", mat="Mutterschaft: keine Kostenbeteiligung", gp="Hausarzt",
               hmo="HMO", tel="Telmed", models="Erste Anlaufstelle je nach Modell", contact="CSS Kundenservice"),
    "fr": dict(order="D'abord la franchise, puis la quote-part", ded="Franchise ordinaire, adultes", co="Quote-part après la franchise",
               cap="Quote-part maximale, adultes", capc="Quote-part maximale, enfants", treat="Jour du traitement",
               counts="détermine l'année", year="La date du traitement compte", hosp="Contribution hospitalière par jour",
               med="Quote-part pour certains médicaments", mat="Maternité : aucune participation", gp="Médecin de famille",
               hmo="HMO", tel="Telmed", models="Premier contact selon le modèle", contact="Service clientèle CSS"),
    "en": dict(order="First the deductible, then the co-payment", ded="Ordinary deductible, adults", co="Co-payment after the deductible",
               cap="Highest co-payment a year, adults", capc="Highest co-payment a year, children", treat="Day of treatment",
               counts="decides the year", year="The treatment date counts", hosp="Hospital contribution per day",
               med="Co-payment on certain medicines", mat="Maternity: no cost sharing", gp="Family doctor", hmo="HMO",
               tel="Telmed", models="First point of contact by model", contact="CSS Customer Service"),
}
# the words an answer uses for the two parts of the cost sharing, and for a child (in the caller's question)
_W_DED = r"franchise|deductible"
_W_CO = r"selbstbehalt|quote-part|co-?payment"
_W_PCT = r"\s*(?:%|prozent|pour[ -]cent|percent|per cent)"
_CHILD = re.compile(r"\b(?:kind|kinds|kindes|kinder|kindern|tochter|sohn|baby|jugendlich\w*|minderjährig\w*|enfants?|fils|fille|"
                    r"bébé|mineure?s?|child|children|kids?|daughter|minors?)\b", re.I)


def _n(number: str) -> str:
    """The pattern for this number said by itself: not as part of a longer one (1'300, 300.50, 13000)."""
    return rf"(?<![\d'’.,]){number}(?![\d'’]|[.,]\d)"


def _topics_of(source_id: Any) -> tuple:
    return _TOPIC_OF.get(re.sub(r"-(de|fr|it|en)$", "", str(source_id)), ())


def _is_emergency(data: Any) -> bool:
    """The harness's emergency card (css_harness.visuals.emergency_card): the numbers 144 and 143."""
    facts = (data or {}).get("facts") or []
    return any(isinstance(f, dict) and str(f.get("value")) in ("144", "143") for f in facts)


def topic_cards(source_ids: list, lang: str = "de", said: str = "", child: bool = False) -> list[dict]:
    """Pictures for an answer that explains a rule: zero to three stage cards (protocol.md 'Pictures'), in the order
    of the source cards the answer rests on. `said` is what Cassie has said of the answer so far (harness text): a
    picture is in the list only once its number or its words were said. `child`: the caller asked about a child, so
    the amounts that hold for adults only (300, 700, 15 a day) are not shown."""
    t, p = _T.get(lang, _T["de"]), _PICT.get(lang, _PICT["de"])
    topics: list[str] = []
    for s in source_ids:
        for topic in _topics_of(s):
            if topic not in topics:
                topics.append(topic)
    has = lambda *patterns: all(re.search(x, said, re.I) for x in patterns)  # noqa: E731
    fact = lambda icon, value, label: dict(type="key_facts", title=label, icon=icon, facts=[dict(label=label, value=value)])  # noqa: E731
    order = dict(type="flow", title=p["order"], nodes=[dict(label=t["fr"], value="", kind="franchise"),
                                                       dict(label=t["co"], value="", kind="copay"),
                                                       dict(label=t["ins"], value="", kind="insurer")])
    cap = [(fact("shield", "CHF 350", p["capc"]), child and has(_n("350"))),
           (fact("shield", "CHF 700", p["cap"]), not child and has(_n("700")))]
    both = (order, has(_W_DED, _W_CO))
    pictures = dict(
        deductible=[(fact("wallet", "CHF 300", p["ded"]), not child and has(_n("300"), _W_DED)), both],
        copay=[(fact("calculator", "10 %", p["co"]), has(_n("10") + _W_PCT)), *cap, both],
        cap=cap,
        order=[both],
        year=[(dict(type="flow", title=p["year"], nodes=[dict(label=p["treat"], value="", kind="other", icon="doctor"),
                                                        dict(label=p["counts"], value="", kind="other", icon="calendar")]),
               has(r"behandlung|traitement|treatment"))],
        hospital=[(fact("hospital", "CHF 15", p["hosp"]), not child and has(_n("15")))],
        medicines=[(fact("pharmacy", "40 %", p["med"]), has(_n("40") + _W_PCT))],
        maternity=[(fact("family", "CHF 0", p["mat"]),
                    has(r"mutterschaft|maternité|maternity", r"\bkein|\bweder\b|aucun|\bpas de\b|\bni\b|\bno\b|\bneither\b"))],
        models=[(dict(type="flow", title=p["models"], arrows=False,
                      nodes=[dict(label=p["gp"], value="", kind="other", icon="doctor"),
                             dict(label=p["hmo"], value="", kind="other", icon="clinic"),
                             dict(label=p["tel"], value="", kind="other", icon="phone")]),
                 has(r"hausarzt|hausärzt|hmo|telmed|médecin de famille|family doctor"))],
        contact=[(fact("phone", "0844 277 277", p["contact"]), has(r"0844\s*277\s*277"))],
    )
    cards: list[dict] = []
    for topic in topics:
        for card, shown in pictures[topic]:
            if shown and card not in cards:
                cards.append(card)
    return cards[:3]


def _num(v: Any) -> float:
    try:
        return float(str(v).replace("'", "").replace("’", "").replace(" ", ""))
    except (TypeError, ValueError):
        return 0.0


def _chf(v: Any) -> str:
    x = _num(v)
    s = f"{x:,.2f}" if round(x, 2) != int(x) else f"{int(x):,}"
    return "CHF " + s.replace(",", "'")


def _date_ch(iso: str) -> str:
    m = re.fullmatch(r"(\d{4})-(\d\d)-(\d\d)", iso or "")
    return f"{m[3]}.{m[2]}.{m[1]}" if m else str(iso or "")


def short_source(title: str) -> str:
    """'Krankenversicherungsgesetz (KVG) Art. 64, Kostenbeteiligung' -> 'KVG Art. 64'."""
    t = (title or "").strip()
    cited = re.match(r"([A-Z][A-Za-z]{1,6}) (?:Art\.|art\.)\s?(\d+[a-z]?)", t)
    if cited:  # 'KVG Art. 64 Abs. 2 Bst. b' -> 'KVG Art. 64': the article is the page the link opens
        return f"{cited[1]} Art. {cited[2]}"
    abbr = re.search(r"\(([A-Z][A-Za-z]{1,6})\)", t)
    art = re.search(r"\b(?:Art\.|art\.)\s?\d+[a-z]?", t)
    if abbr:
        return f"{abbr[1]} {art[0]}" if art else abbr[1]
    head = re.split(r",| und | et | and ", t)[0].strip()
    return head if len(head) <= 40 else head[:38].rstrip() + " …"


# Who publishes what is read at an address: the name the screen shows for a source whose title is a topic
# ("Was ist der Selbstbehalt?") and not a law ("... (KVG) Art. 64").
_PUBLISHERS = (("priminfo.admin.ch", "priminfo.admin.ch"), ("bag.admin.ch", "BAG"), ("fedlex.admin.ch", "Fedlex"),
               ("css.ch", "CSS"), ("ch.ch", "ch.ch"), ("fmh.ch", "FMH"))
# The laws on fedlex.admin.ch by their place in the collection: each is a source of its own, with its own page.
_LAWS = (("/eli/cc/1995/1328_1328_1328/", "KVG"), ("/eli/cc/1995/3867_3867_3867/", "KVV"),
         ("/eli/cc/1995/4964_4964_4964/", "KLV"))


def source_name(title: str, url=None) -> str:
    """The few words a source is shown as: the law and its article if the title names one, else the law or the
    publisher its address belongs to, else the start of the title."""
    t = title.strip() if isinstance(title, str) else ""
    if re.search(r"\(([A-Z][A-Za-z]{1,6})\)", t) or re.match(r"[A-Z][A-Za-z]{1,6} (?:Art\.|art\.)\s?\d", t):
        return short_source(t)
    try:
        parts = urlsplit(web_link(url) or "")
        host, path = (parts.hostname or "").lower(), parts.path
    except ValueError:
        host, path = "", ""
    for domain, name in _PUBLISHERS:
        if host == domain or host.endswith("." + domain):
            if name == "Fedlex":
                return next((law for mark, law in _LAWS if path.startswith(mark)), name)
            return name
    return short_source(t)


def web_link(url) -> str | None:
    """The address of a source if it is a web page the screen can link to, else None (a file in the repo, nothing)."""
    u = url.strip() if isinstance(url, str) else ""
    if not re.match(r"https?://", u, re.I) or re.search(r"\s", u):
        return None
    try:
        parts = urlsplit(u)
        host, _ = parts.hostname or "", parts.port  # a port that is none raises here
    except ValueError:
        return None
    return u if "." in host.strip(".") else None


def map_card(kind: str, data: dict, lang: str = "de") -> list[dict]:
    """One harness `Card` -> zero or more demo-one stage cards (protocol.md 'Pictures')."""
    t = _T.get(lang, _T["de"])
    d = data or {}
    if kind == "cost_split":
        parts = [dict(label=t["fr"], amount=_num(d.get("franchise_part")), kind="franchise"),
                 dict(label=t["co"], amount=_num(d.get("copay")), kind="copay")]
        if _num(d.get("hospital")) > 0:
            parts.append(dict(label=t["hosp"], amount=_num(d.get("hospital")), kind="other"))
        parts.append(dict(label=t["ins"], amount=_num(d.get("insurer")), kind="insurer"))
        cards = [dict(type="cost_split", title=t["split"], total=_num(d.get("bill")), currency="CHF", parts=parts,
                      note=f"{t['you']}: {_chf(d.get('patient'))}")]
        inp = d.get("inputs") or {}
        items = []
        if _num(inp.get("franchise")) > 0:
            items.append(dict(label=t["fr"], value=_num(inp.get("franchise_used")) + _num(d.get("franchise_part")),
                              max=_num(inp.get("franchise")), unit="CHF"))
        if _num(inp.get("copay_cap")) > 0:
            items.append(dict(label=t["cap"], value=_num(inp.get("copay_used")) + _num(d.get("copay")),
                              max=_num(inp.get("copay_cap")), unit="CHF"))
        if items:
            cards.append(dict(type="progress", title=f"{t['prog']} {d.get('year', '')}".strip(), items=items))
        return cards
    if kind == "calc_steps":
        val = {s.get("step"): s.get("value") for s in d.get("steps") or [] if isinstance(s, dict)}
        nodes = [dict(label=t["fr"], value=_chf(val.get("franchise_part")), kind="franchise"),
                 dict(label=t["co"], value=_chf(val.get("copay")), kind="copay")]
        if _num(val.get("hospital")) > 0:
            nodes.append(dict(label=t["hosp"], value=_chf(val.get("hospital")), kind="other"))
        nodes.append(dict(label=t["ins"], value=_chf(val.get("insurer")), kind="insurer"))
        return [dict(type="flow", title=t["flow"], nodes=nodes[:4])]
    if kind == "sources":
        pages: dict[str, str | None] = {}  # name -> its page; named twice, the first page it gives is its link
        for s in d.get("sources") or []:
            if not isinstance(s, dict):
                continue
            name = source_name(s.get("title"), s.get("url"))
            if name:
                pages[name] = pages.get(name) or web_link(s.get("url"))
        items = [dict(title=n, url=u) if u else dict(title=n) for n, u in list(pages.items())[:3]]
        return [dict(type="sources", title=t["src"], items=items)] if items else []
    if kind == "deadline":
        facts = []
        for key in ("lower", "higher"):
            if isinstance(d.get(key), dict) and d[key].get("deadline"):
                facts.append(dict(label=t[key], value=_date_ch(d[key]["deadline"])))
        return [dict(type="key_facts", title=f"{t['dl']} {d.get('for_year', '')}".strip(), facts=facts)] if facts else []
    if kind == "compare":
        rows = [r for r in d.get("rows") or [] if isinstance(r, dict)]
        if not rows:
            return []
        return [dict(type="line_chart", title=f"{t['cmp']} ({_chf(d.get('bill'))})", x_label=t["cmp_x"], y_label=t["cmp_y"],
                     unit="CHF", x=[_num(r.get("franchise")) for r in rows],
                     series=[dict(label=t["you"], values=[_num(r.get("patient")) for r in rows]),
                             dict(label=t["ins"], values=[_num(r.get("insurer")) for r in rows])])]
    if kind == "profile":
        items = [dict(label=t["fr"], value=_num(d.get("franchise_used")), max=_num(d.get("franchise")), unit="CHF"),
                 dict(label=t["cap"], value=_num(d.get("copay_used")), max=_num(d.get("copay_cap")), unit="CHF")]
        return [dict(type="progress", title=f"{t['prog']} {d.get('year', '')}".strip(),
                     items=[i for i in items if i["max"] > 0])]
    if kind == "handover":
        return [dict(type="handover", title=t["ho"], reason=d.get("reason", ""))]
    return [dict(type=kind, **d)]


# ====================================================================== dialect voice

# Spoken when every translator failed for a sentence (the Standard German sentence stays on screen as caption).
# Bernese checked by ear by a teammate (5 Dec); the others NEED NATIVE REVIEW, like dialect_voice/fillers.py.
FALLBACK_SCREEN = {
    "ag": "Das zeig ich Ihne grad uf em Bildschirm.",
    "be": "Das zeigen i Ihne grad uf em Bildschirm.",
    "bs": "Das zeig ich Ihne grad uf em Bildschirm.",
    "gr": "Das zeig i Ihna grad uf em Bildschirm.",
    "lu": "Das zeig ich Ihne grad uf em Bildschirm.",
    "sg": "Da zeig ich Ihne grad uf em Bildschirm.",
    "vs": "Das zeig ich Ihne grad uf em Bildschirm.",
    "zh": "Das zeig ich Ihne grad uf em Bildschirm.",
}

# dialect_voice.fillers ids -> filler kinds of protocol v2 (used until D's PreparedVoice exists)
FILLER_KINDS = {"mhm": "ack", "luege": "think", "guetfrog": "think", "rechne": "calc", "verbinde": "handover"}

# The same kinds for a caller who is answered in English or French (own_filler_pack("en"), ("fr"))
FILLERS_FOREIGN = {
    "en": {
        "ack": [("en-okay", "Okay."), ("en-right", "All right.")],
        "think": [("en-look", "One moment, please, I'm looking that up."), ("en-question", "Good question, let me think.")],
        "calc": [("en-calc", "One moment, let me work that out.")],
        "handover": [("en-handover", "I'm happy to put you through.")],
    },
    # "hd": a caller the dialect classifier heard speaking Standard German (main.py, DIALECT_ID): no translation
    "hd": {
        "ack": [("hd-mhm", "Mhm.")],
        "think": [("hd-look", "Einen Moment bitte, ich schaue nach."), ("hd-question", "Gute Frage, einen Moment.")],
        "calc": [("hd-calc", "Einen Moment, ich rechne das aus.")],
        "handover": [("hd-handover", "Ich verbinde Sie gern.")],
    },
    "fr": {
        "ack": [("fr-okay", "Okay."), ("fr-accord", "D'accord.")],
        "think": [("fr-look", "Un instant, s'il vous plaît, je regarde."), ("fr-question", "Bonne question, je réfléchis.")],
        "calc": [("fr-calc", "Un instant, je calcule.")],
        "handover": [("fr-handover", "Je vous mets volontiers en relation.")],
    },
}


@dataclass
class Rendered:
    """One sentence ready for the browser."""
    text: str                 # dialect text (what is spoken)
    wav: bytes | None         # None: no audio (TTS failed, or a language we have no voice for)
    duration: float           # seconds of audio
    source: str               # prepared:<id> | local | api | english | fallback | tts_error | no_voice
    numbers_ok: bool = True
    voice: str = ""           # the voice that spoke it: css-tts ("" = unknown or no audio)


def wav_duration(wav: bytes) -> float:
    try:
        with wave.open(io.BytesIO(wav)) as w:
            return w.getnframes() / float(w.getframerate() or 1)
    except Exception:
        return 0.0


class _NoPrepared:
    """Stand-in for worker D's `PreparedVoice` until `dialect_voice/prepared.py` exists."""

    def __init__(self, dialect: str):
        self.dialect = dialect

    def lookup(self, text: str) -> Any:
        return None

    def filler_texts(self) -> dict[str, list[tuple[str, str]]]:
        from dialect_voice import fillers
        out: dict[str, list[tuple[str, str]]] = {}
        for fid, kind in FILLER_KINDS.items():
            text = fillers.FILLERS.get(fid, {}).get(self.dialect)
            if text:
                out.setdefault(kind, []).append((f"{self.dialect}-{fid}", text))
        return out


def prepared_voice(dialect: str) -> Any:
    try:
        from dialect_voice.prepared import PreparedVoice  # worker D
    except ImportError:
        return _NoPrepared(dialect)
    try:
        return PreparedVoice(dialect)
    except Exception as e:
        log("PreparedVoice failed:", type(e).__name__, "- using the stub")
        return _NoPrepared(dialect)


class LocalTranslator:
    """Apertus 1.5B + LoRA on mlx (Mac only). Loads in a thread; `ready` is False until then."""
    name = "local"
    local = True  # runs on this machine: `DialectVoice` gives it the one-thread pool, one sentence at a time

    def __init__(self) -> None:
        self._tr: Any = None
        self._lock = threading.Lock()
        self.failed = False

    @staticmethod
    def adapter() -> str:
        """Folder with the LoRA weights: `BRIDGE_ADAPTER`, else the translator's default (1.5b-mix)."""
        from dialect_voice.translator import DEFAULT_ADAPTER
        return os.path.expanduser(os.environ.get("BRIDGE_ADAPTER", "").strip() or DEFAULT_ADAPTER)

    @staticmethod
    def available() -> bool:
        # without trained weights the base model mostly echoes Standard German: then the gateway translates
        if sys.platform != "darwin" or not os.path.exists(os.path.join(LocalTranslator.adapter(), "adapters.safetensors")):
            return False
        try:
            import importlib.util
            return importlib.util.find_spec("mlx_lm") is not None
        except Exception:
            return False

    @property
    def ready(self) -> bool:
        return self._tr is not None

    @property
    def configured(self) -> bool:
        return not self.failed

    def load(self, dialect: str) -> None:
        with self._lock:
            if self._tr is not None or self.failed:
                return
            try:
                from dialect_voice.translator import Translator
                tr = Translator(adapter_path=self.adapter())
                tr.warmup((dialect,))
                self._tr = tr
                log("local translator ready")
            except Exception as e:
                self.failed = True
                log("local translator failed to load:", type(e).__name__)

    def __call__(self, text: str, dialect: str) -> Any:
        if self._tr is None:
            raise RuntimeError("local translator not loaded")
        return self._tr.translate_ex(text, dialect)


def translator_url() -> str:
    """`TRANSLATOR_URL`: the llama-server with the team's fine-tuned translator (translation/models/manifest.json;
    `./start.sh` starts one with `TRANSLATOR_SERVE=1`). Empty: no such translator."""
    return os.environ.get("TRANSLATOR_URL", "").strip()


class ServerTranslator:
    """The fine-tuned dialect translator (Apertus 8B + LoRA) behind llama.cpp's llama-server at `TRANSLATOR_URL`,
    on this computer's GPU or a teammate's. Asked first; while it is loading or does not answer, it is left out for
    `RETRY_AFTER_S` and the next translator speaks. `TRANSLATOR_MODEL` names its manifest entry (the prompt format
    the adapter was trained with); default: the manifest's `default_translator`."""
    name = "server"
    local = False  # the server answers several requests at once (its slots): its own pool, `_SERVER_POOL`
    RETRY_AFTER_S = 5.0
    WARM_TEXT = "Guten Tag."

    def __init__(self, url: str | None = None, client: Any = None) -> None:
        self.url = (url if url is not None else translator_url()).rstrip("/")
        self._client = client
        self._lock = threading.Lock()
        self._down_until = 0.0
        self._warmed = False

    def _tr(self) -> Any:
        with self._lock:
            if self._client is None:
                from dialect_voice.server_translator import LlamaServerTranslator
                self._client = LlamaServerTranslator(self.url, prompt=self.prompt_format())
            return self._client

    @staticmethod
    def prompt_format() -> str:
        """The prompt format of the model `TRANSLATOR_MODEL` (manifest), else the default model's."""
        try:
            from dialect_voice.models import translator_entry
            _, entry = translator_entry(os.environ.get("TRANSLATOR_MODEL", "").strip() or None)
            return entry.get("prompt") or "apertus-8b-gsw"
        except (Exception, SystemExit) as e:  # a missing or broken manifest must not stop the voice
            log("translator manifest unreadable:", type(e).__name__, "- using the 8B prompt")
            return "apertus-8b-gsw"

    @property
    def configured(self) -> bool:
        return bool(self.url)

    @property
    def ready(self) -> bool:
        return self.configured and time.monotonic() >= self._down_until

    def _down(self) -> None:
        self._down_until = time.monotonic() + self.RETRY_AFTER_S

    def timed_out(self, step: float) -> None:
        """`DialectVoice` gave up waiting (its thread may still be in the request): with time enough, it hangs."""
        if step >= 2.0:
            self._down()

    def ping(self) -> None:
        """Keep-alive (`DialectVoice.keepalive`): the server's health, which costs no tokens. A server that came
        up meanwhile is asked again at once."""
        if not self.configured:
            return
        if self._tr().health() == "ok":
            self._down_until = 0.0
        else:
            self._down()

    def load(self, dialect: str) -> None:
        """At a call's start: health, then one short translation in this dialect, which fills the server's prompt
        cache with the fixed part of the prompt."""
        if not self.configured:
            return
        try:
            self.ping()
            if self.ready and not self._warmed:
                self(self.WARM_TEXT, dialect)
                self._warmed = True
                log("translator server ready:", self.url)
        except Exception as e:
            log("translator server warm-up failed:", type(e).__name__)

    def __call__(self, text: str, dialect: str) -> Any:
        if not self.configured:
            raise RuntimeError("no translator server set (TRANSLATOR_URL)")
        left = _time_left()  # the sentence's budget (`DialectVoice._translate_live`); None: the client's 20 s
        if left is not None and left <= 0.05:
            raise TimeoutError("no time left for this sentence")
        from dialect_voice.guard import untranslated
        from dialect_voice.server_translator import ServerUnavailable
        try:
            got = self._tr().translate_ex(text, dialect, timeout=None if left is None else min(left, 20.0))
        except ServerUnavailable:
            self._down()
            raise
        except TimeoutError:
            if left is None or left >= 2.0:  # a timeout with time enough: the server hangs
                self._down()
            raise
        # the 8B sometimes stops translating halfway and copies the German rest: the next translator, not German audio
        if untranslated(text, got.text):
            raise RuntimeError("translator server left the sentence in Standard German")
        return got


class GatewayTranslator:
    """70B few-shot translation over one gateway endpoint (prompt as in translation/eval/run_eval.py --api).
    `DialectVoice` makes one per endpoint, in the order of the harness's gateways (`translator_settings`), and
    asks the next one when this one fails or its translation does not pass the number guard."""
    name = "api"
    POOL = Path(os.environ.get("BRIDGE_FEWSHOT_POOL", str(Path.home() / "apertus-data" / "data" / "real" / "train.jsonl")))
    SHOTS = 3

    def __init__(self, settings: tuple[str, str, str] | None = None, client: Any = None, name: str = "api"):
        if settings is None:
            settings = next(iter(translator_settings()), None)  # the first choice; None = no gateway
        self._settings = settings
        self.name = name
        self._client = client
        self._pool: dict[str, list[tuple[str, str, set[str]]]] = {}
        self._pool_lock = threading.Lock()
        self._down_until = 0.0  # an endpoint that did not answer at all is left out for RETRY_AFTER_S
        self._timeouts = 0  # read timeouts in a row, across callers, of requests that had time enough

    RETRY_AFTER_S = 20.0
    PING_TIMEOUT_S = 5.0
    # A sentence's budget is short, so one timed-out request may be the budget's fault. A hung endpoint times out
    # every time: after DOWN_AFTER timeouts in a row of requests that had at least TELLING_S, it is left out too.
    DOWN_AFTER = 3
    TELLING_S = 2.0

    @property
    def ready(self) -> bool:
        return self._settings is not None and time.monotonic() >= self._down_until

    @property
    def configured(self) -> bool:
        """An endpoint is set (it may be left out for a moment, see `ready`)."""
        return self._settings is not None

    def _http(self) -> Any:
        with self._pool_lock:  # several sentences are translated at once: one client, not one per thread
            if self._client is None:
                self._client = httpx.Client(timeout=httpx.Timeout(20.0, connect=5.0))
            return self._client

    def _shots_for(self, dialect: str) -> list[tuple[str, str, set[str]]]:
        with self._pool_lock:
            if dialect not in self._pool:
                rows: list[tuple[str, str, set[str]]] = []
                try:
                    with self.POOL.open(encoding="utf-8") as f:
                        for line in f:
                            r = json.loads(line)
                            meta = r.get("meta") or {}
                            if meta.get("dialect") != dialect or meta.get("dir") != "de2gsw":
                                continue
                            src, tgt = r["messages"][1]["content"], r["messages"][2]["content"]
                            if 10 <= len(src) <= 220:
                                rows.append((src, tgt, set(re.findall(r"\w+", src.lower()))))
                except OSError:
                    pass
                self._pool[dialect] = rows
            return self._pool[dialect]

    # Without it the 70B sometimes treats a statement as a task ("Ich rechne mit ..." -> "Deine Gesamtkosten
    # berechnen sich wie folgt:"). With it, it answers questions instead of translating them, so questions
    # get the plain training prompt.
    STRICT = " Gib nur die Übersetzung aus. Beantworte nichts, rechne nichts, ergänze nichts."

    _chat_warmed = False  # per process: one real translation is enough, the shared gateway budget is small

    def load(self, dialect: str) -> None:
        """Warm-up: few-shot pool into memory, then one tiny translation the first time in this process (the
        first chat request after start was measured several seconds slower than the next ones); later calls
        (a new connection, another dialect) only ping, which costs no tokens."""
        self._shots_for(dialect)
        if self._settings is None:
            return
        try:
            if GatewayTranslator._chat_warmed:
                self.ping()
            else:
                GatewayTranslator._chat_warmed = True
                self("Guten Tag.", dialect)
        except Exception as e:
            log("gateway translator warm-up failed:", type(e).__name__)

    def ping(self) -> None:
        """Keep-alive: a cheap GET that keeps the pooled connection open (no tokens)."""
        if self._settings is not None:
            base, key, _ = self._settings
            self._http().get(base.rstrip("/") + "/models", headers={"Authorization": "Bearer " + key},
                             timeout=self.PING_TIMEOUT_S)

    # The second try after an echo (`DialectVoice._translate_one`): the same greedy prompt would give the same echo,
    # so it gets other examples and says plainly that a copy is wrong. It also forbids quotes and comments: a question
    # gets no STRICT line, and "say it differently" invites `Auf Walliserdeutsch: ...`, which would be spoken.
    NO_COPY = (" Gib nur die Übersetzung im Dialekt aus, ohne Kommentar und ohne Anführungszeichen;"
               " gib den hochdeutschen Satz nie unverändert zurück.")
    echo_retry = True

    def messages(self, text: str, dialect: str, echoed: bool = False) -> list[dict]:
        from dialect_voice.translator import system_prompt
        q = set(re.findall(r"\w+", text.lower()))
        pool = self._shots_for(dialect)
        ranked = sorted(pool, key=lambda r: -len(q & r[2]) / (1 + len(r[2]) ** 0.5))
        # after an echo: the next most similar examples (the first ones did not help), or the same if there are no more
        best = (ranked[self.SHOTS: 2 * self.SHOTS] or ranked[: self.SHOTS]) if echoed else ranked[: self.SHOTS]
        strict = "" if text.rstrip().endswith("?") else self.STRICT
        msgs = [{"role": "system", "content": system_prompt(dialect) + strict + (self.NO_COPY if echoed else "")}]
        for src, tgt, _ in reversed(best):  # most similar example closest to the query
            msgs += [{"role": "user", "content": src}, {"role": "assistant", "content": tgt}]
        msgs.append({"role": "user", "content": text})
        return msgs

    def __call__(self, text: str, dialect: str, echoed: bool = False) -> str:
        if self._settings is None:
            raise RuntimeError("no gateway settings")
        base, key, model = self._settings
        body = {"model": model, "messages": self.messages(text, dialect, echoed), "temperature": 0,
                "max_tokens": 3 * len(text.split()) + 24, "stop": ["\n"]}  # one line: a long reply is a wrong one
        left = _time_left()  # the sentence's budget (`DialectVoice._translate_live`); None: the client's 20 s
        if left is not None and left <= 0.05:
            raise TimeoutError("no time left for this sentence")
        limit = {} if left is None else {"timeout": min(left, 20.0)}
        try:
            r = self._http().post(base.rstrip("/") + "/chat/completions", json=body,
                                  headers={"Authorization": "Bearer " + key}, **limit)
        except httpx.ReadTimeout:
            with self._pool_lock:
                if left is None or left >= self.TELLING_S:
                    self._timeouts += 1
                # the client's full read timeout, or the same timeout again and again, says the endpoint hangs
                if left is None or self._timeouts >= self.DOWN_AFTER:
                    self._down_until = time.monotonic() + self.RETRY_AFTER_S
                    self._timeouts = 0
            raise
        except (httpx.NetworkError, httpx.ConnectTimeout, httpx.RemoteProtocolError):
            self._down_until = time.monotonic() + self.RETRY_AFTER_S
            raise
        with self._pool_lock:
            self._timeouts = 0  # it answered
        if r.status_code != 200:
            raise RuntimeError(f"gateway HTTP {r.status_code}")  # never the body: it may echo headers
        content = (r.json()["choices"][0]["message"].get("content") or "").strip()
        line = next((ln.strip() for ln in content.splitlines() if ln.strip()), "")
        line = _unquote(line)  # a reply in quotes would be spoken with them, and a quoted echo would not count as one
        if not line:
            raise RuntimeError("gateway answered without a translation")  # the next translator, not an empty sentence
        return line


_QUOTES = {'"': '"', "„": "“", "“": "”", "«": "»", "»": "«", "'": "'"}


def _unquote(line: str) -> str:
    """One pair of matching quotation marks around the whole reply taken off; anything else as it is."""
    if len(line) >= 2 and _QUOTES.get(line[0]) == line[-1]:
        return line[1:-1].strip()
    return line


_FEWSHOT_WARNED = False


def fewshot_loaded() -> bool:
    """Is the gateway translator's few-shot pool (`BRIDGE_FEWSHOT_POOL`) there to read?"""
    try:
        return GatewayTranslator.POOL.is_file() and GatewayTranslator.POOL.stat().st_size > 0
    except OSError:
        return False


def check_fewshot() -> bool:
    """Says it once, loudly, when the pool is missing: the 70B then translates without examples, and the dialect
    is clearly worse. Nothing else fails, so nobody would notice."""
    global _FEWSHOT_WARNED
    ok = fewshot_loaded()
    if not ok and not _FEWSHOT_WARNED:
        _FEWSHOT_WARNED = True
        log("WARNING " * 3 + f"the few-shot pool {GatewayTranslator.POOL} is missing or empty: the gateway "
            "translator works WITHOUT examples (worse dialect). Set BRIDGE_FEWSHOT_POOL to the training pairs.")
    return ok


class TtsBusy(RuntimeError):
    """css-tts answered 503: busy with another answer, or its model is still loading."""


class TtsAway(RuntimeError):
    """css-tts failed again and again: it is not asked until `CssTTS.retry_after_s` has passed."""


class NoEnglish(RuntimeError):
    """This css-tts is too old for the language: it refuses it, or (older than its `lang` field) says German numbers."""


class CssTTS:
    """The team's css-tts service (`css-tts/`: Qwen3-TTS voice clone, needs an NVIDIA GPU), the one voice of the
    harness engine. It runs on `TTS_URL`, on this machine or a teammate's.

    It gets the dialect sentence the caller is shown (prepared or translated, numbers checked), with whole
    numbers as words of the dialect and the "ch" spellings the voice needs (`dialect.spell_numbers`,
    `dialect.for_voice`, as for the legacy engine), and the dialect's number words for the other number forms
    (`dialect.voice_numbers`). An HTTP 503, a read timeout or a failure leaves that sentence
    without audio: the caller reads it. After `away_after` consecutive failures to connect or return valid audio
    the service is not asked for `retry_after_s`, so no caller waits `timeout_s` per sentence for a service that
    is gone. English (`ask(text, "en")`) goes out as written."""
    name = "css-tts"

    def __init__(self, url: str | None = None, client: Any = None, retry_after_s: float = 30.0,
                 timeout_s: float | None = None, away_after: int | None = None, busy_wait_s: float | None = None):
        self.url = (url or TTS_URL).rstrip("/")
        self._client = client
        self.retry_after_s = retry_after_s
        self.timeout_s = TTS_TIMEOUT_S if timeout_s is None else timeout_s
        self.away_after = TTS_AWAY_AFTER if away_after is None else away_after
        self.busy_wait_s = TTS_BUSY_WAIT_S if busy_wait_s is None else busy_wait_s
        self.busy_pause_s = 0.7  # between two tries while the service is busy
        self._answers = 0  # answer sentences being voiced now: the fillers wait for them
        self._fails = 0  # failed requests in a row
        self._slow = 0  # read timeouts in a row: busy once is normal, every time is a service that hangs
        self._down_until = 0.0
        self._lock = threading.Lock()

    def _http(self) -> Any:
        with self._lock:
            if self._client is None:
                # the service generates one answer at a time; a request that waits longer than this goes without audio
                self._client = httpx.Client(timeout=httpx.Timeout(self.timeout_s, connect=min(2.0, self.timeout_s)))
            return self._client

    def mark_away(self) -> None:
        """The service does not answer: captions only until it is asked again after `retry_after_s`."""
        self._down_until = time.monotonic() + self.retry_after_s

    def _failed(self) -> None:
        """One failed request can be chance; `away_after` in a row is a service that is away."""
        with self._lock:
            self._fails += 1
            if self._fails >= self.away_after:
                self.mark_away()

    @staticmethod
    def spoken(text: str, dialect: str) -> str:
        import dialect as voice_spelling  # demo-one/backend/dialect.py
        return voice_spelling.for_voice(voice_spelling.spell_numbers(text, dialect), dialect)

    def ask(self, text: str, dialect: str, seed: int | None = None, background: bool = False) -> bytes:
        """The WAV of one text; raises when the service does not answer with audio (`TtsBusy` for a 503, which
        does not count as a failure). A `seed` makes the take repeatable, and the service then keeps it in its
        disk cache (used for the fillers).

        The service generates one text at a time. An answer sentence that finds it busy asks again for up to
        `busy_wait_s`: there is no other voice, so a short wait is better than a sentence without sound.
        `background` is for the fillers: they wait until no answer sentence is being voiced, and give up at the
        first "busy" (they are asked for again later)."""
        if background:
            until = time.monotonic() + 20.0
            while self._answers > 0 and time.monotonic() < until:
                time.sleep(0.1)
            return self._ask_once(text, dialect, seed)
        with self._lock:
            self._answers += 1
        try:
            until = time.monotonic() + self.busy_wait_s
            while True:
                try:
                    return self._ask_once(text, dialect, seed)
                except TtsBusy as e:
                    # a read timeout already waited long enough; "still loading" will not be over in time
                    if not getattr(e, "again", False) or time.monotonic() + self.busy_pause_s > until:
                        raise
                    time.sleep(self.busy_pause_s)
        finally:
            with self._lock:
                self._answers -= 1

    def _ask_once(self, text: str, dialect: str, seed: int | None = None) -> bytes:
        """One request to the service."""
        import dialect as voice_spelling  # demo-one/backend/dialect.py
        english = dialect in ("en", "fr", "it", "hd")  # read as written ("hd": Standard German); the rest are dialects
        body: dict[str, Any] = ({"text": text, "lang": "de", "dialect": False, "stream": False} if dialect == "hd" else
                                {"text": text, "lang": dialect, "stream": False} if english else
                                {"text": self.spoken(text, dialect), "dialect": True, "stream": False})
        if seed is not None:
            body["seed"] = seed
        if not english and (numbers := voice_spelling.voice_numbers(dialect)):  # dates, Rappen, % in the dialect's words too
            body["numbers"] = numbers
        voice = voice_spelling.VOICE.get(dialect)
        try:
            r = self._http().post(self.url + "/speak", json={**body, "voice": voice} if voice else body)
            if r.status_code == 404 and voice:  # this css-tts does not have the voice: its default voice, as before
                log(f"tts: voice {voice!r} for dialect {dialect!r} is not installed on css-tts; using its default voice")
                r = self._http().post(self.url + "/speak", json=body)
        except httpx.ReadTimeout as exc:
            with self._lock:
                self._slow += 1
                if self._slow >= TTS_SLOW_AWAY_AFTER:
                    self._slow = 0
                    self.mark_away()
            raise TtsBusy("css-tts is still generating") from exc
        except Exception:
            self._failed()
            raise
        with self._lock:
            self._slow = 0  # it answered
        if english and r.status_code == 422:
            raise NoEnglish("update the css-tts service")  # not a failure: it still speaks German
        # a 200 that is not a WAV (an error page of a proxy in between, say) is no speech either
        sound = r.status_code == 200 and r.content[:4] == b"RIFF" and r.content[8:12] == b"WAVE"
        if r.status_code != 503 and not sound:
            self._failed()
            raise RuntimeError(f"css-tts HTTP {r.status_code}" + ("" if r.status_code != 200 else ", not a WAV"))
        with self._lock:
            self._fails = 0
            if sound:
                self._down_until = 0.0  # it speaks: a request that failed beside this one does not keep it away
        if r.status_code == 503:
            busy = TtsBusy("css-tts HTTP 503")
            try:  # "busy" comes with Retry-After 2, "the model is still loading" with 10
                busy.again = float(r.headers.get("retry-after", 2)) <= 3  # type: ignore[attr-defined]
            except (TypeError, ValueError):
                busy.again = True  # type: ignore[attr-defined]
            raise busy
        if english and r.headers.get("content-language") not in (dialect, "de" if dialect == "hd" else dialect):
            raise NoEnglish("update the css-tts service")
        return r.content

    @property
    def away(self) -> bool:
        return time.monotonic() < self._down_until

    async def speak(self, text: str, dialect: str) -> tuple[bytes, str]:
        """The engine's way in: (WAV, name of the voice). The request waits in the voice pool. Raises while the
        service is away, and when it is busy or fails: the sentence then goes out without audio."""
        if self.away:
            raise TtsAway(f"css-tts is not asked for up to {self.retry_after_s:.0f} s")
        return await _in(_VOICE_POOL, self.ask, text, dialect), self.name


class SpeakQueue:
    """One call's sentences go to css-tts one at a time, in the order they came. The service generates one answer
    and lets only `CSS_TTS_MAX_QUEUE` (4) wait, so a whole answer sent at once would get 503s from the sixth sentence
    on. Other calls are not in this queue (the voice pool lets them through side by side)."""

    def __init__(self) -> None:
        self._last: asyncio.Future | None = None

    def join(self) -> tuple[asyncio.Future | None, asyncio.Future]:
        """Call before the sentence's first await, so the place is its arrival: (the sentence before, this one)."""
        before, self._last = self._last, asyncio.get_running_loop().create_future()
        return before, self._last

    @staticmethod
    def leave(before: asyncio.Future | None, mine: asyncio.Future) -> None:
        """This sentence is done (or dropped). The next one goes once the one before has gone too: a dropped
        sentence never lets two requests of one call run at once."""
        def done(_: Any = None) -> None:
            if not mine.done():
                mine.set_result(None)
        if before is None or before.done():
            done()
        else:
            before.add_done_callback(done)

    @staticmethod
    async def wait(before: asyncio.Future | None) -> None:
        if before is not None:
            await asyncio.wait([before])  # unlike `await before`, a dropped sentence does not cancel the one before


def voice_installed() -> bool:
    """Can the harness engine speak? Only when the css-tts service is the chosen voice (`TTS`, its default)."""
    return TTS == "css-tts"


def guard_wanted() -> bool:
    """`BRIDGE_GUARD=1`: the team's medical-advice guard (`css_guard`, Apertus 70B) reads every sentence the model
    wrote before it is spoken, and the question. Off by default: one more 70B call per written sentence."""
    return os.environ.get("BRIDGE_GUARD", "").strip().lower() in ("1", "true", "on", "yes")


def default_tts() -> Any:
    """The voice of the harness engine: the css-tts service (`voice_installed` keeps the engine from starting
    with any other `TTS`)."""
    return CssTTS()


def _numbers_equal(a: str, b: str) -> bool:
    from dialect_voice.guard import numbers
    return numbers(a) == numbers(b)


class DialectVoice:
    """Standard German sentence in, dialect text + WAV out. Shared by all connections (models load once), so
    nothing in here may make one caller wait for another: see `render`.

    `translators`: callables (text_de, dialect) -> str | TranslationResult, tried in order; each may have
    `ready` (skipped while False) and `name`. `tts`: `CssTTS` (`speak`, `ask`), or a callable (text, dialect) ->
    WAV bytes; optional `warm`. `prepared`: callable dialect -> object with `lookup(text)` and `filler_texts()`.
    """
    KEEPALIVE_S = 20.0   # between two pings of the translator's gateway connection
    WARM_AGAIN_S = 20.0  # a dialect that was warmed this recently is not warmed again by the next caller
    STEP_SHARE = 2 / 3   # of the time left, for a translator that is not the last one
    ECHO_RETRY_MIN_S = 1.0  # time the sentence must still have for one more try after an echo

    def __init__(self, translators: list[Any] | None = None, tts: Any = None,
                 prepared: Callable[[str], Any] = prepared_voice):
        self.translators = translators if translators is not None else self._default_translators()
        self.tts = tts
        self._prepared_factory = prepared
        self._prepared: dict[str, Any] = {}
        self._own_fillers: dict[str, dict[str, list[tuple[str, str, bytes]]]] = {}  # per dialect, voiced by css-tts
        self._own_fillers_lock = threading.Lock()  # two callers at once: rendered once
        self._own_fillers_wait: asyncio.Lock | None = None  # ... and the others wait on the event loop, not in a thread
        self._warm_at: dict[str, float] = {}
        self._warm_lock = threading.Lock()
        self._keepalive_users = 0
        self._keepalive_task: asyncio.Task | None = None

    @staticmethod
    def _default_translators() -> list[Any]:
        mode = os.environ.get("BRIDGE_TRANSLATOR", "auto").strip().lower()
        out: list[Any] = []
        if mode in ("auto", "server") and (translator_url() or mode == "server"):
            out.append(ServerTranslator())  # "server" without TRANSLATOR_URL: listed, not configured, says so in ready
        if mode in ("auto", "local") and LocalTranslator.available():
            out.append(LocalTranslator())
        if mode in ("auto", "api"):
            # one per endpoint: a failure, or a translation the number guard rejects, goes on to the next endpoint
            endpoints = translator_settings()
            out += [GatewayTranslator(s, name="api" if i == 0 else f"api-{i + 1}") for i, s in enumerate(endpoints)]
            if endpoints:
                check_fewshot()
            else:
                out.append(GatewayTranslator())  # not ready: skipped, and says so in `ready`
        return out

    def prepared(self, dialect: str) -> Any:
        if dialect not in self._prepared:
            self._prepared[dialect] = self._prepared_factory(dialect)
        return self._prepared[dialect]

    def _tts(self) -> Any:
        if self.tts is None:
            self.tts = default_tts()
        return self.tts

    def voice_now(self) -> str:
        """Name of the voice that speaks the next sentence."""
        try:
            return getattr(self._tts(), "name", "")
        except Exception:
            return ""

    # -- start of a session ------------------------------------------------------------------
    def warm(self, dialect: str) -> None:
        """Blocking: load the voice, the prepared table and the local translator. Run in the warm pool. Many
        callers starting at once warm a dialect once, not once each."""
        with self._warm_lock:
            now = time.monotonic()
            if now - self._warm_at.get(dialect, -1e9) < self.WARM_AGAIN_S:
                return
            self._warm_at[dialect] = now
        try:
            tts = self._tts()
            if hasattr(tts, "warm"):
                tts.warm(dialect)
        except Exception as e:
            log("voice warm-up failed:", type(e).__name__)
        try:
            self.prepared(dialect)
        except Exception as e:
            log("prepared table failed:", type(e).__name__)
        for tr in self.translators:
            if hasattr(tr, "load"):
                tr.load(dialect)

    def own_filler_pack(self, dialect: str) -> dict[str, list[tuple[str, str, bytes]]] | None:
        """Blocking. The fillers voiced by css-tts, kept per dialect (or "en", "fr"); None when it is away or any
        clip failed: no fillers rather than half of them (the caller is asked again later)."""
        if dialect in self._own_fillers:
            return self._own_fillers[dialect]
        tts = self._tts()
        if not hasattr(tts, "ask"):
            return None
        with self._own_fillers_lock:
            if dialect in self._own_fillers:
                return self._own_fillers[dialect]
            if getattr(tts, "away", False):
                return None
            pack: dict[str, list[tuple[str, str, bytes]]] = {}
            try:
                texts = FILLERS_FOREIGN[dialect] if dialect in FILLERS_FOREIGN else self.prepared(dialect).filler_texts()
                for kind, items in texts.items():
                    pack[kind] = [(i, text, tts.ask(text, dialect, seed=0, background=True)) for i, text in items]
            except Exception as e:
                # the voice keeps its own count of failures (`CssTTS.ask`): busy is not away
                log("fillers in the css-tts voice failed:", type(e).__name__)
                return None
            if not any(pack.values()):
                return None  # nothing to say is not a pack worth keeping
            self._own_fillers[dialect] = pack
            return pack

    async def own_fillers(self, dialect: str) -> dict[str, list[tuple[str, str, bytes]]] | None:
        """`own_filler_pack` for the engine: one thread of the voice pool renders a pack, the other callers wait
        here for it instead of each blocking a thread."""
        if dialect in self._own_fillers:
            return self._own_fillers[dialect]
        if self._own_fillers_wait is None:
            self._own_fillers_wait = asyncio.Lock()
        async with self._own_fillers_wait:
            return await _in(_VOICE_POOL, self.own_filler_pack, dialect)

    # -- one sentence ------------------------------------------------------------------------
    def _translate_one(self, tr: Any, src: str, dialect: str, deadline: float | None = None) -> tuple[str, str] | None:
        """Blocking: one translator's try, number guard included. `deadline` (monotonic) is passed to the
        translator through `_BUDGET`, so its request gives up in time and frees the thread."""
        from dialect_voice.guard import guarded_translate
        name = getattr(tr, "name", "?")

        echoed = False

        def translate(text: str):
            if deadline is not None and time.monotonic() >= deadline:
                raise TimeoutError("no time left for this sentence")
            return tr(text, dialect, echoed=True) if echoed else tr(text, dialect)

        _BUDGET.deadline = deadline
        try:
            g = guarded_translate(translate, src)
            # Standard German echoed back: one more try with a prompt that differs (`GatewayTranslator.messages`),
            # in the same deadline and through the same number guard; measured live, else the sentence was lost
            # Only with ECHO_RETRY_MIN_S left: a request with a fraction of a second times out anyway, and a connect
            # timeout leaves the endpoint out for RETRY_AFTER_S for every caller
            room = deadline is None or deadline - time.monotonic() >= self.ECHO_RETRY_MIN_S
            if not g.fallback and g.ok and g.identical and getattr(tr, "echo_retry", False) and room:
                log("translator", name, "echoed Standard German, trying once more")
                echoed = True
                g = guarded_translate(translate, src)
        except Exception as e:
            log("translator", name, "error:", type(e).__name__)
            return None
        finally:
            _BUDGET.deadline = None
        if g.fallback or not g.ok:
            log("translator", name, "guard fallback:", g.reason)
            return None
        if g.identical:  # Standard German echoed back: never spoken (short shared phrases belong in prepared data)
            log("translator", name, "echoed Standard German")
            return None
        return g.text, getattr(tr, "name", "translator")

    def _translate(self, text_de: str, dialect: str) -> tuple[str, str] | None:
        """Blocking, no time limit (tools and tests; the engine uses `_translate_live`). (dialect text,
        translator name) or None if every translator failed."""
        from dialect_voice.guard import strip_markdown
        src = strip_markdown(text_de)
        for tr in self.translators:
            if getattr(tr, "ready", True) is False:
                continue
            got = self._translate_one(tr, src, dialect)
            if got is not None:
                return got
        return None

    async def _translate_live(self, text_de: str, dialect: str, budget_s: float | None = None) -> tuple[str, str] | None:
        """(dialect text, translator name), or None when no translator gave one within `budget_s`
        (`BRIDGE_TRANSLATE_BUDGET_S`): the wait for a free slot, every endpoint and the number guard's second try
        together. At most `BRIDGE_TRANSLATE_CONC` sentences are translated at once in the whole process."""
        from dialect_voice.guard import strip_markdown
        src = strip_markdown(text_de)
        budget = TRANSLATE_BUDGET_S if budget_s is None else budget_s
        deadline = time.monotonic() + budget
        slots = _translate_slots()
        try:
            await asyncio.wait_for(slots.acquire(), budget)
        except asyncio.TimeoutError:
            log("translation: no free slot in time")
            return None
        try:
            for i, tr in enumerate(self.translators):
                left = deadline - time.monotonic()
                if left <= 0.05:
                    log("translation: out of time")
                    return None
                if getattr(tr, "ready", True) is False:
                    continue
                # not the last one: it leaves time for the next, so one hanging endpoint does not cost the sentence
                more = any(getattr(x, "ready", True) is not False for x in self.translators[i + 1:])
                step = left * self.STEP_SHARE if more else left
                pool = (_LOCAL_POOL if getattr(tr, "local", False)
                        else _SERVER_POOL if isinstance(tr, ServerTranslator) else _TRANSLATE_POOL)
                try:
                    # the thread gives up at the same moment (`_translate_one`); the short grace lets it say why
                    got = await asyncio.wait_for(_in(pool, self._translate_one, tr, src, dialect, time.monotonic() + step),
                                                 step + 0.1)
                except asyncio.TimeoutError:
                    log("translator", getattr(tr, "name", "?"), "took too long")
                    if hasattr(tr, "timed_out"):
                        tr.timed_out(step)
                    continue
                if got is not None:
                    return got
            return None
        finally:
            slots.release()

    def _prepared_hit(self, text_de: str, dialect: str) -> tuple[str, str]:
        """In memory, no model: (dialect text, source) of a prepared sentence, or ("", "")."""
        try:
            hit = self.prepared(dialect).lookup(text_de)
        except Exception as e:
            log("prepared lookup error:", type(e).__name__)
            hit = None
        if hit is None or not getattr(hit, "text", "") or not _numbers_equal(hit.text, text_de):
            return "", ""
        return hit.text, f"prepared:{getattr(hit, 'source', '')}"

    async def voice(self, text: str, source: str, dialect: str) -> Rendered:
        """The audio of one dialect sentence, in the voice pool. No audio from css-tts (busy, failed, away): the
        sentence goes out as caption only, never in another voice."""
        if not text:
            return Rendered("", None, 0.0, source, numbers_ok=False)
        tts = self._tts()
        by = getattr(tts, "name", "")
        try:
            if hasattr(tts, "speak"):
                wav, by = await tts.speak(text, dialect)
            else:
                wav = await _in(_VOICE_POOL, tts, text, dialect)
        except Exception as e:
            log("no audio for this sentence, caption only:", type(e).__name__)
            if source == "fallback":
                # "I'll show you that on the screen" is only worth hearing: without sound the caption is the
                # answer itself (`text_de`), which an empty `text` leaves to the browser
                return Rendered("", None, 0.0, "tts_error", numbers_ok=False)
            return Rendered(text, None, 0.0, "tts_error")
        return Rendered(text, wav, wav_duration(wav), source, numbers_ok=source != "fallback", voice=by)

    def _english_sync(self, text: str, lang: str = "en") -> Rendered:
        """Blocking. No translator, css-tts reads it as written. The request has the service's timeout, and
        `CssTTS.ask` keeps the count of failures that marks the service away."""
        tts = self._tts()
        if not hasattr(tts, "ask") or getattr(tts, "away", False):
            return Rendered(text, None, 0.0, "no_voice")
        try:
            wav = tts.ask(text, lang)
        except Exception as e:
            log(f"css-tts voice ({lang}) failed:", type(e).__name__, e if isinstance(e, NoEnglish) else "")
            return Rendered(text, None, 0.0, "tts_error")
        return Rendered(text, wav, wav_duration(wav), "standard" if lang == "hd" else "english",
                        voice=getattr(tts, "name", ""))

    async def render(self, text_de: str, lang: str, dialect: str, allow_fallback: bool = True,
                     order: asyncio.Lock | None = None, queue: SpeakQueue | None = None) -> Rendered:
        """One sentence, for any number of callers at once.

        1. The prepared table, in memory and before any lock: a prepared sentence (the emergency, handover and
           legal texts are prepared) never waits for a translator, its own call's or another caller's.
        2. A miss is translated. `order` is the calling engine's own lock: the sentences of one call are
           translated one at a time in arrival order (asyncio.Lock is FIFO), so sentence 1 never waits behind
           sentence 3 at the gateway. Other calls are not in that queue. `_translate_live` bounds the time.
        3. The voice. `queue` is the calling engine's own `SpeakQueue`: its sentences reach css-tts one at a
           time, in arrival order. Sentence N is voiced while N+1 is translated.

        English and Italian are not translated and are spoken by css-tts alone (`_english_sync`), and so is "hd":
        Standard German for a caller the dialect classifier heard speaking it (no prepared table, no translator)."""
        before, mine = queue.join() if queue is not None else (None, None)
        try:
            if lang in ("en", "fr", "it", "hd"):  # no translator: straight to the voice pool
                await SpeakQueue.wait(before)
                return await _in(_VOICE_POOL, self._english_sync, text_de, lang)
            if lang != "de":
                return Rendered(text_de, None, 0.0, "no_voice")  # a language css-tts does not speak
            if dialect not in self._prepared:
                try:
                    await _in(_PREPARED_POOL, self.prepared, dialect)  # first use: the table is read from disk
                except Exception as e:
                    log("prepared table failed:", type(e).__name__)
            text, source = self._prepared_hit(text_de, dialect)
            if not text:
                if order is None:
                    got = await self._translate_live(text_de, dialect)
                else:
                    async with order:
                        got = await self._translate_live(text_de, dialect)
                if got is not None:
                    text, source = got
                elif not allow_fallback:
                    text, source = "", "fallback_skipped"
                else:
                    text, source = FALLBACK_SCREEN.get(dialect, FALLBACK_SCREEN[DEFAULT_DIALECT]), "fallback"
            await SpeakQueue.wait(before)
            return await self.voice(text, source, dialect)
        finally:
            if mine is not None:
                SpeakQueue.leave(before, mine)

    # -- the translator's gateway connection -------------------------------------------------
    def keepalive(self) -> None:
        for tr in self.translators:
            if hasattr(tr, "ping"):
                try:
                    tr.ping()
                except Exception:
                    pass

    def acquire_keepalive(self) -> None:
        """A call started: keep the translator's gateway connection open while any call is open (a cold TLS
        setup costs ~1 s). One task for the whole process, however many calls (needs a running loop)."""
        self._keepalive_users += 1
        task = self._keepalive_task
        if task is None or task.done() or task.get_loop() is not asyncio.get_running_loop():
            self._keepalive_task = asyncio.ensure_future(self._keepalive_loop())

    def release_keepalive(self) -> None:
        """A call ended. The pings stop when no call holds the keep-alive any more."""
        self._keepalive_users = max(0, self._keepalive_users - 1)
        if self._keepalive_users == 0 and self._keepalive_task is not None:
            self._keepalive_task.cancel()
            self._keepalive_task = None

    async def _keepalive_loop(self) -> None:
        while self._keepalive_users > 0:
            await asyncio.sleep(self.KEEPALIVE_S)
            if self._keepalive_users > 0:
                await _in(_TRANSLATE_POOL, self.keepalive)


_VOICE: DialectVoice | None = None

# The AI disclosure spoken at the first start (main.py `hello`), in the caller's dialect. The caption stays the
# Standard German text from main.py. Rendered once per dialect, voice and process (a few translator calls), then
# cached. The key names the voice that spoke it. A notice without audio (css-tts busy or away) is not kept.
INTRO_DE = "Hey, ich bin Cassie, der KI-Assistent der CSS. Wie kann ich dir helfen?"
_INTRO: dict[tuple[str, str, str], str | None] = {}  # (dialect, text, voice) -> base64 WAV, or None: no dialect text
_INTRO_LOCKS: dict[tuple[str, str], tuple[Any, asyncio.Lock]] = {}


def _intro_lock(key: tuple[str, str]) -> asyncio.Lock:
    """One lock per notice, so callers who start together render it once. A lock belongs to the event loop it
    was first waited on, so it is kept with its loop (a server has one; the tests start many)."""
    loop = asyncio.get_running_loop()
    held = _INTRO_LOCKS.get(key)
    if held is None or held[0] is not loop:
        held = _INTRO_LOCKS[key] = (loop, asyncio.Lock())
    return held[1]
_INTRO_SAID: dict[tuple[str, str, str], str] = {}  # the dialect words of that sound, for the captions


def join_wavs(wavs: list[bytes], pause_s: float = 0.25) -> bytes | None:
    """One WAV from several mono 16-bit WAVs of the same rate, with a short pause between them; None if they differ."""
    pcm, rate = b"", None
    for i, w in enumerate(wavs):
        with wave.open(io.BytesIO(w)) as r:
            if r.getnchannels() != 1 or r.getsampwidth() != 2 or (rate is not None and r.getframerate() != rate):
                return None
            rate = r.getframerate()
            pcm += (b"\x00\x00" * int(rate * pause_s) if i else b"") + r.readframes(r.getnframes())
    if rate is None:
        return None
    out = io.BytesIO()
    with wave.open(out, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes(pcm)
    return out.getvalue()


def get_voice() -> DialectVoice:
    global _VOICE
    if _VOICE is None:
        _VOICE = DialectVoice()
    return _VOICE


def readiness() -> dict[str, Any]:
    """What the pipeline's readiness check (`/api/ready`) needs to know about the dialect voice. Cheap: no model
    is loaded and no service is asked. Before the first call it reports what the settings promise."""
    voice = _VOICE
    tts = getattr(voice, "tts", None)
    try:
        translators = voice.translators if voice is not None else DialectVoice._default_translators()
    except Exception as e:
        log("readiness: translators unknown:", type(e).__name__)
        translators = []
    usable = [t for t in translators if getattr(t, "configured", True)]
    gateway = [t for t in usable if isinstance(t, GatewayTranslator)]
    return {
        "voice": getattr(tts, "name", "") or ("css-tts" if TTS == "css-tts" else ""),
        "voice_installed": voice_installed(),
        "voice_away": bool(getattr(tts, "away", False)),          # css-tts does not answer: captions only meanwhile
        "translator": [getattr(t, "name", "?") for t in usable],  # the ones that are set up, in the order they are asked
        "translator_ready": bool(usable),
        # the fine-tuned translator's server: None = not set up; False = not answering at the moment (retried)
        "translator_server": next((bool(t.ready) for t in usable if isinstance(t, ServerTranslator)), None),
        "fewshot_needed": bool(gateway),                          # only the gateway translator uses the pool
        "fewshot_loaded": check_fewshot() if gateway else fewshot_loaded(),
    }


# ====================================================================== the engine

_STEP = {"listening": "listen", "thinking": "search", "speaking": "answer"}
_STEP_TEXT = {
    "de": {"listen": "Ich höre zu …", "search": "Ich schaue nach …", "calc": "Ich rechne …", "answer": "Ich antworte …",
           "handover": "Ich verbinde …"},
    "fr": {"listen": "J'écoute …", "search": "Je cherche …", "calc": "Je calcule …", "answer": "Je réponds …",
           "handover": "Je vous mets en relation …"},
    "en": {"listen": "Listening …", "search": "Looking it up …", "calc": "Calculating …", "answer": "Answering …",
           "handover": "Connecting you …"},
}
_CALC_ROUTES = ("calculate", "example", "compare", "factors", "insure_franchise")
_HANDOVER_ROUTES = ("medical", "account", "no_source", "explain.no_source", "checks_failed", "error", "ui.person")


def filler_kind_for(route: str) -> str | None:
    """Filler kind for a harness route. None = no filler at all (emergency: the 144 sentence comes first)."""
    r = route or ""
    if r == "emergency":
        return None
    if r in _CALC_ROUTES or r.startswith("calc"):
        return "calc"
    if r in _HANDOVER_ROUTES or r.startswith("handover"):
        return "handover"
    return "think"


@dataclass
class _Out:
    """Bookkeeping for one harness `Say` of a turn."""
    seq: int
    text_de: str
    layer: str
    last: bool
    task: asyncio.Task | None = None
    rendered: Rendered | None = None
    sent: bool = False
    dropped: bool = False
    played: str = ""           # "", started, finished, interrupted (what we told the harness)
    cut: bool = False          # a Cancel covered it (sent or not): no playback estimate for it any more
    fixed: bool = True         # a fixed text of the harness; False: written or filled in for this answer
    timers: list[asyncio.TimerHandle] = field(default_factory=list)


@dataclass
class _Turn:
    turn: int
    text: str = ""
    heard: bool = False        # a transcript (even an empty one: no speech) arrived since the last resume
    lang: str = "de"
    heard_lang: str = ""       # the language of the caller's audio (speech-to-text / lang_id); `lang` follows the harness
    lang_prob: float = 0.8     # how sure the audio is of it (on_language); 0.8 when nobody said
    tseq: int = 0              # Transcript.seq
    final: bool = False
    t_final: float = 0.0
    route: str = ""
    filler_kind: str | None = "think"
    filler_sent: bool = False
    filler_task: asyncio.Task | None = None
    outs: list[_Out] = field(default_factory=list)
    wake: asyncio.Event = field(default_factory=asyncio.Event)
    sender: asyncio.Task | None = None
    harness_done: bool = False
    done_sent: bool = False
    cancelled: bool = False
    ui_sent: bool = False
    pictured: bool = False     # the harness sent a picture card for this turn (a calculation, a deadline)
    rule_cards: list = field(default_factory=list)  # the harness's own picture of a rule, held back (see _on_event)
    topic_ids: list = field(default_factory=list)   # the source cards the answer rests on so far (see topic_cards)
    said: str = ""             # the answer's sentences sent so far, harness text
    pictures: list = field(default_factory=list)    # the topic pictures sent for this turn
    fallback_used: bool = False
    guard_cut: bool = False    # css_guard found medical advice: the rest of the written answer is withdrawn
    any_say: bool = False      # a say with audio or text went out
    t_first_harness_say: float = 0.0


# Shown when a turn's speech-to-text gave nothing to answer (the caller is asked to say it again).
_STT_FAILED = {
    "de": "Ich habe Sie leider nicht verstanden. Bitte sagen Sie es noch einmal.",
    "fr": "Je ne vous ai pas compris. Pouvez-vous répéter, s'il vous plaît ?",
    "it": "Non ho capito. Può ripetere, per favore?",
    "en": "Sorry, I did not catch that. Please say it again.",
}
KEEP_TURNS = 8  # finished turns an engine remembers (the last answers may still be playing); older ones are dropped


def fixed_intro(sentences: list[str], dialect: str) -> list[str] | None:
    """The greeting ("Hey, I am Cassie, the AI assistant of CSS ...") as it is written out per dialect in
    `dialects/<code>.json` (`phrases`), one dialect sentence per Standard German sentence, or None when that
    file has no such text. The legal notice then depends on no model: it is spoken even while the gateway is
    away. A file's text may start with a sentence of its own ("Grüezi."), which is left out when `sentences` has none."""
    try:
        import dialect as dialect_files  # demo-one/backend/dialect.py
        phrases = dialect_files.spec(dialect)["phrases"]
    except Exception:
        return None
    split = lambda t: re.split(r"(?<=[.?!])\s+", t.strip())  # noqa: E731
    for de, gsw in phrases.items():
        de_s, gsw_s = split(de), split(gsw)
        if len(de_s) != len(gsw_s):
            continue
        for skip in (0, 1):  # with or without the greeting in front
            if de_s[skip:] == sentences and len(de_s) > skip:
                return gsw_s[skip:]
    return None


class HarnessEngine:
    """Implements the Engine interface of docs/fast-voice-plan.md on top of `css_harness`."""

    def caption(self, text: str) -> str:
        """The caller's words as the screen shows them, cleaned the way the harness cleans its own input
        (`css_harness.sanitize`: personal numbers, IBANs and birth dates removed, also a number that follows one),
        so the screen never shows what the harness itself does not keep."""
        own = getattr(self.session, "caption", None)  # with the call's state: also a number announced a turn earlier
        if own is not None:
            return own(text)
        from css_harness import sanitize
        had_id = bool(getattr(self.session, "_had_id", False))  # the turn before was an identification number
        return sanitize.clean(text, after_number=had_id).text

    def __init__(self, send: SEND, *, dialect: str = DEFAULT_DIALECT, lang: str = "de",
                 profile_token: str | None = None, session_factory: Callable[..., Any] | None = None,
                 deps: Any = None, voice: DialectVoice | None = None, filler_after_s: float = FILLER_AFTER_S,
                 harness_options: dict | None = None, guard: Any = None):
        self.send = send
        self.guard = guard  # css_guard.MedicalGuard, or None (see `guard_wanted`)
        self.dialect = dialect if dialect in DIALECTS else DEFAULT_DIALECT
        self.lang = lang
        self.profile_token = profile_token
        self._factory = session_factory
        self._deps = deps
        self.voice = voice
        self.filler_after_s = filler_after_s
        self.harness_options = dict(harness_options or {})  # css_harness options (css_harness/README.md)
        self.consent = False  # the caller's yes to keeping their learning profile (`config.consent`); off until given
        self.session: Any = None
        self.personal: Any = None  # personal.Personal (user customization), made with the first session
        self._pump_task: asyncio.Task | None = None
        self._tasks: set[asyncio.Task] = set()
        self._turns: dict[int, _Turn] = {}
        self._last_spoken_turn: int | None = None
        self._pending_cut: _Turn | None = None  # an answer cut short, counted once the caller's next turn has words
        self._playhead = 0.0      # estimated monotonic time when the browser's audio queue runs dry
        self._real_playback = False  # set when the browser reports playback itself (on_playback)
        self._closed = False
        self._order = asyncio.Lock()  # this call's sentences are translated in order; no other call waits on it
        self._speaking = SpeakQueue()  # ... and reach css-tts one at a time, in order
        self._keepalive_held = False
        self._intro_words: dict[tuple[str, str], str | None] = {}  # (dialect, text) -> words of the notice this caller got
        # whose fillers the browser has now: "de" the dialect's, "en"/"fr" that language's, "" none (Italian callers)
        self._fillers_for = "de"
        self._pack_of: str | None = None  # the dialect (or "en", "fr") whose fillers the browser holds now
        # the dialect classifier (main.py, DIALECT_ID): a Standard German speaker gets no translation (`set_standard`);
        # the call's first German answer waits for its first decision (`hold_for_dialect`)
        self.standard = False
        self._heard_german = False  # a turn of this conversation was heard as German (a later "Merci" stays German)
        self._dialect_gate: tuple[asyncio.Future, float] | None = None  # (decided, loop time to give up at)
        self._intro_task: asyncio.Task | None = None  # the greeting being voiced at the start of the call
        self._fillers_task: asyncio.Task | None = None  # the one task that voices and sends the dialect's fillers

    # ------------------------------------------------------------------ helpers
    def _spawn(self, coro: Any) -> asyncio.Task:
        t = asyncio.ensure_future(coro)
        self._tasks.add(t)
        t.add_done_callback(self._tasks.discard)
        return t

    async def _send(self, **msg: Any) -> None:
        try:
            await self.send(**msg)
        except Exception as e:  # the socket closed: nothing more to do for this message
            log("send failed:", msg.get("type"), type(e).__name__)

    async def _feed(self, ev: Any) -> None:
        if self.session is not None and not self._closed:
            await self.session.feed(ev)

    def _turn(self, turn: int) -> _Turn:
        t = self._turns.get(turn)
        if t is None:
            t = self._turns[turn] = _Turn(turn, lang=self.lang)
        return t

    def _new_session(self) -> None:
        factory = self._factory
        if factory is None:
            from css_harness import create_session
            factory = create_session
        if self._deps is None:
            self._deps = build_deps()
        self.session = factory(SessionConfig(lang=self.lang, dialect=self.dialect, options=dict(self.harness_options)),  # type: ignore[arg-type]
                               self._deps)
        # the harness calls css_guard itself, on text it has cleaned of ID numbers; the bridge's own guard is only for a
        # harness that was started with its guard off
        if self.guard is None and guard_wanted() and self.harness_options.get("guard") is False:
            try:
                from css_guard import MedicalGuard
                self.guard = MedicalGuard(self._deps.llm)
                log("medical-advice guard (css_guard) is on")
            except Exception as e:
                log("css_guard could not be loaded:", type(e).__name__)
        self._pump_task = self._spawn(self._pump(self.session))

    # ------------------------------------------------------------------ Engine interface
    async def start(self) -> None:
        """After `config`: open the harness session, send the dialect fillers, warm gateway, voice, translator."""
        if self.voice is None:
            self.voice = get_voice()
        if getattr(self.voice, "tts", None) is None and not voice_installed():
            # main.py then answers with the legacy engine and says so, instead of answers nobody hears
            raise RuntimeError("no dialect voice installed (pip install -r requirements-harness.txt)")
        if self.session is None:
            self._new_session()
            await self._feed(SessionStart(session_id=uuid.uuid4().hex[:12], lang=self.lang,  # type: ignore[arg-type]
                                          dialect=self.dialect, profile_token=self.profile_token, consent=self.consent))
            await self.personal_start()
        # ready (cached) by the time the browser sends `hello`; the fillers are voiced after it (`_send_own_fillers`)
        self._intro_task = self._spawn(self.intro_audio(INTRO_DE))
        await self.send_fillers()
        self._spawn(_in(_WARM_POOL, self.voice.warm, self.dialect))
        self._spawn(self._warm_gateway())
        if not self._keepalive_held and hasattr(self.voice, "acquire_keepalive"):
            self._keepalive_held = True
            self.voice.acquire_keepalive()  # one keep-alive for the whole process, released in `close`

    async def intro_audio(self, text_de: str = INTRO_DE) -> str | None:
        """The disclosure in the session's dialect as one base64 WAV, or None (the browser then shows the text
        only). Every sentence goes through the same path as an answer (prepared, translator + number check,
        css-tts); if any sentence fails, there is no audio at all: never Standard German audio, never half of it.
        The words of that sound are kept with it for `intro_said`."""
        audio, said = await self._intro(self.dialect, text_de)
        # the words of the sound just returned, whatever the dialect is by now (a chip may have changed it)
        self._intro_words[text_de] = said if audio else None
        return audio

    async def _intro(self, dialect: str, text_de: str) -> tuple[str | None, str | None]:
        """The notice as (sound, the words it says), both from the same cache entry."""
        if self.voice is None:
            self.voice = get_voice()
        key = (dialect, text_de, self.voice.voice_now())
        if key in _INTRO:
            return _INTRO[key], _INTRO_SAID.get(key)
        async with _intro_lock((dialect, text_de)):
            if key in _INTRO:
                return _INTRO[key], _INTRO_SAID.get(key)
            sentences = re.split(r"(?<=[.?!])\s+", text_de.strip())
            fixed = fixed_intro(sentences, dialect)
            wavs, said = [], []
            for i, sentence in enumerate(sentences):
                try:
                    if fixed is not None:  # the legal notice as written per dialect: no model in between
                        r = await self.voice.voice(fixed[i], "fixed:intro", dialect)
                    else:
                        r = await self.voice.render(sentence, "de", dialect, allow_fallback=False, order=self._order,
                                                    queue=self._speaking)
                except Exception as e:
                    log("intro render failed:", type(e).__name__)
                    r = None
                if r is None or r.wav is None or not r.numbers_ok or not r.text:
                    if fixed is None and r is not None and (not r.text or not r.numbers_ok):
                        _INTRO[key] = None  # no dialect text for it: asking again would not help
                    return None, None  # the voice failed: not kept, it may be back for the next caller
                wavs.append(r.wav)
                said.append(r.text.strip())
            try:
                joined = join_wavs(wavs)
            except Exception as e:  # a sound that cannot be read: no notice sound, the caption still comes
                log("intro join failed:", type(e).__name__)
                joined = None
            if joined is None:
                return None, None
            audio = base64.b64encode(joined).decode()
            _INTRO[key] = audio
            _INTRO_SAID[key] = " ".join(said)
            return audio, _INTRO_SAID[key]

    def intro_said(self, text_de: str = INTRO_DE) -> str | None:
        """The words of the sound `intro_audio` last returned to this caller for this text, in the session's
        dialect, for the captions; None before it has been made or where there is no sound."""
        return self._intro_words.get(text_de)

    async def set_dialect(self, dialect: str) -> None:
        """The caller picked another dialect chip: new voice and fillers from the next sentence on."""
        if dialect in DIALECTS and dialect != self.dialect:
            self.dialect = dialect
            await self.send_fillers()
            if self.voice is not None:
                self._spawn(_in(_WARM_POOL, self.voice.warm, dialect))

    async def set_standard(self, on: bool) -> None:
        """main.py: the dialect classifier heard a Standard German speaker (on) or a dialect (off). On: the German
        answers are spoken in Standard German as written, with Standard German fillers; nothing is translated."""
        self.mark_standard(on)

    def mark_standard(self, on: bool) -> None:
        """`set_standard` without waiting: the flag at once (a reset or a dropped turn must not leave it behind for
        a task someone may cancel), the fillers follow in a task of the engine's own."""
        if bool(on) == self.standard:
            return
        self.standard = bool(on)
        log("voice: Standard German, no translation" if on else f"voice: dialect {self.dialect}, translated")
        if self._fillers_for in ("de", "hd") and self.voice is not None:
            self._spawn(self._follow_language("de"))

    def forget_dialect(self) -> None:
        """main.py: a new conversation or caller: no Standard German decision, no answer waiting for one."""
        self._dialect_gate = None
        self._heard_german = False
        self.mark_standard(False)

    def hold_for_dialect(self, gate: asyncio.Future, wait_s: float) -> None:
        """main.py: this call's first German turn is being scored. Its answer is voiced once `gate` is done or
        `wait_s` after now (the commit), whichever comes first, so the first sentence already has the right voice
        (the 70B writes meanwhile, so this rarely costs time)."""
        self._dialect_gate = (gate, asyncio.get_running_loop().time() + wait_s)

    async def _dialect_decided(self) -> None:
        held = self._dialect_gate
        if held is None:
            return
        gate, until = held
        left = until - asyncio.get_running_loop().time()
        if not gate.done() and left > 0:
            await asyncio.wait({gate}, timeout=left)
        if self._dialect_gate is held:
            self._dialect_gate = None  # decided, or too slow: the next sentences do not wait again

    async def send_fillers(self) -> None:
        assert self.voice is not None
        if self._fillers_for != "de":
            return  # an Italian caller has none, an English or French one keeps their own: nothing to send
        # css-tts voices them the first time, which takes a moment: they follow on their own. Until then the
        # browser must not keep another dialect's pack (after a dialect change): an empty one takes it away.
        if self._pack_of not in (None, self.dialect) and self.dialect not in getattr(self.voice, "_own_fillers", {}):
            self._pack_of = None
            await self._send(type="fillers", dialect=self.dialect, clips={})
        if self._fillers_task is not None and not self._fillers_task.done():
            self._fillers_task.cancel()  # of the dialect before, or an earlier try for this one: one is enough
        self._fillers_task = self._spawn(self._send_own_fillers(self.dialect))

    async def _follow_language(self, lang: str) -> None:
        """A caller answered in English or French hears no Swiss German "Mhm, jo" before it, and the other way
        round. An Italian caller hears none: there are no Italian fillers yet."""
        if lang == "de" and self.standard:
            lang = "hd"  # a Standard German speaker: Standard German fillers, not the dialect's
        want = lang if lang == "de" or lang in FILLERS_FOREIGN else ""
        if want == self._fillers_for:
            return
        self._fillers_for = want
        if want in FILLERS_FOREIGN:  # not voiced yet: no fillers, `_send_foreign_fillers` brings them when they are
            ready = getattr(self.voice, "_own_fillers", {}).get(want)
            await self._send_pack(want, ready or {})
            if ready is None:  # the try at the start of the call found css-tts busy or away: once more now
                self._spawn(self._send_foreign_fillers())
        elif want == "de":
            await self.send_fillers()
        else:
            self._pack_of = None
            await self._send(type="fillers", dialect=self.dialect, clips={})

    async def _send_foreign_fillers(self) -> None:
        """Voiced once per process, after the dialect's, so that they are there when a caller speaks that language."""
        assert self.voice is not None
        for lang in FILLERS_FOREIGN:
            pack = await self.voice.own_fillers(lang)  # in the voice pool, one render for all callers
            if pack is not None and not self._closed:
                await self._send_pack(lang, pack)

    async def _send_pack(self, dialect: str, pack: dict[str, list[tuple[str, str, bytes]]]) -> None:
        if (dialect if dialect in FILLERS_FOREIGN else "de") != self._fillers_for:
            return  # not the language of the answers now (also a late pack); `_follow_language` sends it when it is
        clips = {kind: [dict(id=i, text=txt, mime="audio/wav", audio=base64.b64encode(wav).decode())
                        for i, txt, wav in items] for kind, items in pack.items()}
        self._pack_of = dialect if any(clips.values()) else None
        await self._send(type="fillers", dialect=dialect, clips=clips)

    async def _send_own_fillers(self, dialect: str) -> None:
        """The fillers voiced by css-tts. Until they are, none are sent (no other voice stands in); the service is
        asked again until it is back."""
        assert self.voice is not None
        if dialect != self.dialect or self._closed:
            return  # the caller picked another dialect before this task ran
        ready = getattr(self.voice, "_own_fillers", {}).get(dialect)
        if ready is not None:
            await self._send_pack(dialect, ready)
            await self._send_foreign_fillers()
            return
        # Not voiced yet: the greeting first, so the service (one sentence at a time) is free for it. It is the
        # call's own task (`start`), only waited for here: one request, and one count if it fails.
        if self._intro_task is not None and not self._intro_task.done():
            await asyncio.wait({self._intro_task})
        for _ in range(20):  # about ten minutes of asking, then the call goes on without fillers
            if dialect != self.dialect or self._closed:
                return
            pack = await self.voice.own_fillers(dialect)
            if dialect != self.dialect or self._closed:  # the caller picked another dialect, or hung up, meanwhile
                return
            if pack is not None:
                await self._send_pack(dialect, pack)
                await self._send_foreign_fillers()
                return
            await asyncio.sleep(float(getattr(self.voice.tts, "retry_after_s", 30.0)) + 1.0)

    async def set_profile(self, token: str | None) -> None:
        """The host logged a customer in or out (`config.profile_token`). What was said belongs to the customer
        before: the conversation starts anew with the new profile (or none), the dialect stays."""
        token = token or None
        if token == self.profile_token:
            return
        self.profile_token = token
        self.consent = False  # another customer, or nobody: the yes of the one before is not theirs
        if self.session is not None:
            await self.reset()

    async def set_consent(self, granted: bool) -> None:
        """The caller answered the question on the screen (`config.consent`): may Cassie keep how they like things
        explained? Without a yes nothing is read from the learning profile and nothing is written to it. A yes that
        is taken back removes what was kept (the harness does that, `delete_preferences`)."""
        granted = bool(granted)
        if granted and self.consent:
            return  # a no is always passed on: said again in a new call, it still removes what an earlier call kept
        self.consent = granted
        if self.session is not None:
            from css_contract import UiEvent
            await self._feed(UiEvent("consent", {"granted": granted}))
            await self.personal_start()  # with a yes: what earlier calls taught; without: only the profile

    # ------------------------------------------------------------------ user customization (personal.py)
    async def personal_start(self) -> None:
        """A new harness session (a call, a login, a reset): read what is known about the caller."""
        if getattr(self._deps, "profiles", None) is None:
            return  # nobody to know anything about
        if self.personal is None:
            from personal import Personal  # demo-one/backend/personal.py
            self.personal = Personal(self._deps.profiles, DIALECTS, home=self.dialect,
                                     adapt=os.environ.get("BRIDGE_ADAPT", "1") != "0", pool=_PREPARED_POOL)
        self.personal.consent = self.consent
        await self.personal.login(self.profile_token)
        if self.personal.detail != getattr(self.session, "detail", self.personal.detail):
            from css_contract import UiEvent  # the level the call starts with (remembered, or the profile's)
            await self._feed(UiEvent("detail_level", {"level": self.personal.detail}))
        log("personal:", self.personal.state())

    async def personal_dialect(self, page_dialect: str | None = None) -> str | None:
        """main.py, for every `config`: the dialect to speak from now on (the one the page names, else the
        logged-in customer's own, else the server's), or None to stay. main.py owns the switch (`use_engine`)."""
        if self.personal is None:
            return None
        dialect = self.personal.dialect(page_dialect)
        return dialect if dialect != self.dialect else None

    async def personal_heard(self, t: _Turn) -> None:
        """After a turn. "Einfacher bitte" changed the harness's level: it is kept for the customer. A second
        request to hear an answer again: simple answers from now on."""
        if self.personal is None:
            return
        detail = getattr(self.session, "detail", None)  # css_harness: simple / normal / fast
        if detail == self.personal.detail:
            changed = False  # nearly every turn: nothing to keep
        elif self.personal.remembers:  # the setting is written to the learning file: not on the event loop
            personal, token = self.personal, self.personal.token  # the customer of this turn, before any wait
            changed = personal.heard(detail, keep=False)
            if changed and token:
                learned = await _in(_PREPARED_POOL, personal.keep_level, token, detail)
                if self.personal is personal and personal.token == token:  # still the same customer
                    personal.learned = learned
        else:
            changed = self.personal.heard(detail)
        if changed:
            log("personal: the caller asked for it:", self.personal.state())
        if t.route == "repeat":
            await self._personal_adapt("repeats", t)

    async def personal_cut(self, t: _Turn, msg: dict) -> None:
        """The caller cut an answer short. The second time: brief answers from now on. It counts only when it is
        clearly the caller's wish: their voice (or a tap) cut it, not a typed question or their own question going
        on; it cut at least CUT_COUNTS_MS of the answer (a cut in its first second is the caller starting to talk
        a little early, or the loudspeaker's echo); and the caller's next turn has words (an empty one means it was
        not them: a noise, or Cassie's own voice). That last check waits for the next turn (`_final`)."""
        if self.personal is None or not t.any_say or not any(o.played == "interrupted" for o in t.outs):
            return
        reason = msg.get("reason") or "voice"  # a browser without `reason` cut by voice or tap
        try:
            spoken = float(msg.get("spoken_ms") or 0)
        except (TypeError, ValueError):
            spoken = 0.0
        if reason not in ("voice", "tap") or spoken < CUT_COUNTS_MS:
            log(f"personal: cut of turn {t.turn} not counted ({reason}, {spoken:.0f} ms of the answer)")
            return
        if any(x.turn > t.turn and x.final and x.text for x in self._turns.values()):
            await self._personal_adapt("interrupts", t)
        else:
            self._pending_cut = t  # counted once the caller's next turn has words

    async def _confirm_cut(self, t: _Turn) -> None:
        """The caller's turn `t` ended: with words, a cut before it counts (personal_cut); without, it does not."""
        cut = self._pending_cut
        if cut is None or t.turn <= cut.turn:
            return
        self._pending_cut = None
        if t.turn != cut.turn + 1:
            log(f"personal: cut of turn {cut.turn} not counted (turn {t.turn} is not the caller's next one)")
        elif t.text:
            await self._personal_adapt("interrupts", cut)
        else:
            log(f"personal: cut of turn {cut.turn} not counted (the next turn had no words)")

    async def _personal_adapt(self, sign: str, t: _Turn) -> None:
        level = self.personal.noticed(sign, t.turn)
        if level:
            from css_contract import UiEvent  # the host's way to set the level (CONTRACT.md); nobody pressed anything
            await self._feed(UiEvent("detail_level", {"level": level}))
            log(f"personal: {sign}:", self.personal.state())

    async def _warm_gateway(self) -> None:
        llm = getattr(self._deps, "llm", None)
        if llm is None:
            return
        try:
            warm = getattr(llm, "warm", None)  # worker A may add it
            if callable(warm):
                await asyncio.wait_for(warm(), 15)
            else:
                await asyncio.wait_for(llm.chat("deep", [{"role": "user", "content": "Hallo"}], max_tokens=1), 15)
            log("gateway warm")
        except Exception as e:
            log("gateway warm-up failed:", type(e).__name__)

    async def on_language(self, turn: int, lang: str, prob: float, settled: bool) -> None:
        """The language layer's word on this turn (main.py calls it before `on_transcript`): how sure the audio is
        of the turn's language. The harness gets that instead of a fixed 0.8, so a settled French conversation
        stays French on "Oui" (it trusts a short turn's label from 0.9 on) and an unsure label leaves the decision
        to the words."""
        t = self._turn(turn)
        if t.final:
            return
        t.lang_prob = max(0.0, min(1.0, float(prob)))

    async def on_dialect_id(self, turn: int, decision: dict) -> None:
        """main.py, with DIALECT_ID=1, after the dialect classifier heard a final German turn: its decision goes
        into the turn trace. It changes nothing here; main.py switches the dialect by `set_dialect`."""
        trace = getattr(self._deps, "trace", None)
        if trace is not None and not self._closed:
            trace.write({"session_id": getattr(self.session, "_session_id", None), "turn_id": turn,
                         "stage": "dialect_id", **decision})

    async def on_transcript(self, turn: int, text: str, lang: str, final: bool) -> None:
        t = self._turn(turn)
        if t.final:
            return
        t.text = (text or "").strip()
        t.heard = True
        t.lang = lang if lang in ("de", "fr", "en", "it") else "de"
        t.heard_lang = t.lang
        if t.lang == "de" and t.text.strip():
            self._heard_german = True
        if not t.text:
            if final:
                await self._finish_empty(t)
            return
        await self._follow_language(t.lang)
        if final:
            await self._final(t)
        # A snapshot (final=False) is only stored. It is not fed to the harness as `stable`: the browser sends one
        # at every pause, so the harness would start a speculative read (2 model calls on the shared gateway
        # budget) for every part of a question, and the last snapshot's transcript arrives after the commit anyway
        # (STT of the last piece takes longer than the 550 ms hold), so an early read would not save time.

    async def on_commit(self, turn: int) -> None:
        t = self._turns.get(turn)
        if t is None or (not t.final and not t.heard):
            # No transcript reached us for what the caller said (the snapshot's speech-to-text failed, or the
            # caller went on and the rest was never transcribed). Not a silent end: the caller is asked again.
            await self._stt_failed(self._turn(turn))
            return
        if t.final:
            return
        if not t.text:  # speech-to-text ran and found no speech (noise): nothing to answer, nothing to say
            await self._finish_empty(t)
            return
        await self._final(t)

    async def on_resume(self, turn: int) -> None:
        # The caller kept speaking after a snapshot. The harness keys its early read on the text and reuses it
        # at `final` only for the same text, so nothing has to be cancelled there. Nothing is spoken before
        # final, so there is nothing to stop in the browser either.
        t = self._turns.get(turn)
        if t is None or t.final:
            return
        if t.filler_task is not None:
            t.filler_task.cancel()
        t.text = ""  # the snapshot's text is only part of the question now; the next snapshot brings all of it
        t.heard = False

    async def on_text(self, turn: int, text: str) -> None:
        t = self._turn(turn)
        t.text = (text or "").strip()
        if not t.text:
            await self._finish_empty(t)
            return
        await self._final(t)

    async def on_interrupt(self, msg: dict) -> None:
        """The browser cut the answer of `msg["turn"]`; `heard` = the dialect words that were played."""
        turn = msg.get("turn")
        t = self._turns.get(turn) if isinstance(turn, int) else None
        if t is None:
            return
        heard = str(msg.get("heard") or "").split()
        left = len(heard)
        cut_done = False
        if not t.outs and not t.done_sent:
            # the caller cut in before the harness said anything (still reading or writing): a Playback for a
            # sentence that does not exist yet cancels the turn there (contract v0.1.4)
            await self._feed(Playback(t.turn, -1, "interrupted"))  # type: ignore[arg-type]
        for o in t.outs:
            self._clear_timers(o)
            if o.dropped:
                continue
            if not o.sent or o.rendered is None:
                if not cut_done:  # nothing of it was played: the harness cancels it and everything after
                    await self._playback(t, o, "interrupted", "")
                    cut_done = True
                continue
            if cut_done:
                continue
            n = len(o.rendered.text.split()) or 1
            if left >= n:
                left -= n
                if o.played != "finished":
                    await self._playback(t, o, "finished", o.text_de)
            else:
                de = o.text_de.split()
                k = round(len(de) * left / n)
                await self._playback(t, o, "interrupted", " ".join(de[:k]))
                left = 0
                cut_done = True
        # the browser stopped this turn's audio: nothing more of it is sent
        t.cancelled = True
        for o in t.outs:
            if not o.sent:
                o.dropped = True
                if o.task is not None:
                    o.task.cancel()
        t.wake.set()
        self._playhead = time.monotonic()
        await self.personal_cut(t, msg)

    def browser_reports_playback(self) -> None:
        """The browser said at session setup (`config.playback`) that it reports playback itself: no estimate from
        the send time, from the first sentence on. A sentence may wait in the browser while the caller goes on
        after a commit; an estimate would call it heard, and the empty `interrupt` that follows could not undo it."""
        self._real_playback = True

    async def on_playback(self, msg: dict) -> None:
        """Optional (worker B): real per-sentence playback events {turn, seq, kind, heard}. Once called, the
        engine stops estimating playback from WAV lengths."""
        self._real_playback = True
        t = self._turns.get(msg.get("turn"))  # type: ignore[arg-type]
        if t is None:
            return
        o = next((x for x in t.outs if x.seq == msg.get("seq")), None)
        # "interrupted" is left to on_interrupt, which maps the heard dialect words back to German; the browser
        # sends playback(interrupted) just before it, and the first report would fix an empty heard text
        if o is not None and msg.get("kind") in ("started", "finished"):
            for x in t.outs:
                self._clear_timers(x)
            await self._playback(t, o, msg["kind"], o.text_de if msg["kind"] == "finished" else "")

    async def reset(self) -> None:
        """Forget the conversation: a fresh harness session (the dialect stays)."""
        await self._stop_all()
        old, self.session = self.session, None
        if old is not None:
            try:
                await old.close()
            except Exception:
                pass
        self._turns.clear()
        self._last_spoken_turn = None
        self._pending_cut = None
        self._new_session()
        await self._feed(SessionStart(session_id=uuid.uuid4().hex[:12], lang=self.lang,  # type: ignore[arg-type]
                                      dialect=self.dialect, profile_token=self.profile_token, consent=self.consent))
        if self.voice is not None:
            await self._follow_language("de")  # the new conversation starts in German again
        await self.personal_start()

    async def close(self) -> None:
        if self._closed:
            return
        await self._stop_all()
        if self.session is not None:
            try:
                await self.session.feed(SessionEnd("hangup"))
                await self.session.close()
            except Exception:
                pass
        self._closed = True
        if self._keepalive_held:
            self._keepalive_held = False
            self.voice.release_keepalive()  # type: ignore[union-attr]
        tasks = [t for t in self._tasks if not t.done()]
        for t in tasks:
            t.cancel()
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)

    async def _stop_all(self) -> None:
        for t in self._turns.values():
            t.cancelled = True
            for o in t.outs:
                self._clear_timers(o)
                if o.task is not None and not o.task.done():
                    o.task.cancel()
            for task in (t.sender, t.filler_task):
                if task is not None and not task.done():
                    task.cancel()

    # ------------------------------------------------------------------ turn start
    async def _final(self, t: _Turn) -> None:
        t.final = True
        t.t_final = time.monotonic()
        await self._confirm_cut(t)
        try:
            from css_harness import guards
            flags = guards.scan(t.text)
            if "emergency" in flags:
                t.filler_kind = None
            elif "medical" in flags:
                t.filler_kind = "handover"
        except Exception:
            pass
        t.sender = self._spawn(self._sender(t))
        t.filler_task = self._spawn(self._filler_after(t))
        if self.guard is not None:
            self._spawn(self._guard_question(t))  # beside the answer: it adds no wait
        # A call that opens with "Bonjour" is French, also when nobody said how sure the label is (the harness needs 0.9 to
        # believe it for a short turn). Later on a short "Merci" does not change the language: Swiss Germans say it too.
        first = not any(o.final and o.text for o in self._turns.values() if o is not t)
        prob = max(t.lang_prob, 0.9) if first and t.lang != "de" else t.lang_prob
        await self._feed(Transcript(t.turn, t.tseq, "final", t.text, lang=t.lang, lang_prob=prob))  # type: ignore[arg-type]
        t.tseq += 1

    async def _guard_question(self, t: _Turn) -> None:
        """css_guard's reading of the question (about someone's health, or only about insurance?). It is logged for
        the team: the harness's own request check decides what is answered, and every written sentence is
        checked before it is spoken (`_render`). Never the caller's words."""
        try:
            # the gateway gets what the harness itself keeps: no insurance number, IBAN, mail or birth date
            # (`t.text` stays as it is: the harness needs to see that a number was there)
            from css_harness.sanitize import clean
            v = await self.guard.check_input(clean(t.text).text)
            log(f"turn {t.turn}: guard on the question: {v.detail} ({v.score:.2f}, {v.ms} ms)")
        except Exception as e:
            log("guard on the question failed:", type(e).__name__)

    async def _finish_empty(self, t: _Turn) -> None:
        t.final = True
        t.done_sent = True
        await self._confirm_cut(t)
        await self._send(type="done", turn=t.turn)
        self._prune_turns()

    async def _stt_failed(self, t: _Turn) -> None:
        """The turn ends without an answer because nothing was understood: `error` (code `stt_failed`, a short
        text in the session's language for the screen), then `done`."""
        t.final = True
        t.done_sent = True
        await self._confirm_cut(t)
        await self._send(type="error", turn=t.turn, code="stt_failed",
                         message=_STT_FAILED.get(self.lang, _STT_FAILED["de"]))
        await self._send(type="done", turn=t.turn)
        self._prune_turns()

    def _prune_turns(self) -> None:
        """A long call does not keep every turn: only the last `KEEP_TURNS` finished ones (an interrupt or a
        playback report can still name them), the last one that sent audio, and the open ones."""
        done = [k for k, t in self._turns.items() if t.done_sent]
        for k in done[:-KEEP_TURNS]:
            if k != self._last_spoken_turn:
                del self._turns[k]

    async def _filler_after(self, t: _Turn) -> None:
        await asyncio.sleep(self.filler_after_s)
        await self._maybe_filler(t)

    async def _maybe_filler(self, t: _Turn, kind: str | None = None) -> None:
        if t.filler_sent or t.any_say or t.cancelled or t.done_sent:
            return
        kind = kind or t.filler_kind
        if kind is None:
            return
        t.filler_sent = True
        await self._send(type="filler", turn=t.turn, kind=kind)

    # ------------------------------------------------------------------ harness output
    async def _pump(self, session: Any) -> None:
        try:
            async for ev in session.events():
                if session is not self.session:
                    return  # reset: an old session's late output is dropped
                try:
                    await self._on_event(ev)
                except asyncio.CancelledError:
                    raise
                except Exception as e:
                    log("event", getattr(ev, "type", "?"), "failed:", type(e).__name__, str(e)[:200])
        except asyncio.CancelledError:
            raise
        except Exception as e:
            log("harness stream ended:", type(e).__name__)

    async def _on_event(self, ev: Any) -> None:
        if isinstance(ev, Trace):
            if ev.stage == "read" and ev.turn_id in self._turns:
                t = self._turns[ev.turn_id]
                t.route = str(ev.data.get("route") or "")
                t.filler_kind = None if ev.data.get("emergency") else filler_kind_for(t.route)
                lang = ev.data.get("lang")
                if lang in ("de", "fr", "en", "it"):
                    t.lang = lang
                    # the harness decides; speech-to-text only guessed. Should it answer an Italian caller in
                    # German, they read it and hear neither dialect nor dialect fillers
                    await self._follow_language("it" if t.heard_lang == "it" and lang == "de" else lang)
                if t.filler_kind == "calc":
                    await self._status(t, "calc")
            return
        t = self._turns.get(getattr(ev, "turn_id", None))  # type: ignore[arg-type]
        if t is None:
            t = self._turn(ev.turn_id)  # a UI turn (tap) the harness opened itself
            t.final = True
            t.sender = self._spawn(self._sender(t))
        if t.cancelled and isinstance(ev, (Status, Card)):
            return  # the caller cut this turn off: no late steps or cards for it (a Handover still shows)
        if isinstance(ev, Status):
            hint = getattr(ev, "filler", "")  # contract v0.1.4: the harness's own filler hint, once the plan is known
            if hint:
                t.filler_kind = None if hint == "none" else hint
                if hint == "think":
                    # the 70B writes this answer (the longest wait): a dialect "Momänt, ich lueg" right away
                    await self._maybe_filler(t, "think")
            step = _STEP.get(ev.state)
            if step == "search" and t.filler_kind == "calc":
                step = "calc"
            if step:
                await self._status(t, step)
        elif isinstance(ev, Card):
            cards = map_card(ev.kind, ev.data, t.lang)
            if ev.kind == "key_facts" and not _is_emergency(ev.data):
                # The harness's picture of a rule (css_harness.visuals.card_visual): a list of facts made for a
                # card with room for it. The orb shows one thing at a time, so the pictures of the topic take its
                # place (see _topic_pictures); it is shown only where the topic has none.
                t.rule_cards.extend(cards)
                return
            if ev.kind == "sources":
                # what the answer rests on: its pictures follow with the sentences (see _topic_pictures)
                self._rests_on(t, [s.get("id") for s in (ev.data or {}).get("sources") or [] if isinstance(s, dict)])
                held, t.rule_cards = t.rule_cards, []
                if held and not t.pictured and not any(_topics_of(i) for i in t.topic_ids):
                    t.pictured = True
                    await self._ui(t, held)
            if any(c.get("type") not in ("sources", "handover", "contact") for c in cards):
                t.pictured = True
            await self._ui(t, cards)
            if ev.kind == "sources":
                await self._topic_pictures(t)  # for the sentences that were spoken before the sources were known
            if ev.kind in ("cost_split", "calc_steps", "compare") and t.filler_kind == "think":
                t.filler_kind = "calc"
        elif isinstance(ev, Say):
            if ev.layer == "fast" and ev.fixed and not t.outs and not ev.last:
                # the harness's Standard German "one moment": never spoken, a dialect filler instead
                await self._maybe_filler(t, t.filler_kind or "think")
                return
            if t.cancelled:
                return
            o = _Out(ev.seq, ev.text, ev.layer, ev.last, fixed=ev.fixed)
            if t.guard_cut and not ev.fixed:
                o.dropped = True  # the written answer was withdrawn: what the model still writes is not spoken
                t.outs.append(o)
                t.wake.set()
                return
            if not t.t_first_harness_say:
                t.t_first_harness_say = time.monotonic()
            self._rests_on(t, getattr(ev, "source_ids", ()))  # the cards this sentence cites
            # An Italian caller the harness answered in German: that answer is shown, not spoken (the dialect voice
            # is for callers who speak German, css-tts's Italian voice would read German). "it" still picks the
            # Italian fixed texts if the sentence is withdrawn.
            caption_only = t.heard_lang == "it" and ev.lang == "de"
            o.task = self._spawn(self._render(t, o, "it" if caption_only else ev.lang, spoken=not caption_only))
            t.outs.append(o)
            t.wake.set()
        elif isinstance(ev, Cancel):
            # reason "late_guard": a late safety label cut the answer; the handover Says that follow
            # (seq >= from_seq) are still sent and must be played
            await self._cancel(t, ev.from_seq, getattr(ev, "reason", ""))
        elif isinstance(ev, Handover):
            await self._ui(t, map_card("handover", {"reason": ev.reason}, t.lang))
            if not t.outs:  # nothing will be said otherwise: a dialect "I'll connect you"
                await self._maybe_filler(t, "handover")
        elif isinstance(ev, Clarify):
            pass  # the question back is in the Says already
        elif isinstance(ev, TurnDone):
            t.harness_done = True
            if ev.checks.get("completed") is False:
                t.cancelled = True
            t.wake.set()
            await self.personal_heard(t)

    async def _status(self, t: _Turn, step: str) -> None:
        texts = _STEP_TEXT.get(t.lang, _STEP_TEXT["de"])
        await self._send(type="status", turn=t.turn, step=step, text=texts.get(step, ""))

    @staticmethod
    def _rests_on(t: _Turn, ids: Any) -> None:
        """More source cards the answer rests on: those a sentence cites, then those of the `sources` card."""
        for i in ids or ():
            if i and i not in t.topic_ids:
                t.topic_ids.append(i)

    async def _topic_pictures(self, t: _Turn) -> None:
        """An answer that explains a rule has no calculation to show: the pictures of its topic, each one once Cassie
        has said its number or words. None when the harness sent pictures of its own, and none for an answer that
        was cut off or withdrawn."""
        if t.pictured or t.cancelled or t.guard_cut or not t.topic_ids:
            return
        wanted = topic_cards(t.topic_ids, t.lang, t.said, bool(_CHILD.search(t.text or "")))
        new = [c for c in wanted if c not in t.pictures][:max(0, 3 - len(t.pictures))]
        if new:
            t.pictures.extend(new)
            await self._ui(t, new)

    async def _ui(self, t: _Turn, cards: list[dict]) -> None:
        if not cards:
            return
        await self._send(type="ui", turn=t.turn, replace=not t.ui_sent, cards=cards)
        t.ui_sent = True

    async def _render(self, t: _Turn, o: _Out, lang: str, spoken: bool = True) -> None:
        assert self.voice is not None
        # css_guard reads a sentence the model wrote while it is translated and voiced: no extra wait
        verdict = (asyncio.ensure_future(self.guard.check_sentence(o.text_de))
                   if self.guard is not None and not o.fixed else None)
        try:
            if spoken and lang == "de":
                if t.heard_lang in ("fr", "en") and not self._heard_german:
                    lang = "hd"  # a caller who never spoke German asked for German: Standard German, not dialect
                else:
                    await self._dialect_decided()  # the call's first German answer: dialect or Standard German
                    if self.standard:
                        lang = "hd"  # spoken as written: no translation
            r = (await self.voice.render(o.text_de, lang, self.dialect, order=self._order, queue=self._speaking) if spoken
                 else Rendered(o.text_de, None, 0.0, "no_voice"))
        except asyncio.CancelledError:
            if verdict is not None:
                verdict.cancel()
            raise
        except Exception as e:
            log("render failed:", type(e).__name__)
            r = Rendered("", None, 0.0, "error", numbers_ok=False)  # caption only, never German audio
        if verdict is not None:
            try:
                v = await verdict
            except Exception as e:  # the guard itself reports failures as verdicts; this is a broken guard
                log("guard on a sentence failed:", type(e).__name__)
                v = None
            if v is not None and v.violation:
                log(f"turn {t.turn}: guard withdrew sentence {o.seq}: {v.detail} ({v.source}, {v.ms} ms)")
                r = await self._withdraw(t, o, lang)
        o.rendered = r
        t.wake.set()

    async def _withdraw(self, t: _Turn, o: _Out, lang: str) -> Rendered | None:
        """css_guard found medical advice in a written sentence. Detection is its part, this is what the prototype
        does about it: the sentence and whatever the model wrote after it are not spoken; in its place, once,
        the harness's own fixed "I cannot judge that medically" and the pointer to a person."""
        first = not t.guard_cut
        t.guard_cut = True
        for later in t.outs:
            if later.seq > o.seq and not later.fixed and not later.sent:
                later.dropped = True
                if later.task is not None:
                    later.task.cancel()
        if not first:  # an earlier sentence of this answer already said it
            o.dropped = True
            return None
        from css_harness import texts
        text_lang = "de" if lang == "hd" else lang  # "hd" is the Standard German voice, its texts are German
        call_144 = texts.fixed("emergency", text_lang)  # always follows, unless this answer already said it
        heard = any(x is not o and call_144 in (x.text_de or "") for x in t.outs)
        o.text_de, o.fixed = texts.fixed("medical", text_lang) + ("" if heard else " " + call_144), True
        await self._ui(t, map_card("handover", {"reason": "medical"}, t.lang))
        try:
            return await self.voice.render(o.text_de, lang, self.dialect, order=self._order, queue=self._speaking)
        except asyncio.CancelledError:
            raise
        except Exception as e:
            log("render failed:", type(e).__name__)
            return Rendered("", None, 0.0, "error", numbers_ok=False)

    async def _cancel(self, t: _Turn, from_seq: int, reason: str = "") -> None:
        # late_guard: every sentence emitted before the cancel belongs to the withdrawn answer. The harness's
        # from_seq can be too high when it estimated playback (a slow render may not even be sent yet).
        for o in t.outs:
            if reason == "late_guard" or o.seq >= from_seq:
                o.cut = True
                self._clear_timers(o)
                if not o.sent:
                    o.dropped = True
                    if o.task is not None:
                        o.task.cancel()
        if any(o.sent for o in t.outs) or t.filler_sent:
            self._playhead = time.monotonic()
        t.wake.set()
        await self._send(type="cancel", turn=t.turn, from_seq=from_seq, reason=reason)

    # ------------------------------------------------------------------ ordered sending
    async def _sender(self, t: _Turn) -> None:
        """Sends the turn's sentences in `seq` order as soon as each is rendered, then `done`."""
        i = 0
        while True:
            while i < len(t.outs) and (t.outs[i].dropped or t.cancelled):
                if not t.outs[i].sent:
                    t.outs[i].dropped = True
                i += 1
            if i < len(t.outs):
                o = t.outs[i]
                if o.rendered is None:
                    if o.task is not None and o.task.done() and (o.task.cancelled() or o.task.exception()):
                        o.dropped = True  # rendering failed outright: skip, never German audio
                        continue
                    t.wake.clear()
                    await t.wake.wait()
                    continue
                await self._send_say(t, o)
                i += 1
                continue
            if t.harness_done:
                break
            t.wake.clear()
            await t.wake.wait()
        if t.filler_task is not None:
            t.filler_task.cancel()
        for o in t.outs:  # audio that was rendered but never sent (dropped, cut off) is not kept either
            if o.rendered is not None:
                o.rendered.wav = None
        if not t.done_sent:
            t.done_sent = True
            await self._send(type="done", turn=t.turn)
        self._prune_turns()

    async def _send_say(self, t: _Turn, o: _Out) -> None:
        r = o.rendered
        assert r is not None
        o.sent = True
        if r.source == "fallback":
            if t.fallback_used:  # the "see the screen" sentence once per turn; after that the caption alone
                r = Rendered("", None, 0.0, "fallback_repeat", numbers_ok=False)
                o.rendered = r
            t.fallback_used = True
        if not t.any_say and t.t_final:  # timings for the team's latency log; never the caller's words
            now = time.monotonic()
            log(f"turn {t.turn}: harness first Say {t.t_first_harness_say - t.t_final:.2f} s, first say sent "
                f"{now - t.t_final:.2f} s after final ({r.source}, route {t.route or '?'})")
        t.any_say = True
        if t.filler_task is not None:
            t.filler_task.cancel()
        if o.text_de and not o.dropped:
            t.said += " " + o.text_de
            await self._topic_pictures(t)  # the picture with the sentence that says its number
        audio = base64.b64encode(r.wav).decode() if r.wav else None
        # The bytes go to the browser and are not kept here: a long call would hold every answer's audio. Text
        # and duration stay (an interrupt maps the heard words back, the playback estimate needs the length).
        r.wav = None
        if audio:
            self._last_spoken_turn = t.turn
        await self._send(type="say", turn=t.turn, layer=o.layer, seq=o.seq, text=r.text, text_de=o.text_de,
                         mime="audio/wav", audio=audio, last=o.last)
        if o.cut or t.cancelled:
            return  # a Cancel or an interrupt came in while the say was being sent
        if not audio and not r.text and not o.text_de:
            # nothing to play or show: the browser skips it and reports no playback, so the harness hears it here
            await self._playback(t, o, "finished", o.text_de)
            return
        self._schedule_playback(t, o, r.duration)

    # ------------------------------------------------------------------ playback estimate -> harness
    def _schedule_playback(self, t: _Turn, o: _Out, duration: float) -> None:
        """Tell the harness when the sentence probably plays, so its ledger of heard sentences stays right."""
        if self._real_playback:
            return
        now = time.monotonic()
        start = max(now, self._playhead)
        self._playhead = start + duration + 0.15
        loop = asyncio.get_running_loop()

        def fire(kind: str) -> None:
            if not self._closed and not o.dropped and not o.cut and o.played not in ("finished", "interrupted"):
                self._spawn(self._playback(t, o, kind, o.text_de if kind == "finished" else ""))

        o.timers.append(loop.call_later(max(0.0, start - now), fire, "started"))
        o.timers.append(loop.call_later(max(0.0, start - now) + duration + 0.3, fire, "finished"))

    @staticmethod
    def _clear_timers(o: _Out) -> None:
        for h in o.timers:
            h.cancel()
        o.timers.clear()

    async def _playback(self, t: _Turn, o: _Out, kind: str, heard_de: str) -> None:
        if o.played in ("finished", "interrupted"):
            return
        o.played = kind
        await self._feed(Playback(t.turn, o.seq, kind, heard_text=heard_de))  # type: ignore[arg-type]


def create_engine(send: SEND, config: dict | None = None, **kw: Any) -> HarnessEngine:
    """Factory for main.py: `config` is the browser's `config` message (`dialect`, optional `profile_token`,
    optional `consent`: the caller's yes to keeping their learning profile)."""
    cfg = config or {}
    d = str(cfg.get("dialect") or os.environ.get("BRIDGE_DIALECT", DEFAULT_DIALECT)).lower()
    engine = HarnessEngine(send, dialect=d if d in DIALECTS else DEFAULT_DIALECT,
                           profile_token=cfg.get("profile_token"), **kw)
    engine.consent = cfg.get("consent") is True
    return engine
