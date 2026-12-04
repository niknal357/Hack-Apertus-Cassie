"""The only place where the model writes what the caller hears: an explanation for which no
prepared sentence exists. It writes from source cards only, and every sentence is checked in code.

Ported from local-model-harness (branch harness-foundation):
- agent/ground.py: BEFORE trusting an answer, ask the 70B, without showing any draft, whether the
  question can be answered from the given text at all (SQuAD 2.0: 64.8 -> 74.5). Here: "no" means
  no answer is spoken and the turn becomes a handover with "no reliable source".
- no harness system prompt: the instructions are in the user message.
From harness/ in this repo: whole cards are shown, and a citation must name a card that was shown.
"""

from __future__ import annotations

import asyncio
import re
from collections.abc import AsyncIterator, Awaitable, Callable
from typing import Any

from . import checker, guards, sanitize
from .state import Sentence

LANG_NAME = {"de": "Standard German (Hochdeutsch, Sie-form, Swiss spelling with ss instead of ß)", "fr": "French (vous)",
             "en": "English", "it": "Italian"}

GATE_PROMPT = """<cards>
{cards}
</cards>

<question>
{question}
</question>

Can the question be answered from the information given in the cards, either because they state the answer or because the answer can be worked out from them? Reply with yes or no only."""

WRITE_PROMPT = """You are the voice assistant of a Swiss health insurer on the phone. Answer the customer's question using ONLY the source cards below.

SOURCE CARDS:
{cards}

CUSTOMER: {question}

Write the spoken answer in {language}. Rules:
- {n} short sentences, one per line. Plain spoken text: no lists, no markdown, no headings.
- End every line with the id of the card it comes from in square brackets, like this: [{example_id}]
- Use only facts and numbers that are in the cards. Write amounts as digits followed by the currency word, for example "700 Franken".
- Do not recommend a deductible, an insurance model or an insurer. Give no medical advice. Do not promise that the insurer pays.
- If the cards do not answer the question, write exactly: NO_ANSWER

ANSWER:"""

REPAIR_PROMPT = """SOURCE CARD [{id}]:
{card}

This sentence was written for a customer but failed a check ({reason}):
{sentence}

Rewrite it in {language} as ONE short spoken sentence that uses only facts and numbers from the card. Output only the sentence. If that is not possible, write exactly: NO_ANSWER"""

_LINE = re.compile(r"^\s*(?:[-*•]\s*|\d+[.)]\s+)?(.*?)\s*(?:\[([^\]\s]+)\])?\s*$")
_WORD = re.compile(r"[^\W\d_]{5,}")


def show_cards(cards: list) -> str:
    return "\n\n".join(f"[{c.id}] {c.title}" + (f" (as of {c.as_of})" if c.as_of else "") + f"\n{c.text}" for c in cards)


def parse_yes(reply: str) -> bool | None:
    m = re.search(r"[^\W\d_]+", reply or "")
    if not m:
        return None
    w = m.group(0).lower()
    if w in ("yes", "ja", "oui", "si", "sì"):
        return True
    if w in ("no", "nein", "non"):
        return False
    return None


def overlap(sentence: str, card_text: str) -> float:
    """Share of the sentence's content words that also occur in the card (first 5 letters compared)."""
    words = {w.lower()[:5] for w in _WORD.findall(sentence)}
    if not words:
        return 1.0
    body = {w.lower()[:5] for w in _WORD.findall(card_text)}
    return len(words & body) / len(words)


def check_written(text: str, card: Any | None, lang: str) -> dict[str, bool]:
    if card is None:
        return {"source": False}
    body = f"{card.title}\n{card.text}"
    res = {"source": True, "digits": sanitize.number_words(text) == text}  # amounts must be digits, never words
    res.update(checker.check_sentence(text, lang, checker.numbers(body), all_numbers=True,
                                      wrong_language=guards.wrong_language))
    res["length"] = len(text.split()) <= 40
    if card.lang == lang:
        res["grounded"] = overlap(text, body) >= 0.4
    return res


