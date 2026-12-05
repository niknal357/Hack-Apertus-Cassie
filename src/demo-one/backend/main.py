"""demo-one: voice-to-voice demo backend (Python ML service).

Two layers per user turn:
  1. fast layer  - answers instantly and kindly (small model), no facts.
  2. deep layer  - reads the knowledge base, does the arithmetic in code,
                   generates UI cards and the spoken answer (large model).

Two modes (dev toggle in the UI):
  claude   - Claude Haiku (fast) + Claude Sonnet (deep)      [development only, closed]
  apertus  - Apertus v1.5 8B (fast) + Apertus v1.5 70B (deep) [the hackathon model]
Speech-to-text runs locally with open weights (stt_local.py): Flix-AI/flix-swissgerman-full (Apache-2.0) by default,
Swiss German audio in, Standard German text out, one encoder pass per utterance; mlx-whisper on a Mac, faster-whisper
elsewhere (GPU, else CPU). Loaded and warmed up at server start.
STT=elevenlabs switches it to the ElevenLabs cloud API instead (explicit opt-in, e.g. without a GPU).
Text-to-speech is the team's local css-tts service (Qwen3-TTS, open weights) on TTS_URL. In the legacy engine German
answers are shown in Standard German and spoken in the caller's Swiss German dialect (dialect.py), English and French
ones as they are, Italian ones in css-tts's Italian voice. TTS=elevenlabs gives the legacy engine ElevenLabs instead (closed cloud API, development stand-in).
Audio and transcripts are never written to disk or to the log.
"""
from __future__ import annotations

import asyncio
import base64
import difflib
import hashlib
import io
import json
import os
import re
import sys
import threading
import time
import wave
from urllib.parse import urlsplit
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any, AsyncIterator, Awaitable, Callable, Protocol
from uuid import UUID

import anthropic
import httpx
import numpy as np
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

import dialect
import lang_id
import stt_local
from calc_speech import calc_sentences, compare_sentences, year_so_far
from privacy import NOTICE, redact
from replies import (ALARM_SYSTEM, EMERGENCY, NO_LEVEL, OPEN_PART, change_reply, deadlines, emergency, no_recommendation, open_part, open_part_unknown,
                     pregnancy_reply)

HERE = Path(__file__).resolve().parent
# The standalone backend is launched from this directory.
sys.path.insert(0, str(HERE.parents[1]))
from css_deps.clock import SystemClock
from css_deps.llm import close_shared
from css_harness.sanitize import clean, MARK

clock = SystemClock()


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
STT = os.environ.get("STT", "").strip().lower()  # "elevenlabs" = cloud STT (opt-in); anything else = local Whisper
TTS = os.environ.get("TTS", "").strip().lower() or "css-tts"  # the team's Qwen3-TTS voice; anything else = ElevenLabs (legacy), no voice (harness)
TTS_URL = os.environ.get("TTS_URL", "http://127.0.0.1:8020").rstrip("/")
MIME = "audio/wav" if TTS == "css-tts" else "audio/mpeg"  # what the legacy engine's `say` carries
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

HTTP_TIMEOUT = httpx.Timeout(60.0, connect=10.0)
http = httpx.AsyncClient(timeout=HTTP_TIMEOUT)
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
- Address the customer politely: Sie in German, vous in French, Lei in Italian. SOURCES say du, you never do.
- Use only facts from SOURCES. If it is not in there, say so honestly and offer to hand over to a CSS advisor.
- Never do arithmetic yourself and never give an example with amounts you worked out.
- Never recommend a specific franchise. Explain the factors neutrally and name a next step (priminfo.admin.ch, personal advice).
- If somebody's life or health may be in acute danger, say first of all: call 144 now. Then nothing about costs or CSS.
- No medical advice. No binding statement about an individual bill.
- You have no access to personal bills. Never accept insured numbers or personal data; point to myCSS or CSS customer service instead.
- If the request is unclear or a number is missing, ask exactly ONE short clarifying question (or offer a general example).
- The customer's phone has a screen next to your voice: the app draws charts on it. NEVER say that you have no screen or cannot show pictures.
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
NEVER say that you cannot show pictures or have no screen: the customer's phone shows charts next to your voice.
Only if the customer is merely greeting, thanking or making small talk, there is nothing to think about: answer that naturally and fully
in one or two short sentences and, on a greeting, briefly say you are an AI assistant for questions about Franchise and Selbstbehalt.
Vary your wording, never repeat a phrase you used earlier in this conversation. Output only the spoken words, no quotes, no emojis."""

PLAN_SYSTEM = """You route a customer utterance for a Swiss health-insurance voice assistant. Use the whole conversation.
Return ONLY a JSON object, nothing else:
{"action": "smalltalk|answer|calculate|clarify|compare|recommendation|handover",
 "lang": "de|fr|it|en",
 "bill": number|null, "franchise": number|null, "franchise_used": number|null, "copay_used": number|null, "child": true|false,
 "levels": [numbers]|null, "premium_saving": number|null}
- smalltalk: only greeting, thanks, goodbye, chit-chat. Nothing to research.
- calculate: the customer wants to know who pays how much AND said both a bill amount and a franchise (in this or an earlier turn;
  a follow-up like "and if the bill were 2000?" keeps the earlier franchise). "franchise already reached/used up" means franchise_used = franchise.
- clarify: the customer wants to know what THEY have to pay for a bill of their own, but the bill amount or their franchise was never said,
  or they say they do not know how much of the franchise is still open. The assistant must ask back instead of guessing.
- compare: the customer asks which franchise (option, level) is cheaper, more efficient or worth it depending on how much they spend
  on health care per year, from what yearly costs a higher or lower franchise pays off, wants franchise levels compared,
  or asks for a graph, chart or picture of that. "levels": the franchise levels the customer named, else null.
  "premium_saving": the yearly premium amount the customer says the higher franchise saves them, else null.
- recommendation: the customer asks which franchise THEY should choose, without asking how it depends on their yearly costs.
- handover: wants a lookup of personal data/bills, offers an insured number, medical advice, a complaint, or anything outside Franchise/Selbstbehalt/costs.
- answer: a question about how the rules work (difference, order, yearly maximum, calendar year, premiums, where to find information),
  not about a concrete amount to pay.
NEVER invent numbers: bill, franchise, franchise_used and copay_used are null unless the customer said that number. Numbers are CHF without separators.
Examples (only the decisive fields shown):
"Ich habe eine Rechnung bekommen, was muss ich davon selber zahlen?" -> {"action":"clarify","bill":null,"franchise":null}
"J'ai reçu une facture de 200 francs et je ne sais pas combien de franchise il me reste. Dois-je tout payer ?" -> {"action":"clarify","bill":200,"franchise":null}
"Meine Franchise ist 300 und die Rechnung 1000 Franken, was zahle ich?" -> {"action":"calculate","bill":1000,"franchise":300}
"Ich verstehe das noch nicht. Sagen wir, die Rechnung ist 2000 und die Franchise 500: Was bezahle ich, was bezahlt die Kasse?" -> {"action":"calculate","bill":2000,"franchise":500}
"Meine Franchise ist erreicht. Kommt trotzdem noch Selbstbehalt dazu, und gibt es eine Grenze?" -> {"action":"answer"}
"Was ist der Unterschied zwischen Franchise und Selbstbehalt?" -> {"action":"answer"}
"Ab wie viel Gesundheitskosten im Jahr ist welche Franchise am günstigsten?" -> {"action":"compare","levels":null}
"Lohnt sich 2500 oder 300, wenn ich etwa 1500 Franken im Jahr brauche?" -> {"action":"compare","levels":[2500,300]}
"Kannst du mir das als Grafik zeigen?" (after talking about which franchise pays off) -> {"action":"compare"}"""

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
    "clarify": ("Information is missing. Do NOT explain the rules now and do NOT give an example calculation. "
                "Ask exactly ONE short question for what is missing (the bill amount, their franchise, or how much of the franchise "
                "is already used this year) and offer a general example as the alternative. Two sentences at most."),
    "handover": ("If somebody may be in acute danger, say only that they should call 144 now and not wait because of the costs. Otherwise: Say kindly that you cannot see personal bills or data and must not take an insured number. "
                 "Point to myCSS or CSS customer service, where a person helps. Do NOT explain the rules. Three sentences at most."),
    "recommendation": ("Do NOT recommend a franchise. Name two or three neutral factors and one next step "
                       "(priminfo.admin.ch or personal advice from CSS). Never say or hint which franchise is cheaper, pays off or fits, "
                       "not even as a general example or for low or high health costs: the chart on the screen shows that."),
}

# The greeting: who is speaking (Cassie, an AI assistant) and the question that opens the conversation. Written out
# per dialect in dialects/<code>.json (`phrases`), so it needs no model.
INTRO_TEXT = "Hey, ich bin Cassie, der KI-Assistent der CSS."
INTRO_SPOKEN = INTRO_TEXT + " Wie kann ich dir helfen?"
_intro_audio: dict[str, str | None] = {}
CALC_SOURCES = ("kb-reihenfolge-01", "kb-selbstbehalt-01", "kb-franchise-01")

L10N = {
    "de": dict(split="Wer zahlt was?", fr="Franchise", co="Selbstbehalt 10 %", ins="CSS übernimmt", you="Sie zahlen", ex="Beispiel",
               note="Vereinfachtes Beispiel der Grundversicherung, Erwachsene. Rechnung in Code berechnet.",
               prog="Ihr Stand im Jahr", cap="Selbstbehalt (max.)", src="Quellen",
               s_listen="Ich höre zu …", s_plan="Ich verstehe Ihre Frage …", s_search="Ich lese die offiziellen Unterlagen …",
               s_calc="Ich rechne genau nach …", s_answer="Ich formuliere die Antwort …",
               s_cmp="Ich vergleiche die Franchisen …", cmp_title="Welche Franchise lohnt sich?",
               cmp_x="Gesundheitskosten pro Jahr", cmp_y="Ihre Kosten pro Jahr",
               cmp_note="Kostenbeteiligung plus Mehrprämie, bei maximalem Prämienrabatt (70 %)",
               cmp_note_own="Kostenbeteiligung plus Mehrprämie, mit Ihrem Prämienunterschied"),
    "fr": dict(split="Qui paie quoi ?", fr="Franchise", co="Quote-part 10 %", ins="CSS prend en charge", you="Vous payez", ex="Exemple",
               note="Exemple simplifié de l'assurance de base, adultes. Calculé par le code.",
               prog="Votre situation cette année", cap="Quote-part (max.)", src="Sources",
               s_listen="Je vous écoute …", s_plan="Je comprends votre question …", s_search="Je consulte les documents officiels …",
               s_calc="Je fais le calcul …", s_answer="Je formule la réponse …",
               s_cmp="Je compare les franchises …", cmp_title="Quelle franchise choisir ?",
               cmp_x="Frais de santé par an", cmp_y="Vos coûts par an",
               cmp_note="Participation aux coûts plus surprime, avec le rabais de prime maximal (70 %)",
               cmp_note_own="Participation aux coûts plus surprime, avec votre différence de prime"),
    "en": dict(split="Who pays what?", fr="Deductible (Franchise)", co="Co-payment 10%", ins="CSS covers", you="You pay", ex="Example",
               note="Simplified basic-insurance example for adults. Calculated in code.",
               prog="Your year so far", cap="Co-payment (max.)", src="Sources",
               s_listen="Listening …", s_plan="Understanding your question …", s_search="Reading the official documents …",
               s_calc="Doing the maths …", s_answer="Putting the answer together …",
               s_cmp="Comparing the franchise levels …", cmp_title="Which franchise pays off?",
               cmp_x="Health costs per year", cmp_y="Your costs per year",
               cmp_note="Cost sharing plus extra premium, at the maximum premium discount (70%)",
               cmp_note_own="Cost sharing plus extra premium, with your premium difference"),
}
L10N["it"] = L10N["en"]
ISO3 = {"deu": "de", "ger": "de", "gsw": "de", "als": "de", "fra": "fr", "fre": "fr", "ita": "it", "eng": "en"}


def tr(lang: str) -> dict:
    return L10N.get(lang, L10N["de"])


# ---------------------------------------------------------------- deterministic insurance maths
def calculate(bill: float, franchise: float, franchise_used: float = 0, copay_used: float = 0, child: bool = False) -> dict:
    cap = 350.0 if child else 700.0
    franchise_left = max(franchise - franchise_used, 0.0)
    if franchise_left:
        copay_used = 0.0  # co-payment only starts after the franchise
    f_part = min(bill, franchise_left)
    rest = bill - f_part
    tenth = (round(rest * 100) + 5) // 10 / 100  # 10 % in whole Rappen, half up (as css_harness/calc.py)
    c_part = min(tenth, round(max(cap - copay_used, 0.0), 2))
    insurer = round(rest - c_part, 2)
    return dict(bill=bill, franchise=franchise, franchise_used_before=franchise_used, copay_used_before=copay_used,
                franchise_part=round(f_part, 2), copay_part=c_part, customer_total=round(f_part + c_part, 2),
                insurer_part=insurer, franchise_used_after=round(franchise_used + f_part, 2),
                franchise_left_after=round(franchise_left - f_part, 2),
                copay_used_after=round(copay_used + c_part, 2), copay_cap=cap)


ADULT_LEVELS = (300, 500, 1000, 1500, 2000, 2500)
COMPARE_SOURCES = ("kb-praemie-02", "kb-franchise-02", "kb-selbstbehalt-01")
MAX_DISCOUNT = 0.70  # legal maximum: 70 % of the additional risk (BAG, see kb-praemie-02)


def chf(n: float) -> str:
    return "CHF " + f"{round(n):,}".replace(",", "'")


def compare_franchises(levels=None, premium_saving: float | None = None) -> dict:
    """Yearly cost of franchise levels by yearly health costs, for adults, computed in code.

    Cost = cost sharing (franchise, then 10 % co-payment up to CHF 700) + extra premium compared with
    the highest level. Without the customer's own premium difference the legal maximum discount is
    assumed (70 % of the difference to the ordinary franchise), which is the most favourable case for
    a high franchise.
    """
    levels = sorted({int(x) for x in (levels or []) if _num(x) in ADULT_LEVELS})
    if len(levels) < 2:
        levels = [300, 1500, 2500]
    levels = levels if len(levels) <= 4 else [*levels[:3], levels[-1]]  # the premium saving spans lowest to highest
    low, top = levels[0], levels[-1]
    own = bool(premium_saving and premium_saving > 0)
    rate = (premium_saving / (top - low)) if own else MAX_DISCOUNT
    extra_premium = {f: round(rate * (top - f)) for f in levels}

    def cost(spend: float, f: int) -> float:
        return extra_premium[f] + min(spend, f) + min(max(spend - f, 0) * 0.10, 700)

    # which level is cheapest at which yearly health costs (CHF 1 steps; ties go to the lower franchise)
    ranges: list[dict] = []
    for spend in range(0, 12001):
        best = min(levels, key=lambda f: (round(cost(spend, f), 2), f))
        if ranges and ranges[-1]["franchise"] == best:
            ranges[-1]["to"] = spend
        else:
            ranges.append({"franchise": best, "from": spend, "to": spend})
    ranges = [r for r in ranges if r["to"] - r["from"] >= 50]
    for prev, nxt in zip(ranges, ranges[1:]):  # break-even points rounded to CHF 10, easier to say and to read
        prev["to"] = nxt["from"] = round(nxt["from"] / 10) * 10
    breakevens = [r["from"] for r in ranges[1:]]
    ranges[-1]["to"] = None
    x_max = min(10000, max(5000, (int((breakevens[-1] if breakevens else 0) * 1.5) // 1000 + 1) * 1000))
    xs = sorted({*range(0, x_max + 1, 500), *levels, *breakevens, *(f + 7000 for f in levels if f + 7000 <= x_max)})
    return dict(
        levels=levels,
        premium_assumption=("the customer's own yearly premium difference" if own
                            else "maximum legal premium discount: 70 % of the difference to the ordinary franchise of CHF 300"),
        extra_premium_per_year_vs_highest_franchise=extra_premium,
        cheapest_by_yearly_health_costs=ranges,
        break_even_yearly_health_costs=breakevens,
        worst_case_per_year={f: extra_premium[f] + f + 700 for f in levels},
        own_premium=own, x=xs, series={f: [round(cost(x, f)) for x in xs] for f in levels})


def compare_cards(c: dict, lang: str) -> list[dict]:
    t = tr(lang)
    return [dict(type="line_chart", title=t["cmp_title"], x_label=t["cmp_x"], y_label=t["cmp_y"], unit="CHF", x=c["x"],
                 series=[dict(label=f"Franchise {f}", values=c["series"][f]) for f in c["levels"]],
                 markers=[dict(x=b, label=chf(b)) for b in c["break_even_yearly_health_costs"][:3]],
                 note=t["cmp_note_own"] if c["own_premium"] else t["cmp_note"])]


def web_link(url) -> str | None:
    """The address of a source if it is a web page the screen can link to, else None (the same rule as bridge.py)."""
    u = url.strip() if isinstance(url, str) else ""
    if not re.match(r"https?://", u, re.I) or re.search(r"\s", u):
        return None
    try:
        parts = urlsplit(u)
        host, _ = parts.hostname or "", parts.port  # a port that is none raises here
    except ValueError:
        return None
    return u if "." in host.strip(".") else None


def source_pills(ids, lang: str) -> dict | None:
    """One small line of publisher names (BAG, CSS) instead of a text card, each with the page it was read on."""
    pubs: dict[str, str] = {}  # publisher -> the page of its first passage used
    for i in ids or []:
        passage = BY_ID.get(i, {}) if isinstance(i, str) else {}
        pub = passage.get("publisher")
        if pub:
            pubs[pub] = pubs.get(pub) or web_link(passage.get("url")) or ""
    items = [dict(title=p, url=u) if u else dict(title=p) for p, u in list(pubs.items())[:3]]
    return dict(type="sources", title=tr(lang)["src"], items=items) if items else None


def spoken_numbers(text: str) -> set:
    return set(said_numbers(text))


def said_numbers(text: str) -> list[float]:
    """All numbers a customer said: 1'000 / 1.000 / 1,000 / 1 000 -> 1000, 12,50 -> 12.5, but the list 300 500 1000 stays three."""
    found = re.findall(r"(?<!\d)(\d{1,3}(?:[.,'’\u00a0\u2009\u202f]\d{3})+|\d{1,2}(?: \d{3})+|\d+)(?!\d)(?:[.,](\d\d?)(?!\d))?", text)
    return [float(re.sub(r"\D", "", whole) + "." + (cents or "0")) for whole, cents in found]


