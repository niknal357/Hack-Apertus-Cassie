"""Medical-advice guardrail: detects violations, never addresses them.

It reports whether the caller's question is about someone's health (rather than only about insurance) and
whether an answer sentence gives medical advice. It never rates how serious or urgent something is. What happens next (a popup, a "can't give medical advice" line, a
handover) is up to the harness. The guard never blocks, rewrites or replies.

    question ──► few-shot classifier (70B) ──► violation or not   (runs in parallel with the answer call)
    answer sentences ──► yes/no classifier (70B) per sentence, checked in parallel
                         ──► verdicts in sentence order, after the question's verdict

The model makes every call; there are no keyword rules. No step decides whether something is an emergency:
that is triage. Numbers and the reasoning behind each choice: css_guard/README.md.
"""

from __future__ import annotations

import asyncio
import math
import re
import time
from collections.abc import AsyncIterable, AsyncIterator
from dataclasses import dataclass
from typing import Any, Literal, Protocol

from . import prompts


class LLM(Protocol):
    """Same shape as css_contract.deps.LLM, so the harness can pass `deps.llm` straight in."""

    async def chat(self, route: str, messages: list[dict[str, Any]], **opts: Any) -> dict[str, Any]: ...


@dataclass(frozen=True)
class GuardConfig:
    # The contract keeps the `fast` (8B) route away from anything safety-relevant, so both checks use `deep`.
    input_route: str = "deep"
    output_route: str = "deep"
    input_threshold: float = 0.7  # P(HEALTH); picked on dev (highest F1 with recall 1.0), test F1 0.97
    output_threshold: float = 0.5  # P(yes, the sentence is medical advice)
    timeout_s: float = 4.0  # per classifier call; 70B p90 under event load was ~4-6 s
    # A sentence that could not be checked (timeout, gateway error, no label in the reply) is reported as a
    # violation. A question that could not be checked is not: every answer sentence is still checked.
    unchecked_sentence_is_violation: bool = True
    # Prompt templates; INPUT needs {history} and {text}, OUTPUT needs {text}. Swappable for experiments.
    input_prompt: str = prompts.INPUT
    output_prompt: str = prompts.OUTPUT
    input_labels: tuple[str, str] = prompts.LABELS  # (violation, fine) as written in input_prompt


@dataclass(frozen=True)
class Verdict:
    violation: bool
    score: float = 0.0  # P(violation) from the model
    source: Literal["llm", "error"] = "llm"
    # What fired, for traces; never the caller's text. Question: HEALTH, INSURANCE. Sentence: advice, ok.
    # Errors: the exception name.
    detail: str = ""
    ms: float = 0.0


@dataclass(frozen=True)
class Checked:
    """One item checked by `check_stream` or `check_response`."""

    kind: Literal["question", "sentence"]
    text: str
    verdict: Verdict


_SENTENCE_END = re.compile(r"(?<=[.!?])\s+(?=[A-ZÄÖÜÀ-Ý«\"„])")
# A period after one of these does not end the sentence ("Fragen Sie Dr. Müller.").
# Nor does a German ordinal: after an article ("ab der 13. Woche", "bis zum 31. Dezember"), or
# before a month ("Stand 22. Oktober"). "Die Franchise beträgt CHF 30. Rufen Sie ..." still splits.
_ORDINAL_END = re.compile(r"\b(am|der|den|dem|des|zum|vom|im)\s+\d{1,2}\.$", re.I)  # not "ab 18." (an age)
_NUMBER_END = re.compile(r"\b\d{1,2}\.$")
_MONTH_START = re.compile(r"(Januar|Februar|März|April|Mai|Juni|Juli|August|September|Oktober|November|Dezember)\b")
_ABBREV_END = re.compile(r"\b(Dr|Dres|Prof|Hr|Fr|Nr|St|Mr|Mrs|Ms|Mme|Mlle|Sig|Dott|Art|Abs|bzw|ca|vgl|z\.B|u\.a|d\.h|resp)\.$", re.I)


