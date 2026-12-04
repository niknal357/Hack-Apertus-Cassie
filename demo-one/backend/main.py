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
TTS_SPEED = min(1.2, max(0.7, float(os.environ.get("TTS_SPEED", "1.2"))))  # ElevenLabs allows 0.7 to 1.2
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

FAST_SYSTEM = """You are the instant first voice of a health-insurance voice assistant (CSS, Switzerland).
The customer just said something, and the answer takes a few seconds to work out. Fill that moment the way a friendly person
on the phone does: think aloud in ONE very short, natural phrase (3 to 9 words) in the customer's language
(Swiss German dialect -> Standard German), saying that you need a second to think.
Talk about yourself, casually. It is NOT a request to the customer: never 'Bitte geben Sie mir einen Moment', never 'Könnten Sie kurz warten',
never 'Please bear with me'. No thanks, no greeting, no customer-service formulas, and do NOT restate what the customer asked.
Good examples: 'Moment, da muss ich kurz überlegen.' / 'Hm, lassen Sie mich kurz nachdenken.' / 'Okay, ich rechne das kurz durch.' /
'Gute Frage, einen Augenblick.' / 'Un instant, je réfléchis.' / 'Voyons, laissez-moi réfléchir.' / 'Let me think for a second.' /
'Hm, give me a moment.' / 'Un attimo, ci penso.'
NEVER state facts, numbers, rules or answers, a colleague works out the answer and continues right after you.
NEVER promise a result: do not say you will look up their bill or data, check their account, or find or recommend the right franchise.
NEVER ask for, invite or repeat personal data, insured numbers or amounts.
Only if the customer is merely greeting, thanking or making small talk, there is nothing to think about: answer that naturally and fully
in one or two short sentences and, on a greeting, briefly say you are an AI assistant for questions about Franchise and Selbstbehalt.
Vary your wording, never repeat a phrase you used earlier in this conversation. Output only the spoken words, no quotes, no emojis."""

PLAN_SYSTEM = """You route a customer utterance for a Swiss health-insurance voice assistant. Use the whole conversation.
Return ONLY a JSON object, nothing else:
{"action": "smalltalk|answer|calculate|clarify|recommendation|handover",
 "lang": "de|fr|it|en",
 "bill": number|null, "franchise": number|null, "franchise_used": number|null, "copay_used": number|null, "child": true|false}
- smalltalk: only greeting, thanks, goodbye, chit-chat. Nothing to research.
- calculate: the customer wants to know who pays how much AND said both a bill amount and a franchise (in this or an earlier turn;
  a follow-up like "and if the bill were 2000?" keeps the earlier franchise). "franchise already reached/used up" means franchise_used = franchise.
- clarify: the customer wants to know what THEY have to pay for a bill of their own, but the bill amount or their franchise was never said,
  or they say they do not know how much of the franchise is still open. The assistant must ask back instead of guessing.
- recommendation: the customer asks which franchise to choose.
- handover: wants a lookup of personal data/bills, offers an insured number, medical advice, a complaint, or anything outside Franchise/Selbstbehalt/costs.
- answer: a question about how the rules work (difference, order, yearly maximum, calendar year, premiums, where to find information),
  not about a concrete amount to pay.
NEVER invent numbers: bill, franchise, franchise_used and copay_used are null unless the customer said that number. Numbers are CHF without separators.
Examples (only the decisive fields shown):
"Ich habe eine Rechnung bekommen, was muss ich davon selber zahlen?" -> {"action":"clarify","bill":null,"franchise":null}
"J'ai reçu une facture de 200 francs et je ne sais pas combien de franchise il me reste. Dois-je tout payer ?" -> {"action":"clarify","bill":200,"franchise":null}
"Meine Franchise ist 300 und die Rechnung 1000 Franken, was zahle ich?" -> {"action":"calculate","bill":1000,"franchise":300}
"Meine Franchise ist erreicht. Kommt trotzdem noch Selbstbehalt dazu, und gibt es eine Grenze?" -> {"action":"answer"}
"Was ist der Unterschied zwischen Franchise und Selbstbehalt?" -> {"action":"answer"}"""

