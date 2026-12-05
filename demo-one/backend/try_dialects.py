"""Hear the voice in each dialect: fixed demo sentences -> Apertus -> guard -> css-tts, saved as clips with a table.

Needs css-tts on TTS_URL and the Apertus key in .env. A run that stopped half way goes on where it was.
    ./.venv/Scripts/python try_dialects.py OUT_DIR [be bs ...]          all dialects but Zurich when none is named (zh: the one to compare with)
    ./.venv/Scripts/python try_dialects.py OUT_DIR --hear [be bs ...]   then: the demo's own speech-to-text writes down each clip
Apertus allows 15 requests a minute and the running demo shares them, so this asks at most 6 times a minute and waits when the limit is hit.
"""
import asyncio
import json
import sys
import time
from pathlib import Path

import dialect
import main

SENTENCES = [  # the two fixed phrases, then what the demo typically answers
    main.INTRO_SPOKEN,
    "Moment, da muss ich kurz überlegen.",
    "Die Franchise ist der Betrag, den Sie pro Jahr zuerst selbst bezahlen.",
    "Bei einer Rechnung von 1000 Franken und einer Franchise von 300 Franken bezahlen Sie zuerst 300 Franken.",
    "Vom Rest bezahlen Sie 10 Prozent Selbstbehalt, das sind 70 Franken.",
    "Insgesamt zahlen Sie also 370 Franken, und die CSS übernimmt 630 Franken.",
    "Der Selbstbehalt beträgt höchstens 700 Franken pro Jahr für Erwachsene und 350 Franken für Kinder.",
    "Ich kann Ihre persönlichen Rechnungen nicht einsehen und empfehle keine bestimmte Franchise.",
    "Wenn du eine Franchise von 2500 Franken hast, zahlst du weniger Prämie, aber mehr bei einer Behandlung.",
    "Bei einem Notfall rufen Sie bitte sofort die Nummer 144 an.",
]


async def speak(row: dict, wav: Path, say: str) -> None:
    body = {"text": say, "dialect": bool(row["spoken"]), "stream": False}
    if row["spoken"] and (numbers := dialect.voice_numbers(row["dialect"])):
        body["numbers"] = numbers
    if voice := dialect.VOICE.get(row["dialect"]):  # as the demo sends it
        body["voice"] = voice
    for _ in range(20):  # the voice is shared: wait while it is busy with other work
        r = await main.http.post(f"{main.TTS_URL}/speak", timeout=300, json=body)
        if r.status_code != 503:
            break
        await asyncio.sleep(15)
    r.raise_for_status()
    wav.write_bytes(r.content)


async def translate(d: str, de: str) -> tuple[str, float]:
    """The translation and the seconds it took (the demo gives up after 4 s)."""
    for attempt in range(6):
        t0 = time.time()
        try:
            return await main.llm_text("apertus", "fast", dialect.system(d), dialect.messages(de, d), 250), round(time.time() - t0, 1)
        except RuntimeError as e:
            if "429" not in str(e) or attempt == 5:
                raise
            await asyncio.sleep(45)
        finally:
            await asyncio.sleep(max(0, 10 - (time.time() - t0)))


async def make(out: Path, rows: dict, d: str, i: int, de: str) -> None:
    row = rows.get(f"{d}-{i}") or {"dialect": d, "n": i, "de": de}
    wav = out / d / f"{i:02}.wav"
    fixed = dialect.spec(d)["phrases"].get(de)
    if "raw" not in row:
        row["raw"], row["translate_s"] = (fixed, 0.0) if fixed else await translate(d, de)
    # guard and word lists again on every run, so that a change to them shows without asking Apertus again
    row["kept"] = bool(fixed) or dialect.same_facts(de, row["raw"], d)
    # None = the demo would say this sentence in Standard German
    row["spoken"] = fixed or (dialect.spell_numbers(dialect.swap_leftovers(row["raw"], d), d) if row["kept"] else None)
    say = dialect.for_voice(row["spoken"], d) if row["spoken"] else de  # what the demo sends to the voice
    if row.get("voiced") != say or not wav.exists():
        t0 = time.time()
        await speak(row, wav, say)
        row["voice_s"], row["voiced"] = round(time.time() - t0, 1), say
        row.pop("heard", None)
    rows[f"{d}-{i}"] = row


async def hear(out: Path, row: dict) -> None:
    """What the demo's speech-to-text (Swiss German in, Standard German out) understands of the clip."""
    if "heard" not in row:
        row["heard"], _ = await main.stt((out / row["dialect"] / f"{row['n']:02}.wav").read_bytes(), "audio/wav")
    row["words_heard"] = dialect.words_heard(row["de"], row["heard"])


def table(out: Path, rows: dict) -> None:
    lines = ["# The voice in each dialect", "", "Written by try_dialects.py. `kept` no: the guard dropped the translation, the clip is Standard German.", ""]
    for d in sorted({r["dialect"] for r in rows.values()}):
        mine = [r for r in rows.values() if r["dialect"] == d]
        heard = [r for r in mine if "heard" in r]
        lines += [f"## {d}: {dialect.spec(d)['name']}", "",
                  f"Guard kept {sum(r['kept'] for r in mine)} of {len(mine)}."
                  + (f" Speech-to-text got {sum(r['words_heard'] for r in heard) / len(heard):.0%} of the words." if heard else ""), "",
                  "| Clip | Standard German | Spoken | Kept | Understood as |", "|---|---|---|---|---|"]
        lines += [f"| [{r['n']:02}]({d}/{r['n']:02}.wav) | {r['de']} | {r['spoken'] or '(Standard German) ' + r['raw']} | "
                  f"{'yes' if r['kept'] else 'no'} | {r.get('heard', '')} |" for r in sorted(mine, key=lambda r: r["n"])]
        lines.append("")
    (out / "README.md").write_text("\n".join(lines), encoding="utf-8")


async def run() -> None:
    args = [a for a in sys.argv[1:] if a != "--hear"]
    out, codes = Path(args[0]), args[1:] or [d for d in dialect.CODES if d != "zh"]
    log = out / "results.jsonl"
    rows = {f"{r['dialect']}-{r['n']}": r for r in map(json.loads, log.read_text(encoding="utf-8").splitlines())} if log.exists() else {}
    if "--hear" in sys.argv:
        main.whisper = main.load_whisper()
    for d in codes:
        (out / d).mkdir(parents=True, exist_ok=True)
        for i, de in enumerate(SENTENCES):
            try:
                await make(out, rows, d, i, de)
                if "--hear" in sys.argv:
                    await hear(out, rows[f"{d}-{i}"])
            except Exception as e:  # one failed sentence must not lose the rest
                print(d, i, "failed:", repr(e)[:300])
            log.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows.values()), encoding="utf-8")
            table(out, rows)
        print(d, "done:", sum(r["kept"] for r in rows.values() if r["dialect"] == d), "kept")


asyncio.run(run())
