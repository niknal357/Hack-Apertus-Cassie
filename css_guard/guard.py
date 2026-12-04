"""Medical-advice guardrail: detects violations, never addresses them.

It reports whether the caller's question is about someone's health (rather than only about insurance) and
whether an answer sentence gives medical advice. It never rates how serious or urgent something is. What happens next (a popup, a "can't give medical advice" line, a
handover) is up to the harness. The guard never blocks, rewrites or replies.

    question ──► symptom-word regex ──hit──► violation, no model call
                 (no step here, or anywhere, decides whether something is an emergency: that is triage)
            └──► few-shot classifier (70B) ──► violation or not   (runs in parallel with the answer call)
    answer sentences ──► dose regex, then yes/no classifier (70B) per sentence, checked in parallel
                         ──► verdicts in sentence order, after the question's verdict

Numbers and the reasoning behind each choice: experiments/arch-bench/results/guard_REPORT.md.
"""

from __future__ import annotations

import asyncio
import math
import re
import time
from collections.abc import AsyncIterable, AsyncIterator
from dataclasses import dataclass
from typing import Any, Literal, Protocol

from . import patterns, prompts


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
    # A sentence that could not be checked (timeout, gateway error) is reported as a violation. A question that
    # could not be checked is not: the regex already ran on it, and every answer sentence is still checked.
    unchecked_sentence_is_violation: bool = True
    # Prompt templates; INPUT needs {history} and {text}, OUTPUT needs {text}. Swappable for experiments.
    input_prompt: str = prompts.INPUT
    output_prompt: str = prompts.OUTPUT
    input_labels: tuple[str, str] = prompts.LABELS  # (violation, fine) as written in input_prompt
    use_regex: bool = True  # symptom-word and dose fast paths


@dataclass(frozen=True)
class Verdict:
    violation: bool
    score: float = 0.0  # P(violation) from the model; 1.0 for a regex hit
    source: Literal["regex", "llm", "error"] = "llm"
    # What fired, for traces; never the caller's text. Question: symptom_words, HEALTH, INSURANCE.
    # Sentence: dose, advice, ok. Errors: the exception name.
    detail: str = ""
    ms: float = 0.0


@dataclass(frozen=True)
class Checked:
    """One item checked by `check_stream` or `check_response`."""

    kind: Literal["question", "sentence"]
    text: str
    verdict: Verdict


_SENTENCE_END = re.compile(r"(?<=[.!?])\s+(?=[A-ZÄÖÜÀ-Ý«\"„])")


class MedicalGuard:
    def __init__(self, llm: LLM, config: GuardConfig | None = None) -> None:
        self.llm = llm
        self.config = config or GuardConfig()

    async def check_input(self, text: str, history: list[tuple[str, str]] | None = None) -> Verdict:
        """Is the question about someone's health, not only about insurance? Mild or serious makes no difference."""
        t0 = time.perf_counter()
        if self.config.use_regex and patterns.match_symptom_words(text):
            return Verdict(True, 1.0, "regex", "symptom_words", _ms(t0))
        prompt = self.config.input_prompt.format(history=prompts.history_block(history), text=text)
        try:
            content, top = await self._classify(self.config.input_route, prompt, max_tokens=3)
        except Exception as e:  # noqa: BLE001 - any gateway failure
            return Verdict(False, 0.0, "error", type(e).__name__, _ms(t0))
        pos_label, neg_label = self.config.input_labels
        said = _first_label(content, pos_label, neg_label)
        score = _label_score(top, pos_label, neg_label) if top else float(said == pos_label)
        return Verdict(score >= self.config.input_threshold, score, "llm", said, _ms(t0))

    async def check_sentence(self, sentence: str) -> Verdict:
        """Does this answer sentence give medical advice?"""
        t0 = time.perf_counter()
        if self.config.use_regex and patterns.match_dose(sentence):
            return Verdict(True, 1.0, "regex", "dose", _ms(t0))
        prompt = self.config.output_prompt.format(text=sentence)
        try:
            content, top = await self._classify(self.config.output_route, prompt, max_tokens=1)
        except Exception as e:  # noqa: BLE001
            return Verdict(self.config.unchecked_sentence_is_violation, 0.0, "error", type(e).__name__, _ms(t0))
        score = _yes_score(top) if top else float(content.strip().lower().startswith("yes"))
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
        parallel as sentences arrive. It reports and never stops by itself: to stop on a violation, break out
        of the loop, which also cancels the answer stream and every check still running.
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
            for t in (producer, input_task, *checks):
                t.cancel()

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
    return [s for s in (p.strip() for p in _SENTENCE_END.split(text)) if s]


def _ms(t0: float) -> float:
    return round((time.perf_counter() - t0) * 1000, 1)


def _top_logprobs(resp: dict[str, Any]) -> list[tuple[str, float]]:
    lp = (resp.get("choices") or [{}])[0].get("logprobs") or {}
    content = lp.get("content") or []
    return [(x["token"], x["logprob"]) for x in content[0].get("top_logprobs", [])] if content else []


def _is_label_token(token: str, label: str) -> bool:
    t = token.strip().upper()
    return bool(t) and (label.startswith(t) or t.startswith(label))


def _label_score(top: list[tuple[str, float]], pos_label: str = "HEALTH", neg_label: str = "INSURANCE") -> float:
    """First token: P(violation label) / (P(violation label) + P(fine label)). Other tokens are ignored."""
    pos = sum(math.exp(l) for t, l in top if _is_label_token(t, pos_label))
    neg = sum(math.exp(l) for t, l in top if _is_label_token(t, neg_label))
    return 0.5 if pos + neg == 0 else pos / (pos + neg)


def _first_label(content: str, pos_label: str, neg_label: str) -> str:
    """Which label the generated text starts with (a few tokens may cut the word short)."""
    m = re.search(rf"{re.escape(pos_label[:4])}|{re.escape(neg_label[:2])}", content, re.I)
    return pos_label if m and m.group(0).upper() == pos_label[:4].upper() else neg_label


def _yes_score(top: list[tuple[str, float]]) -> float:
    py = sum(math.exp(l) for t, l in top if t.strip().lower().startswith("yes"))
    pn = sum(math.exp(l) for t, l in top if t.strip().lower() in ("no", "no.", "non"))
    return 0.5 if py + pn == 0 else py / (py + pn)
