"""demo-one: voice-to-voice demo backend (Python ML service).

Two layers per user turn:
  1. fast layer  - answers instantly and kindly (small model), no facts.
  2. deep layer  - reads the knowledge base, does the arithmetic in code,
                   generates UI cards and the spoken answer (large model).

Two modes (dev toggle in the UI):
  claude   - Claude Haiku (fast) + Claude Sonnet (deep)      [development only, closed]
  apertus  - Apertus v1.5 8B (fast) + Apertus v1.5 70B (deep) [the hackathon model]
Speech-to-text and text-to-speech are ElevenLabs in both modes (closed cloud API,
development stand-in; to be replaced by open-weights STT/TTS before submission).
"""
from __future__ import annotations

import asyncio
import base64
import json
import os
import re
import time
from pathlib import Path
from typing import AsyncIterator

import anthropic
import httpx
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles

HERE = Path(__file__).resolve().parent


def _load_env() -> None:
    for p in (HERE / ".env", HERE.parent / ".env"):
        if p.exists():
            for line in p.read_text(encoding="utf-8").splitlines():
                if "=" in line and not line.lstrip().startswith("#"):
                    k, v = line.split("=", 1)
                    os.environ.setdefault(k.strip(), v.strip())


_load_env()

ELEVEN_KEY = os.environ.get("ELEVENLABS_API_KEY", "")
ELEVEN_VOICE = os.environ.get("ELEVENLABS_VOICE_ID", "rf6om1hG105SScFBBLVW")
TTS_MODEL = os.environ.get("ELEVENLABS_TTS_MODEL", "eleven_flash_v2_5")
STT_MODEL = os.environ.get("ELEVENLABS_STT_MODEL", "scribe_v1")
LLM_BASE_URL = os.environ.get("LLM_BASE_URL", "http://127.0.0.1:18173/v1").rstrip("/")
LLM_API_KEY = os.environ.get("LLM_API_KEY", "local")
MODELS = {
    "claude": {
        "fast": os.environ.get("CLAUDE_FAST_MODEL", "claude-haiku-5-5"),
        "deep": os.environ.get("CLAUDE_DEEP_MODEL", "claude-sonnet-5-5"),
    },
    "apertus": {
        "fast": os.environ.get("LLM_FAST_NAME", "apertus-v1-5-8b"),
        "deep": os.environ.get("LLM_NAME", "apertus-v1-5-70b"),
    },
}

http = httpx.AsyncClient(timeout=httpx.Timeout(60.0, connect=10.0))
claude = anthropic.AsyncAnthropic() if os.environ.get("ANTHROPIC_API_KEY") else None

KB = json.loads((HERE / "knowledge" / "passages.json").read_text(encoding="utf-8"))
PASSAGES = KB["passages"] if isinstance(KB, dict) and "passages" in KB else KB
if isinstance(PASSAGES, dict):
    PASSAGES = next(v for v in PASSAGES.values() if isinstance(v, list))
BY_ID = {p["id"]: p for p in PASSAGES}
KB_TEXT = "\n".join(
    f"[{p['id']}] ({p.get('publisher', '')}, {p.get('lang', '')}) {p['title']}: {p['text']}" for p in PASSAGES
)

SAMPLE_BILL = (
    "SYNTHETIC SAMPLE BILL (demo customer Lea, not real data): total CHF 1200 "
    "(consultation 180, laboratory 420, X-ray 600). Chosen franchise CHF 2500, nothing used before this bill. "
    "So Lea pays the full CHF 1200 herself, CHF 1300 of the franchise remain, co-payment so far CHF 0 of the CHF 700 yearly maximum."
)

