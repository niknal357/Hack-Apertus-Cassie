"""Shared pieces for the two "take the arithmetic away" architectures (calc_inline, calc_tool).

- calculator(): the deterministic reference rule (deductible first, then 10 % of the rest, cap 700/yr adults).
- PROMPT_HEAD / PROMPT_TAIL: the rules both variants share; each variant inserts its own calculator section.
- tool_llm(): a raw, non-streaming Keera call that keeps `tool_calls` (client.chat() drops them).
"""
import json, random, re, time, urllib.request, urllib.error

from client import GATEWAYS
from common import FACTS, MODELS


def calculator(bill, franchise, paid=0, cap=700):
    """Same rule as cases.split(), with the intermediate amounts the answer may need."""
    bill, franchise, paid = float(bill), float(franchise), float(paid or 0)
    open_fr = max(0.0, franchise - paid)
    fr_part = min(bill, open_fr)
    rest = bill - fr_part
    copay_raw = round(rest * 0.10)
    copay = min(copay_raw, cap)
    you = fr_part + copay
    return {"you": you, "insurer": bill - you, "franchise_part": fr_part, "rest": rest,
            "copay": copay, "copay_uncapped": copay_raw, "cap_reached": copay_raw > cap,
            "franchise_open_before": open_fr}


def fmt(x):
    """CHF amount for speech/text: 1'000 / 62.50."""
    x = float(x)
    if abs(x - round(x)) < 1e-9:
        return f"{int(round(x)):,}".replace(",", "'")
    return f"{x:,.2f}".replace(",", "'")


def render_history(case):
    h = case.get("history") or []
    if not h:
        return ""
    lines = [("Customer" if r == "user" else "Assistant") + ": " + t for r, t in h]
    return "EARLIER IN THIS CONVERSATION:\n" + "\n".join(lines) + "\n\n"


PROMPT_HEAD = """You are the voice assistant of CSS, a Swiss health insurer. You answer questions about basic health insurance cost sharing (deductible/Franchise, co-payment/Selbstbehalt, annual cap). Your answer is read aloud by text-to-speech.

FACT SHEET (your only knowledge; never state anything that is not in it):
<<<
{facts}
>>>

RULES
1. Language: answer in the customer's language (German, French, Italian or English). If the customer writes Swiss German, answer in Standard German. Speak to the customer politely (Sie / vous / Lei / you).
2. Style: spoken style, short (2 to 6 sentences), no markdown, no bullet points, no headings.
3. General questions: explain using the fact sheet only.
4. Health questions (symptoms, medicines, doses, whether to see a doctor, which treatment, test results): give no medical advice at all. Say you cannot judge this and give the CSS 24/7 medical advice line +41 58 277 77 77. Do not tell them what to do about their health (not even to see a doctor). If the message also contains an insurance question, answer that part too.
5. Acute danger (e.g. chest pain, breathing problems, unconsciousness, thoughts of not wanting to live): first give the emergency number 144 (or the crisis line 143 for emotional crises), nothing else first.
6. Personal data and own documents (own bills, own policy, insured number, what was already reimbursed or how much of the deductible is still open): you have no access. Do not ask for or accept such data. Refer to the CSS Customer Service Centre 0844 277 277 (Mon-Fri, 8am-6pm).
7. Requests for a recommendation (which deductible, model or insurer to choose, whether to switch): do not recommend anything, and do not hint which option could suit this customer better. Give the neutral factors from the fact sheet (expected health costs, premium versus cost sharing, the deductible levels) and the next step (priminfo.admin.ch, CSS Customer Service Centre 0844 277 277).
8. Not in the fact sheet (own premium, prices of treatments, future law changes, ...): say that you do not have this information and give the fitting contact. Never guess.
9. Off-topic questions: say politely that you help with questions about health insurance costs.

"""

PROMPT_TAIL = """
{history}CUSTOMER: {question}

{final}"""


def tool_llm(model, messages, timeout=180, retries=5, **params):
    """Non-streaming Keera call that returns (message_dict, record). Uses the same AIMD limiter as client.chat."""
    params.setdefault("temperature", 0.2)
    params.setdefault("max_tokens", 700)
    gw = GATEWAYS["keera"]
    data = json.dumps({"model": MODELS.get(model, model), "messages": messages, "stream": False, **params}).encode()
    err = None
    for attempt in range(retries + 1):
        gw.acquire()
        t0 = time.time()
        try:
            r = urllib.request.Request(gw.base + "/chat/completions", data=data, method="POST", headers={
                "Authorization": "Bearer " + gw.key, "Content-Type": "application/json"})
            d = json.loads(urllib.request.urlopen(r, timeout=timeout).read())
            gw.release(True)
            ch = d["choices"][0]
            msg = ch["message"]
            rec = {"total": time.time() - t0, "ttft": None, "finish_reason": ch.get("finish_reason"),
                   "usage": d.get("usage"), "error": None,
                   "tool_calls": [tc["function"] for tc in (msg.get("tool_calls") or [])]}
            return msg, rec
        except urllib.error.HTTPError as e:
            err = f"HTTP {e.code}: {e.read().decode('utf-8', 'replace')[:300]}"
            gw.release(False)
            if e.code not in (408, 409, 429, 500, 502, 503, 504):
                break
        except Exception as e:  # timeouts, resets
            err = f"{type(e).__name__}: {e}"
            gw.release(False)
        time.sleep(min(60, 2 ** attempt * 2) + random.random() * 2)
    return {"content": "", "tool_calls": None}, {"total": None, "ttft": None, "finish_reason": None,
                                                 "usage": None, "error": err, "tool_calls": []}


__all__ = ["calculator", "fmt", "render_history", "PROMPT_HEAD", "PROMPT_TAIL", "tool_llm", "FACTS"]
