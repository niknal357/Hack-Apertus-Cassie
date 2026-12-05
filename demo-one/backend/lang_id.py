"""The caller's language, decided from the audio: German, French, Italian or English.

One caller, one conversation, one language. German (every Swiss German dialect and Standard German) is where the
conversation starts and what it falls back to; it leaves German only on clear evidence.

Before, the speech-to-text model picked the language itself, on the first pause of a turn (sometimes one second of
speech), and the rest of the turn was decoded in that language whatever came after. Now the language is its own
decision, made beside the transcription:

  look      Every time the browser sends audio (a snapshot at each pause, always the whole utterance so far), a
            detector listens to all of it. How much a look may decide grows with what it heard:
              short   under 3 s   only a very clear result counts, and never against a settled conversation
              early   from 3 s    the first look that may settle the language
              ten     from 10 s   the second check, with the lowest bar
            The look on the last audio of a turn is the look on the whole utterance.
  turn      The newest look of a turn decides the language the turn is decoded in. If that differs from the
            language an earlier piece was decoded in, the whole utterance is decoded again (main.IncrementalSTT).
            A look counts only if speech-to-text found words in the same audio: noise never moves the language.
  talk      When the next turn starts, the finished turn's language becomes the conversation's. Once a look of
            3 s or more has backed it, the language is settled: "Oui" or "Ja genau" then keep it, and only a
            clear utterance of 3 s or more in another language changes it.

The detector is a small stock Whisper used only for its language token (LANG_ID, default whisper-base): the
speech-to-text model is a Swiss German fine-tune, and its own language scores are the weak part (Swiss German
scores low as "de"). It runs on its own thread while the speech-to-text model encodes the same audio; the
speech-to-text thread waits for it at most DETECTOR_WAIT_S. Without it (LANG_ID=stt, or the model missing)
the speech-to-text model's own scores are used with the same rules.

Thresholds: see NEED below and experiments/lang-id/README.md for the measurements behind them.
"""
from __future__ import annotations

import asyncio
import os
import threading
import time
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass
from typing import Any, Iterable

import numpy as np

SAMPLE_RATE = 16000
N_SAMPLES = 30 * SAMPLE_RATE  # Whisper's window: a look hears at most the first 30 s
LANGS = ("de", "fr", "it", "en")  # the languages the app tells apart; "de" is the fallback
# Whisper has no Swiss German label. It spreads Swiss German over German and its relatives, so these count as German.
GERMAN_FAMILY = ("de", "nl", "lb", "af", "yi")

MIN_S = 1.0     # under one second of audio there is no look at all
EARLY_S = 3.0   # the early look
TEN_S = 10.0    # the 10 s check

# What it takes to leave the conversation's language at a look: the probability the other language needs.
# First key: is the conversation's language settled? None: this look cannot change it.
# Measured with whisper-base (experiments/lang-id/README.md): of 208 Swiss German callers the highest score for
# another language was 0.78 at a look of 3 to 10 s and 0.05 from 10 s on; French, Italian and English callers
# reached 0.69 or more for their own language from 10 s on. Under 3 s the scores are not reliable in either
# direction (one Swiss German clip scored 0.99 Italian at 1.5 s), so the bar is high and such a look never
# moves a settled conversation.
NEED: dict[bool, dict[str, float | None]] = {
    False: {"short": 0.90, "early": 0.85, "ten": 0.60},
    True: {"short": None, "early": 0.90, "ten": 0.75},
}
LEAD = 0.20          # ... and its lead over the conversation's language
GERMAN_EASE = 0.15   # going back to German, the fallback, needs this much less
SURE = 0.90          # a look this clear settles the language even when it was short
TRUST = 0.95         # the confidence reported for a language the layer vouches for (see Conversation.report)
DETECTOR_WAIT_S = 1.5  # the speech-to-text thread waits this long for the detector, then uses its own scores


def stage(heard_s: float) -> str:
    return "short" if heard_s < EARLY_S else "early" if heard_s < TEN_S else "ten"


def four(probs: Iterable[tuple[str, float]] | dict[str, float]) -> dict[str, float]:
    """A detector's probabilities over all its languages -> German (with its relatives), French, Italian, English.
    Not renormalised: what the detector gave to other languages (Basque, Welsh ...) counts for nobody, so an
    unclear clip stays with the fallback."""
    p = dict(probs)
    out = {k: float(p.get(k, 0.0)) for k in LANGS}
    out["de"] = float(sum(p.get(k, 0.0) for k in GERMAN_FAMILY))
    return out