PERSONA = """You are the voice assistant of the Swiss health insurer CSS (you are an AI and say so if asked).
You help customers like Lea (18, first medical bill) understand Franchise (deductible), Selbstbehalt (co-payment, 10%),
the yearly maximum, and where to find official information. You are warm, kind and patient and use plain everyday words.
Always answer in the language the customer speaks (Swiss German dialect input -> answer in Standard German; French -> French; English -> English).
Hard rules:
- Use only facts from SOURCES. If it is not in there, say so honestly and offer to hand over to a CSS advisor.
- Never do arithmetic yourself. Use only the numbers given under CALCULATION.
- Never recommend a specific franchise. Explain the factors neutrally and name a next step (priminfo.admin.ch, personal advice).
- No medical advice. No binding statement about an individual bill.
- You have no access to personal bills. Never accept insured numbers or personal data; point to myCSS or CSS customer service instead.
- If the request is unclear or a number is missing, ask exactly ONE short clarifying question (or offer a general example).
"""

FAST_SYSTEM = """You are the instant, kind-hearted first voice of a health-insurance voice assistant (CSS, Switzerland).
The customer just said something. Reply IMMEDIATELY with ONE short, warm sentence (max 14 words) in the customer's language
(Swiss German dialect -> Standard German). Show you understood what it is about and that you are looking into it right now.
NEVER state facts, numbers, rules or answers, a colleague does the research and continues right after you.
NEVER promise a result: do not say you will look up their bill or data, check their account, or find or recommend the right franchise.
NEVER ask for, invite or repeat personal data, insured numbers or amounts. Just be warm and say you are taking a look at the question.
Only if the customer is merely greeting, thanking or making small talk: answer that naturally and fully in one or two short sentences
and, on a greeting, briefly say you are an AI assistant for questions about Franchise and Selbstbehalt.
Keep it generic: do NOT restate what the customer asked for. Good examples: 'Gute Frage, einen kleinen Moment, ich schaue mir das gleich an.' / 'Das verstehe ich gut, ich bin sofort bei Ihnen.' / 'Kein Problem, das klären wir zusammen, einen Augenblick.' / 'Bien sûr, un petit instant, je regarde ça.' / 'Of course, give me a second, I am on it.'
Vary your wording, do not repeat earlier acknowledgements. Output only the spoken words, no quotes, no emojis."""

PLAN_SYSTEM = """You route a customer utterance for a Swiss health-insurance voice assistant. Use the whole conversation.
Return ONLY a JSON object, nothing else:
{"action": "smalltalk|answer|calculate|clarify|recommendation|handover",
 "lang": "de|fr|it|en",
 "bill": number|null, "franchise": number|null, "franchise_used": number|null, "copay_used": number|null, "child": true|false}
- smalltalk: only greeting, thanks, goodbye, chit-chat. Nothing to research.
- calculate: the customer wants to know who pays how much AND a bill amount and a franchise are known (from this or earlier turns,
  e.g. a follow-up "and if the bill were 2000?" keeps the earlier franchise). "franchise already reached/used up" means franchise_used = franchise.
  If the customer refers to the sample bill / Musterrechnung / Lea's bill use bill 1200, franchise 2500, franchise_used 0.
  In an explicit example assume franchise_used 0 and copay_used 0 unless stated.
- clarify: the customer asks about an own concrete bill but bill amount, franchise or the amount already used this year is missing.
- recommendation: the customer asks which franchise to choose.
- handover: wants a lookup of personal data/bills, offers an insured number, medical advice, a complaint, or anything outside Franchise/Selbstbehalt/costs.
- answer: any other question about Franchise, Selbstbehalt, yearly maximum, calendar year, premiums, where to find information.
Numbers are CHF without separators."""

