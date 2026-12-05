#!/usr/bin/env python3
"""Renders Cassie's welcome with the project's voice and writes its captions and figure marks.

The welcome is what the voice agent says when it opens: a greeting, then one worked
example (test question 2 of the challenge: a deductible of CHF 300 and a bill of
CHF 1'000) during which the orb turns into figures. It is a stand-in for the real
voice and the real answers: it lets us see how the orb, the captions and the figures
behave while something is spoken. Voice: css-tts, the project's Qwen3-TTS voice clone
(see css-tts/ and NOTICE.md), reading Zurich German.

Writes, next to the element's sources:
  welcome.mp3   the spoken welcome (mono, 24 kHz)
  welcome.ts    the same words in groups of two or three, with the second each group
                starts, and the second each figure is due

A mark in square brackets, such as [bill], names the figure the orb turns into just
before the word that follows it; [orb] turns it back. What each name shows is in
speech/welcome-figures.ts, and that file's test checks the two against each other.

The voice is spoken sentence by sentence, so every sentence starts at a known second.
Within a sentence css-tts does not tell when a word is said: the pauses of the voice are
matched to the commas and the rest is shared out by the words' length (css_voice.py).

Needs: css-tts running (its address in TTS_URL, default http://127.0.0.1:8020) and ffmpeg
on the PATH. Run from anywhere:

    TTS_URL=https://<address of css-tts> python src/mycss-mock/scripts/make-welcome.py
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "projects" / "voicebot-element" / "src" / "app" / "speech"

DIALECT = "zh"
LANG = "gsw-CH"
SCRIPT = (
    "Grüezi, ich bin Cassie, Ihri KI-Assistäntin vo de CSS. "
    "Ich zeig Ihne churz, wie ich öppis erkläre. "
    "Nämed mer aa, [deductible] Ihri Franchise isch drühundert Franke, "
    "und Si überchömed [bill] e Arztrechnig über tuusig Franke. "
    "[first] Zerscht zahled Si d Franchise, also drühundert Franke. "
    "Vom Räscht zahled Si [share] zäh Prozänt Selbstbehalt. "
    "[second] Das sind sibezg Franke. "
    "[third] Di übrige sächshundertdriissg Franke übernimmt d CSS. "
    "[total] Si zahled also drühundertsibezg Franke sälber. "
    "[limit] De Selbstbehalt isch für Erwachseni begränzt, uf höchschtens sibehundert Franke pro Jahr. "
    "[orb] Wie chan ich Ihne hälfe?"
)
MARK = re.compile(r"\[([a-z]+)\]")
# The words alone, as they are spoken and shown.
TEXT = " ".join(MARK.sub(" ", SCRIPT).split())
# The orb needs a moment to change: a figure sets off this long before its word.
MARK_LEAD = 0.35
# The voice of css-tts that reads it (css-tts/voices/): named, so that every machine gives the same voice.
VOICE = "css-lu"
# The same seed gives the same recording again; another one gives another reading.
SEED = 1
# A sentence read faster or slower than this (letters per second) was misread: try the next seed.
PACE = (6.0, 24.0)
# Seconds of silence between sentences, and the most words shown at once.
SENTENCE_PAUSE = 0.55
MAX_WORDS = 3
CLAUSE_END = ",.;:?!"
BITRATE = "40k"

sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[2] / "demo-one" / "backend"))


def for_voice(sentence: str) -> str:
    """The sentence as the voice gets it: the spellings the live prototype sends it too (bridge.CssTTS.spoken),
    such as the "ch" it would otherwise read the Standard German way. Nobody sees this spelling."""
    import dialect as voice_spelling  # demo-one/backend/dialect.py

    return voice_spelling.for_voice(voice_spelling.spell_numbers(sentence, DIALECT), DIALECT)


def sentence_sound(sentence: str, seed: int) -> tuple[bytes, int]:
    """One sentence as the voice reads it, without the silence around it."""
    import css_voice

    letters = sum(1 for c in sentence if c.isalnum())
    for attempt in range(4):
        pcm, rate = css_voice.speak(for_voice(sentence), seed=seed + 100 * attempt, voice=VOICE)
        pcm = css_voice.trimmed(pcm, rate)
        seconds = len(pcm) / 2 / rate
        if seconds and PACE[0] <= letters / seconds <= PACE[1]:
            return pcm, rate
    raise SystemExit(f"The voice does not read this sentence at a believable pace: {sentence!r}")


def synthesize(text: str = TEXT, seed: int = SEED) -> tuple[bytes, int, list[tuple[float, float]]]:
    """Returns the audio (16-bit mono PCM), its sample rate, and (start, end) seconds of every word."""
    import css_voice

    pcm = b""
    rate = 0
    words: list[tuple[float, float]] = []
    for sentence in re.split(r"(?<=[.!?])\s+", text.strip()):
        sound, this_rate = sentence_sound(sentence, seed)
        if rate and this_rate != rate:
            raise SystemExit(f"css-tts changed its sample rate from {rate} to {this_rate} Hz between two sentences.")
        rate = this_rate
        if pcm:
            pcm += b"\x00\x00" * round(SENTENCE_PAUSE * rate)
        begin = len(pcm) / 2 / rate
        words += [(begin + start, begin + end) for start, end in css_voice.word_times(sound, rate, sentence.split())]
        pcm += sound
    return pcm, rate, words


def splits(count: int, groups: int) -> list[tuple[int, ...]]:
    """Every way to cut `count` words into `groups` runs of 1 to MAX_WORDS words."""
    if groups == 1:
        return [(count,)] if 1 <= count <= MAX_WORDS else []
    return [
        (first, *rest)
        for first in range(1, MAX_WORDS + 1)
        for rest in splits(count - first, groups - 1)
    ]


def shown(clause: list[int], sizes: tuple[int, ...], words: list[tuple[float, float]], end: float) -> list[float]:
    """Seconds each caption of this split stays up: until the next one starts, or the clause ends."""
    starts, position = [], 0
    for take in sizes:
        starts.append(words[clause[position]][0])
        position += take
    return [after - start for start, after in zip(starts, [*starts[1:], end])]


def cues(words: list[tuple[float, float]], text: str = TEXT) -> list[dict]:
    """Groups the words into captions: never across a comma or full stop, never more than MAX_WORDS.

    A clause is cut into as few captions as possible, at the places that keep the
    shortest of them on screen the longest, so none merely flashes by.
    """
    texts = text.split()
    # A number or a lone dash is spoken as more or fewer words than are written. The totals
    # could still agree by chance and every caption after it would be late or early.
    odd = [word for word in texts if not any(c.isalpha() for c in word) or any(c.isdigit() for c in word)]
    if odd:
        raise SystemExit(f"Write these out as words, so each written word is one spoken word: {odd}")
    if len(texts) != len(words):
        raise SystemExit(f"{len(texts)} words written but {len(words)} spoken: timings would be off.")
    clauses: list[list[int]] = [[]]
    for index, word in enumerate(texts):
        clauses[-1].append(index)
        # The mark may sit inside a closing quote or bracket: «Grüezi!»
        if word.rstrip("»«\"'”’)")[-1:] in CLAUSE_END and index < len(texts) - 1:
            clauses.append([])
    out = []
    for clause in clauses:
        end = words[clause[-1]][1]
        best = max(
            splits(len(clause), -(-len(clause) // MAX_WORDS)),
            key=lambda sizes: min(shown(clause, sizes, words, end)),
        )
        position = 0
        for take in best:
            members = clause[position : position + take]
            position += take
            out.append(
                {
                    "at": round(words[members[0]][0], 2),
                    "text": " ".join(texts[i] for i in members),
                }
            )
    return out


def marks(words: list[tuple[float, float]], script: str = SCRIPT) -> list[dict]:
    """The figure marks of the script, each with the second it is due."""
    out, index = [], 0
    for token in script.split():
        found = MARK.fullmatch(token)
        if not found:
            index += 1
            continue
        if index >= len(words):
            raise SystemExit(f"The mark {token} has no word after it.")
        at = max(0.0, words[index][0] - MARK_LEAD)
        if out and at <= out[-1]["at"]:
            raise SystemExit(f"The mark {token} is due no later than the one before it.")
        out.append({"at": round(at, 2), "figure": found.group(1)})
    return out


def number(value: float) -> str:
    """Two decimals at most and no trailing zeros, the way the code formatter writes numbers."""
    return f"{value:.2f}".rstrip("0").rstrip(".")


def write_typescript(path: Path, seconds: float, captions: list[dict], figures: list[dict]) -> None:
    quote = lambda value: "'" + value.replace("\\", "\\\\").replace("'", "\\'") + "'"  # noqa: E731
    lines = [
        "// Written by scripts/make-welcome.py together with welcome.mp3. Do not edit by hand.",
        "import type { SpokenLine } from './spoken-line';",
        "",
        "/**",
        " * Cassie's welcome: a greeting and one worked example. The project's voice (css-tts), Zurich German.",
        " * A stand-in for the real voice and the real answers.",
        " */",
        "export const WELCOME: SpokenLine = {",
        f"  lang: {quote(LANG)},",
        f"  text: {quote(TEXT)},",
        f"  seconds: {number(seconds)},",
        "  cues: [",
        *[f"    {{ at: {number(cue['at'])}, text: {quote(cue['text'])} }}," for cue in captions],
        "  ],",
        "  marks: [",
        *[f"    {{ at: {number(mark['at'])}, figure: {quote(mark['figure'])} }}," for mark in figures],
        "  ],",
        "};",
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


def write_mp3(pcm: bytes, rate: int, path: Path) -> None:
    """Writes the audio as a small mono MP3 without any tags."""
    with tempfile.TemporaryDirectory() as folder:
        source = Path(folder) / "line.wav"
        with wave.open(str(source), "wb") as file:
            file.setnchannels(1)
            file.setsampwidth(2)
            file.setframerate(rate)
            file.writeframes(pcm)
        subprocess.run(
            ["ffmpeg", "-loglevel", "error", "-y", "-i", str(source), "-ac", "1"]
            + ["-codec:a", "libmp3lame", "-b:a", BITRATE, "-map_metadata", "-1"]
            + [str(path)],
            check=True,
        )


def main() -> None:
    pcm, rate, words = synthesize()
    captions = cues(words)
    figures = marks(words)
    seconds = len(pcm) / 2 / rate
    OUT.mkdir(parents=True, exist_ok=True)
    write_mp3(pcm, rate, OUT / "welcome.mp3")
    write_typescript(OUT / "welcome.ts", seconds, captions, figures)
    print(json.dumps({"seconds": round(seconds, 2), "marks": figures, "cues": captions}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