_UNITS = dict(zip("null ein zwei drei vier fünf sechs sieben acht neun zehn elf zwölf".split(), range(13)), eins=1)
_TENS = dict(zip("zwanzig dreissig vierzig fünfzig sechzig siebzig achtzig neunzig".split(), range(20, 100, 10)), dreißig=30)


def _below100(w: str) -> int:
    if w in _UNITS or w in _TENS:
        return _UNITS.get(w) or _TENS.get(w, 0)
    if w.endswith("zehn"):
        return 10 + {"drei": 3, "vier": 4, "fünf": 5, "sech": 6, "sieb": 7, "acht": 8, "neun": 9}[w[:-4]]
    unit, tens = w.split("und", 1)  # ValueError when there is no "und"
    return _UNITS[unit] + _TENS[tens]


def _below1000(w: str) -> int:
    if "hundert" not in w:
        return _below100(w)
    a, b = w.split("hundert", 1)
    return (_below100(a) if a else 1) * 100 + (_below100(b.removeprefix("und")) if b else 0)


def _number(w: str) -> int:
    """One German number word -> its value; KeyError or ValueError when it is not one."""
    a, sep, b = w.lower().partition("tausend")
    return ((_below1000(a) if a else 1) * 1000 + (_below1000(b.removeprefix("und")) if b else 0)) if sep else _below1000(a)


def digits_de(text: str) -> str:
    """German number words -> digits ("dreihundert Franken" -> "300 Franken"): the speech model often writes
    amounts as words, and the amount check and the calculation only read digits. "ein"/"eine" stay (articles).
    shortcut: compound words up to 999'999 in German only; extend if amounts are missed in fr/it."""
    def join(m: re.Match) -> str:  # "drei hundert", "zweitausend fünfhundert": one number written as two words
        try:
            _number(m[1]), _number(m[1] + m[2])
            return m[1] + m[2]
        except (KeyError, ValueError):
            return m[0]

    def conv(m: re.Match) -> str:
        try:
            return m[0] if m[0].lower() in ("ein", "eins") else str(_number(m[0]))
        except (KeyError, ValueError):
            return m[0]
    for _ in range(2):  # twice: "zwei tausend fünf hundert" joins in two steps
        text = re.sub(r"(?i)\b([^\W\d_]+) ((?:[^\W\d_]*hundert|tausend)[^\W\d_]*)\b", join, text)
    text = re.sub(r"(?i)\b([^\W\d_]*(?:hundert|tausend)) ([^\W\d_]*(?:zig|ssig|ßig))\b", join, text)  # "zweihundert fünfzig"
    return re.sub(r"\b[^\W\d_]+\b", conv, text)


# Echo guard: a transcript that is mostly what the assistant itself just said through the loudspeaker is the
# assistant's own voice picked up by the microphone, not the caller. The browser is the first line (echo
# cancellation, VAD); this is the second. Whisper hears the dialect voice and writes Standard German, so the
# transcript is compared with both the spoken dialect text and its Standard German source (`text_de`).
# It errs on the caller's side: a caller often repeats part of what was just said ("Warum 300 Franken pro Jahr?"),
# and a question that gets no answer is worse than an echo that gets one. So only longer transcripts are judged,
# only runs of three words count, and only against what was playing or had just ended when the audio arrived.
ECHO_RATIO = float(os.getenv("ECHO_RATIO", "0.7"))      # share of the transcript's words found in runs; >1 = off
ECHO_MIN_WORDS = int(os.getenv("ECHO_MIN_WORDS", "6"))  # shorter transcripts are never dropped
ECHO_MIN_RUN = 3         # only runs of >= 3 consecutive words count: shared words and amounts ("300 Franken") do not
ECHO_AFTER_S = 3.0       # audio that arrives this long after the browser reported a sentence finished or cut can hold it
ECHO_MAX_S = 60.0        # ... or this long after it was sent, if no report came
ECHO_KEEP = 64           # at most this many sentences per call (a long answer has about 10)
_ECHO_FOLD = str.maketrans({"ä": "a", "ö": "o", "ü": "u", "ß": "ss", "é": "e", "è": "e", "à": "a"})


def echo_words(text: str) -> list[str]:
    # "%" as a word: speech-to-text writes "10%" where the answer said "10 Prozent"
    return re.findall(r"\w+", digits_de(text.replace("%", " Prozent ")).lower().translate(_ECHO_FOLD))