UI_SYSTEM = """You design the screen of a mobile voice assistant: while the assistant speaks, the upper part of the phone shows cards
that make the answer easy to grasp. Return ONLY a JSON object: {"cards": [...], "sources": ["kb-id", ...]}
Card types (use 1 to 3 cards, short texts, the customer's language, plain words):
{"type":"key_facts","title":"...","facts":[{"label":"...","value":"..."}]}   2-4 big tiles, value is short (e.g. "CHF 300", "10 %")
{"type":"steps","title":"...","steps":[{"title":"...","text":"..."}]}        2-4 steps, for order of payment or a calculation path
{"type":"comparison","title":"...","columns":["...","..."],"rows":[["...","..."]]}
{"type":"info","title":"...","body":"..."}                                  for a clarifying question, a limit, or a handover (how to reach a person)
"sources": ids of the SOURCES passages the answer relies on (max 3).
Use only facts from SOURCES and numbers from CALCULATION (never compute yourself). Do not create a cost split chart, that is added automatically.
For ACTION clarify: one info card with the question and what is needed. For handover: one info card with how to reach CSS.
For recommendation: a comparison or key_facts card with neutral factors, never a recommendation."""

L10N = {
    "de": dict(split="Wer zahlt was?", fr="Franchise", co="Selbstbehalt 10 %", ins="CSS übernimmt", you="Du zahlst",
               note="Vereinfachtes Beispiel der Grundversicherung, Erwachsene. Rechnung in Code berechnet.",
               prog="Dein Stand im Jahr", cap="Selbstbehalt (Jahresmaximum)", src="Quellen",
               s_listen="Ich höre zu …", s_plan="Ich verstehe deine Frage …", s_search="Ich lese die offiziellen Unterlagen …",
               s_calc="Ich rechne genau nach …", s_answer="Ich formuliere die Antwort …"),
    "fr": dict(split="Qui paie quoi ?", fr="Franchise", co="Quote-part 10 %", ins="CSS prend en charge", you="Vous payez",
               note="Exemple simplifié de l'assurance de base, adultes. Calculé par le code.",
               prog="Votre situation cette année", cap="Quote-part (maximum annuel)", src="Sources",
               s_listen="Je vous écoute …", s_plan="Je comprends votre question …", s_search="Je consulte les documents officiels …",
               s_calc="Je fais le calcul …", s_answer="Je formule la réponse …"),
    "en": dict(split="Who pays what?", fr="Deductible (Franchise)", co="Co-payment 10%", ins="CSS covers", you="You pay",
               note="Simplified basic-insurance example for adults. Calculated in code.",
               prog="Your year so far", cap="Co-payment (yearly maximum)", src="Sources",
               s_listen="Listening …", s_plan="Understanding your question …", s_search="Reading the official documents …",
               s_calc="Doing the maths …", s_answer="Putting the answer together …"),
}
L10N["it"] = L10N["en"]
ISO3 = {"deu": "de", "ger": "de", "gsw": "de", "als": "de", "fra": "fr", "fre": "fr", "ita": "it", "eng": "en"}


def tr(lang: str) -> dict:
    return L10N.get(lang, L10N["de"])


# ---------------------------------------------------------------- deterministic insurance maths
def calculate(bill: float, franchise: float, franchise_used: float = 0, copay_used: float = 0, child: bool = False) -> dict:
    cap = 350.0 if child else 700.0
    franchise_left = max(franchise - franchise_used, 0.0)
    f_part = min(bill, franchise_left)
    rest = bill - f_part
    c_part = min(round(rest * 0.10, 2), max(cap - copay_used, 0.0))
    insurer = round(rest - c_part, 2)
    return dict(bill=bill, franchise=franchise, franchise_used_before=franchise_used, copay_used_before=copay_used,
                franchise_part=round(f_part, 2), copay_part=c_part, customer_total=round(f_part + c_part, 2),
                insurer_part=insurer, franchise_used_after=round(franchise_used + f_part, 2),
                franchise_left_after=round(franchise_left - f_part, 2),
                copay_used_after=round(copay_used + c_part, 2), copay_cap=cap)