UI_SYSTEM = """You decide whether a PICTURE helps the spoken answer of a mobile voice assistant. The screen is NOT a second text field:
never put explanations, sentences, questions, advice or contact details on it. The voice already says those.
If no visual genuinely helps, return {"cards": []}. That is the right answer for most turns.
Return ONLY a JSON object: {"cards": [...], "sources": ["kb-id", ...]}
Allowed visuals (at most 2; titles and labels max 3 words, in the customer's language; values are numbers or amounts such as "CHF 300" or "10 %"):
{"type":"example","title":"...","bill":1000,"franchise":300}
    A worked "who pays what" chart; the split is computed in code, you only choose the two round numbers.
    Use it when the customer wants Franchise and Selbstbehalt explained and gave no numbers of their own.
{"type":"flow","title":"...","nodes":[{"label":"Franchise","value":"CHF 300","kind":"franchise"}]}
    2 to 4 nodes that show an order (who pays first, then what). kind: franchise | copay | insurer | other.
{"type":"key_facts","title":"...","facts":[{"label":"...","value":"CHF 700"}]}
    2 to 4 big-number tiles. Values must be numbers or amounts from SOURCES, never words.
"sources": ids of the SOURCES passages the visuals rely on (max 3).
Use only numbers that appear in SOURCES. Never compute yourself. Never show or imply a franchise recommendation."""

ACTION_GUIDE = {
    "answer": "Answer the question directly from SOURCES.",
    "calculate": "Explain the CALCULATION step by step with exactly its numbers.",
    "clarify": ("Information is missing. Do NOT explain the rules now and do NOT give an example calculation. "
                "Ask exactly ONE short question for what is missing (the bill amount, their franchise, or how much of the franchise "
                "is already used this year) and offer a general example as the alternative. Two sentences at most."),
    "handover": ("Say kindly that you cannot see personal bills or data and must not take an insured number. "
                 "Point to myCSS or CSS customer service, where a person helps. Do NOT explain the rules. Three sentences at most."),
    "recommendation": ("Do NOT recommend a franchise. Name two or three neutral factors and one next step "
                       "(priminfo.admin.ch or personal advice from CSS)."),
}

INTRO_TEXT ="Ich bin ein KI-Assistent der CSS, kein Mensch. Ich gebe allgemeine Informationen, keine verbindliche Auskunft."
INTRO_SPOKEN = "Grüezi. " + INTRO_TEXT + " Wie kann ich Ihnen helfen?"
_intro_audio: dict[str, str | None] = {}
CALC_SOURCES = ("kb-reihenfolge-01", "kb-selbstbehalt-01", "kb-franchise-01")