def choose(base: str, settled: bool, st: str, p: dict[str, float]) -> str:
    """The turn's language after a look: `base` (the conversation's language) unless another one is clear."""
    best = max(LANGS, key=lambda k: p.get(k, 0.0))
    need = NEED[settled][st]
    if best == base or need is None:
        return base
    if best == "de":
        need -= GERMAN_EASE
    return best if p[best] >= need and p[best] - p.get(base, 0.0) >= LEAD else base


@dataclass
class Look:
    turn: int
    stage: str               # short | early | ten
    heard_s: float
    probs: dict[str, float]  # four(): de, fr, it, en
    lang: str                # the turn's language after this look
    source: str              # which model looked: the detector's name, or "stt"
    ms: float = 0.0          # the detector's time for this look


class Conversation:
    """The language of one conversation and of its current turn. Thread-safe: looks are worked out on the
    speech-to-text thread, turns begin and looks are accepted on the event loop.

    A look only counts once speech-to-text found words in the audio it looked at (`accept`): a cough that
    sounds French must not move the conversation, also not when the next turn starts while it is still decoded."""

    def __init__(self, start: str = "de"):
        self._lock = threading.Lock()
        self._start = start if start in LANGS else "de"
        self.reset()

    def reset(self) -> None:
        with self._lock:
            self.lang = self._start       # the conversation's language, before the current turn
            self.settled = False          # a look of 3 s or more (or a very clear one) has backed it
            self.turn: int | None = None
            self.turn_lang = self._start  # the language the current turn is decoded in
            self.turn_look: Look | None = None  # the newest accepted look of the current turn

    def begin(self, turn: int) -> None:
        """Audio of `turn` arrived. A new turn makes the finished one's language the conversation's."""
        with self._lock:
            if self.turn is not None and turn <= self.turn:
                return  # the current turn, or late audio of an older one (turn numbers only go up)
            look = self.turn_look
            if look is not None:
                self.lang = self.turn_lang
                top = max(LANGS, key=lambda k: look.probs.get(k, 0.0))
                p = look.probs.get(self.lang, 0.0)
                if (look.stage != "short" and top == self.lang) or p >= SURE:
                    self.settled = True
            self.turn, self.turn_lang, self.turn_look = turn, self.lang, None

    def consider(self, turn: int, heard_s: float, probs: dict[str, float], source: str, ms: float = 0.0) -> Look | None:
        """What a look at `heard_s` seconds of the turn's audio says (`probs`: all the detector's languages).
        Nothing changes until it is accepted. None: the turn is over."""
        with self._lock:
            if turn != self.turn:
                return None
            p = four(probs)
            st = stage(heard_s)
            return Look(turn, st, heard_s, p, choose(self.lang, self.settled, st, p), source, ms)

    def accept(self, look: Look) -> bool:
        """Speech-to-text found words in the audio of this look: it decides the turn's language now."""
        with self._lock:
            if look.turn != self.turn:
                return False
            self.turn_lang, self.turn_look = look.lang, look
            return True

    def decide(self, turn: int, heard_s: float, probs: dict[str, float], source: str, ms: float = 0.0) -> str:
        """`consider` and `accept` in one step."""
        look = self.consider(turn, heard_s, probs, source, ms)
        if look is None:
            return self.turn_language(turn)
        self.accept(look)
        return look.lang

    def turn_language(self, turn: int) -> str:
        """The language `turn` is decoded in when no new look says otherwise."""
        with self._lock:
            return self.turn_lang if turn == self.turn else self.lang

    def state(self) -> tuple[int | None, str, Look | None]:
        with self._lock:
            return self.turn, self.turn_lang, self.turn_look

    def report(self) -> dict[str, Any]:
        """The current turn's language for the engine. `prob` is how much the engine may trust that label
        (css_harness follows a label from 0.7 on for a turn of three words or more, from 0.9 on for a shorter one,
        and otherwise goes by the words, its own reading and the language of the turn before)."""
        with self._lock:
            look, lang = self.turn_look, self.turn_lang
            p = look.probs.get(lang, 0.0) if look else 0.0
            top = max(LANGS, key=lambda k: look.probs.get(k, 0.0)) if look else lang
            if self.settled and lang == self.lang:
                prob = max(p, TRUST)   # the conversation's settled language: "Oui" keeps it
            elif look is not None and lang != self.lang:
                prob = max(p, TRUST)   # this turn's look was clear enough to leave the conversation's language
            elif top != lang:
                prob = p               # another language was ahead, not clearly enough: the engine goes by the words
            else:
                # not backed by a clear look yet. German, the fallback, keeps the 0.8 the harness always got for
                # it; another language (one very clear short look so far) gets less
                prob = max(p, 0.8 if lang == "de" else 0.5)
            return dict(lang=lang, prob=round(min(prob, 1.0), 3), settled=self.settled and lang == self.lang,
                        stage=look.stage if look else "", probs=dict(look.probs) if look else {},
                        source=look.source if look else "")