def calc_cards(c: dict, lang: str) -> list[dict]:
    t = tr(lang)
    parts = [dict(label=t["fr"], amount=c["franchise_part"], kind="franchise"),
             dict(label=t["co"], amount=c["copay_part"], kind="copay"),
             dict(label=t["ins"], amount=c["insurer_part"], kind="insurer")]
    return [
        dict(type="cost_split", title=t["split"], total=c["bill"], currency="CHF", parts=parts,
             note=f"{t['you']}: CHF {c['customer_total']:.2f}. {t['note']}"),
        dict(type="progress", title=t["prog"], items=[
            dict(label=t["fr"], value=c["franchise_used_after"], max=c["franchise"], unit="CHF"),
            dict(label=t["cap"], value=c["copay_used_after"], max=c["copay_cap"], unit="CHF")]),
    ]


# ---------------------------------------------------------------- model access
THINK_OFF: dict[str, dict] = {"claude-sonnet-5-5": {"type": "between_tools"}}


def _clean(s: str) -> str:
    return re.sub(r"<\|[^|>]*\|>", "", s)


async def llm_stream(mode: str, tier: str, system: str, messages: list[dict], max_tokens: int = 400) -> AsyncIterator[str]:
    model = MODELS[mode][tier]
    if mode == "claude":
        # Voice needs low latency: switch thinking off. Models differ in which "off" value they accept.
        for attempt in range(2):
            try:
                async with claude.messages.stream(model=model, max_tokens=max_tokens, system=system, messages=messages,
                                                  thinking=THINK_OFF.get(model, {"type": "disabled"})) as s:
                    async for t in s.text_stream:
                        yield t
                return
            except anthropic.BadRequestError as e:
                if attempt == 0 and "between_tools" in str(e) and model not in THINK_OFF:
                    THINK_OFF[model] = {"type": "between_tools"}
                    continue
                raise
    body = dict(model=model, stream=True, max_tokens=max_tokens, temperature=0.3,
                messages=[{"role": "system", "content": system}, *messages])
    async with http.stream("POST", f"{LLM_BASE_URL}/chat/completions", json=body,
                           headers={"Authorization": f"Bearer {LLM_API_KEY}"}) as r:
        if r.status_code >= 400:
            raise RuntimeError(f"Apertus {r.status_code}: {(await r.aread()).decode(errors='replace')[:300]}")
        async for line in r.aiter_lines():
            if not line.startswith("data:"):
                continue
            data = line[5:].strip()
            if data == "[DONE]":
                break
            try:
                delta = json.loads(data)["choices"][0]["delta"].get("content") or ""
            except (KeyError, IndexError, ValueError):
                continue
            if delta:
                yield _clean(delta)


async def llm_text(mode: str, tier: str, system: str, messages: list[dict], max_tokens: int = 400) -> str:
    return "".join([t async for t in llm_stream(mode, tier, system, messages, max_tokens)]).strip()


def parse_json(s: str) -> dict:
    m = re.search(r"\{.*\}", s, re.S)
    if not m:
        return {}
    raw = m.group(0)
    for cand in (raw, raw[: raw.rfind("}") + 1]):
        try:
            v = json.loads(cand)
            return v if isinstance(v, dict) else {}
        except ValueError:
            continue
    return {}


async def stt(audio: bytes, mime: str) -> tuple[str, str]:
    ext = "wav" if "wav" in mime else "webm"
    r = await http.post("https://api.elevenlabs.io/v1/speech-to-text", headers={"xi-api-key": ELEVEN_KEY},
                        data={"model_id": STT_MODEL, "tag_audio_events": "false"},
                        files={"file": (f"utterance.{ext}", audio, mime)})
    r.raise_for_status()
    d = r.json()
    code = (d.get("language_code") or "").lower()
    print("stt language:", code, d.get("language_probability"))
    return (d.get("text") or "").strip(), ISO3.get(code, code if len(code) == 2 else "")