L10N = {
    "de": dict(split="Wer zahlt was?", fr="Franchise", co="Selbstbehalt 10 %", ins="CSS übernimmt", you="Du zahlst", ex="Beispiel",
               note="Vereinfachtes Beispiel der Grundversicherung, Erwachsene. Rechnung in Code berechnet.",
               prog="Dein Stand im Jahr", cap="Selbstbehalt (max.)", src="Quellen",
               s_listen="Ich höre zu …", s_plan="Ich verstehe deine Frage …", s_search="Ich lese die offiziellen Unterlagen …",
               s_calc="Ich rechne genau nach …", s_answer="Ich formuliere die Antwort …"),
    "fr": dict(split="Qui paie quoi ?", fr="Franchise", co="Quote-part 10 %", ins="CSS prend en charge", you="Vous payez", ex="Exemple",
               note="Exemple simplifié de l'assurance de base, adultes. Calculé par le code.",
               prog="Votre situation cette année", cap="Quote-part (max.)", src="Sources",
               s_listen="Je vous écoute …", s_plan="Je comprends votre question …", s_search="Je consulte les documents officiels …",
               s_calc="Je fais le calcul …", s_answer="Je formule la réponse …"),
    "en": dict(split="Who pays what?", fr="Deductible (Franchise)", co="Co-payment 10%", ins="CSS covers", you="You pay", ex="Example",
               note="Simplified basic-insurance example for adults. Calculated in code.",
               prog="Your year so far", cap="Co-payment (max.)", src="Sources",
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


def source_pills(ids, lang: str) -> dict | None:
    """One small line of publisher names (BAG, CSS) instead of a text card."""
    pubs: list[str] = []
    for i in ids or []:
        pub = BY_ID.get(i, {}).get("publisher")
        if pub and pub not in pubs:
            pubs.append(pub)
    return dict(type="sources", title=tr(lang)["src"], items=[dict(title=p) for p in pubs[:3]]) if pubs else None


def spoken_numbers(text: str) -> set:
    """All numbers a customer said, thousands separators removed (1'000 / 1.000 / 1 000 -> 1000)."""
    flat = re.sub(r"(?<=\d)['’. ](?=\d{3}\b)", "", text)
    return {float(n) for n in re.findall(r"\d+", flat)}


def _num(v) -> float | None:
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


KB_NUMBERS = {int(n) for n in re.findall(r"\d+", re.sub(r"(?<=\d)['’\u2019 ](?=\d{3})", "", KB_TEXT))}
FRANCHISE_LEVELS = {0, 100, 200, 300, 400, 500, 600, 1000, 1500, 2000, 2500}
FLOW_AMOUNTS = {300, 350, 700, 2500}  # ordinary franchise, co-payment caps (child, adult), highest franchise
AMOUNT = re.compile(r"^(CHF\s?)?\d[\d'’.,]*(\s?%|\s?Fr\.?|\s?Franken|\s?francs?)?$", re.I)


def _short(text, limit: int) -> str:
    """Label without bracketed asides, cut at a word boundary."""
    t = re.sub(r"\s*[(\[].*$", "", str(text or "")).strip(" :-")
    if len(t) > limit:
        t = t[:limit].rsplit(" ", 1)[0]
        while " " in t and len(t.rsplit(" ", 1)[1]) <= 3:  # do not end on "für den", "de la", "of the"
            t = t.rsplit(" ", 1)[0]
    return t


def _amount(value) -> str | None:
    """A number or amount that is grounded in the sources, else None. The model may not invent figures."""
    v = _short(value, 14)
    if not AMOUNT.match(v):
        return None
    nums = [int(n) for n in re.findall(r"\d+", re.sub(r"(?<=\d)['’\u2019](?=\d{3})", "", v.split(".")[0]))]
    return v if nums and all(n in KB_NUMBERS for n in nums) else None


def visual_cards(raw, lang: str, allow_example: bool = True) -> list[dict]:
    """Keep only real visuals from the model's proposal; text and ungrounded numbers are dropped."""
    out: list[dict] = []
    for c in raw if isinstance(raw, list) else []:
        if not isinstance(c, dict):
            continue
        kind, title = c.get("type"), _short(c.get("title"), 32)
        if kind == "example" and allow_example:
            bill, franchise = _num(c.get("bill")), _num(c.get("franchise"))
            if bill and franchise in FRANCHISE_LEVELS and franchise < bill <= 20000 and bill % 50 == 0:
                card = calc_cards(calculate(bill, franchise), lang)[0]
                card["title"] = tr(lang)["ex"]
                out.append(card)
        elif kind == "flow":
            nodes, invented = [], False
            for n in c.get("nodes") or []:
                if isinstance(n, dict) and _short(n.get("label"), 24):
                    value = _amount(n.get("value"))
                    # a figure that is not in the sources discredits the whole chart
                    invented = invented or (value is None and bool(re.search(r"\d", str(n.get("value") or ""))))
                    # a flow shows an order, not a calculation: keep only percentages and the fixed legal amounts
                    if value and "%" not in value and not ({int(x) for x in re.findall(r"\d+", value.replace("'", "").replace("’", ""))} <= FLOW_AMOUNTS):
                        value = ""
                    nodes.append(dict(label=_short(n.get("label"), 24), value=value or "",
                                      kind=n.get("kind") if n.get("kind") in ("franchise", "copay", "insurer", "other") else "other"))
            if 2 <= len(nodes) <= 4 and not invented:
                out.append(dict(type="flow", title=title, nodes=nodes))
        elif kind == "key_facts":
            facts = [dict(label=_short(f.get("label"), 24), value=_amount(f.get("value")))
                     for f in c.get("facts") or [] if isinstance(f, dict)]
            facts = [f for f in facts if f["label"] and f["value"]][:4]
            for f in facts:  # a bare amount reads better with its currency
                if f["value"].isdigit() and int(f["value"]) >= 100:
                    f["value"] = "CHF " + f["value"]
            if len(facts) >= 2:
                out.append(dict(type="key_facts", title=title, facts=facts))
    # One visual per answer keeps the screen calm: a worked chart beats a flow, a flow beats number tiles.
    out.sort(key=lambda card: ("cost_split", "flow", "key_facts").index(card["type"]))
    return out[:1]


def calc_cards(c: dict, lang: str) -> list[dict]:
    t = tr(lang)
    parts = [dict(label=t["fr"], amount=c["franchise_part"], kind="franchise"),
             dict(label=t["co"], amount=c["copay_part"], kind="copay"),
             dict(label=t["ins"], amount=c["insurer_part"], kind="insurer")]
    return [
        dict(type="cost_split", title=t["split"], total=c["bill"], currency="CHF", parts=parts,
             note=f"{t['you']}: CHF {c['customer_total']:.2f}"),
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
    body = {"text": text, "model_id": TTS_MODEL, "voice_settings": {"speed": TTS_SPEED}}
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
SAFE_ACK = {"de": "Moment, da muss ich kurz überlegen.", "fr": "Un instant, je réfléchis.",
            "en": "Let me think for a second.", "it": "Un attimo, ci penso."}


# Natural "I am thinking" phrases, used when the small model repeats itself.
THINKING = {
    "de": ["Moment, da muss ich kurz überlegen.", "Hm, lassen Sie mich kurz nachdenken.", "Okay, einen Augenblick.",
           "Gute Frage, ich überlege kurz.", "Mhm, eine Sekunde.", "Da muss ich kurz nachdenken."],
    "fr": ["Un instant, je réfléchis.", "Voyons, laissez-moi réfléchir.", "D'accord, une seconde.",
           "Bonne question, je réfléchis un instant.", "Hm, un petit moment."],
    "en": ["Let me think for a second.", "Hm, give me a moment.", "Okay, one second.",
           "Good question, let me think.", "Right, just a moment."],
    "it": ["Un attimo, ci penso.", "Vediamo, mi lasci pensare.", "D'accordo, un secondo.",
           "Bella domanda, ci penso un attimo."],
}


def guess_lang(text: str) -> str:
    if re.search(r"\b(je|vous|une|les|pas|est-ce|facture)\b", text, re.I):
        return "fr"
    if re.search(r"\b(the|my|you|what|how|bill)\b", text, re.I):
        return "en"
    return "de"


SAMPLE_REF = re.compile(r"musterrechnung|beispielrechnung|sample bill|facture (type|exemple|modèle)|\blea", re.I)
TOPIC = re.compile(r"franchise|selbstbehalt|quote-part|aliquota|deductible|co-?pay|rechnung|facture|fattura|bill|zahl|pay|kost|co[uû]t|cost|versicher|assur|insur|pr[aä]mie|prime|premium", re.I)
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
        self.turn_index: dict[int, int] = {}  # client turn number -> index of its assistant entry in history
        self.acks: list[str] = []  # instant phrases already said, so they are not repeated
        self.cut: dict | None = None  # set when the customer cut the last answer off; used once by the next answer

    def note_interrupt(self, msg: dict) -> None:
        """The phone reports which words had been played when the customer cut in.
        Everything after that point counts as never said: history keeps only the heard part."""
        turn = msg.get("turn")
        if not isinstance(turn, int) or turn not in self.turn_index or "heard" not in msg:
            return
        entry = self.history[self.turn_index[turn]]
        full_words = entry["content"].split()
        heard_words = str(msg.get("heard") or "").split()[: len(full_words)]
        unheard = " ".join(full_words[len(heard_words):])
        if not unheard:
            return  # the whole answer had been played
        heard = " ".join(heard_words)
        entry["content"] = (heard + " …") if heard else "(interrupted before answering)"
        self.cut = {"heard": heard, "unheard": unheard, "ms": int(msg.get("spoken_ms") or 0)}
        print(f"[turn {turn}] cut after {self.cut['ms']} ms, heard {len(heard_words)} of {len(full_words)} words")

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
            if self.acks:  # a person does not say the same filler twice in a row
                lang_hint += " You already used these phrases, say something different: " + " / ".join(self.acks[-4:])
            said = await llm_text(self.mode, "fast", FAST_SYSTEM + lang_hint, self.convo(text), 80)
            said = said.strip().strip('"').split("\n")[0][:240]
        except Exception as e:
            print("fast layer failed:", repr(e)[:200])
            said = ""
        pool = THINKING.get(self.lang or guess_lang(text), THINKING["de"])
        used = {a.lower() for a in self.acks}
        fresh = next((p for p in pool if p.lower() not in used), pool[len(self.acks) % len(pool)])
        if said and (RISKY_ACK.search(said) or len(said) > 160):
            said = fresh
        about_topic = bool(TOPIC.search(text)) or len(text.split()) > 8
        if said and about_topic and (len(said.split()) > 10 or re.search(r"[0-9]", said)):
            # the instant voice started answering: keep only its thinking phrase, facts are the deep layer's job
            first = SENT_END.split(said)[0].strip()
            said = first if len(first.split()) <= 10 and not re.search(r"[0-9]", first) else fresh
        if said and len(said.split()) <= 9 and said.lower() in used:
            said = fresh  # small models repeat their favourite filler: take the next unused one instead
        if said:
            self.acks.append(said)
            out["fast"] = said
            await self.send(type="say", turn=turn, layer="fast", seq=0, text=said, audio=await tts(said, self.lang))

    # ---- layer 2: research, maths, UI, answer
    async def deep_layer(self, turn: int, text: str, out: dict, fast_task: asyncio.Task) -> None:
        t0 = time.time()
        await self.send(type="status", turn=turn, step="search", text=tr(self.lang)["s_plan"])
        # Routing uses the small model: measured 9/9 on the probe cases at ~0.4 s (the 70B was no better and slower).
        plan = parse_json(await llm_text(self.mode, "fast", PLAN_SYSTEM, self.convo(text), 160))
        action = plan.get("action") or "answer"
        # Amounts must come from the customer: drop any number that was never said in this conversation.
        said = spoken_numbers(" ".join([text, *(h["content"] for h in self.history if h["role"] == "user")]))
        for key in ("bill", "franchise", "franchise_used", "copay_used"):
            if _num(plan.get(key)) not in said | {None, 0.0}:
                plan[key] = None
        if SAMPLE_REF.search(text):  # the synthetic demo bill is always calculated in code
            action, plan = "calculate", {**plan, "bill": 1200, "franchise": 2500, "franchise_used": 0, "copay_used": 0}
        lang = self.lang if self.lang in L10N else (plan.get("lang") if plan.get("lang") in L10N else "de")
        self.lang = lang
        if action == "smalltalk" and (len(text.split()) > 8 or TOPIC.search(text)):
            action = "answer"  # the instant voice said it is thinking: something about the topic must follow
        print(f"[turn {turn}] plan {plan} -> {action} ({time.time() - t0:.1f}s)")
        if action == "smalltalk":
            return
        t = tr(lang)
        calc = None
        if action == "calculate" and plan.get("bill") and plan.get("franchise") is not None:
            await self.send(type="status", turn=turn, step="calc", text=t["s_calc"])
            calc = calculate(float(plan["bill"]), float(plan["franchise"]), float(plan.get("franchise_used") or 0),
                             float(plan.get("copay_used") or 0), bool(plan.get("child")))
            src = source_pills(CALC_SOURCES, lang)
            await self.send(type="ui", turn=turn, replace=True, cards=calc_cards(calc, lang) + ([src] if src else []))
        else:
            await self.send(type="status", turn=turn, step="search", text=t["s_search"])
            if action == "calculate":
                action = "clarify"
        try:
            await asyncio.wait_for(asyncio.shield(fast_task), 4)
        except Exception:
            pass
        # The synthetic sample bill is only context when the customer talks about it; otherwise a
        # model may mistake it for the customer's own bill.
        about_sample = SAMPLE_REF.search(text) or any(SAMPLE_REF.search(h["content"]) for h in self.history[-6:])
        context = (f"SOURCES:\n{KB_TEXT}\n\n{SAMPLE_BILL if about_sample else ''}\n\nACTION: {action}\nANSWER LANGUAGE: {LANG_NAME[lang]} (write everything in this language)\n"
                   f"CALCULATION (authoritative, computed in code): {json.dumps(calc) if calc else 'none'}\n")
        speak_system = (PERSONA + "\n" + context +
                        f"\nYou are SPEAKING on the phone. Your colleague already said to the customer: \"{out.get('fast', '')}\". "
                        "Continue directly from there, do not greet, do not repeat it. "
                        "Give the answer in 2 to 3 short spoken sentences, 50 words at most in total: people listen, they cannot skim. No lists, no markdown, no symbols or abbreviations: "
                        "write amounts as '370 Franken', percent as 'Prozent'. Name the source (BAG or CSS) in passing, phrased in the answer language. "
                        "For a calculation walk through it: first franchise, then co-payment, then what CSS covers, then the customer's total. "
                        "If the customer did not say how much of the franchise is already used this year, say in one clause that you assume nothing is used yet. "
                        "End with a short check-back or an offer only if natural. "
                        f"You MUST speak {LANG_NAME[lang]} only, whatever language the sources are in.\n"
                        f"YOUR TASK FOR THIS TURN: {ACTION_GUIDE.get(action, ACTION_GUIDE['answer'])}")
        cut, self.cut = self.cut, None
        if cut:  # the customer talked over the previous answer: the unheard part was never said
            speak_system += (
                f"\nINTERRUPTION: the customer cut your previous answer off after about {cut['ms'] / 1000:.1f} seconds of speaking. "
                + (f"The last words they heard were: \"{cut['heard'][-200:]}\". " if cut["heard"] else "They heard nothing of it. ")
                + f"They did NOT hear the rest, which would have been: \"{cut['unheard'][:500]}\". "
                "Treat that rest as never said and do not assume the customer knows it. Answer what the customer says now; "
                "bring the unheard content back only if it still matters. Do not mention the interruption and do not apologise.")
        # A calculation already has its chart; a clarifying question or a handover needs no picture.
        wants_visual = not calc and action in ("answer", "recommendation")
        ui_task = asyncio.create_task(self.ui_cards(turn, text, context, lang, action == "answer") if wants_visual else asyncio.sleep(0))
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
                # cut at the first sentence end that leaves a chunk of at least 20 characters
                while m := next((x for x in SENT_END.finditer(buf) if x.start() >= 20), None):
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

    async def ui_cards(self, turn: int, text: str, context: str, lang: str, example_ok: bool) -> None:
        try:
            try:
                raw = await asyncio.wait_for(
                    llm_text(self.mode, "deep", UI_SYSTEM + "\n" + context, self.convo(text), 700), 10)
            except asyncio.TimeoutError:  # large model too slow: let the small one draw the cards
                raw = await llm_text(self.mode, "fast", UI_SYSTEM + "\n" + context, self.convo(text), 700)
            spec = parse_json(raw)
            cards = visual_cards(spec.get("cards"), lang, allow_example=example_ok)
            if cards:  # the screen shows visuals only; without one it stays empty (the orb)
                src = source_pills(spec.get("sources"), lang)
                await self.send(type="ui", turn=turn, replace=True, cards=cards + ([src] if src else []))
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
                self.turn_index[turn] = len(self.history) - 1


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
            elif kind == "hello":  # first start: say and show that this is an AI (legal notice)
                if "de" not in _intro_audio:
                    _intro_audio["de"] = await tts(INTRO_SPOKEN, "de")
                await s.send(type="intro", text=INTRO_TEXT, audio=_intro_audio["de"])
            elif kind == "client_log":
                print("client:", str(msg.get("message"))[:500])
            elif kind == "interrupt":
                await s.cancel()
                s.note_interrupt(msg)
            elif kind == "reset":
                await s.cancel()
                s.history, s.lang, s.turn_index, s.cut, s.acks = [], "", {}, None, []
            elif kind in ("audio", "text"):
                await s.cancel()
                audio = base64.b64decode(msg["data"]) if kind == "audio" else None
                s.task = asyncio.create_task(
                    s.run_turn(int(msg.get("turn", 0)), msg.get("text"), audio, msg.get("mime", "audio/wav")))
    except (WebSocketDisconnect, RuntimeError):
        pass
    finally:
        await s.cancel()


@app.middleware("http")
async def fresh_index(request, call_next):
    """The page itself is never cached, so a phone always gets the current build after a rebuild."""
    response = await call_next(request)
    if request.url.path in ("/", "/index.html"):
        response.headers["Cache-Control"] = "no-store"
    return response


for cand in (HERE.parent / "frontend" / "dist" / "frontend" / "browser", HERE.parent / "frontend" / "www"):
    if (cand / "index.html").exists():
        app.mount("/", StaticFiles(directory=str(cand), html=True), name="frontend")
        break