def _attribute(text: str, cited: str | None, cards: list) -> Any | None:
    by_id = {c.id: c for c in cards}
    if cited and cited in by_id:
        return by_id[cited]
    if cited:  # an id that was never shown
        return None
    nums = checker.numbers(text)
    for c in cards:  # no id given: the first shown card that contains all its numbers
        if nums <= checker.numbers(f"{c.title}\n{c.text}"):
            return c
    return None


Chat = Callable[..., Awaitable[str]]
Stream = Callable[..., AsyncIterator[str]]


async def gate(chat: Chat, question: str, cards: list) -> bool:
    """False only on a clear "no". Errors and unclear replies let the answer through (the checks still apply)."""
    try:
        reply = await chat([{"role": "user", "content": GATE_PROMPT.format(cards=show_cards(cards), question=question)}],
                           temperature=0, max_tokens=4)
    except asyncio.CancelledError:
        raise
    except Exception:
        return True
    return parse_yes(reply) is not False


async def write(chat: Chat, stream: Stream, question: str, cards: list, lang: str, detail: str,
                use_gate: bool = True) -> AsyncIterator[tuple[Sentence | None, dict[str, bool]]]:
    """Yields (checked sentence, its checks). A failed sentence gets one repair; if that fails too it is
    yielded as (None, checks) so the turn can report it. Yields nothing at all when the gate says no."""
    gate_task = asyncio.ensure_future(gate(chat, question, cards)) if use_gate else None
    n = {"fast": "1 or 2", "simple": "2 to 4 very simple", "normal": "2 to 4"}.get(detail, "2 to 4")
    prompt = WRITE_PROMPT.format(cards=show_cards(cards), question=question, language=LANG_NAME.get(lang, "German"),
                                 n=n, example_id=cards[0].id)
    buf = ""
    count = 0
    try:
        async def lines() -> AsyncIterator[str]:
            nonlocal buf
            async for delta in stream([{"role": "user", "content": prompt}], temperature=0, max_tokens=260):
                buf += delta
                while "\n" in buf:
                    line, buf = buf.split("\n", 1)
                    if line.strip():
                        yield line
            if buf.strip():
                yield buf

        async for line in lines():
            if "NO_ANSWER" in line:
                break
            if gate_task is not None:
                if not await gate_task:
                    return
                gate_task = None
            m = _LINE.match(line)
            text, cited = (m.group(1), m.group(2)) if m else (line.strip(), None)
            text = sanitize.amount_formats(re.sub(r"\s*\[[^\]\s]+\]", "", text).strip().strip('"'))  # "1'000" -> "1000"
            if not text or count >= 5:
                continue
            for sent in checker.split_sentences(text) or [text]:
                card = _attribute(sent, cited, cards)
                checks = check_written(sent, card, lang)
                if not all(checks.values()) and card is not None:
                    reason = ", ".join(k for k, v in checks.items() if not v)
                    try:
                        fixed = (await chat([{"role": "user", "content": REPAIR_PROMPT.format(
                            id=card.id, card=card.text, reason=reason, sentence=sent,
                            language=LANG_NAME.get(lang, "German"))}], temperature=0, max_tokens=90)).strip()
                    except asyncio.CancelledError:
                        raise
                    except Exception:
                        fixed = ""
                    fixed = sanitize.amount_formats(re.sub(r"\s*\[[^\]\s]+\]", "", fixed.split("\n")[0]).strip().strip('"'))
                    if fixed and "NO_ANSWER" not in fixed:
                        again = check_written(fixed, card, lang)
                        if all(again.values()):
                            sent, checks = fixed, {**again, "repaired": True}
                if all(v for k, v in checks.items() if k != "repaired") and card is not None:
                    count += 1
                    yield Sentence(sent, source_ids=(card.id,), kind="written"), checks
                else:
                    yield None, checks
    finally:
        if gate_task is not None:
            gate_task.cancel()
