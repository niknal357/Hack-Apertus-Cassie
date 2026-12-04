#!/usr/bin/env python3
"""Renders the voice of the showcase (site/showcase/) with Piper.

The showcase is a short conversation that shows what the orb's figure library does with
the logic of the generative UI: the customer's words are typed, Cassie answers aloud, and
the orb turns into the figures of the customer's own case. Which figures appear, and
with which amounts, is worked out by the element while the page plays (genui/). Only
Cassie's voice is recorded here, in Zurich German like her welcome.

Writes into site/showcase/:
  reel/<n>.mp3   one recording per line
  reel.json      the lines in order: what the customer says (if anything), Cassie's
                 words in groups of two or three with the second each group starts, and
                 the second each figure is due

A mark in square brackets, such as [total], names the step of the figure the orb turns
into just before the word that follows it. The steps are those of genui/scenes.ts. The
amounts Cassie names are written out as words; scripts/test-genui.mjs checks them against
what the element works out, so the voice can never name another amount than the figure.

Voice and needs: see make-welcome.py. Run from anywhere:

    python src/mycss-mock/scripts/make-showcase.py
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "site" / "showcase"

spec = importlib.util.spec_from_file_location("make_welcome", HERE / "make-welcome.py")
welcome = importlib.util.module_from_spec(spec)
spec.loader.exec_module(welcome)

# What the customer says is typed on the page, as speech recognition would deliver it.
# A line without `customer` is said by Cassie on her own.
REEL = [
    {
        "says": (
            "Grüezi, ich bin Cassie. "
            "Ich zeig Ihne, wie ich mit Ihrne eigete Zahle rächne."
        ),
    },
    {
        "customer": "Ich habe eine Arztrechnung bekommen. Was muss ich davon selber zahlen?",
        "says": (
            "[case] Zerscht zahled Si d Franchise, dänn zäh Prozänt vom Räscht. "
            "Wie hoch isch d Rechnig?"
        ),
    },
    {
        "customer": "achthundertfüfzg Franke",
        "says": "[case] Und wie hoch isch Ihri Franchise?",
    },
    {
        "customer": "drühundert",
        "says": (
            "[bill] Vo Ihrer Rechnig über achthundertfüfzg Franke "
            "[first] zahled Si zerscht d Franchise, also drühundert Franke. "
            "[share] Vom Räscht zahled Si zäh Prozänt, "
            "[second] das sind füfefüfzg Franke. "
            "[third] D CSS übernimmt vierhundertfüfenünzg Franke. "
            "[total] Si zahled also drühundertfüfefüfzg Franke. "
            "Händ Si das Jahr scho anderi Arztrechnige zahlt?"
        ),
    },
    {
        "customer": "ja, zweihundert Franke",
        "says": (
            "[first] Dänn sind vo de Franchise nur no hundert Franke offe. "
            "[second] Dezue chömed füfesibezg Franke Selbstbehalt. "
            "[total] Si zahled also hundertfüfesibezg Franke, "
            "und d CSS sächshundertfüfesibezg."
        ),
    },
    {
        "customer": "Ich han das Jahr scho 4200 Franke Arztchöschte gha. Wie viel chan no dezue cho?",
        "says": (
            "[franchise] Ihri Franchise vo drühundert Franke isch voll. "
            "[copay] Vom Selbstbehalt händ Si drühundertnünzg vo sibehundert Franke zahlt. "
            "[total] Das Jahr chömed höchschtens no drühundertzäh Franke dezue."
        ),
    },
    {
        "customer": "Ich war im Dezember beim Arzt und die Rechnung kam erst im Januar. Zu welchem Jahr zählt das?",
        "says": (
            "[timeline] Es zellt s Datum vo de Behandlig, nöd s Datum vo de Rechnig. "
            "De Termin im Dezämber ghört also zum alte Jahr."
        ),
    },
    {
        "customer": "Welche Franchise soll ich fürs nächste Jahr wählen?",
        "says": (
            "[premium] E Empfehlig chan ich Ihne nöd gä, das hanget vo Ihrne Chöschte ab. "
            "Mit de tüüfe Franchise isch d Prämie höcher, mit de höche tüüfer. "
            "[most] Defür zahled Si im Jahr höchschtens tuusig Franke sälber, "
            "oder drüütuusigzweihundert. "
            "[handover] Für e persönlichi Beratig hilft Ihne de Kundedienscht gärn wiiter."
        ),
    },
    {
        "says": "Jetzt sind Si dra. Stelled Si mir e Frag.",
    },
]


def main() -> None:
    (OUT / "reel").mkdir(parents=True, exist_ok=True)
    voice = welcome.load_voice()
    lines = []
    total = 0.0
    for number, entry in enumerate(REEL, start=1):
        script = entry["says"]
        text = " ".join(welcome.MARK.sub(" ", script).split())
        pcm, rate, words = welcome.synthesize(text, voice)
        seconds = len(pcm) / 2 / rate
        total += seconds
        welcome.write_mp3(pcm, rate, OUT / "reel" / f"{number}.mp3")
        line = {
            "lang": welcome.LANG,
            "text": text,
            "seconds": round(seconds, 2),
            "cues": welcome.cues(words, text),
            "marks": welcome.marks(words, script),
        }
        lines.append(
            {
                **({"customer": entry["customer"]} if "customer" in entry else {}),
                "sound": f"reel/{number}.mp3",
                "line": line,
            }
        )
        print(f"{number}: {seconds:5.1f} s  {text[:60]}")
    (OUT / "reel.json").write_text(
        json.dumps(lines, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"{total:.1f} s of voice in {len(lines)} lines")


if __name__ == "__main__":
    main()
