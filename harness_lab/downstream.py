"""Downstream simulator: translator + TTS + player, and the frontend's voice-activity barge-in.

- Consumes `Say` in order. Each sentence becomes ready `translate_ms + tts_first_ms` after it arrived
  (translation is skipped for Standard-German/French output when no dialect is set); preparation runs
  in parallel with playback of earlier sentences, as in the real pipeline.
- Plays at speaking rate (syllables/s), word by word, and feeds `Playback(started/progress/finished/
  interrupted)` back to the harness with `heard_text` = the words the caller actually heard.
- `Cancel(turn_id, from_seq)` drops queued sentences of that turn with seq >= from_seq and stops the one
  playing if it is covered.
- A real barge-in (`interrupt()`) stops the sentence that is playing and holds the queue while the caller
  speaks (`resume()` after their final). The player does NOT clear the queue itself: sentences the harness
  did not cancel play afterwards and are flagged `stale` (contract clarification 9).
"""

from __future__ import annotations

import asyncio
import re
from collections import deque
from dataclasses import dataclass, field
from typing import Any, Awaitable, Callable

from css_contract import Playback, Say


@dataclass
class LatencyModel:
    translate_base_ms: int = 220  # Swiss German translator (dialect output) per sentence
    translate_per_word_ms: int = 12
    tts_first_ms: int = 280  # time to first audio chunk
    syllables_per_s: float = 4.6  # TTS speaking rate
    progress_every_words: int = 3

    def prep_ms(self, say: Say, dialect: str | None) -> int:
        words = len(say.text.split())
        tr = self.translate_base_ms + self.translate_per_word_ms * words if dialect else 0
        return tr + self.tts_first_ms

    def word_ms(self, word: str) -> int:
        syl = max(1, len(re.findall(r"[aeiouyäöüéèàâ]+", word.lower())))
        digits = len(re.findall(r"\d", word))  # numbers are spoken as several words
        syl += digits * 2 if digits else 0
        pause = 180 if word.endswith((".", "?", "!", ":")) else 90 if word.endswith(",") else 0
        return int(1000 * syl / self.syllables_per_s) + pause


@dataclass
class Item:
    say: Say
    arrived_ms: int
    ready_ms: int
    stale: bool = False


@dataclass
class PlayerState:
    playing: Item | None = None
    heard_words: list[str] = field(default_factory=list)
    paused: bool = False