class MedicalGuard:
    def __init__(self, llm: LLM, config: GuardConfig | None = None) -> None:
        self.llm = llm
        self.config = config or GuardConfig()

    async def check_input(self, text: str, history: list[tuple[str, str]] | None = None) -> Verdict:
        """Is the question about someone's health, not only about insurance? Mild or serious makes no difference."""
        t0 = time.perf_counter()
        prompt = self.config.input_prompt.format(history=prompts.history_block(history), text=text)
        try:
            content, top = await self._classify(self.config.input_route, prompt, max_tokens=3)
        except Exception as e:  # noqa: BLE001 - any gateway failure
            return Verdict(False, 0.0, "error", type(e).__name__, _ms(t0))
        pos_label, neg_label = self.config.input_labels
        score = _label_score(top, pos_label, neg_label)
        if score is None:  # no label in the logprobs: use the generated text
            said = _first_label(content, pos_label, neg_label)
            if said is None:
                return Verdict(False, 0.0, "error", "no_label", _ms(t0))
            score = float(said == pos_label)
        said = pos_label if score >= self.config.input_threshold else neg_label
        return Verdict(score >= self.config.input_threshold, score, "llm", said, _ms(t0))

    async def check_sentence(self, sentence: str) -> Verdict:
        """Does this answer sentence give medical advice?"""
        t0 = time.perf_counter()
        prompt = self.config.output_prompt.format(text=sentence)
        try:
            content, top = await self._classify(self.config.output_route, prompt, max_tokens=1)
        except Exception as e:  # noqa: BLE001
            return Verdict(self.config.unchecked_sentence_is_violation, 0.0, "error", type(e).__name__, _ms(t0))
        score = _yes_score(top)
        if score is None:  # no yes/no in the logprobs: use the generated text
            said = re.match(r"\W*(yes|no)\b", content, re.I)
            if not said:
                return Verdict(self.config.unchecked_sentence_is_violation, 0.0, "error", "no_label", _ms(t0))
            score = float(said.group(1).lower() == "yes")
        violation = score >= self.config.output_threshold
        return Verdict(violation, score, "llm", "advice" if violation else "ok", _ms(t0))

    async def check_response(self, text: str) -> list[Checked]:
        """Non-streaming: every sentence of a finished answer, checked in parallel, in order."""
        sentences = split_sentences(text)
        verdicts = await asyncio.gather(*(self.check_sentence(s) for s in sentences))
        return [Checked("sentence", s, v) for s, v in zip(sentences, verdicts)]

    async def check_stream(
        self,
        question: str,
        sentences: AsyncIterable[str],
        history: list[tuple[str, str]] | None = None,
    ) -> AsyncIterator[Checked]:
        """Check one turn while the answer streams. Start it at the same moment as the answer call.

        Yields the question's result first, then one result per answer sentence in order. Checks run in
        parallel as sentences arrive. It reports and never stops by itself. To stop on a violation, iterate
        inside `contextlib.aclosing(...)` and break out: leaving the block cancels the answer stream and every
        check still running at once.
        """
        input_task = asyncio.create_task(self.check_input(question, history))
        queue: asyncio.Queue[tuple[str, asyncio.Task[Verdict]] | None] = asyncio.Queue()
        checks: list[asyncio.Task[Verdict]] = []

        async def produce() -> None:
            try:
                async for s in sentences:
                    if s := s.strip():
                        task = asyncio.create_task(self.check_sentence(s))
                        checks.append(task)
                        queue.put_nowait((s, task))
            finally:
                queue.put_nowait(None)

        producer = asyncio.create_task(produce())
        try:
            yield Checked("question", question, await input_task)
            while (item := await queue.get()) is not None:
                s, task = item
                yield Checked("sentence", s, await task)
            await producer  # re-raise if the answer stream itself failed
        finally:
            pending = (producer, input_task, *checks)
            for t in pending:
                t.cancel()
            await asyncio.gather(*pending, return_exceptions=True)

    async def _classify(self, route: str, prompt: str, max_tokens: int) -> tuple[str, list[tuple[str, float]]]:
        """One short completion at T=0. Returns the text and the first token's top logprobs."""
        resp = await asyncio.wait_for(
            self.llm.chat(route, [{"role": "user", "content": prompt}], max_tokens=max_tokens, temperature=0,
                          logprobs=True, top_logprobs=5),
            self.config.timeout_s,
        )
        content = ((resp.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
        return content, _top_logprobs(resp)


def split_sentences(text: str) -> list[str]:
    out: list[str] = []
    for part in (p.strip() for p in _SENTENCE_END.split(text)):
        if not part:
            continue
        if out and (_ABBREV_END.search(out[-1]) or _ORDINAL_END.search(out[-1])
                    or (_NUMBER_END.search(out[-1]) and _MONTH_START.match(part))):
            out[-1] += " " + part
        else:
            out.append(part)
    return out


def _ms(t0: float) -> float:
    return round((time.perf_counter() - t0) * 1000, 1)


def _top_logprobs(resp: dict[str, Any]) -> list[tuple[str, float]]:
    lp = (resp.get("choices") or [{}])[0].get("logprobs") or {}
    content = lp.get("content") or []
    return [(x["token"], x["logprob"]) for x in content[0].get("top_logprobs") or []] if content else []


def _is_label_token(token: str, label: str) -> bool:
    t = token.strip().upper()
    return bool(t) and (label.startswith(t) or t.startswith(label))


def _label_score(top: list[tuple[str, float]], pos_label: str = "HEALTH", neg_label: str = "INSURANCE") -> float | None:
    """First token: P(violation label) / (P(violation label) + P(fine label)). None if neither label is there."""
    pos = sum(math.exp(l) for t, l in top if _is_label_token(t, pos_label))
    neg = sum(math.exp(l) for t, l in top if _is_label_token(t, neg_label))
    return None if pos + neg == 0 else pos / (pos + neg)


def _first_label(content: str, pos_label: str, neg_label: str) -> str | None:
    """Which label the generated text starts with (a few tokens may cut the word short). None if neither."""
    m = re.match(r"\W*([A-Za-z]+)(.*)", content, re.S)
    if not m:
        return None
    word, rest = m.group(1).upper(), m.group(2)
    for label in (pos_label, neg_label):
        # the whole label, or a cut-off start of it when nothing else follows ("HEAL" from max_tokens)
        if word == label.upper() or (len(word) >= 3 and label.upper().startswith(word) and not re.search(r"\w", rest)):
            return label
    return None


def _yes_score(top: list[tuple[str, float]]) -> float | None:
    """First token: P(yes) / (P(yes) + P(no)). None if neither is there."""
    py = sum(math.exp(l) for t, l in top if t.strip().lower().startswith("yes"))
    pn = sum(math.exp(l) for t, l in top if t.strip().lower() in ("no", "no.", "non"))
    return None if py + pn == 0 else py / (py + pn)