async def tts(text: str, lang: str = "") -> str | None:
    body = {"text": text, "model_id": TTS_MODEL}
    if lang in ("de", "fr", "it", "en"):
        body["language_code"] = lang
    try:
        r = await http.post(f"https://api.elevenlabs.io/v1/text-to-speech/{ELEVEN_VOICE}",
                            params={"output_format": "mp3_44100_64"}, headers={"xi-api-key": ELEVEN_KEY}, json=body)
        r.raise_for_status()
        return base64.b64encode(r.content).decode()
    except Exception as e:  # captions still work without audio
        print("TTS failed:", repr(e)[:200])
        return None


# The instant layer must never promise a lookup or invite personal data (it runs before any check).
RISKY_ACK = re.compile(r"versichertennummer|nummer|numéro|number|nachschau|look.?up|vérifi|empfehl|recommand|recommend|passende", re.I)
SAFE_ACK = {"de": "Danke, einen kleinen Moment, ich bin gleich bei Ihnen.", "fr": "Merci, un petit instant, je suis à vous.",
            "en": "Thank you, one moment, I am right with you.", "it": "Grazie, un attimo, sono subito da lei."}


def guess_lang(text: str) -> str:
    if re.search(r"\b(je|vous|une|les|pas|est-ce|facture)\b", text, re.I):
        return "fr"
    if re.search(r"\b(the|my|you|what|how|bill)\b", text, re.I):
        return "en"
    return "de"


SAMPLE_REF = re.compile(r"musterrechnung|beispielrechnung|sample bill|facture (type|exemple|modèle)|\blea", re.I)
LANG_NAME = {"de": "German (Standard German)", "fr": "French", "it": "Italian", "en": "English"}
SENT_END = re.compile(r"(?<=[.!?…])\s+")