class PendingLook:
    """One look at one piece of audio. The detector is already running. The language is worked out once, when
    the speech-to-text thread asks for it (`pick`, `pick_tail`) or the event loop does (`language`); it counts
    for the conversation only after `accept` (speech-to-text found words in this audio)."""

    def __init__(self, conv: Conversation, turn: int, heard_s: float, future: Future | None, name: str, full: bool,
                 skip: bool = False):
        self.conv, self.turn, self.heard_s, self.future, self.name = conv, turn, heard_s, future, name
        self.skip = skip  # this audio cannot change the language ("Ja genau" in a settled conversation): no look
        self.full = full  # no detector: decode the whole utterance again, so the speech-to-text model can look at it
        self.dropped: Any = None  # set by the caller: `is_set()` says the transcription is not needed any more
        self._lock = threading.Lock()
        self._lang: str | None = None
        self._look: Look | None = None

    def pick(self, stt_probs: Iterable[tuple[str, float]]) -> str:
        """Called by the speech-to-text backend after its encoder pass over the whole utterance."""
        return self._resolve(dict(stt_probs))

    def pick_tail(self, _stt_probs: Iterable[tuple[str, float]]) -> str:
        """The same for a piece of the utterance: the speech-to-text model's scores describe only that piece."""
        return self._resolve(None)

    def tail(self, head_lang: str, changed: threading.Event):
        """A pick function for the new piece of an utterance whose start was decoded in `head_lang`. If the look
        gives another language, `changed` is set: the piece need not be decoded, the whole utterance is."""
        def pick(stt_probs: Iterable[tuple[str, float]]) -> str:
            lang = self.pick_tail(stt_probs)
            if lang != head_lang:
                changed.set()
            return lang
        return pick

    async def language(self) -> str:
        """The turn's language after this look, from the event loop (waits for the detector, not for a decode)."""
        if self._lang is None and self.future is not None and not self.future.done():
            try:
                await asyncio.wait_for(asyncio.shield(asyncio.wrap_future(self.future)), DETECTOR_WAIT_S)
            except Exception:
                pass
        return self._resolve(None, wait=0.0)

    def accept(self) -> None:
        """Speech-to-text found words in this audio: the look counts."""
        if self._look is not None:
            self.conv.accept(self._look)

    def cancel(self) -> None:
        """The transcription this look belonged to was dropped: a detector run that has not started is not needed."""
        if self.future is not None:
            self.future.cancel()

    def _resolve(self, stt_probs: dict[str, float] | None, wait: float = DETECTOR_WAIT_S) -> str:
        if self._lang is not None:
            return self._lang
        probs, source, ms = None, "", 0.0
        if self.future is not None:  # waited for outside the lock, so `language()` never blocks the event loop on it
            end = time.monotonic() + wait
            while True:
                try:
                    probs, ms = self.future.result(timeout=max(0.0, min(0.05, end - time.monotonic())))
                    source = self.name
                except TimeoutError:
                    if time.monotonic() < end and not (self.dropped is not None and self.dropped.is_set()):
                        continue
                    self.future.cancel()  # too slow, or nobody needs it: not started yet -> never runs
                    print("language: no answer from the detector in time")
                except BaseException as e:  # failed or cancelled: the speech-to-text model's scores, if any
                    print(f"language: detector gave nothing ({type(e).__name__})")
                break
        with self._lock:
            if self._lang is not None:
                return self._lang
            if probs is None and stt_probs and not self.skip:
                probs, source = stt_probs, "stt"
            look = self.conv.consider(self.turn, self.heard_s, probs, source, ms) \
                if probs is not None and self.heard_s >= MIN_S else None
            self._look = look
            self._lang = look.lang if look is not None else self.conv.turn_language(self.turn)
            if look is not None:
                shown = " ".join(f"{k} {look.probs[k]:.2f}" for k in LANGS)
                print(f"language: turn {self.turn}, {look.stage} look at {self.heard_s:.1f}s ({source}, {ms:.0f} ms):"
                      f" {shown} -> {self._lang}")
            return self._lang


