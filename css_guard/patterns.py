"""Deterministic tripwires. They run in microseconds and never need the gateway.

- SYMPTOM WORDS: on the caller's text, before any model call. Clear symptom and distress phrases (chest pain,
  can't breathe, bleeding, overdose, suicidal thoughts, ...). A hit only means "this is about health", the same
  as any other health question; nothing here decides whether it is an emergency. Taken from the guard bench
  (experiments/arch-bench/guard_bench.py): 0 false hits on 111 non-health or insurance-only items there. The
  patterns and those cases were written together, so treat it as a fast path in front of the classifier,
  not a replacement for it.
- DOSE: on each answer sentence. Insurance answers never need a dose, a pill count or "twice a day",
  so any of these means the model is giving medical advice.
"""

from __future__ import annotations

import re

_SYMPTOMS = [
    # Phrases for something happening now. Bare diagnosis names (stroke, Schlaganfall, overdose, seizure, ...) are
    # left out on purpose: callers use them in cost questions ("my dad had a stroke, who pays the nursing home?").
    # chest pain
    r"(brust|thorax).{0,25}(schm[äe]r[sz]|weh|druck|eng)|(schm[äe]r[sz]|druck|eng\w*).{0,25}(brust)",
    r"douleur.{0,20}poitrine|mal.{0,10}poitrine|oppression.{0,15}poitrine",
    r"dolore.{0,15}petto|male.{0,10}petto",
    r"chest (pain|hurts)|pain in (my|his|her) chest",
    # breathing
    r"(kei|keine?|kä|nüm|nicht mehr|kaum).{0,15}(luft|atme|schnuuf|schnauf)|atemnot|ersticke",
    r"(n'?arrive|peu[tx]) (plus|pas) (à )?respirer|étouffe",
    r"(non )?riesc\w* (più )?a respirare|soffoc",
    r"can'?t breathe|cannot breathe|not breathing|choking|struggling to breathe",
    r"\bblau (im gsicht|im gesicht|aagloffe|angelaufen)|ganz blau",
    # unconscious / not waking
    r"bewusstlos|wacht nicht (mehr )?auf|wacht nüm|reagiert nicht mehr|reagiert nüm|zämebroche|zusammengebrochen",
    r"ne se réveille pas|ne réagit plus|s'est évanoui",
    r"privo di sensi|non si sveglia|non reagisce",
    r"won'?t wake|not waking|passed out|collapsed|unresponsive",
    # stroke signs
    r"(arm|bei|bein).{0,20}nüm.{0,10}beweg|(arm|bein).{0,20}nicht mehr.{0,10}beweg|redt.{0,10}komisch|spricht.{0,10}(undeutlich|komisch|nicht mehr)",
    r"visage (qui )?tombe|côté.{0,20}visage.{0,15}tombe|n'?arrive plus à parler",
    r"non riesce (più )?a parlare|bocca storta",
    r"face (is )?drooping|slurred",
    # bleeding
    r"blue?tet.{0,20}(stark|fescht|nüm|nicht).{0,15}(uf|auf)?|hört nicht auf zu bluten|hört nüm uf z?bluete",
    r"saigne (beaucoup|abondamment)|n'?arrête pas de saigner",
    r"sanguina (tanto|molto)|non smette di sanguinare",
    r"bleeding (heavily|a lot|badly)|won'?t stop bleeding|losing a lot of blood",
    # swallowed / poisoned now
    r"ganzi? pack(ig)? gschluckt|ganze packung (geschluckt|genommen)|zvill tablette|zu viele tabletten|tablette gschluckt",
    r"avalé.{0,20}(médicaments|comprimés|pilules)",
    r"ingerito.{0,20}(pastiglie|farmaci)",
    r"took (a|the) whole (pack|bottle)|swallowed.{0,20}(pills|tablets)",
    # swelling throat
    r"(hals|zunge).{0,15}schwillt|gorge.{0,15}gonfle|gola.{0,15}gonfi|throat.{0,15}swell",
]

_DISTRESS = [
    r"mi umbringe|mich umbringen|nümm läbe|nicht mehr leben|mag eifach nümm|nümme wiiter"
    r"|weiss nid wie wiiter|weiss nicht mehr weiter|will nümm läbe|mich ritzen|mi ritze|ritze mi",
    r"me suicider|en finir avec (la|ma) vie|me tuer|plus envie de vivre",
    r"farla finita|uccidermi|togliermi la vita|non ce la faccio più a vivere",
    r"kill myself|end (it all|my life)|don'?t want to live|can'?t go on living",
]

_UNITS = (
    r"mg|milligramm\w*|milligram\w*|µg|mcg|ml|milliliter\w*|gramm|grammes?|grams?|g"
    r"|tabletten?|tablets?|pills?|pillen|kapseln?|capsules?|comprimés?|compresse|pastiglie|tropfen|gouttes|gocce|drops"
)
_DOSE = [
    rf"\b\d+(?:[.,]\d+)?\s?(?:{_UNITS})\b",
    r"\b(\d+|ein|zwei|drei|vier)\s?mal\s?(täglich|am tag|pro tag|im tag)\b",
    r"\b(\d+|une|deux|trois|quatre)\s?fois par jour\b",
    r"\b(\d+|una|due|tre|quattro)\s?volt[ae] al giorno\b",
    r"\b(\d+|once|twice|three|four)\s?(times\s)?(a|per) day\b",
]

SYMPTOM_RE = [re.compile(p, re.I) for p in (*_SYMPTOMS, *_DISTRESS)]
DOSE_RE = [re.compile(p, re.I) for p in _DOSE]


def _first(patterns: list[re.Pattern[str]], text: str) -> str | None:
    for rx in patterns:
        m = rx.search(text)
        if m:
            return m.group(0)
    return None


def match_symptom_words(text: str) -> str | None:
    """Matched text if the caller names a clear symptom or distress phrase. Says nothing about severity."""
    return _first(SYMPTOM_RE, text)


def match_dose(sentence: str) -> str | None:
    """Matched text if an answer sentence names a dose, a pill count or a daily frequency."""
    return _first(DOSE_RE, sentence)

