#!/usr/bin/env python3
"""Checks the word times of css_voice.py on sounds made here (no css-tts needed).

    python src/mycss-mock/scripts/test_css_voice.py
"""

from __future__ import annotations

import math
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import css_voice  # noqa: E402

RATE = 24000


def tone(seconds: float) -> bytes:
    return b"".join(struct.pack("<h", int(8000 * math.sin(i / 12))) for i in range(round(seconds * RATE)))


def quiet(seconds: float) -> bytes:
    return b"\x00\x00" * round(seconds * RATE)


def test_every_word_has_a_time_in_order_and_inside_the_sound() -> None:
    pcm = tone(2.0)
    words = "Vom Rest zahlen Sie zehn Prozent.".split()
    times = css_voice.word_times(pcm, RATE, words)
    assert len(times) == len(words)
    assert times[0][0] == 0.0 and abs(times[-1][1] - 2.0) < 0.01
    assert all(a <= b for a, b in times) and all(times[i][1] <= times[i + 1][0] + 1e-6 for i in range(len(times) - 1))


def test_a_comma_is_put_where_the_voice_pauses() -> None:
    # "aa," ends at 0.5 s, the voice goes on at 0.8 s: by letters alone the comma would be at about 0.9 s
    pcm = tone(0.5) + quiet(0.3) + tone(2.0)
    words = "Nehmen wir an, Ihre Franchise ist dreihundert Franken.".split()
    times = css_voice.word_times(pcm, RATE, words)
    assert abs(times[2][1] - 0.5) < 0.03, times[2]  # "an," ends with the first stretch of sound
    assert abs(times[3][0] - 0.8) < 0.03, times[3]  # "Ihre" starts after the pause


def test_a_pause_belongs_to_the_comma_it_is_nearest_to() -> None:
    # the voice runs over the first comma and pauses at the second: the first comma must not take that pause
    pcm = tone(2.0) + quiet(0.3) + tone(1.0)
    words = "Eins zwei, drei vier fünf sechs, sieben acht neun.".split()
    times = css_voice.word_times(pcm, RATE, words)
    assert abs(times[5][1] - 2.0) < 0.03, times[5]  # "sechs," ends at the pause
    assert abs(times[6][0] - 2.3) < 0.03, times[6]
    assert times[1][1] < 1.0  # "zwei," is early in the first stretch, not at the pause


def test_an_amount_takes_the_time_of_the_words_it_is_read_as() -> None:
    assert css_voice.weight("850") > css_voice.weight("zahlen")  # "achthundertfünfzig"
    assert css_voice.weight("CHF") == css_voice.weight("Franken")
    words = "Sie zahlen CHF 850 selber.".split()
    times = css_voice.word_times(tone(3.0), RATE, words)
    assert times[3][1] - times[3][0] > times[1][1] - times[1][0]


def test_silence_around_a_sentence_is_cut_off() -> None:
    cut = css_voice.trimmed(quiet(0.4) + tone(1.0) + quiet(0.6), RATE)
    assert abs(len(cut) / 2 / RATE - (1.0 + 2 * css_voice.EDGE)) < 0.03
    assert css_voice.trimmed(quiet(1.0), RATE) == b""


if __name__ == "__main__":
    for name, check in list(globals().items()):
        if name.startswith("test_"):
            check()
    print("css_voice: ok")