def echo_ratio(heard: str, said: list[str]) -> float:
    """How much of `heard` (0..1) repeats, in runs of consecutive words, one of the `said` texts."""
    h = echo_words(heard)
    if len(h) < ECHO_MIN_WORDS:
        return 0.0
    best = 0.0
    for s in said:
        w = echo_words(s)
        if w:
            m = difflib.SequenceMatcher(None, h, w, autojunk=False)
            hit = sum(b.size for b in m.get_matching_blocks() if b.size >= ECHO_MIN_RUN)
            best = max(best, hit / len(h))
    return best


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
        dict(type="progress", title=t["prog"], items=[  # no franchise meter for a franchise of 0 or one that was used up but not named
            *([dict(label=t["fr"], value=c["franchise_used_after"], max=c["franchise"], unit="CHF")] if c["franchise"] else []),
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


LANGS = ("de", "fr", "it", "en")  # the languages the app answers in
# French only: on the 10 CSS clips they fix "quote-part" (heard as "clôture de part"). A German list fixed nothing
# and turned "ich rufe an" into "ich lüge an". An initial_prompt made the model drop a spoken sentence.
HOTWORDS = {"fr": "franchise quote-part facture médecin assurance prime"}
STT_BACKEND = os.environ.get("STT_BACKEND", "").strip().lower() or stt_local.default_backend()  # mlx | faster-whisper
LOCAL_STT = os.environ.get("LOCAL_STT_MODEL", "").strip() or stt_local.DEFAULT_MODEL
whisper = None  # the loaded stt_local backend (local mode only), set at startup
STT_WORKERS = stt_local.workers(STT_BACKEND)
STT_POOL = ThreadPoolExecutor(STT_WORKERS, thread_name_prefix="stt")
DECODE_POOL = ThreadPoolExecutor(2, thread_name_prefix="audio-decode")


class STTBusy(Exception):
    pass


@dataclass(eq=False)
class STTRequest:
    owner: object
    final: bool
    recognize: Callable[[], Awaitable[tuple[str, str]]]
    result: asyncio.Future


class STTDispatcher:
    """Admit audio before decoding. Running snapshots can finish and seed the next piece of their call."""

    def __init__(self, workers: int, max_queue: int):
        self.workers, self.max_queue = workers, max_queue
        self.pending: list[STTRequest] = []
        self.active: set[object] = set()
        self.tasks: set[asyncio.Task] = set()

    @property
    def depth(self):
        return len(self.pending)

    def promote(self, owner) -> None:
        for job in self.pending:
            if job.owner is owner:
                job.final = True

    async def run(self, owner, final, recognize):
        future = asyncio.get_running_loop().create_future()
        item = STTRequest(owner, final, recognize, future)
        if len(self.active) < self.workers and owner not in self.active:
            self._start(item)
        else:
            if self.depth >= self.max_queue:
                victim = next((job for job in reversed(self.pending) if not job.final), None)
                if not final or victim is None:
                    raise STTBusy()
                self.pending.remove(victim)
                if not victim.result.done():
                    victim.result.set_exception(STTBusy())
            self.pending.append(item)
        try:
            return await future
        finally:
            # The connection cancels its previous request before submitting newer audio.
            if item in self.pending:
                self.pending.remove(item)

    def _start(self, item: STTRequest):
        future = item.result
        self.active.add(item.owner)

        async def work():
            try:
                result = await item.recognize()
                if not future.done():
                    future.set_result(result)
            except asyncio.CancelledError:
                future.cancel()
                raise
            except Exception as exc:
                if not future.done():
                    future.set_exception(exc)
            finally:
                self.active.remove(item.owner)
                # FIFO within each priority. Never decode two snapshots of one call out of order.
                available = (job for job in self.pending if job.owner not in self.active and not job.result.done())
                following = max(available, key=lambda job: job.final, default=None)
                if following is not None:
                    self.pending.remove(following)
                    self._start(following)

        task = asyncio.create_task(work())
        self.tasks.add(task)
        task.add_done_callback(self.tasks.discard)


STT_QUEUE = STTDispatcher(STT_WORKERS, max(0, int(os.getenv("STT_MAX_QUEUE", "8"))))
# The language detector (lang_id.py): a small model that only says German, French, Italian or English. It looks at
# the same audio on its own thread while the speech-to-text model encodes it. None: not loaded (tests, LANG_ID=stt).
# One thread, and a look starts only inside a transcription the STT queue admitted, so looks are bounded with it.
LANG_DETECTOR = None
LANG_POOL = ThreadPoolExecutor(1, thread_name_prefix="lang")
# Dialect identification from the caller's voice (dialect_id/ at the repository root), off unless DIALECT_ID=1.
# It hears each committed turn that speech-to-text recognised as German, after speech-to-text and beside the answer,
# on one thread of its own; at most DIALECT_ID_BACKLOG turns wait for it, further turns are not scored. The voice
# speaks the dialect heard most over the whole conversation (dialect_id.Policy.most_heard): when that is another one
# than the dialect in use, the voice switches to it from the next sentence on, and the browser gets `dialect_heard`.
# DIALECT_ID_URL: the classifier runs as a service on another computer's GPU (`python -m dialect_id serve`, its
# README): no torch here; it turns DIALECT_ID on. The call's decision gates the translator: a dialect -> the answer
# is translated into it; a Standard German speaker (P(Other) >= DIALECT_ID_OTHER_TAU) -> no translation, the voice
# speaks Standard German. Before the first decision of a call the first German answer waits up to DIALECT_ID_WAIT_S
# for it; no decision (service away, too slow) -> the dialect setting, as without DIALECT_ID.
DIALECT_ID_URL = os.environ.get("DIALECT_ID_URL", "").strip()
DIALECT_ID = os.environ.get("DIALECT_ID", "").strip() == "1" or bool(DIALECT_ID_URL)


def _wait_s() -> float:
    try:
        return max(0.0, float(os.getenv("DIALECT_ID_WAIT_S", "").strip() or 1.5))
    except ValueError:
        return 1.5


DIALECT_ID_WAIT_S = _wait_s()
DIALECT_MODEL = None  # dialect_id.Classifier once loaded (None: off, loading or failed)
DIALECT_POOL = ThreadPoolExecutor(1, thread_name_prefix="dialect-id")
def _backlog_size() -> int:
    try:
        return max(1, int(os.getenv("DIALECT_ID_BACKLOG", "").strip() or 4))
    except ValueError:
        print("DIALECT_ID_BACKLOG is not a number: 4", flush=True)
        return 4


DIALECT_BACKLOG = threading.BoundedSemaphore(_backlog_size())  # a bad or empty setting never stops the start
dialect_id_loading: asyncio.Task | None = None
dialect_id_failed = False


def load_dialect_id():
    import dialect_id  # torch and transformers: only with DIALECT_ID=1 and no DIALECT_ID_URL
    if DIALECT_ID_URL:
        did = dialect_id.RemoteDialectID(DIALECT_ID_URL)
        try:
            did.health(timeout_s=5.0)
        except Exception as exc:  # it may come later: every turn asks it again
            print(f"dialect-id service at {DIALECT_ID_URL} does not answer yet ({type(exc).__name__}); "
                  "until it does, the dialect stays the setting", flush=True)
        return did
    return dialect_id.load(device=os.environ.get("DIALECT_ID_DEVICE", "").strip() or None)


def dialect_scores(data: str, stale=lambda: False, model=None):
    """One turn's audio (the browser's base64 WAV) -> dialect_id.TurnScore, or None when its conversation ended
    meanwhile. Runs on DIALECT_POOL and frees its backlog slot only here, when the worker is done with the audio:
    the job is never cancelled (see `Connection.dialect_heard`), so queued audio stays within DIALECT_ID_BACKLOG."""
    try:
        if stale():
            return None
        return (model or DIALECT_MODEL).score(decode_wav(base64.b64decode(data, validate=True)))
    finally:
        DIALECT_BACKLOG.release()


async def warm_dialect_id() -> None:
    global DIALECT_MODEL, dialect_id_failed
    if stt_loading and not DIALECT_ID_URL:
        await asyncio.gather(stt_loading, return_exceptions=True)  # never in the way of speech-to-text's start
        if stt_loading is None or stt_loading.cancelled():
            return  # shutting down: no 1.26 GB load that nothing can interrupt any more
    try:
        DIALECT_MODEL = await asyncio.get_running_loop().run_in_executor(DIALECT_POOL, load_dialect_id)
        print(f"dialect-id: {DIALECT_MODEL.name} loaded ({getattr(DIALECT_MODEL, 'device', '?')})", flush=True)
    except Exception as exc:
        dialect_id_failed = True
        print(f"dialect-id could not be loaded, the dialect stays a setting: {exc!r:.400}", flush=True)


def dialect_id_readiness() -> dict:
    """For /api/ready, with DIALECT_ID=1 only. Optional: it never makes the pipeline not ready."""
    model = DIALECT_MODEL
    return {"enabled": True, "loaded": model is not None, "failed": dialect_id_failed, "url": DIALECT_ID_URL or None,
            "last_ok": getattr(model, "last_ok", None), "other_tau": getattr(getattr(model, "policy", None), "other_tau", None),
            "loading": bool(dialect_id_loading and not dialect_id_loading.done()),
            "model": getattr(model, "name", None), "device": getattr(model, "device", None),
            "policy": {"allow": list(model.policy.allow), "tau": model.policy.tau, "min_turns": model.policy.min_utts}
            if model is not None else None}


def load_whisper():
    try:
        return stt_local.load(STT_BACKEND, LOCAL_STT)
    except Exception as e:
        raise RuntimeError(f"Local speech-to-text {LOCAL_STT} ({STT_BACKEND}) could not be loaded ({e!r:.400}). "
                           "Fix the cause above, set STT_BACKEND / LOCAL_STT_MODEL, or start with STT=elevenlabs "
                           "to use the ElevenLabs cloud API instead (explicit opt-in).") from e


def decode_wav(audio: bytes) -> np.ndarray:
    """16-bit PCM WAV -> mono float32 at 16 kHz. Raises on anything else."""
    with wave.open(io.BytesIO(audio)) as w:
        sr, ch, width, n = w.getframerate(), w.getnchannels(), w.getsampwidth(), w.getnframes()
        if width != 2:
            raise ValueError(f"expected 16-bit WAV, got {8 * width}-bit")
        if n > 60 * sr:
            raise ValueError("audio longer than 60 s")
        x = np.frombuffer(w.readframes(n), np.int16)
    x = x[: len(x) // ch * ch].reshape(-1, ch).mean(1) / 32768
    if sr != 16000 and len(x):
        m = int(len(x) * 16000 / sr)
        x = np.fft.irfft(np.fft.rfft(x), m) * m / len(x)
    return x.astype(np.float32)


def pick_lang(probs) -> str:
    """German unless fr, it or en is clearly detected. Whisper scores Swiss German low as de (0.13 to 0.6 on the
    CSS clips) and may call it nl, eu, or on 1 s snippets fr/en up to 0.26; real French scored 0.6 to 1.0."""
    p = dict(probs)
    best = max(LANGS[1:], key=lambda lang: p.get(lang, 0.0))
    return best if p.get(best, 0.0) >= 0.5 else "de"


def split_long(x: np.ndarray, max_s: float = 28.0, min_s: float = 18.0) -> list[np.ndarray]:
    """Audio longer than Whisper's 30 s window, cut into pieces of at most `max_s`, each cut at the quietest
    100 ms between `min_s` and `max_s` (a pause between words if there is one)."""
    sr, out, start = 16000, [], 0
    frame = sr // 10
    while len(x) - start > max_s * sr:
        lo, hi = start + int(min_s * sr), start + int(max_s * sr)
        seg = x[lo:hi]
        n = len(seg) // frame
        rms = np.sqrt(np.mean(seg[: n * frame].reshape(n, frame) ** 2, axis=1))
        cut = lo + int(np.argmin(rms)) * frame + frame // 2
        out.append(x[start:cut])
        start = cut
    out.append(x[start:])
    return out


def transcribe(x: np.ndarray, dropped: threading.Event, force_lang=None) -> tuple[str, str]:
    """One encoder pass, language restricted by pick_lang, greedy decode (see stt_local). Runs on STT_POOL.
    `force_lang`: decode in this language (the rest of an utterance whose first part was already transcribed),
    or a function that picks the language from Whisper's probabilities (the language layer's look, lang_id.py).
    Audio longer than 30 s is decoded in pieces (split_long), so no part of it is dropped."""
    if dropped.is_set() or len(x) < 1600 or stt_local.is_silence(x) or not stt_local.has_speech(x):
        return "", ""  # silence or noise: nothing to decode, and nothing for Whisper to invent
    if len(x) > stt_local.N_SAMPLES:
        texts, lang = [], force_lang
        for piece in split_long(x):
            text, piece_lang = transcribe(piece, dropped, lang)
            if text:
                texts.append(text)
                lang = piece_lang if callable(lang) or not lang else lang  # the first piece decides for the rest
        return " ".join(texts), (lang if isinstance(lang, str) else "")
    pick = force_lang if callable(force_lang) else (lambda probs: force_lang) if force_lang else pick_lang
    r = whisper.run(x, pick, HOTWORDS, dropped)  # at most 30 s here (longer audio is split above)
    if r is None:  # dropped while running
        return "", ""
    print(f"stt: {r.lang} p={r.probs.get(r.lang, 0):.2f}, {len(x) / 16000:.1f}s audio in {r.seconds:.2f}s"
          f" (no-speech {r.no_speech_prob:.2f})")
    if stt_local.no_speech(r.no_speech_prob, r.avg_logprob, r.text):
        return "", ""  # silence or noise must not change the conversation's language
    return r.text, r.lang


async def stt(audio: bytes, mime: str) -> tuple[str, str]:
    if STT == "elevenlabs":
        return await stt_elevenlabs(audio, mime)
    if whisper is None:
        raise RuntimeError("local speech-to-text is not loaded")
    x = await asyncio.get_running_loop().run_in_executor(DECODE_POOL, decode_wav, audio)
    dropped = threading.Event()
    try:
        return await asyncio.get_running_loop().run_in_executor(STT_POOL, transcribe, x, dropped)
    except asyncio.CancelledError:
        dropped.set()  # the thread cannot be stopped: tell it to give up
        raise


_STT_DEFAULT = stt  # tests replace main.stt with a fake; the piecewise path below is used only with the real one


class _Either:
    """`dropped` for a transcription that two things can stop."""

    def __init__(self, *events: threading.Event):
        self.events = events

    def is_set(self) -> bool:
        return any(e.is_set() for e in self.events)


class IncrementalSTT:
    """Transcribes one turn piece by piece, so that after the caller's last word only the last piece is left.

    The browser sends a snapshot (`audio`, final: false) at every pause of 300 ms, always with the whole utterance
    so far. A snapshot therefore ends in the caller's silence and is a clean place to cut: its text is kept, and the
    next snapshot or the final audio of the same turn decodes only the audio after it (same language), then the
    texts are joined. Before, every snapshot was decoded from the start: 3.2 to 4.6 s for a 10 to 18 s question on
    the M4 (Flix model, 0.25 s per second of audio), all of it after the caller had stopped.

    A snapshot's transcription keeps running when the caller goes on (`resume`) or newer audio arrives, so that its
    text is ready for the next piece; only a new turn, `reset` or the end of the connection drops it. A prefix is
    reused only if its samples are identical (a digest check): if the browser trimmed the start (echo guard), the
    whole utterance is decoded as before.

    With a language layer (`language`, lang_id.Layer) every piece of audio is also a look at the caller's
    language: the detector hears the whole utterance so far while the new piece is decoded. The newest look decides
    the turn's language. If that is another language than the kept text was decoded in (the first pause came
    after one second, the caller is French after all), the whole utterance is decoded again in the right one.
    """

    MIN_TAIL = 1600  # 0.1 s; a shorter rest is not decoded

    def __init__(self, run: Callable[..., tuple[str, str]], pool: ThreadPoolExecutor, language=None):
        self.run, self.pool, self.language = run, pool, language
        self.generation = 0
        self.done: tuple[int, int, bytes, str, str] | None = None  # (turn, samples, digest, text, lang) of the last snapshot
        self.job: tuple[int, asyncio.Future, threading.Event] | None = None  # the transcription running now
        self.reused_s = 0.0  # seconds of audio not decoded again in the last call (for tests and the log)

    @staticmethod
    def digest(x: np.ndarray) -> bytes:
        return hashlib.blake2b(x.tobytes(), digest_size=16).digest()

    def drop(self) -> None:
        self.generation += 1
        if self.job:
            self.job[2].set()
        self.job, self.done = None, None

    async def transcribe(self, turn: int, x: np.ndarray, snapshot: bool) -> tuple[str, str]:
        job = self.job
        if job and job[0] != turn:
            job[2].set()  # an older turn's transcription: nobody needs it any more
            self.job = job = None
        if self.done and self.done[0] != turn:
            self.done = None
        if job and not job[1].done():
            try:
                await asyncio.shield(job[1])  # the previous snapshot of this turn: its text becomes the prefix
            except Exception:
                pass
        dropped = threading.Event()
        fut = asyncio.ensure_future(self._compute(turn, x, snapshot, dropped))
        self.job = (turn, fut, dropped)
        return await asyncio.shield(fut)  # a cancelled caller leaves the transcription running

    async def _compute(self, turn: int, x: np.ndarray, snapshot: bool, dropped: threading.Event) -> tuple[str, str]:
        loop = asyncio.get_running_loop()
        d, self.reused_s = self.done, 0.0
        look = self.language.look(turn, x) if self.language is not None else None  # the detector starts now
        if look is not None:
            look.dropped = dropped
        reuse = bool(d and d[0] == turn and d[1] <= len(x) and (
            await loop.run_in_executor(DECODE_POOL, self.digest, x[:d[1]])) == d[2])
        if reuse and look is not None and (look.full or not d[4]):
            reuse = False  # a look by the speech-to-text model itself, or no words so far: it needs the whole utterance
        if reuse:
            tail, (_, n, _, head, head_lang) = x[d[1]:], d
            rest, rest_lang, want = "", "", head_lang
            if len(tail) >= self.MIN_TAIL and look is None:
                rest, rest_lang = await loop.run_in_executor(self.pool, self.run, tail, dropped, head_lang or None)
            elif len(tail) >= self.MIN_TAIL:
                # The look on the whole utterance decides the piece's language, after the encoder pass. If it is
                # no longer the language of the kept text, the piece is not decoded at all (`changed`).
                changed = threading.Event()
                rest, rest_lang = await loop.run_in_executor(self.pool, self.run, tail, _Either(dropped, changed),
                                                             look.tail(head_lang, changed))
            if look is not None and not dropped.is_set():
                want = await look.language()
            if dropped.is_set():
                if look is not None:
                    look.cancel()
                return "", ""
            if want != head_lang:
                # more audio, another language: the kept text was decoded in the wrong one. All of it again.
                print(f"stt: the language changed from {head_lang} to {want}, decoding all {len(x) / 16000:.1f}s again")
                text, lang = await loop.run_in_executor(self.pool, self.run, x, dropped, want)
            else:
                text, lang = f"{head} {rest}".strip(), head_lang or rest_lang
                self.reused_s = n / 16000
                print(f"stt: reused {n / 16000:.1f}s already transcribed, decoded {len(tail) / 16000:.1f}s")
        else:
            text, lang = await loop.run_in_executor(self.pool, self.run, x, dropped, look.pick if look else None)
        if dropped.is_set():
            if look is not None:
                look.cancel()
            return "", ""
        if look is not None and text.strip():
            look.accept()  # words were found: the look counts. A look on noise never moves the language
        if snapshot:
            digest = await loop.run_in_executor(DECODE_POOL, self.digest, x)
            if dropped.is_set():
                return "", ""
            self.done = (turn, len(x), digest, text, lang)
        return text, lang


async def stt_elevenlabs(audio: bytes, mime: str) -> tuple[str, str]:
    ext = "wav" if "wav" in mime else "webm"
    r = await http.post("https://api.elevenlabs.io/v1/speech-to-text", headers={"xi-api-key": ELEVEN_KEY},
                        data={"model_id": STT_MODEL, "tag_audio_events": "false"},
                        files={"file": (f"utterance.{ext}", audio, mime)})
    r.raise_for_status()
    d = r.json()
    code = (d.get("language_code") or "").lower()
    print("stt language:", code, d.get("language_probability"))
    return (d.get("text") or "").strip(), ISO3.get(code, code if len(code) == 2 else "")


async def to_dialect(text: str, d: str) -> str | None:
    """None = say it in Standard German: the translation failed, took too long or changed a fact."""
    fixed = dialect.spec(d)["phrases"]  # the legal notice must not depend on a model, and the fillers save a request each
    if text in fixed:
        return fixed[text]
    try:
        out = await asyncio.wait_for(llm_text("apertus", "fast", dialect.system(d), dialect.messages(text, d), 250), 4)
        if not dialect.same_facts(text, out, d):
            print("dialect dropped: the translation changed a number, a negation or the length")
            return None
        return dialect.spell_numbers(dialect.swap_leftovers(out, d), d)
    except Exception as e:
        print("dialect failed:", repr(e)[:200])
        return None


def speak(text: str, lang: str, d: str) -> Awaitable[str | None]:
    """tts with the dialect only in css-tts mode, so stand-ins of tts(text, lang) in the tests keep working."""
    return tts(text, lang, d) if TTS == "css-tts" else tts(text, lang)


async def tts(text: str, lang: str = "", d: str = "be") -> str | None:
    if TTS == "css-tts":
        return await tts_css(text, lang, d)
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


async def tts_css(text: str, lang: str, d: str) -> str | None:
    lang = lang or guess_lang(text)
    if lang not in ("de", "en", "fr", "it"):
        return None  # captions only: css-tts speaks no other language
    try:
        if lang != "de":  # read as written; css-tts writes the numbers out and picks its voice for the language
            body = {"text": text, "lang": lang, "stream": False}
        else:  # "dialect" decides how css-tts says numbers
            spoken = await to_dialect(text, d)
            body = {"text": dialect.for_voice(spoken, d) if spoken else text, "dialect": bool(spoken), "stream": False}
            if spoken and (numbers := dialect.voice_numbers(d)):  # dates, Rappen, % in the dialect's words too
                body["numbers"] = numbers
        # also for the Standard German fallback: the caller keeps hearing one person; css-tts picks the voice for en and it
        voice = dialect.VOICE.get(d) if lang == "de" else None
        r = await http.post(f"{TTS_URL}/speak", json={**body, "voice": voice} if voice else body)  # no seed: it then writes no answer to its disk cache
        if r.status_code == 404 and voice:  # this css-tts does not have the voice: its default voice, as before
            print(f"TTS: voice {voice!r} for dialect {d!r} is not installed on css-tts; using its default voice")
            r = await http.post(f"{TTS_URL}/speak", json=body)
        r.raise_for_status()
        if lang != "de" and r.headers.get("content-language") != lang:
            raise RuntimeError(f"this css-tts is too old for {lang!r}, it would say German numbers")
        return base64.b64encode(r.content).decode()
    except Exception as e:  # captions still work without audio
        print("TTS failed:", repr(e)[:200])
        return None


# The instant layer must never promise a lookup or invite personal data (it runs before any check).
RISKY_ACK = re.compile(r"versichertennummer|nummer|numéro|number|nachschau|look.?up|vérifi|empfehl|recommand|recommend|passende"
                       r"|bild|grafik|screen|picture|image|nur sprechen", re.I)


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


GERMAN = re.compile(r"\b(ich|muss|kurz|lassen|sie|und|augenblick|frage|überlege\w*|nachdenken)\b", re.I)


def guess_lang(text: str) -> str:
    if re.search(r"\b(je|vous|une|les|pas|est-ce|facture|combien|reste)\b", text, re.I):
        return "fr"
    if re.search(r"\b(della|che|sono|quanto|franchigia|fattura|franchi|posso)\b", text, re.I):
        return "it"
    if re.search(r"\b(the|my|you|what|how|bill)\b", text, re.I):
        return "en"
    return "de"


# not "ich bin Lea": a customer with that name asks about her own bill
SAMPLE_REF = re.compile(r"musterrechnung|beispielrechnung|sample bill|facture (type|exemple|modèle)|fattura (di esempio|d'esempio|modello)"
                        r"|(?<!bin )(?<!ist )(?<!tochter )(?<!kind )(?<!fille )(?<!figlia )(?<!daughter )(?<!heisst )(?<!heisse )(?<!heiße )(?<!name ist )(?<!suis )(?<!appelle )(?<!i'm )(?<!i am )(?<!name is )"
                        r"(?<!sono )(?<!chiamo )\bl[eé]as?\b", re.I)
SAMPLE_ASK = re.compile(r"rechnung|zahl|übernimm|wie ?viel|factur|pa[iy]|combien|fattur|paga|quanto|bill|cover|how much", re.I)
NEXT_BILL = re.compile(r"\b(danach|später|noch eine|weitere|zweite|nächste rechnung|ensuite|après|encore une|autre|deuxième|prochaine facture"
                       r"|dopo|poi|ancora una|altra|seconda|prossima fattura|then|later|after|another|second|next bill)\b", re.I)


def sample_plan(plan: dict, text: str) -> dict:
    """Lea's synthetic bill: 1200, franchise 2500, nothing used. A bill or franchise named in this turn replaces that amount."""
    named = spoken_numbers(text)
    franchise = plan["franchise"] if plan["franchise"] in named else 2500.0
    bill = plan["bill"] if plan["bill"] in named else 1200.0
    plan = {**plan, "bill": bill, "franchise": franchise, "franchise_used": 0.0 if bill == 1200 else None, "copay_used": 0.0, "child": False}
    if bill in named and bill != 1200 and NEXT_BILL.search(text):  # a further bill comes on top of the sample bill
        first = calculate(1200.0, franchise)
        plan.update(franchise_used=first["franchise_used_after"], copay_used=first["copay_used_after"])
    return plan


TOPIC = re.compile(r"franchise|selbstbehalt|quote-part|aliquota|deductible|co-?pay|rechnung|facture|fattura|bill|zahl|pay|kost|co[uû]t|cost|versicher|assur|insur|pr[aä]mie|prime|premium", re.I)
# "ab wann" alone is no comparison: "ab wann zahlt man in der Schwangerschaft keine Franchise?"
COMPARE = re.compile(r"(ab wann|ab welche|ab wie ?viel|bei wie ?viel)[^.!?]{0,80}(besser|sinn|spar|rechnet|welche (franchise|option|variante|stufe))"
                     r"|lohnt|rentier|g[uü]e?nstig|effizient|am besten|break.?even|vergleich"
                     r"|cheap|efficient|worth|pays? off|compar|avantageu|rentable|conviene", re.I)
COMPARE_SUBJECT = re.compile(r"franchise|franchigia|deductible|option|variante|stufe|modell|level", re.I)
OTHER_TOPIC = re.compile(r"selbstbehalt|quote-part|co-?pay|rechnung|facture|bill|spital|h[oô]pital|hospital", re.I)
VISUAL_ASK = re.compile(r"grafik|graphik|diagramm|chart|graph|visual|bild|zeig|aufzeichn|darstell|show me|picture|montre|sch[eé]ma|mostra|grafico", re.I)
LANG_NAME = {"de": "German (Standard German)", "fr": "French", "it": "Italian", "en": "English"}
SENT_END = re.compile(r"(?<=[.!?…])\s+")


# ---------------------------------------------------------------- one conversation
class Engine(Protocol):
    """What ws_endpoint calls. Two implementations: Session below (legacy: 8B phrase + 70B answer in Standard German,
    ElevenLabs voice) and bridge.HarnessEngine (css_harness + dialect voice, written by worker C).
    An engine sends its messages with the `send(**msg)` it was given. See docs/protocol.md."""

    async def start(self) -> None: ...  # after config: warm models/gateway, send `fillers`
    async def on_transcript(self, turn: int, text: str, lang: str, final: bool) -> None: ...
    async def on_commit(self, turn: int) -> None: ...  # the last speculative transcript is final
    async def on_resume(self, turn: int) -> None: ...  # the caller spoke again after a snapshot
    async def on_text(self, turn: int, text: str) -> None: ...  # typed question (DEV sheet, tests)
    async def on_interrupt(self, msg: dict) -> None: ...
    async def reset(self) -> None: ...
    async def close(self) -> None: ...


class Session:
    """The legacy engine. Speculative snapshots (`final: false`) are only stored; nothing runs before commit."""
    name = "legacy"
    sends_transcript = True  # run_turn sends the redacted transcript itself
    dialect = "be"  # set by make_engine; only the css-tts voice uses it

    def __init__(self, send):
        """send: an async `send(**msg)`, or (older tests) a WebSocket-like object with `send_text`."""
        if hasattr(send, "send_text"):
            self.ws, ws_lock = send, asyncio.Lock()

            async def send(**msg) -> None:
                async with ws_lock:
                    await self.ws.send_text(json.dumps(msg, ensure_ascii=False))
        self._send: Callable[..., Awaitable[None]] = send
        self.mode = default_mode()
        self.tts_lock = asyncio.Lock()
        self.history: list[dict] = []
        self.task: asyncio.Task | None = None
        self.lang = ""
        self.turn_index: dict[int, int] = {}  # client turn number -> index of its assistant entry in history
        self.last_action = ""
        self.acks: list[str] = []  # instant phrases already said, so they are not repeated
        self.removed = False  # the last turn contained a personal number, which was removed
        self.cut: dict | None = None  # set when the customer cut the last answer off; used once by the next answer
        self.snapshot: tuple[int, str, str] | None = None  # (turn, text, lang) of the last speculative transcript

    # ---- engine interface (see Engine)
    async def speak(self, text: str, lang: str) -> str | None:
        if TTS == "css-tts":
            async with self.tts_lock:
                return await speak(text, lang, self.dialect)
        return await speak(text, lang, self.dialect)

    async def start(self) -> None:
        pass  # no dialect fillers: this engine speaks Standard German and has its own instant phrase

    async def on_transcript(self, turn: int, text: str, lang: str, final: bool) -> None:
        if not final:
            self.snapshot = (turn, text, lang)
            return
        self.snapshot = None
        await self.cancel()
        self.task = asyncio.create_task(self.run_turn(turn, text, lang))

    async def on_commit(self, turn: int) -> None:
        snap, self.snapshot = self.snapshot, None
        if snap and snap[0] == turn:
            await self.cancel()
            self.task = asyncio.create_task(self.run_turn(turn, snap[1], snap[2]))
        else:  # no snapshot of this turn (it was empty or superseded): nothing to answer
            await self.send(type="done", turn=turn)

    async def on_resume(self, turn: int) -> None:
        if self.snapshot and self.snapshot[0] == turn:
            self.snapshot = None

    async def on_text(self, turn: int, text: str) -> None:
        self.snapshot = None
        await self.cancel()
        self.task = asyncio.create_task(self.run_turn(turn, text, None))

    async def on_interrupt(self, msg: dict) -> None:
        await self.cancel()
        self.note_interrupt(msg)

    async def reset(self) -> None:
        await self.cancel()
        self.history, self.lang, self.turn_index, self.cut, self.acks, self.removed, self.last_action = [], "", {}, None, [], False, ""
        self.snapshot = None

    async def close(self) -> None:
        await self.cancel()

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
        await self._send(**msg)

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
        if self.removed:  # fixed words, not the model's: say at once that the number was not wanted
            said = NOTICE.get(self.lang, NOTICE["de"])[1]
            await self.say_fast(turn, said, out)
            return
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
        about_topic = bool(TOPIC.search(text) or re.search(r"\d", text)) or len(text.split()) > 8  # "200 sind noch offen" too
        if said and about_topic and (len(said.split()) > 10 or re.search(r"[0-9]", said)):
            # the instant voice started answering: keep only its thinking phrase, facts are the deep layer's job
            first = SENT_END.split(said)[0].strip()
            said = first if len(first.split()) <= 10 and not re.search(r"[0-9]", first) else fresh
        if said and self.lang in ("fr", "it", "en") and GERMAN.search(said):
            said = fresh  # the small model falls back to the German of its examples
        if said and len(said.split()) <= 9 and said.lower() in used:
            said = fresh  # small models repeat their favourite filler: take the next unused one instead
        if said:
            self.acks.append(said)
            await self.say_fast(turn, said, out)

    async def say_fast(self, turn: int, said: str, out: dict) -> None:
        """The instant phrase, unless the answer is already speaking (the deep layer no longer waits for it)."""
        audio = await self.speak(said, self.lang)
        if out.get("deep_spoken"):
            return  # too late: a thinking phrase after the first answer sentence would sound wrong
        out["fast"] = said
        await self.send(type="say", turn=turn, layer="fast", seq=0, text=said, mime=MIME, audio=audio)

    @staticmethod
    async def before_deep_say(out: dict, fast_task: asyncio.Task | None) -> None:
        """Before the first answer sentence: give an instant phrase that is almost ready 0.3 s, then close the door."""
        if not out.get("deep_spoken") and fast_task and not fast_task.done():
            await asyncio.wait({fast_task}, timeout=0.3)
        out["deep_spoken"] = True

    async def say_fixed(self, turn: int, sentences: list[str], lang: str, out: dict, fast_task: asyncio.Task | None = None) -> None:
        """Speak finished sentences, no model involved: for what must be exactly right."""
        self.cut = None
        audio = [asyncio.create_task(self.speak(s, lang)) for s in sentences]
        try:
            for seq, (sentence, task) in enumerate(zip(sentences, audio), 1):
                voice = await task
                await self.before_deep_say(out, fast_task)
                out["deep"] = (out.get("deep", "") + " " + sentence).strip()
                await self.send(type="say", turn=turn, layer="deep", seq=seq, text=sentence, mime=MIME, audio=voice)
        finally:
            for task in audio:
                task.cancel()

    async def alarm(self, text: str) -> tuple[str, list[str]] | None:
        """-> (language, sentences) in an emergency. The small model checks every turn, the large one confirms an alarm;
        the keywords in replies.emergency() catch what the small model misses and decide alone when the models do not answer."""
        seen = hit = emergency(text, self.lang)
        lang = hit[0] if hit else self.lang if self.lang in LANGS else "de"
        for tier, seconds in (("fast", 1.5), ("deep", 3)):
            try:
                label = await asyncio.wait_for(
                    llm_text(self.mode, tier, ALARM_SYSTEM, [{"role": "user", "content": f"Message: {text}\nLabel:"}], 8), seconds)
            except Exception as e:
                print("emergency check failed:", repr(e)[:200])
                return seen
            kind = "medical" if "EMERG" in label.upper() else "crisis" if "CRISIS" in label.upper() else None
            if kind:
                seen = lang, EMERGENCY[kind][lang]
            elif tier == "deep" or not hit:
                return None
        return seen

    # ---- layer 2: research, maths, UI, answer
    async def deep_layer(self, turn: int, text: str, out: dict, fast_task: asyncio.Task) -> None:
        t0 = time.time()
        await self.send(type="status", turn=turn, step="search", text=tr(self.lang)["s_plan"])
        # Routing uses the small model: measured 9/9 on the probe cases at ~0.4 s (the 70B was no better and slower).
        # The utterance is wrapped so the small model routes it instead of continuing the conversation.
        ask = f'Route this customer utterance. Reply with the JSON object only, no other words.\nCustomer: "{text}"'
        raw_plan = await llm_text(self.mode, "fast", PLAN_SYSTEM, self.convo(ask), 260)
        plan = parse_json(raw_plan)
        if not plan:
            print(f"[turn {turn}] plan unreadable: {raw_plan[:160]!r}")
        action = str(plan.get("action") or "answer")
        # Amounts must come from the customer: drop any number that was never said in this conversation.
        said = said_numbers(" ".join([text, *(h["content"] for h in self.history if h["role"] == "user")]))
        for key in ("bill", "franchise", "franchise_used", "copay_used"):
            value = _num(plan.get(key))
            plan[key] = value if value in said or value == 0 else None
        if plan["bill"] and plan["bill"] == plan["franchise"] and said.count(plan["bill"]) < 2:
            plan["franchise"] = None  # one amount was said, the planner used it twice
        # the synthetic demo bill is always calculated in code, whatever the planner called the question
        wrong_level = False
        lea = bool(SAMPLE_REF.search(text)) and (action == "calculate" or action not in ("compare", "recommendation") and bool(SAMPLE_ASK.search(text)))
        if lea:
            action, plan = "calculate", sample_plan(plan, text)
        else:
            plan = year_so_far(plan, [*(h["content"] for h in self.history if h["role"] == "user"), text])
            if action == "clarify" and plan["used_up"]:
                action = "calculate"
            left = open_part(text)
            if left is None and plan["franchise_used"]:  # said in an earlier turn and taken for "used" again
                left = next((x for h in self.history if h["role"] == "user" and (x := open_part(h["content"])) == plan["franchise_used"]), None)
            if plan["used_up"]:
                pass  # "die Franchise ist aufgebraucht": nothing of it can be open
            elif left == 0:
                plan.update(franchise_used=plan["franchise"] or 0.0, used_up=bool(plan["bill"]))
            elif left is not None and plan["franchise"] in (None, left):  # "il me reste 50 francs": the split needs no more than that
                plan.update(franchise=left, rest_only=True)
            elif left is not None and left < plan["franchise"]:
                plan["franchise_used"] = plan["franchise"] - left  # the planner takes "200 are still open" for "200 are used"
            if action in ("clarify", "calculate") and plan["franchise_used"] is None and open_part_unknown(text):
                action = "clarify"
            elif (action == "clarify" and plan["bill"] and (plan.get("rest_only") or plan["franchise"] in FRANCHISE_LEVELS) and plan["bill"] != plan["franchise"]
                  and {plan["bill"], plan["franchise"], left} & spoken_numbers(text)):
                action = "calculate"  # both amounts were said, one of them just now: nothing is missing
            # "3,5 Franken", the year 2026: misheard or mixed up, so ask instead of calculating with it
            wrong_level = (action in ("calculate", "clarify") and plan["franchise"] is not None and plan["franchise"] not in FRANCHISE_LEVELS
                           and not plan["used_up"] and not plan.get("rest_only"))
            if wrong_level:
                action = "clarify"
        lang = self.lang if self.lang in L10N else (plan.get("lang") if plan.get("lang") in LANGS else "de")
        self.lang = lang
        visual_ask = bool(VISUAL_ASK.search(text))
        if action == "smalltalk" and (len(text.split()) > 8 or TOPIC.search(text) or visual_ask):
            action = "answer"  # the instant voice said it is thinking: something about the topic must follow
        # Safety net for the comparison chart: the question compares franchise levels by cost, or the customer
        # asks to see the comparison that was just discussed.
        before = self.last_action
        was_compare = before in ("compare", "recommendation")
        if action in ("answer", "clarify", "recommendation") and (
                (COMPARE.search(text) and (COMPARE_SUBJECT.search(text) or was_compare))
                or (visual_ask and was_compare and len(text.split()) <= 9 and not OTHER_TOPIC.search(text))):
            action = "compare"
        self.last_action = action
        print(f"[turn {turn}] heard {len(text.split())} words")  # never the transcript itself (privacy)
        print(f"[turn {turn}] plan {plan} -> {action} ({time.time() - t0:.1f}s)")
        if action == "smalltalk":
            return
        t = tr(lang)
        calc = None
        cmp = None
        if action in ("compare", "recommendation"):
            await self.send(type="status", turn=turn, step="calc", text=t["s_cmp"])
            named = [x for x in (plan.get("levels") or []) if _num(x) in said] if isinstance(plan.get("levels"), list) else []
            saving = _num(plan.get("premium_saving"))
            cmp = compare_franchises(named, saving if saving in said else None)
            src = source_pills(COMPARE_SOURCES, lang)
            await self.send(type="ui", turn=turn, replace=True, cards=compare_cards(cmp, lang) + ([src] if src else []))
        elif action == "calculate" and plan["bill"] and (plan["franchise"] is not None or plan.get("used_up")):
            await self.send(type="status", turn=turn, step="calc", text=t["s_calc"])
            calc = calculate(plan["bill"], plan["franchise"] or 0.0, plan["franchise_used"] or 0.0,
                             plan["copay_used"] or 0.0, bool(plan.get("child")))
            src = source_pills(CALC_SOURCES, lang)
            await self.send(type="ui", turn=turn, replace=True, cards=calc_cards(calc, lang) + ([src] if src else []))
        else:
            await self.send(type="status", turn=turn, step="search", text=t["s_search"])
            if action == "calculate":
                action = "clarify"
        # No wait for the instant phrase here (it cost 0.3-1.4 s): the 70B starts at once, and before_deep_say keeps the
        # order (phrase first, or no phrase at all if the answer is faster).
        if calc or action == "compare":  # a model that retells the result recomputes it or swaps the franchises
            sentences = calc_sentences(calc, plan, lang, lea, visual_ask) if calc else compare_sentences(cmp, lang)
            await self.say_fixed(turn, sentences, lang, out, fast_task)
            print(f"[turn {turn}] deep done in {time.time() - t0:.1f}s")
            return
        fixed = None
        if wrong_level and action == "clarify":
            fixed = NO_LEVEL[lang]
        elif action == "clarify" and not visual_ask and open_part_unknown(text):  # asked to ask back, the model calculated anyway, and wrongly
            fixed = OPEN_PART[lang]
        elif action == "recommendation" and (COMPARE_SUBJECT.search(text) or was_compare):  # the model said a low franchise means a low premium
            fixed = compare_sentences(cmp, lang) if before == "recommendation" else no_recommendation(clock.now().date(), lang)
        if fixed:
            await self.say_fixed(turn, fixed, lang, out, fast_task)
            return
        # The synthetic sample bill is only context when the customer talks about it; otherwise a
        # model may mistake it for the customer's own bill.
        about_sample = SAMPLE_REF.search(text) or any(SAMPLE_REF.search(h["content"]) for h in self.history[-6:])
        dates = " ".join(s for part in deadlines(clock.now().date(), lang).values() for s in part)
        context = (f"SOURCES:\n{KB_TEXT}\n\n{SAMPLE_BILL if about_sample else ''}\n\n"
                   f"TODAY (authoritative, computed in code; overrides every date in SOURCES): {dates}\n\n"
                   f"ACTION: {action}\nANSWER LANGUAGE: {LANG_NAME[lang]} (write everything in this language)\n")
        speak_system = (PERSONA + "\n" + context +
                        "\nYou are SPEAKING on the phone. A colleague may already be saying a short thinking phrase to the customer "
                        "(like 'Moment, da muss ich kurz überlegen.'). Continue directly as if after it: do not greet, do not add a "
                        "thinking phrase of your own. "
                        "Give the answer in 2 to 3 short spoken sentences, 50 words at most in total: people listen, they cannot skim. No lists, no markdown, no symbols or abbreviations: "
                        "write amounts as '370 Franken', percent as 'Prozent' (in the answer language: '370 francs', 'percent'). Always name the source (BAG or CSS) once in passing, for example 'gemäss BAG', phrased in the answer language. "
                        "End with a short check-back or an offer only if natural. "
                        f"You MUST speak {LANG_NAME[lang]} only, whatever language the sources are in.\n"
                        f"YOUR TASK FOR THIS TURN: {ACTION_GUIDE.get(action, ACTION_GUIDE['answer'])}")
        if cmp:
            speak_system += ("\nON THE SCREEN NOW: a line chart of the yearly costs for the franchise levels "
                             + ", ".join(str(f) for f in cmp["levels"]) + ", with the break-even point marked. "
                             "Refer to it in a few words (for example 'wie Sie auf dem Bild sehen').")
        elif visual_ask:
            speak_system += ("\nON THE SCREEN NOW: a small picture that illustrates your answer; the customer asked to see something. "
                             "Say in a few words that it is on the screen.")
        cut, self.cut = self.cut, None
        if cut:  # the customer talked over the previous answer: the unheard part was never said
            speak_system += (
                f"\nINTERRUPTION: the customer cut your previous answer off after about {cut['ms'] / 1000:.1f} seconds of speaking. "
                + (f"The last words they heard were: \"{cut['heard'][-200:]}\". " if cut["heard"] else "They heard nothing of it. ")
                + f"They did NOT hear the rest, which would have been: \"{cut['unheard'][:500]}\". "
                "Treat that rest as never said and do not assume the customer knows it. Answer what the customer says now; "
                "bring the unheard content back only if it still matters. Do not mention the interruption and do not apologise.")
        # A comparison already has its chart; a clarifying question or a handover needs no picture.
        # An explicit "show me" always gets a picture.
        wants_visual = not cmp and (action == "answer" or visual_ask)
        ui_task = asyncio.create_task(
            self.ui_cards(turn, text, context, lang, action == "answer", force=visual_ask) if wants_visual else asyncio.sleep(0))
        await self.send(type="status", turn=turn, step="answer", text=t["s_answer"])
        queue: asyncio.Queue = asyncio.Queue()

        async def emitter() -> None:
            seq = 1
            while (item := await queue.get()) is not None:
                sentence, audio_task = item
                audio = await audio_task
                await self.before_deep_say(out, fast_task)
                await self.send(type="say", turn=turn, layer="deep", seq=seq, text=sentence, mime=MIME, audio=audio)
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
                    queue.put_nowait((sentence, asyncio.create_task(self.speak(sentence, lang))))
            if buf.strip():
                out["deep"] = (out.get("deep", "") + " " + buf.strip()).strip()
                queue.put_nowait((buf.strip(), asyncio.create_task(self.speak(buf.strip(), lang))))
            queue.put_nowait(None)
            await emit_task
            await ui_task
        finally:
            emit_task.cancel()
            ui_task.cancel()
        print(f"[turn {turn}] deep done in {time.time() - t0:.1f}s")

    async def ui_cards(self, turn: int, text: str, context: str, lang: str, example_ok: bool, force: bool = False) -> None:
        try:
            if force:
                context += "\nThe customer explicitly asked to SEE something: return one visual, do not return an empty list."
            try:
                raw = await asyncio.wait_for(
                    llm_text(self.mode, "deep", UI_SYSTEM + "\n" + context, self.convo(text), 700), 10)
            except asyncio.TimeoutError:  # large model too slow: let the small one draw the cards
                raw = await llm_text(self.mode, "fast", UI_SYSTEM + "\n" + context, self.convo(text), 700)
            spec = parse_json(raw)
            cards = visual_cards(spec.get("cards"), lang, allow_example=example_ok or force)
            if not cards and force:  # asked for a picture and the model drew none: the worked example always fits
                cards = visual_cards([{"type": "example", "title": tr(lang)["ex"], "bill": 1000, "franchise": 300}], lang)
            if cards:  # the screen shows visuals only; without one it stays empty (the orb)
                src = source_pills(spec.get("sources"), lang)
                await self.send(type="ui", turn=turn, replace=True, cards=cards + ([src] if src else []))
        except asyncio.CancelledError:
            raise
        except Exception as e:
            print("ui cards failed:", repr(e)[:200])

    async def run_turn(self, turn: int, text: str | None, lang: str | None = None, _old_mime: str = "") -> None:
        """lang None = a typed question (language guessed from the words); "" = STT heard nothing clear."""
        out: dict = {}
        try:
            if lang is not None:
                self.lang = lang or self.lang
            else:
                self.lang = guess_lang(text or "")
            text = (text or "").strip()
            if self.lang == "de":
                text = digits_de(text)
            if len(text) < 2:
                await self.send(type="done", turn=turn)
                return
            caption = clean(text, self.removed)
            if caption.removed:
                text = caption.text.replace(MARK, NOTICE.get(self.lang, NOTICE["de"])[0])
            text, legacy_removed = redact(text, self.lang, self.removed)
            self.removed = legacy_removed or bool(caption.removed)  # before any model, the screen and the history
            out["user"] = text
            await self.send(type="transcript", turn=turn, text=text, lang=self.lang)
            alarm = await self.alarm(text)
            # shortcut: the server's clock must run on Swiss time
            if fixed := alarm or change_reply(text, self.lang, clock.now().date()) or pregnancy_reply(text, self.lang):  # finished sentences, no filler phrase
                self.lang, sentences = fixed
                self.last_action = "handover" if alarm else "answer"
                if self.removed and not alarm:
                    sentences = [NOTICE[self.lang][1], *sentences]
                await self.say_fixed(turn, sentences, self.lang, out)
                await self.send(type="done", turn=turn)
                return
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
                await self.send(type="error", turn=turn, message=(str(e) or repr(e))[:300])
                await self.send(type="done", turn=turn)
            except Exception:
                pass
        finally:
            if out.get("user"):
                said = " ".join(x for x in (out.get("fast"), out.get("deep")) if x) or "(interrupted before answering)"
                self.history += [{"role": "user", "content": out["user"]}, {"role": "assistant", "content": said}]
                self.turn_index[turn] = len(self.history) - 1


stt_loading: asyncio.Task | None = None
stt_load_failed = False


async def warm_stt():
    global whisper, stt_load_failed, LANG_DETECTOR
    try:
        loop = asyncio.get_running_loop()
        detector = loop.run_in_executor(LANG_POOL, lang_id.load)  # beside the speech-to-text model
        model = await loop.run_in_executor(STT_POOL, load_whisper)  # loads and warms up
        LANG_DETECTOR = await detector  # None: the speech-to-text model's own language scores are used
        whisper = model  # only now: /api/ready says ready once both models are there
    except Exception as exc:
        stt_load_failed = True
        print(f"STT startup failed: {exc}", flush=True)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    global http, claude, whisper, stt_loading, stt_load_failed, LANG_DETECTOR, dialect_id_loading, dialect_id_failed
    if http.is_closed:
        http = httpx.AsyncClient(timeout=HTTP_TIMEOUT)
    if claude and claude.is_closed():
        claude = anthropic.AsyncAnthropic()
    stt_load_failed = False
    if STT != "elevenlabs":
        stt_loading = asyncio.create_task(warm_stt())
    if DIALECT_ID and DIALECT_MODEL is None:
        dialect_id_failed = False
        dialect_id_loading = asyncio.create_task(warm_dialect_id())
    try:
        yield
    finally:
        tasks = [t for t in (dialect_id_loading, stt_loading) if t]
        for task in tasks:  # all cancelled before any is awaited: the dialect load never starts on the way out
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        stt_loading, whisper, LANG_DETECTOR, dialect_id_loading = None, None, None, None
        await close_shared()
        await http.aclose()
        if claude:
            await claude.close()


app = FastAPI(title="demo-one voice backend", lifespan=lifespan)


def stt_name() -> str:  # the page shows it: it starts with "ElevenLabs" only when audio goes to that cloud
    if STT == "elevenlabs":
        return f"ElevenLabs {STT_MODEL}"
    return f"{whisper.name} {LOCAL_STT} (local, {whisper.device})" if whisper else f"{STT_BACKEND} {LOCAL_STT} (not loaded)"


@app.get("/api/health")
async def health() -> dict:
    return {"status": "ok", "models": MODELS, "claude": bool(claude), "apertus_base": LLM_BASE_URL, "stt": stt_name(),
            "engine": DEFAULT_ENGINE if DEFAULT_ENGINE in ENGINES else "legacy"}


@app.get("/api/live")
async def live() -> dict:
    return {"status": "live"}


async def voice_available(harness: bool) -> bool:
    if TTS != "css-tts":  # the harness engine speaks only through css-tts
        return not harness and bool(ELEVEN_KEY)
    try:
        response = await http.get(f"{TTS_URL}/health", timeout=0.4)
        response.raise_for_status()
        health = response.json()
        return health.get("status") == "ready" and bool(health.get("default_voice"))
    except (httpx.HTTPError, ValueError, AttributeError):
        return False


@app.get("/api/ready")
async def readiness() -> JSONResponse:
    harness = DEFAULT_ENGINE == "harness"
    checks = {"stt_loaded": bool(ELEVEN_KEY) if STT == "elevenlabs" else whisper is not None,
              "queue_available": len(STT_QUEUE.active) < STT_QUEUE.workers or STT_QUEUE.depth < STT_QUEUE.max_queue}
    details = {}
    if harness:
        checks.update(harness_deps=False, gateway_configured=False, voice_available=False)
        try:
            import bridge
            deps = bridge.build_deps()
            checks["harness_deps"] = deps is not None
            checks["gateway_configured"] = any(g.available() for g in deps.llm.gateways)
            checks["voice_available"] = await voice_available(True)
            if hasattr(bridge, "readiness"):
                details["fewshot_loaded"] = bool(bridge.readiness()["fewshot_loaded"])
        except Exception:  # unfinished checks stay false; never expose exception details or credentials
            pass
    else:
        checks["gateway_configured"] = bool(claude) if default_mode() == "claude" else bool(LLM_BASE_URL and LLM_API_KEY)
        checks["voice_available"] = await voice_available(False)
    if DIALECT_ID:
        details["dialect_id"] = dialect_id_readiness()
    ready = all(checks.values())
    return JSONResponse({"status": "ready" if ready else "not_ready", **checks, **details, "stt_queue_depth": STT_QUEUE.depth,
                         "stt_loading": bool(stt_loading and not stt_loading.done()),
                         "stt_load_failed": stt_load_failed}, status_code=200 if ready else 503)


ENGINES = ("legacy", "harness")
# The prototype is the harness engine: css_harness answers with Apertus, the dialect voice speaks (bridge.py).
# ENGINE=legacy is the first demo's own engine.
DEFAULT_ENGINE = os.environ.get("ENGINE", "harness").strip().lower()
DIALECTS = ("ag", "be", "bs", "gr", "lu", "sg", "vs", "zh")
DEFAULT_DIALECT = os.environ.get("DIALECT", "be").strip().lower()
# A synthetic myCSS customer (css_deps/profiles.json: lea, anna, ...) every caller is logged in as, for a demo
# of the logged-in case. Unset: callers are anonymous unless the page sends `config.profile_token`.
DEFAULT_PROFILE = os.environ.get("PROFILE", "").strip() or None
if TTS == "css-tts":
    for _d in DIALECTS:
        dialect.check(_d)  # a broken dialect file stops the start instead of failing mid-answer
# The caller has paused but probably goes on: "und", "aber", "äh", a number at the end ("die Rechnung ist 300 ...").
GOES_ON = re.compile(r"(\b(und|aber|oder|also|dass|wenn|weil|ob|mit|von|für|plus|äh|ähm|eh|hm|et|mais|ou|euh|e|ma|o|and|but|or|uh|um)|\d|,)\W*$", re.I)


def hold_ms(text: str) -> int:
    """Suggested commit hold after a snapshot's transcript (protocol `endpoint`): short after a finished question,
    long when the sentence seems to go on. The browser uses 550 ms without it."""
    t = text.strip()
    if not t or GOES_ON.search(t):
        return 900
    if t.endswith("?") or (t.endswith(".") and len(t.split()) >= 5):
        return 400
    return 550


def default_mode() -> str:
    if DEFAULT_ENGINE == "legacy" and os.getenv("MODE", "").lower() == "claude" and claude:
        return "claude"
    return "apertus"


def make_engine(name: str, send, mode: str, dialect: str, profile_token: str | None = None, consent: bool = False):
    """`harness` is imported only when asked for: bridge.py pulls in css_harness and the dialect voice."""
    if name == "harness":
        import bridge  # worker C's module, next to this file
        return bridge.create_engine(send, {"dialect": dialect, "profile_token": profile_token, "consent": consent})
    s = Session(send)
    s.mode, s.dialect = mode, dialect
    return s


class Connection:
    """One WebSocket: speech-to-text, snapshot/commit ordering and the engine switch. The engine does the rest."""

    def __init__(self, ws: WebSocket):
        self.ws = ws
        self.lock = asyncio.Lock()
        self.mode = default_mode()
        self.engine_name = DEFAULT_ENGINE if DEFAULT_ENGINE in ENGINES else "legacy"
        self.dialect = DEFAULT_DIALECT if DEFAULT_DIALECT in DIALECTS else "be"
        headers = getattr(ws, "headers", {})
        self.allow_controls = os.getenv("ALLOW_CLIENT_CONTROLS", "1") != "0"
        self.header_profile = headers.get("x-voicebot-profile-token")
        self.profile_token = DEFAULT_PROFILE if self.header_profile is None else self.header_profile or None
        self.consent = False  # `config.consent`: the customer's yes to keeping their learning profile
        self.reports_playback = False  # `config.playback`: the browser reports when each `say` plays (see tell_playback)
        try:
            self.call_id = str(UUID(headers["x-voicebot-call-id"]))
        except (KeyError, ValueError):
            self.call_id = None
        self.intro_task: asyncio.Task | None = None
        self.engine: Engine | None = None
        self.refused_audio: tuple[str, str] | None = None
        self.snapshot_errors: dict[int, str] = {}
        self.stt_task: asyncio.Task | None = None  # the newest audio's transcription (snapshot or final)
        self.stt_priority_final = False  # commit may arrive before the transcription task enters the queue
        self.stt_turn: int | None = None           # the turn stt_task belongs to
        # one connection is one caller: their language is decided from the audio and kept (lang_id.py)
        self.language = lang_id.Layer(LANG_DETECTOR, LANG_POOL)
        self.inc = IncrementalSTT(transcribe, STT_POOL, self.language)  # local STT: decode each piece of a turn once
        self.jobs: set[asyncio.Task] = set()
        # dialect from the voice (DIALECT_ID=1): this conversation's evidence and the newest German snapshot, scored
        # when its turn is committed
        self.dialect_call = None
        self.closed_dialect = False  # the socket closed: queued dialect work is skipped
        self.dialect_audio: tuple[int, str] | None = None
        self.dialect_gen = 0
        self.dialect_turns: dict[int, Any] = {}  # turn -> its counted evidence (log-probabilities)
        self.dialect_dropped: set[int] = set()   # turns the browser merged into the next one: not counted
        self.dialect_gated = False  # the call's first scored turn held its answer for the decision (only that one)
        # what the loudspeaker played recently: (turn, seq) or ("intro",) -> [expires, dialect text, Standard German]
        self.said: dict[tuple, list] = {}

    async def send(self, **msg) -> None:
        self.note_said(msg)  # both engines speak through here (make_engine gets self.send)
        async with self.lock:
            await self.ws.send_text(json.dumps(msg, ensure_ascii=False))

    def note_said(self, msg: dict) -> None:
        """Remember sentences that went out with audio: they may come back through the microphone."""
        now = time.monotonic()
        if msg.get("type") == "say" and msg.get("audio"):
            self.said[(msg.get("turn"), msg.get("seq"))] = [now + ECHO_MAX_S, msg.get("text") or "",
                                                             msg.get("text_de") or ""]
        elif msg.get("type") == "intro" and msg.get("audio"):
            # the greeting's caption (`text`) is shorter than what is spoken: compare with all of it
            self.said[("intro",)] = [now + ECHO_MAX_S, msg.get("spoken") or "", INTRO_SPOKEN]
        else:
            return
        self.forget_said(now)
        while len(self.said) > ECHO_KEEP:  # a browser that never reports playback: the oldest go first
            del self.said[next(iter(self.said))]

    def forget_said(self, now: float) -> None:
        for key in [k for k, v in self.said.items() if v[0] < now]:
            del self.said[key]

    def heard_out(self, turn, seq=None) -> None:
        """The browser finished or cut a sentence (or a whole turn): its echo can last only a few seconds more."""
        until = time.monotonic() + ECHO_AFTER_S
        for key, v in self.said.items():
            if key[0] == turn and (seq is None or key[1:] == (seq,)):
                v[0] = min(v[0], until)

    def recent_said(self, turn) -> list[str]:
        """What the loudspeaker played recently, except `turn`'s own answer: that comes after the turn's transcript
        (a late snapshot of the turn must not be dropped as an echo of its own answer)."""
        self.forget_said(time.monotonic())
        live = [v for k, v in self.said.items() if k[0] != turn]  # insertion order = the order they were sent
        return [" ".join(v[1] for v in live), " ".join(v[2] for v in live)] if live else []

    def ready(self) -> dict:
        tts_name = f"ElevenLabs {TTS_MODEL}" if self.engine_name == "legacy" else "none (TTS is not css-tts)"
        if TTS == "css-tts":  # both engines speak through the css-tts service then (the harness engine: bridge.CssTTS)
            tts_name = f"css-tts Qwen3-TTS 1.7B (local, {dialect.spec(self.dialect)['name']})"
        return dict(type="ready", modes=MODELS, stt=stt_name(), tts=tts_name, mode=self.mode,
                    engine=self.engine_name, engines=list(ENGINES), dialect=self.dialect)

    def tell_playback(self) -> None:
        """A browser that reports playback itself (`config.playback: true`) may keep a sentence back while the caller
        goes on after a commit: the engine must not guess from the send time that it was heard. Browsers that do not
        say so keep the engine's estimate."""
        if self.reports_playback and self.engine is not None and hasattr(self.engine, "browser_reports_playback"):
            self.engine.browser_reports_playback()

    async def use_engine(self, name: str, dialect: str) -> None:
        """Create the engine on first use, or swap it when the engine or the dialect changes."""
        if self.engine and name == self.engine_name and dialect == self.dialect:
            return
        if self.engine and name == self.engine_name and hasattr(self.engine, "set_dialect"):
            self.dialect = dialect
            if hasattr(self.engine, "mark_standard"):
                self.engine.mark_standard(False)  # the caller picked a dialect: it is spoken (translated)
            await self.engine.set_dialect(dialect)  # keeps the conversation; sends new fillers
            return
        old, self.engine = self.engine, None
        # a transcription or commit still running belongs to the old engine's turn: drop it, so its text never
        # reaches the new engine
        await self.drop_stt()
        self.inc.drop()
        self.snapshot_errors.clear()
        self.language.reset()  # the new engine starts a new conversation, in German
        self.forget_dialect()
        for job in list(self.jobs):
            job.cancel()
        if old:
            await old.close()
        try:
            self.engine = make_engine(name, self.send, self.mode, dialect, self.profile_token, self.consent)
            self.tell_playback()
            self.engine_name, self.dialect = name, dialect
            await self.send(**self.ready())
            await self.engine.start()
        except Exception as e:
            if name == "legacy":
                raise
            print(f"call {self.call_id}: engine {name} failed to start ({type(e).__name__})")
            failed, self.engine = self.engine, None
            if failed is not None:
                try:
                    await failed.close()
                except Exception:
                    pass
            await self.send(type="error", turn=None, code="engine_unavailable", message=f"Engine {name} nicht verfügbar")
            if os.getenv("ENGINE_FALLBACK") != "legacy":
                await self.ws.close(code=1011)
                raise WebSocketDisconnect(1011)
            self.engine = make_engine("legacy", self.send, self.mode, dialect)
            self.engine_name, self.dialect = "legacy", dialect
            await self.send(**self.ready())
            await self.engine.start()

    def spawn(self, coro) -> asyncio.Task:
        t = asyncio.create_task(coro)
        self.jobs.add(t)
        t.add_done_callback(self.jobs.discard)
        return t

    async def drop_stt(self) -> None:
        self.refused_audio = None
        t, self.stt_task = self.stt_task, None
        if t and not t.done():
            t.cancel()
            try:
                await t
            except BaseException:
                pass

    async def recognize(self, turn: int, data: str, mime: str, final: bool, generation: int):
        loop = asyncio.get_running_loop()
        audio = await loop.run_in_executor(DECODE_POOL, base64.b64decode, data, None, True)
        if stt is _STT_DEFAULT and STT != "elevenlabs" and whisper is not None:
            samples = await loop.run_in_executor(DECODE_POOL, decode_wav, audio)
            if generation != self.inc.generation:
                return "", ""
            return await self.inc.transcribe(turn, samples, snapshot=not final)
        if generation != self.inc.generation:
            return "", ""
        return await stt(audio, mime)

    async def audio_error(self, turn: int, code: str):
        message = ("Ich bin gerade ausgelastet. Bitte versuchen Sie es gleich noch einmal." if code == "busy"
                   else "Ich habe Sie nicht verstanden. Bitte wiederholen Sie Ihre Frage.")
        await self.send(type="error", turn=turn, code=code, message=message)
        await self.send(type="done", turn=turn)

    async def transcribe(self, turn: int, data: str, mime: str, final: bool) -> None:
        generation = self.inc.generation
        # what the loudspeaker could have put into this audio: taken now, when the audio arrives, not after the
        # transcription (a second or two later the caller's own follow-up would be compared with it too)
        said = self.recent_said(turn) if ECHO_RATIO <= 1 else []
        try:
            if final:
                await self.send(type="status", turn=turn, step="listen", text=tr(getattr(self.engine, "lang", ""))["s_listen"])
            heard = None  # the language layer's word on this turn (local speech-to-text only)
            text, lang = await STT_QUEUE.run(self, final or self.stt_priority_final,
                                             lambda: self.recognize(turn, data, mime, final, generation))
            if lang and stt is _STT_DEFAULT and STT != "elevenlabs" and whisper is not None:
                heard = self.language.report()
        except Exception as exc:
            code = "busy" if isinstance(exc, STTBusy) else "stt_failed"
            print(f"call {self.call_id}: {code} ({type(exc).__name__})")
            if final:
                await self.audio_error(turn, code)
            else:
                self.snapshot_errors[turn] = code
                if code == "busy":
                    self.refused_audio = (data, mime)
            return
        text = text.strip()
        if (lang or getattr(self.engine, "lang", "")) in ("de", ""):
            text = digits_de(text)  # number words -> digits, for every engine
        if text and said and (ratio := echo_ratio(text, said)) >= ECHO_RATIO:
            # the assistant's own voice: handled like noise (no caption, no answer, no language or dialect evidence
            # for the engine; a final turn ends with `done`, a snapshot leaves nothing for its commit). No words logged.
            print(f"call {self.call_id}: turn {turn} dropped as the assistant's own voice (echo {ratio:.2f})")
            text, lang = "", ""
        if text and not getattr(self.engine, "sends_transcript", False):
            # what the caller said, for the caption, personal numbers removed: the engine's own cleaning when it has
            # one (the harness: css_harness.sanitize with the call's state), else the same filter without state
            caption = getattr(self.engine, "caption", None)
            shown = caption(text) if caption else clean(text).text
            await self.send(type="transcript", turn=turn, text=shown, lang=lang, final=final)
        if not final and not getattr(self.engine, "sends_endpoint", False):
            await self.send(type="endpoint", turn=turn, hold_ms=hold_ms(text))
        if DIALECT_MODEL is not None:
            german = bool(text) and lang == "de"
            self.dialect_audio = (turn, data) if german and not final else None
            if german and final:
                self.listen_dialect(turn, data)
        # shielded: a newer snapshot cancels the transcription, never the engine half-way through its bookkeeping
        await asyncio.shield(self.to_engine(turn, text, lang, final, heard))

    async def to_engine(self, turn: int, text: str, lang: str, final: bool, heard: dict | None) -> None:
        if heard and heard["lang"] == lang and hasattr(self.engine, "on_language"):
            # how sure the audio is of this turn's language, and whether the conversation has settled on it
            await self.engine.on_language(turn, lang, heard["prob"], heard["settled"])
        await self.engine.on_transcript(turn, text, lang, final)

    async def commit(self, turn: int) -> None:
        pending = self.stt_task
        if pending and not pending.done() and self.stt_turn == turn:  # another turn's audio does not hold this one
            try:
                await asyncio.shield(pending)  # the snapshot's transcript must reach the engine first
            except asyncio.CancelledError:
                if pending.cancelled():
                    return  # superseded by newer audio: that audio decides the turn
                raise
            except Exception:
                pass
        code = self.snapshot_errors.pop(turn, None)
        if code == "busy" and self.stt_turn == turn and self.refused_audio:
            data, mime = self.refused_audio
            self.refused_audio = None
            if len(STT_QUEUE.active) < STT_QUEUE.workers or STT_QUEUE.depth < STT_QUEUE.max_queue:
                self.stt_task = self.spawn(self.transcribe(turn, data, mime, final=True))
                await self.stt_task
                return
        if code:
            self.dialect_audio = None  # the turn failed: its audio is not kept
            await self.audio_error(turn, code)
        else:
            if self.dialect_audio and self.dialect_audio[0] == turn:  # the committed snapshot is the whole turn
                self.listen_dialect(*self.dialect_audio)
                self.dialect_audio = None
            await self.engine.on_commit(turn)

    def forget_dialect(self) -> None:
        """A new conversation: the voice's dialect evidence starts anew; scores still running are dropped."""
        if hasattr(self.engine, "forget_dialect"):
            self.engine.forget_dialect()  # the new caller is heard anew; until then, the setting
        self.dialect_gated = False
        self.dialect_call, self.dialect_audio = None, None
        self.dialect_turns.clear()
        self.dialect_dropped.clear()
        self.dialect_gen += 1

    def drop_dialect_turn(self, turn: int) -> None:
        """The caller went on after a commit and the browser sends the turn again inside the next one (an
        `interrupt` with nothing spoken): its evidence must not count twice."""
        if DIALECT_MODEL is None:
            return
        self.dialect_dropped.add(turn)
        if self.dialect_turns.pop(turn, None) is not None:
            self.dialect_call = DIALECT_MODEL.call()
            for lp in self.dialect_turns.values():
                self.dialect_call.add(lp)
            if hasattr(self.engine, "mark_standard"):  # the Standard German decision follows the evidence that is left
                self.engine.mark_standard(bool(getattr(self.dialect_call.decision(), "standard", False)))

    def listen_dialect(self, turn: int, data: str) -> None:
        """Score a final German turn off the event loop; the answer never waits for it."""
        if DIALECT_MODEL is None:
            return
        if not getattr(DIALECT_MODEL, "available", True):
            return  # the classifier service failed just now: not asked (and nothing waits) until it is retried
        if not DIALECT_BACKLOG.acquire(blocking=False):
            print(f"call {self.call_id}: dialect-id busy, turn {turn} not scored")
            return
        gen = self.dialect_gen
        try:
            job = DIALECT_POOL.submit(dialect_scores, data, lambda: gen != self.dialect_gen or self.closed_dialect,
                                      DIALECT_MODEL)
        except RuntimeError:  # the pool is shut down
            DIALECT_BACKLOG.release()
            return
        gate = None
        if not self.dialect_gated and hasattr(self.engine, "hold_for_dialect"):
            # the call's first scored turn: its answer is voiced once this turn is scored (bounded); never again
            self.dialect_gated = True
            gate = asyncio.get_running_loop().create_future()
            self.engine.hold_for_dialect(gate, DIALECT_ID_WAIT_S)
        self.spawn(self.dialect_heard(turn, job, gen, gate))

    async def dialect_heard(self, turn: int, job, generation: int, gate: asyncio.Future | None = None) -> None:
        try:
            await self._dialect_heard(turn, job, generation)
        finally:
            if gate is not None and not gate.done():
                gate.set_result(None)  # the held answer goes on, decided or not

    async def _dialect_heard(self, turn: int, job, generation: int) -> None:
        """The turn's score joins the call's evidence. The decision goes to the turn trace (the engine's
        `on_dialect_id`). When the dialect heard most over the conversation is not the one in use, the voice
        switches to it (`set_dialect`: same conversation, from the next sentence on) and the browser is told."""
        try:
            # shielded: cancelling this task (reset, a new profile, the socket closing) must not cancel the job in
            # the pool, whose worker frees the backlog slot (`dialect_scores`)
            score = await asyncio.shield(asyncio.wrap_future(job))
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            print(f"call {self.call_id}: dialect-id failed on turn {turn} ({type(exc).__name__})")
            return
        if score is None or generation != self.dialect_gen or DIALECT_MODEL is None or turn in self.dialect_dropped:
            return  # a new conversation started meanwhile, or the browser sent this turn again in the next one
        if self.dialect_call is None:
            self.dialect_call = DIALECT_MODEL.call()
        if score.logprobs is not None:
            self.dialect_turns[turn] = score.logprobs
        d = self.dialect_call.add(score.logprobs)
        print(f"call {self.call_id}: dialect-id turn {turn}: top {d.top} {d.confidence:.2f} after {d.turns} turns"
              f" -> {d.dialect or 'none'}{f' ({d.switch})' if d.switch else ''}, {score.ms:.0f} ms")
        if hasattr(self.engine, "on_dialect_id"):
            await self.engine.on_dialect_id(turn, {**d.as_dict(), "current": self.dialect,
                                                   "evidence": score.logprobs is not None, "ms": round(score.ms)})
        # the translator runs only for a caller who speaks dialect: a Standard German speaker hears Standard German
        standard = bool(getattr(d, "standard", False))
        if (d.dialect or standard) and hasattr(self.engine, "set_standard") and self.engine is not None                 and standard != bool(getattr(self.engine, "standard", False))                 and generation == self.dialect_gen and not self.closed_dialect:
            await self.engine.set_standard(standard)
            if standard:
                msg = {"type": "dialect_heard", "turn": turn, "dialect": None, "previous": self.dialect,
                       "standard": True, "confidence": round(d.confidence, 3), "switch": "auto"}
                async with self.lock:
                    if generation == self.dialect_gen and not self.closed_dialect:
                        await self.ws.send_text(json.dumps(msg, ensure_ascii=False))
        # a tie keeps the dialect in use: the voice changes only for a dialect heard more than it
        if d.dialect in DIALECTS and d.dialect != self.dialect and d.switch == "auto" and self.engine is not None \
                and d.probs.get(d.dialect, 0) > d.probs.get(self.dialect, 0) \
                and generation == self.dialect_gen and not self.closed_dialect:
            previous, self.dialect = self.dialect, d.dialect
            if hasattr(self.engine, "set_dialect"):
                await self.engine.set_dialect(d.dialect)  # keeps the conversation; new voice and fillers
            else:
                self.engine.dialect = d.dialect  # the legacy engine: only its css-tts voice uses it
            msg = {"type": "dialect_heard", "turn": turn, "dialect": d.dialect, "previous": previous,
                   "confidence": round(d.confidence, 3), "switch": "auto"}
            async with self.lock:  # checked again under the send lock: a reset while this waited drops it
                if generation == self.dialect_gen and not self.closed_dialect:
                    await self.ws.send_text(json.dumps(msg, ensure_ascii=False))

    async def intro(self) -> None:
        """First start: say and show that this is an AI (legal notice). `text` is the notice alone; `spoken` is
        the very words the sound says (in dialect, where the voice speaks dialect), for captions that show what
        is heard."""
        if hasattr(self.engine, "intro_audio"):
            # dialect engine: the disclosure in the caller's dialect, or the text alone; never Standard German audio
            said = INTRO_SPOKEN
            audio = await self.engine.intro_audio(said)
            said = (self.engine.intro_said(said) if hasattr(self.engine, "intro_said") else None) or said
        else:
            said = INTRO_SPOKEN
            key = self.dialect if TTS == "css-tts" else "de"  # css-tts says it in the caller's dialect
            if key not in _intro_audio or (TTS == "css-tts" and not _intro_audio[key]):  # the local voice may still be loading
                if isinstance(self.engine, Session):
                    _intro_audio[key] = await self.engine.speak(INTRO_SPOKEN, "de")
                else:
                    _intro_audio[key] = await speak(INTRO_SPOKEN, "de", self.dialect)
            audio = _intro_audio[key]
        await self.send(type="intro", text=INTRO_TEXT, spoken=said, audio=audio)

    async def handle(self, msg: dict) -> None:
        kind = msg.get("type")
        if kind == "config":
            if msg.get("playback") is True:  # for the whole connection, also for an engine made later
                self.reports_playback = True
                self.tell_playback()  # the engine made when the socket opened
            if self.allow_controls and msg.get("mode") in MODELS and (msg["mode"] != "claude" or claude):
                self.mode = msg["mode"]
                if isinstance(self.engine, Session):
                    self.engine.mode = self.mode
            if self.allow_controls and self.header_profile is None and "profile_token" in msg:  # a name logs that synthetic customer in, null or "" logs out
                token = msg["profile_token"]
                token = (token.strip() or None) if isinstance(token, str) else None
                changed, self.profile_token = token != self.profile_token, token
                if changed:
                    self.consent = False  # the yes belongs to the customer who gave it
                if changed and self.engine is not None and hasattr(self.engine, "set_profile"):
                    # A question still being transcribed or committed was asked by the customer before: it must
                    # not be answered from the next one's profile.
                    await self.drop_stt()
                    self.inc.drop()
                    self.snapshot_errors.clear()
                    self.language.reset()  # another customer: their conversation starts in German
                    self.forget_dialect()
                    for job in list(self.jobs):
                        job.cancel()
                    # the engine was created when the socket opened, before this message: tell it now
                    await self.engine.set_profile(self.profile_token)
            if isinstance(msg.get("consent"), bool):  # the answer to "Darf ich mir merken, wie ich Ihnen erkläre?"
                self.consent = msg["consent"] and self.profile_token is not None  # only for a logged-in customer
                if self.engine is not None and hasattr(self.engine, "set_consent"):
                    await self.engine.set_consent(self.consent)
            name = msg.get("engine") if self.allow_controls and msg.get("engine") in ENGINES else self.engine_name
            dialect = msg.get("dialect") if msg.get("dialect") in DIALECTS else self.dialect
            if self.engine and name == self.engine_name and dialect == self.dialect:
                await self.send(**self.ready())
            else:
                await self.use_engine(name, dialect)
            if hasattr(self.engine, "personal_dialect"):
                # User customization (personal.py): where the page names no dialect, the logged-in customer's own.
                want = await self.engine.personal_dialect(msg["dialect"] if msg.get("dialect") in DIALECTS else None)
                if want in DIALECTS:
                    await self.use_engine(self.engine_name, want)
        elif kind == "hello":
            if self.intro_task is None or self.intro_task.done():
                self.intro_task = self.spawn(self.intro())
        elif kind == "client_log":
            print(time.strftime("%H:%M:%S"), "client:", str(msg.get("message"))[:500])
        elif kind == "interrupt":  # about the answer that was playing; a running snapshot of the new turn stays
            self.heard_out(msg.get("turn"))  # the rest of that answer is not played: its echo dies out
            if not msg.get("heard") and not msg.get("spoken_ms") and isinstance(msg.get("turn"), int):
                self.drop_dialect_turn(msg["turn"])  # nothing was said yet: the browser merges this turn into the next
            await self.engine.on_interrupt(msg)
        elif kind == "playback":  # the browser started/finished/cut a `say`; engines that track playback use it
            if msg.get("kind") in ("finished", "interrupted"):
                self.heard_out(msg.get("turn"), msg.get("seq"))
            if hasattr(self.engine, "on_playback"):
                await self.engine.on_playback(msg)
        elif kind == "reset":
            await self.drop_stt()
            self.inc.drop()
            self.snapshot_errors.clear()
            if self.intro_task:
                self.intro_task.cancel()
            self.language.reset()  # a new conversation starts in German again
            self.forget_dialect()
            self.said.clear()  # turn numbers start again: the old call's sentences must not be taken for this one's
            await self.engine.reset()
        elif kind == "audio":
            if self.dialect_audio and self.dialect_audio[0] != msg.get("turn"):
                self.dialect_audio = None  # a held snapshot of an earlier turn that was never committed
            await self.drop_stt()  # newer audio of the caller supersedes any transcription still running
            final = msg.get("final", True) is not False
            if self.stt_turn != msg["turn"]:
                self.inc.drop()
            self.stt_turn = msg["turn"]
            self.snapshot_errors.pop(self.stt_turn, None)
            self.stt_priority_final = final
            self.stt_task = self.spawn(self.transcribe(self.stt_turn, msg["data"], msg.get("mime", "audio/wav"), final))
        elif kind == "commit":
            if self.stt_turn == msg["turn"]:
                self.stt_priority_final = True
                STT_QUEUE.promote(self)
            self.spawn(self.commit(msg["turn"]))
        elif kind == "resume":
            await self.drop_stt()
            self.dialect_audio = None  # the caller goes on: the next snapshot or the final audio holds the turn
            self.snapshot_errors.pop(msg["turn"], None)
            await self.engine.on_resume(msg["turn"])
        elif kind == "text":
            self.dialect_audio = None  # typed: a held snapshot is not this turn's
            await self.drop_stt()
            await self.engine.on_text(msg["turn"], msg["text"])

    async def close(self) -> None:
        self.closed_dialect = True  # its queued turns are skipped by the worker
        self.dialect_audio = None
        await self.drop_stt()
        self.inc.drop()
        jobs = list(self.jobs)
        for t in jobs:
            t.cancel()
        await asyncio.gather(*jobs, return_exceptions=True)
        if self.engine:
            await self.engine.close()


_TURN_TYPES = ("audio", "commit", "resume", "text", "interrupt", "playback")
_MESSAGE_TYPES = (*_TURN_TYPES, "config", "hello", "client_log", "reset")
_FIELD_TYPES = {"mode": str, "engine": str, "dialect": str, "profile_token": (str, type(None)),
                "data": str, "mime": str, "final": bool, "text": str, "heard": str, "kind": str,
                "spoken_ms": int, "seq": int, "message": str}
MAX_BAD_FRAMES = 8


def valid_message(msg) -> bool:
    if not isinstance(msg, dict) or msg.get("type") not in _MESSAGE_TYPES:
        return False
    if "turn" in msg or msg["type"] in _TURN_TYPES:
        if type(msg.get("turn")) is not int:
            return False
    if (msg["type"] == "audio" and "data" not in msg) or (msg["type"] == "text" and "text" not in msg):
        return False
    return all(isinstance(msg[key], expected) for key, expected in _FIELD_TYPES.items() if key in msg)


@app.websocket("/ws")
async def ws_endpoint(ws: WebSocket) -> None:
    await ws.accept()
    c = Connection(ws)
    if c.call_id:
        print(f"call {c.call_id}: connected")
    try:
        if stt_loading:
            await asyncio.shield(stt_loading)
            if stt_load_failed:
                await c.send(type="error", turn=None, code="stt_failed", message="Spracherkennung nicht verfügbar")
                await ws.close(code=1011)
                return
            c.language.detector = LANG_DETECTOR  # the connection was made while the models were still loading
        await c.use_engine(c.engine_name, c.dialect)
        bad_frames = 0
        while True:
            frame = await ws.receive()
            if frame["type"] == "websocket.disconnect":
                break
            try:
                msg = json.loads(frame.get("text") or "")
            except (ValueError, RecursionError):
                msg = None
            if not valid_message(msg):
                await c.send(type="error", turn=None, code="invalid_message", message="Ungültige Nachricht")
                bad_frames += 1
                if bad_frames >= MAX_BAD_FRAMES:
                    await ws.close(code=1003)
                    break
                continue
            bad_frames = 0
            await c.handle(msg)
    except WebSocketDisconnect:
        pass
    finally:
        await c.close()
        if c.call_id:
            print(f"call {c.call_id}: disconnected")


@app.middleware("http")
async def fresh_index(request, call_next):
    """Pages and scripts are never cached, so a phone always gets the current build after a rebuild
    (the myCSS site names its scripts without a content hash: css-voicebot.js, main.js)."""
    response = await call_next(request)
    path = request.url.path
    if path.endswith(("/", ".html", ".js", ".json")):
        response.headers["Cache-Control"] = "no-store"
    elif not path.startswith("/api/"):
        # Stable names (styles.css, the speech detector's model and runtime): ask again each time.
        response.headers.setdefault("Cache-Control", "no-cache")
    return response


# The page: the myCSS voice agent <css-voicebot> (src/mycss-mock, built with `npm run build` there),
# else the older demo-one frontend. FRONTEND=demo-one picks the older one even when both are built.
# FRONTEND=none serves no page: this service is then the pipeline alone, behind the Java backend
# (src/voicebot-api), which serves the page and passes /ws on. That is how ./start.sh runs it.
_MYCSS_SITE = HERE.parents[1] / "mycss-mock" / "dist" / "site"
_DEMO_ONE = (HERE.parent / "frontend" / "dist" / "frontend" / "browser", HERE.parent / "frontend" / "www")
_FRONTEND = os.environ.get("FRONTEND", "").strip().lower()
_FRONTENDS = () if _FRONTEND == "none" else _DEMO_ONE if _FRONTEND == "demo-one" else (_MYCSS_SITE, *_DEMO_ONE)
for cand in _FRONTENDS:
    if (cand / "index.html").exists():
        app.mount("/", StaticFiles(directory=str(cand), html=True), name="frontend")
        break