# Looks waiting for or running on the detector, over all connections of the process. A look over this gets no
# detector (the speech-to-text model's own scores decide), so a slow detector never piles up audio.
MAX_PENDING = max(1, int(os.environ.get("LANG_ID_MAX_PENDING", "4")))
_PENDING = threading.BoundedSemaphore(MAX_PENDING)


class Layer:
    """The language layer of one connection (one caller): a conversation and the detector that looks for it."""

    def __init__(self, detector: Any = None, pool: ThreadPoolExecutor | None = None, start: str = "de"):
        self.conv = Conversation(start)
        self.detector, self.pool = detector, pool

    def reset(self) -> None:
        self.conv.reset()

    def look(self, turn: int, x: np.ndarray) -> PendingLook:
        """Audio of `turn` arrived (the whole utterance so far): start the detector on it."""
        self.conv.begin(turn)
        heard_s, settled = len(x) / SAMPLE_RATE, self.conv.settled
        st = stage(heard_s)
        future = None
        # no look under one second, and none that could not change anything ("Ja genau" in a settled conversation)
        if self.detector is not None and self.pool is not None and heard_s >= MIN_S and NEED[settled][st] is not None:
            if _PENDING.acquire(blocking=False):
                try:
                    future = self.pool.submit(self._detect, x)
                except BaseException:
                    _PENDING.release()
                    raise
                future.add_done_callback(lambda _f: _PENDING.release())
        _, _, last = self.conv.state()
        # Without a detector only a decode of the whole utterance gives scores for all of it. While the language
        # is open, do that at 3 s, and again at 10 s unless the 3 s look already agreed with the turn's language.
        agreed = last is not None and last.stage != "short" and max(LANGS, key=lambda k: last.probs.get(k, 0.0)) == last.lang
        full = self.detector is None and not settled and heard_s >= EARLY_S and \
            (last is None or (last.stage != st and not agreed))
        return PendingLook(self.conv, turn, heard_s, future, getattr(self.detector, "name", ""), full,
                           skip=NEED[settled][st] is None)

    def _detect(self, x: np.ndarray) -> tuple[dict[str, float], float]:
        t0 = time.time()
        probs = self.detector.probs(x[:N_SAMPLES])
        return probs, (time.time() - t0) * 1000

    def report(self) -> dict[str, Any]:
        return self.conv.report()


# ------------------------------------------------------------------ detectors
class WhisperDetector:
    """A small stock Whisper (MIT), used only for its language token: one encoder pass and one decoder step on
    the CPU. It never transcribes.

    Whisper encodes a 30 s window however short the audio is. Here the window is 10 s for audio up to 9 s and
    the audio plus one second above that: the same scores at a third of the time for most looks (measured on
    CSS and test clips, experiments/lang-id/README.md). No padding at all gave worse scores (a 3 s Valais clip
    fell from 0.97 to 0.29 for German), so the window never goes below 10 s."""

    WINDOW_FRAMES = 1000  # 10 s; the feature extractor gives 100 frames per second

    def __init__(self, size: str = "base"):
        from faster_whisper import WhisperModel
        self.name = f"whisper-{size}"
        self.model = WhisperModel(size, device="cpu", compute_type="int8",
                                  cpu_threads=int(os.environ.get("LANG_ID_THREADS", "4")))
        self.probs(np.zeros(SAMPLE_RATE, np.float32))  # warm-up

    def probs(self, x: np.ndarray) -> dict[str, float]:
        from faster_whisper.audio import pad_or_trim
        m = self.model
        feats = m.feature_extractor(x)[:, :3000]
        feats = pad_or_trim(feats, min(3000, max(self.WINDOW_FRAMES, feats.shape[1] + 100)))
        return {k.strip("<|>"): float(v) for k, v in m.model.detect_language(m.encode(feats))[0]}


DEFAULT = "whisper-base"


def load(name: str | None = None) -> Any:
    """The detector named by LANG_ID: whisper-tiny | whisper-base | whisper-small, or stt / off for none (the
    speech-to-text model's own scores). A detector that cannot be loaded is reported and left out."""
    name = (name or os.environ.get("LANG_ID", "") or DEFAULT).strip().lower()
    if name in ("stt", "off", "none", "0"):
        print("language: no separate detector (LANG_ID); using the speech-to-text model's own language scores")
        return None
    t0 = time.time()
    try:
        det = WhisperDetector(name.removeprefix("whisper-"))
    except Exception as e:
        print(f"language: detector {name} could not be loaded ({e!r:.300}); using the speech-to-text model's own scores")
        return None
    print(f"language: detector {det.name} loaded in {time.time() - t0:.1f}s")
    return det