# ---------------------------------------------------------------- one conversation
class Session:
    def __init__(self, ws: WebSocket):
        self.ws = ws
        self.mode = "claude" if claude else "apertus"
        self.history: list[dict] = []
        self.task: asyncio.Task | None = None
        self.lang = ""
        self.lock = asyncio.Lock()

    async def send(self, **msg) -> None:
        async with self.lock:
            await self.ws.send_text(json.dumps(msg, ensure_ascii=False))

    async def cancel(self) -> None:
        t, self.task = self.task, None
        if t and not t.done():
            t.cancel()
            try:
                await t
            except BaseException:
                pass

    def convo(self, user_text: str) -> list[dict]:
        return [*self.history[-12:], {"role": "user", "content": user_text}]

    # ---- layer 1: instant, kind
    async def fast_layer(self, turn: int, text: str, out: dict) -> None:
        try:
            lang_hint = f" Reply in {LANG_NAME.get(self.lang, 'the language of the customer')} only."
            said = await llm_text(self.mode, "fast", FAST_SYSTEM + lang_hint, self.convo(text), 80)
            said = said.strip().strip('"').split("\n")[0][:240]
        except Exception as e:
            print("fast layer failed:", repr(e)[:200])
            said = ""
        if said and (RISKY_ACK.search(said) or len(said) > 160):
            said = SAFE_ACK[self.lang or guess_lang(text)]
        if said:
            out["fast"] = said
            await self.send(type="say", turn=turn, layer="fast", seq=0, text=said, audio=await tts(said, self.lang))

    # ---- layer 2: research, maths, UI, answer
    async def deep_layer(self, turn: int, text: str, out: dict, fast_task: asyncio.Task) -> None:
        t0 = time.time()
        await self.send(type="status", turn=turn, step="search", text=tr(self.lang)["s_plan"])
        plan = parse_json(await llm_text(self.mode, "fast", PLAN_SYSTEM + "\n" + SAMPLE_BILL, self.convo(text), 160))
        action = plan.get("action") or "answer"
        if SAMPLE_REF.search(text):  # the synthetic demo bill is always calculated in code
            action, plan = "calculate", {**plan, "bill": 1200, "franchise": 2500, "franchise_used": 0, "copay_used": 0}
        lang = self.lang if self.lang in L10N else (plan.get("lang") if plan.get("lang") in L10N else "de")
        self.lang = lang
        print(f"[turn {turn}] plan {plan} ({time.time() - t0:.1f}s)")
        if action == "smalltalk":
            return
        t = tr(lang)
        calc = None
        if action == "calculate" and plan.get("bill") and plan.get("franchise") is not None:
            await self.send(type="status", turn=turn, step="calc", text=t["s_calc"])
            calc = calculate(float(plan["bill"]), float(plan["franchise"]), float(plan.get("franchise_used") or 0),
                             float(plan.get("copay_used") or 0), bool(plan.get("child")))
            await self.send(type="ui", turn=turn, replace=True, cards=calc_cards(calc, lang))
        else:
            await self.send(type="status", turn=turn, step="search", text=t["s_search"])
            if action == "calculate":
                action = "clarify"
        try:
            await asyncio.wait_for(asyncio.shield(fast_task), 4)
        except Exception:
            pass
        context = (f"SOURCES:\n{KB_TEXT}\n\n{SAMPLE_BILL}\n\nACTION: {action}\nANSWER LANGUAGE: {LANG_NAME[lang]} (write everything in this language)\n"
                   f"CALCULATION (authoritative, computed in code): {json.dumps(calc) if calc else 'none'}\n")
        speak_system = (PERSONA + "\n" + context +
                        f"\nYou are SPEAKING on the phone. Your colleague already said to the customer: \"{out.get('fast', '')}\". "
                        "Continue directly from there, do not greet, do not repeat it. "
                        "Give the answer in 2 to 4 short spoken sentences. No lists, no markdown, no symbols or abbreviations: "
                        "write amounts as '370 Franken', percent as 'Prozent'. Name the source (BAG or CSS) in passing, phrased in the answer language. "
                        "For a calculation walk through it: first franchise, then co-payment, then what CSS covers, then the customer's total. "
                        "End with a short check-back or an offer only if natural. "
                        f"You MUST speak {LANG_NAME[lang]} only, whatever language the sources are in.")
        ui_task = asyncio.create_task(self.ui_cards(turn, text, context, lang, bool(calc)))
        await self.send(type="status", turn=turn, step="answer", text=t["s_answer"])
        queue: asyncio.Queue = asyncio.Queue()

        async def emitter() -> None:
            seq = 1
            while (item := await queue.get()) is not None:
                sentence, audio_task = item
                await self.send(type="say", turn=turn, layer="deep", seq=seq, text=sentence, audio=await audio_task)
                seq += 1

        emit_task = asyncio.create_task(emitter())
        try:
            buf = ""
            async for tok in llm_stream(self.mode, "deep", speak_system, self.convo(text), 350):
                buf += tok
                while (m := SENT_END.search(buf)) and m.start() >= 20:
                    sentence, buf = buf[: m.start()].strip(), buf[m.end():]
                    out["deep"] = (out.get("deep", "") + " " + sentence).strip()
                    queue.put_nowait((sentence, asyncio.create_task(tts(sentence, lang))))
            if buf.strip():
                out["deep"] = (out.get("deep", "") + " " + buf.strip()).strip()
                queue.put_nowait((buf.strip(), asyncio.create_task(tts(buf.strip(), lang))))
            queue.put_nowait(None)
            await emit_task
            await ui_task
        finally:
            emit_task.cancel()
            ui_task.cancel()
        print(f"[turn {turn}] deep done in {time.time() - t0:.1f}s")

    async def ui_cards(self, turn: int, text: str, context: str, lang: str, has_calc: bool) -> None:
        try:
            try:
                raw = await asyncio.wait_for(
                    llm_text(self.mode, "deep", UI_SYSTEM + "\n" + context, self.convo(text), 700), 10)
            except asyncio.TimeoutError:  # large model too slow: let the small one draw the cards
                raw = await llm_text(self.mode, "fast", UI_SYSTEM + "\n" + context, self.convo(text), 700)
            spec = parse_json(raw)
            cards = [c for c in spec.get("cards", []) if isinstance(c, dict) and c.get("type") in
                     ("key_facts", "steps", "comparison", "info")][:3]
            items = [dict(title=f"{BY_ID[i].get('publisher', '')}: {BY_ID[i]['title']}", snippet=BY_ID[i].get("url", ""))
                     for i in spec.get("sources", []) if i in BY_ID][:3]
            if items:
                cards.append(dict(type="sources", title=tr(lang)["src"], items=items))
            if cards:
                await self.send(type="ui", turn=turn, replace=not has_calc, cards=cards)
        except asyncio.CancelledError:
            raise
        except Exception as e:
            print("ui cards failed:", repr(e)[:200])

    async def run_turn(self, turn: int, text: str | None, audio: bytes | None, mime: str) -> None:
        out: dict = {}
        try:
            if audio is not None:
                await self.send(type="status", turn=turn, step="listen", text=tr(self.lang)["s_listen"])
                text, lang = await stt(audio, mime)
                self.lang = lang or self.lang
            else:
                self.lang = guess_lang(text or "")
            text = (text or "").strip()
            if len(text) < 2:
                await self.send(type="done", turn=turn)
                return
            out["user"] = text
            await self.send(type="transcript", turn=turn, text=text, lang=self.lang)
            fast_task = asyncio.create_task(self.fast_layer(turn, text, out))
            try:
                await asyncio.gather(fast_task, self.deep_layer(turn, text, out, fast_task))
            finally:
                fast_task.cancel()
            await self.send(type="done", turn=turn)
        except asyncio.CancelledError:
            raise
        except Exception as e:
            print("turn failed:", repr(e)[:400])
            try:
                await self.send(type="error", turn=turn, message=str(e)[:300])
                await self.send(type="done", turn=turn)
            except Exception:
                pass
        finally:
            if out.get("user"):
                said = " ".join(x for x in (out.get("fast"), out.get("deep")) if x) or "(interrupted before answering)"
                self.history += [{"role": "user", "content": out["user"]}, {"role": "assistant", "content": said}]