class Player:
    def __init__(self, *, feed: Callable[[Any], Awaitable[None]], log: Callable[..., None],
                 now_ms: Callable[[], int], speed: float = 1.0, dialect: str | None = None,
                 latency: LatencyModel | None = None):
        self.feed, self.log, self.now_ms, self.speed = feed, log, now_ms, speed
        self.dialect = dialect
        self.lat = latency or LatencyModel()
        self.queue: deque[Item] = deque()
        self.state = PlayerState()
        self.cancelled: dict[int, int] = {}  # turn_id -> from_seq
        self.barged_turns: set[int] = set()
        self.hold_gen = 0  # bumped by every interrupt(); only the newest hold may resume
        self.heard_by_turn: dict[int, list[str]] = {}
        self._wake = asyncio.Event()
        self._stop_current = asyncio.Event()
        self._stop_reason = ""
        self._idle = asyncio.Event()
        self._idle.set()
        self._closed = False
        self.word_listeners: list[Callable[[int, int, str], None]] = []  # (turn_id, n_heard_in_turn, word)

    # ---------------------------------------------------------------- inputs from the harness
    def enqueue(self, say: Say) -> None:
        now = self.now_ms()
        item = Item(say, now, now + int(self.lat.prep_ms(say, self.dialect) / self.speed))
        if say.turn_id in self.barged_turns:
            item.stale = True
        self.queue.append(item)
        self._idle.clear()
        self._wake.set()

    def cancel(self, turn_id: int, from_seq: int) -> None:
        self.cancelled[turn_id] = min(from_seq, self.cancelled.get(turn_id, from_seq))
        dropped = [i for i in self.queue if i.say.turn_id == turn_id and i.say.seq >= from_seq]
        for i in dropped:
            self.queue.remove(i)
            self.log("player", "dropped", turn_id=turn_id, say_seq=i.say.seq, reason="cancel")
        p = self.state.playing
        if p and p.say.turn_id == turn_id and p.say.seq >= from_seq:
            self._stop_reason = "cancel"
            self._stop_current.set()
        self._check_idle()

    # ---------------------------------------------------------------- inputs from the caller (frontend VAD)
    def interrupt(self) -> int | None:
        """Real speech detected while the bot speaks. Returns the turn that was cut, if any."""
        self.state.paused = True
        self.hold_gen += 1
        p = self.state.playing
        if p:
            self.barged_turns.add(p.say.turn_id)
            p.stale = True
            for i in self.queue:
                if i.say.turn_id == p.say.turn_id:
                    i.stale = True
            self._stop_reason = "barge_in"
            self._stop_current.set()
            return p.say.turn_id
        # nothing playing, but queued sentences of an earlier turn are now stale
        turns = {i.say.turn_id for i in self.queue}
        for t in turns:
            self.barged_turns.add(t)
        for i in self.queue:
            i.stale = True
        return self.queue[0].say.turn_id if self.queue else None

    def resume(self) -> None:
        self.state.paused = False
        self._wake.set()

    def is_busy(self) -> bool:
        return self.state.playing is not None or bool(self.queue)

    async def wait_idle(self) -> None:
        await self._idle.wait()

    def close(self) -> None:
        self._closed = True
        self._wake.set()

    # ---------------------------------------------------------------- playback loop
    def _check_idle(self) -> None:
        if self.state.playing is None and not self.queue:
            self._idle.set()

    async def _sleep(self, ms: float) -> None:
        if ms > 0:
            await asyncio.sleep(ms / 1000 / self.speed)

    async def run(self) -> None:
        while not self._closed:
            if not self.queue or self.state.paused:
                self._check_idle()
                self._wake.clear()
                await self._wake.wait()
                continue
            item = self.queue.popleft()
            s = item.say
            if s.turn_id in self.cancelled and s.seq >= self.cancelled[s.turn_id]:
                self.log("player", "dropped", turn_id=s.turn_id, say_seq=s.seq, reason="cancel")
                continue
            self.state.playing = item
            self._stop_current.clear()
            wait = item.ready_ms - self.now_ms()
            if wait > 0:  # ready_ms is already scaled to real time; a barge-in or Cancel ends the wait
                try:
                    await asyncio.wait_for(self._stop_current.wait(), wait / 1000)
                except TimeoutError:
                    pass
            if self.state.paused or self._stop_current.is_set() or (
                    s.turn_id in self.cancelled and s.seq >= self.cancelled[s.turn_id]):
                # cut before the first word was audible: like any interrupted sentence it is gone
                if not (s.turn_id in self.cancelled and s.seq >= self.cancelled[s.turn_id]):
                    self.log("player", "interrupted", turn_id=s.turn_id, say_seq=s.seq, heard_text="",
                             reason="barge_in_before_audio", unheard=s.text)
                    await self.feed(Playback(s.turn_id, s.seq, "interrupted", "", self.now_ms()))
                self.state.playing = None
                self._check_idle()
                continue
            await self._play(item)
            self.state.playing = None
            self._check_idle()

    async def _play(self, item: Item) -> None:
        s = item.say
        words = s.text.split()
        heard: list[str] = []
        self.log("player", "started", turn_id=s.turn_id, say_seq=s.seq, stale=item.stale, text=s.text,
                 queued_ms=self.now_ms() - item.arrived_ms)
        await self.feed(Playback(s.turn_id, s.seq, "started", "", self.now_ms()))
        turn_heard = self.heard_by_turn.setdefault(s.turn_id, [])
        for i, w in enumerate(words):
            try:
                await asyncio.wait_for(self._stop_current.wait(), self.lat.word_ms(w) / 1000 / self.speed)
            except TimeoutError:
                pass
            if self._stop_current.is_set():
                reason = self._stop_reason
                self.log("player", "interrupted", turn_id=s.turn_id, say_seq=s.seq, heard_text=" ".join(heard),
                         reason=reason, unheard=" ".join(words[i:]))
                await self.feed(Playback(s.turn_id, s.seq, "interrupted", " ".join(heard), self.now_ms()))
                return
            heard.append(w)
            turn_heard.append(w)
            for cb in self.word_listeners:
                cb(s.turn_id, len(turn_heard), w)
            if (i + 1) % self.lat.progress_every_words == 0 and i + 1 < len(words):
                await self.feed(Playback(s.turn_id, s.seq, "progress", " ".join(heard), self.now_ms()))
        self.log("player", "finished", turn_id=s.turn_id, say_seq=s.seq)
        await self.feed(Playback(s.turn_id, s.seq, "finished", " ".join(heard), self.now_ms()))