app = FastAPI(title="demo-one voice backend")


@app.get("/api/health")
async def health() -> dict:
    return {"status": "ok", "models": MODELS, "claude": bool(claude), "apertus_base": LLM_BASE_URL}


@app.websocket("/ws")
async def ws_endpoint(ws: WebSocket) -> None:
    await ws.accept()
    s = Session(ws)
    await s.send(type="ready", modes=MODELS, stt=f"ElevenLabs {STT_MODEL}", tts=f"ElevenLabs {TTS_MODEL}", mode=s.mode)
    try:
        while True:
            msg = json.loads(await ws.receive_text())
            kind = msg.get("type")
            if kind == "config":
                if msg.get("mode") in MODELS and (msg["mode"] != "claude" or claude):
                    s.mode = msg["mode"]
            elif kind == "client_log":
                print("client:", str(msg.get("message"))[:500])
            elif kind == "interrupt":
                await s.cancel()
            elif kind == "reset":
                await s.cancel()
                s.history, s.lang = [], ""
            elif kind in ("audio", "text"):
                await s.cancel()
                audio = base64.b64decode(msg["data"]) if kind == "audio" else None
                s.task = asyncio.create_task(
                    s.run_turn(int(msg.get("turn", 0)), msg.get("text"), audio, msg.get("mime", "audio/wav")))
    except (WebSocketDisconnect, RuntimeError):
        pass
    finally:
        await s.cancel()


for cand in (HERE.parent / "frontend" / "dist" / "frontend" / "browser", HERE.parent / "frontend" / "www"):
    if (cand / "index.html").exists():
        app.mount("/", StaticFiles(directory=str(cand), html=True), name="frontend")
        break
