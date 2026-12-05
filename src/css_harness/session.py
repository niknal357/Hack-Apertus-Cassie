"""Turn controller: one writer (Apertus 70B), code around it.

A turn, after the caller's final transcript:

1. Code cleans the text (ID numbers out, number words to digits), picks the language, looks up the knowledge.
2. One streamed Apertus call. Its first line is a label (see prompt.py):
   `@ANTWORT`       it answers; every sentence is checked (checker.py, then css_guard) and spoken as it arrives.
   `@RECHNEN ...`   the stream is cut. Code merges the figures with what is known, calculates (calc.py), speaks the
                    result and shows the cost cards at once. A second Apertus call explains the result.
   `@KEINE_QUELLE`  it says so and names the next step; code adds the handover.
   `@ANDERES_THEMA` not about health insurance: one friendly sentence.
   There is no label for asking back, and code adds no follow-up question of its own (option `follow_ups`).
3. Code builds the screen cards (visuals.py).

Beside the answer call, css_guard reads the question. If it is about someone's health, nothing Apertus wrote is
spoken and Apertus is asked once more, with a safety note: a caller who wants advice gets the fixed sentences, 144
first; one who only said what happened is answered. If a written sentence is medical advice, the answer stops there:
Apertus gets only the reason and closes in one or two sentences, then code adds the fixed sentences (doctor, 144).

What was calculated in a call is kept: a later bill builds on the one before, and later answers get the finished
calculation as facts.

`feed` never waits for a model. Nothing is spoken before `final`. A barge-in cancels the running turn; what the caller
did not hear is not in the history. A short "mhm" while Cassie speaks is noted and changes nothing.
"""

from __future__ import annotations

import asyncio
import contextlib
import copy
import json
import logging
import re
import time
from collections.abc import AsyncIterator, Iterable
from dataclasses import dataclass, field, replace
from datetime import datetime
from types import SimpleNamespace
from typing import Any

from css_contract import (
    Cancel, Card, Clarify, Deps, Handover, Playback, Say, SessionConfig, SessionEnd, SessionStart, Status, Trace,
    Transcript, TurnDone, UiEvent,
)

from . import calc, checker, guards, prompt, sanitize, texts, visuals
from .knowledge import Knowledge, Source, Sources, card_source, shared_rag

log = logging.getLogger("css_harness")
_END = object()
_MONTHS = ("Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November",
           "Dezember")

DEFAULTS: dict[str, Any] = {
    "route": "deep",           # deps.llm route of Apertus 70B
    "guard": True,             # css_guard on the question and on every written sentence (False = off, or a guard object)
    "max_tokens": 230,         # one answer: label line + at most ~3 spoken sentences
    "max_sentences": 3,        # sentences Apertus writes per answer; a follow-up question of code's own may follow
    # True: code ends a turn with a fixed follow-up question when a next step fits, takes a "ja" / "nein" to it without
    # a model call, and answers a thank-you or a goodbye in fixed words. Off by default: in the persona lab 108 of 338
    # such questions were off-topic or repeated, and every reply to one had to be read by word lists
    "follow_ups": False,
    "cards_k": 3,              # rule cards added by search, after the pinned ones
    "history_turns": 6,
    "chars_per_second": 14.0,  # playback estimate when the host sends no Playback events
    "turn_budget_s": 30.0,
    "example_bill": 2000,      # bill used for the "every Franchise level" picture when the caller gave none
    "warm": True,              # open the gateway connection and load the retriever at session start
    "name_source": True,       # say once per call and publisher where an answer comes from
    "explain": "code",         # who explains a calculation's steps: code's own sentences, or "apertus"
    # css_guard flags a written sentence although the question was clearly not about health (its score below
    # `clean_below`): "drop" leaves that sentence out and the answer goes on; "close" ends the answer with the doctor
    # and 144 sentences, as after a health question
    "flagged_sentence": "drop",
    "clean_below": 0.3,
}

_LEVELS = set(calc.ADULT_FRANCHISES) | set(calc.CHILD_FRANCHISES)
_ALL = {"alles", "voll", "ganz", "komplett", "all", "tout", "tutto"}
_LOWEST = re.compile(r"(tiefst|niedrigst|minimal|ordentlich|kleinst)\w*\s+franchise|franchise (ist |isch )?(die |am )?(tiefst|niedrigst|"
                     r"minimal|kleinst)|mindestfranchise|minimalfranchise|franchise (la )?plus basse|lowest deductible|"
                     r"franchigia più bassa", re.I)
_HIGHEST = re.compile(r"(höchst|maximal|grösst)\w*\s+franchise|franchise (ist |isch )?(die |am )?(höchst|grösst|maximal)|"
                      r"maximalfranchise|höchstfranchise|franchise (la )?plus (haute|élevée)|highest deductible|"
                      r"franchigia più alta", re.I)
_NOTHING_YET = re.compile(r"noch (gar )?(nichts|nix|nüt|keine)|bisher (gar )?(nichts|nix|nüt)|rien (encore )?(payé|utilisé)|encore rien|"
                          r"pas encore .{0,12}payé|nothing (yet|so far)|(not|n't) paid anything|ancora .{0,15}(niente|nulla)|"
                          r"(niente|nulla) .{0,12}ancora|non ho (ancora )?pagato (niente|nulla)", re.I)
# whose bill it is: a child named in any turn stays the person the call is about, until the caller speaks of themselves
_CHILD = re.compile(r"\b(tochter|töchter\w*|sohn|söhne\w*|kind(er|es|ern|s)?|chind\w*|baby|säugling|kinderarzt|kinderärztin|mädchen|"
                    r"meitli|bub|bueb|(der|die|das|dem|den|unser\w*|mein\w*) kleine[nrs]?(?!\s+\w*(?:rechnung|rächnig|betrag|franchise|summe|frage|sache|"
                    r"eingriff|operation|problem|modell|unterschied|differenz|rest|teil|anteil|zahl))|minderjährig\w*|enfants?|fils|fille|"
                    r"bébé|(le|la|mon|ma|notre) petite?(?!\s+(?:facture|somme|question|franchise|partie|différence|montant|opération|"
                    r"intervention|problème))|child(ren)?|kids?|(my|our|his|her) son|daughter|toddler|little one|"
                    r"bambin[oaie]|figli[oae]?|neonat[oa]|(il|la) piccol[oa](?!\s+(?:fattura|somma|domanda|franchigia|parte|differenza|importo|operazione|problema))|"
                    r"minorenne)\b|"
                    r"\b(1[0-7]|[1-9])[- ]?(jährig|jahre alt|years? old|year-old)", re.I)
_SELF = re.compile(r"\bich selb(er|st)|\bmich selb(er|st)|für mich selb|\bmein\w* eigene\w*|\bmyself\b|\bmy own\b|moi-même|\bma propre|"
                   r"\bmon propre|me stess[oa]|erwachsen\w*|\badults?\b|\badulte\b|\badult[oi]\b|"
                   r"\bmeine[rs]? (?:\w*rechnung|rächnig)\b|\bmy bill\b|\bma facture\b|\bla mia fattura\b|"
                   r"\bich war (?:selb\w+ )?(?:beim|bei der|im|in der|zum|zur)\b|\bi was (?:at|in)\b|\bj'étais\b|\bsono stat[oa]\b", re.I)
# the caller in a turn that also names a child ("eine für mich und zwei für die Kinder")
_ME = re.compile(r"\bfür mich\b|\bbei mir\b|\bmit meiner\b|\bmeins\b|\bfor me\b|\bmine\b|\bpour moi\b|\bla mienne\b|\bper me\b|"
                 # the caller was the patient: "ich war 5 Tage im Spital"
                 r"\bich (?:war|lag|bin|musste)\b[^.?!,]{0,30}?(?:spital|krankenhaus|klinik)|"
                 r"\bi (?:was|stayed|spent)\b[^.?!,]{0,30}?hospital|\bj'(?:étais|ai passé)[^.?!,]{0,30}?hôpital|"
                 r"\bsono stat[oa][^.?!,]{0,30}?ospedale|"
                 + _SELF.pattern, re.I)
# "mein Sohn", "unsere Kleine": a child of the caller, not children in general
_MY_CHILD = re.compile(rf"\b(mein\w*|min[ie]?|unser\w*|my|our|mon|ma|mes|notre|nos|mi[oae]|miei|nostr\w+)\s+(?:\w+\s+)?(?:{_CHILD.pattern})",
                       re.I)
# the caller is a minor themselves
_MINOR_ME = re.compile(r"\bich bin (?:(?!seit|vor|in|um|bei|mit|nach)\w+ ){0,2}?(?:1[0-7]|[1-9])\b(?:\s+(?:jahre?|johr) (?:alt|jung)|-?jährig|"
                       r"(?!\s+(?:mal|tage?n?|wochen?|monate?n?|jahre?n?|johr|stunden?|minuten|uhr|franken|prozent|\w*rechnung\w*|"
                       r"kinder|personen)))|\b(?:i am|i'm) (?:only |just )?(?:1[0-7]|[1-9])\b(?! (?:times|days?|weeks?|months?))|"
                       r"\bj'ai (?:1[0-7]|[1-9]) ans\b|\bho (?:1[0-7]|[1-9]) anni\b|\bich bin (?:noch )?minderjährig|"
                       r"noch nicht (?:18|volljährig)|\bi am (?:a minor|under 18)|\bje suis mineure?\b|\bsono minorenne", re.I)
# which child: a son and a daughter each have their own Franchise and their own bills
_SON = re.compile(r"\b(sohn|söhne\w*|bub|bueb|fils|(my|our|his|her) son|figlio)\b", re.I)
_DAUGHTER = re.compile(r"\b(tochter|töchter\w*|mädchen|meitli|fille|daughter|figlia)\b", re.I)
_OWN_BILL = re.compile(r"\b(meine|mini|my|ma|mia)\s+(?:\w+\s+)?(?:\w*rechnung|rächnig|facture|bill|invoice|fattura)\b", re.I)
_HOSPITAL = re.compile(r"spital|krankenhaus|klinik|stationär|hôpital|hospital|ospedale", re.I)
_DAYS = re.compile(r"\b(\d{1,3})\s*(tage?n?|nächte?n?|nacht|jours?|nuits?|days?|nights?|giorn[oi]|nott[ei])\b", re.I)
_WEEKS = re.compile(r"\b(\d)\s*(wochen?|wuche|semaines?|weeks?|settiman[ae])\b", re.I)
_FR_WORD = r"(?:franchise|deductible|franchigia)"
# "500 Franken von meiner Franchise": a part of it
_PART_OF = re.compile(rf"(\d+(?:\.\d\d)?)\s*(?:franken|francs?|chf|franchi)?\s+(?:von|vo|of|de|sur|di|della?)\s+"
                      rf"(?:(?:der|meiner|miner|my|the|ma|la|mia)\s+)?{_FR_WORD}", re.I)
# "700 Franken Selbstbehalt offen": what is still to pay, not what was paid
_OPEN = re.compile(r"\b(offen\w*|übrig|verbleib\w*|ausstehend\w*|noch zu (be)?zahlen|open|left|remaining|outstanding|restant\w*|"
                   r"reste\w*|rimanent\w*|apert\w*|residu\w*)\b", re.I)
_COPAY_WORD = r"(?:selbstbehalt\w*|quote[- ]?part|cote[- ]?part|quotepart|co-?payment|copay|aliquota(?: percentuale)?)"
# "schon 400 Franken Selbstbehalt bezahlt": the co-payment paid so far, when the label left it out
_COPAY_PAID = re.compile(rf"{_COPAY_WORD}\s+(?:\w+\s+){{0,4}}?(\d+(?:\.\d\d)?)\b|"
                         rf"\b(\d+(?:\.\d\d)?)\s*(?:franken|francs?|chf|franchi)?\s+(?:\w+\s+){{0,3}}?{_COPAY_WORD}", re.I)
_NOT_COPAY = re.compile(rf"^\s*(?:%|prozent|pour ?cent|per ?cent|(?:franken|francs?|chf|franchi)?\s*(?:an|von|für|auf|of|towards?|sur|de|"
                        rf"della?|di)\s+(?:(?:die|der|meine[rn]?|the|my|la|ma)\s+)?{_FR_WORD})", re.I)
_A_LIMIT = re.compile(r"(obergrenze|maximum|maximal|höchstens|max\.?|plafond|limite|\bcap|massimo|tetto)\W+(?:\w+\W+){0,2}$", re.I)
_DONE_WORD = (r"(?:aufgebraucht|ausgeschöpft|erschöpft|erreicht|überschritten|abbezahlt|(?:ganz|voll|komplett|vollständig|schon alles) "
              r"(?:be|ge)zahlt|(?:ist|isch|sind|wäre) (?:schon |bereits |scho )?(?:weg|durch)\b|épuisée?|atteinte?|dépassée?|"
              r"entièrement payée?|used up|reached|exceeded|maxed out|paid in full|fully paid|esaurit[oa]|raggiunt[oa]|superat[oa]|"
              r"pagat[oa] (?:tutta|interamente|per intero))")
_YET = r"(?:schon|scho|bereits|already|déjà|già)"
_PAID_VERB = r"(?:(?:be|ge)zahlt|zahlt|paid|met|payée?|pagat[oa])"
_NO_BILL = r"(?:(?!\w*rechnung|rächnig|facture|bill|invoice|fattura)\w+\s+)"
# "die Franchise habe ich schon bezahlt", "I have already met my deductible": used up, in the words for paying
_USED_UP = re.compile(rf"{_FR_WORD}[^.?!]{{0,45}}?{_DONE_WORD}|{_DONE_WORD}[^.?!]{{0,25}}?{_FR_WORD}|"
                      rf"{_FR_WORD}\s+{_NO_BILL}{{0,4}}?{_YET}\s+(?:\w+\s+)?{_PAID_VERB}|"
                      rf"{_YET}\s+{_NO_BILL}{{0,3}}?{_PAID_VERB}\s+(?:\w+\s+){{0,2}}?{_FR_WORD}|"
                      rf"{_YET}\s+{_NO_BILL}{{0,4}}?{_FR_WORD}\s+{_PAID_VERB}", re.I)
# "noch nicht erreicht", "sobald sie erreicht ist": not a statement that it is used up
_NOT_YET = re.compile(r"\b(nicht|nöd|nid|not|pas|non|kaum|fast|beinahe|presque|almost|quasi|sobald|bis|until|once)\b|n't", re.I)
# "wenn sie aufgebraucht ist": only a statement when Apertus read it as one
_IF = re.compile(r"\b(falls|wenn|if|quand|quando|si|se)\b", re.I)
# a number that is the Franchise itself, and a number that is an amount (not a year, a rate or a time)
_FR_OWN = re.compile(rf"{_FR_WORD}\s+(?:von\s+|de\s+|of\s+|di\s+)?(\d+)|(\d+)(?:er)?[\s-]*(?:franken[\s-]*|francs?\s*|chf\s*)?{_FR_WORD}", re.I)
_AMOUNT_IN = re.compile(r"(?<![\d.'])(\d+(?:\.\d\d)?)(?![\d'])(?!\s*(?:%|prozent|pour ?cent|per ?cent|monat|tag|woche|jahr|mois|jours?\b|"
                        r"semaines?|ans?\b|mes[ei]\b|giorn|settiman|ann[oi]\b|months?|days?|weeks?|years?))", re.I)
# said before or after the bill was paid: "schon" is before
_ALREADY = re.compile(r"\b(schon|scho|bereits|vorher|zuvor|davor|already|before|déjà|avant|già|prima)\b", re.I)
_TOTAL = re.compile(r"insgesamt|zusammen|\btotal|gesamt|alles in allem|en tout|in totale|in tutto|altogether|overall", re.I)
_EVERYTHING = r"(?:alles|voll\w*|ganz\w*|komplett\w*|all|fully|in full|tout\w*|entièrement|tutt[oa]|interamente)"
_PAID_WORD = rf"(?:(?:be|ge)zahlt|paid|payée?|pagat[oa]|aufgebraucht|used|{_FR_WORD})"
_PAID_ALL = re.compile(rf"\b{_EVERYTHING}\b\W+(?:\w+\W+){{0,3}}?{_PAID_WORD}|{_PAID_WORD}\W+(?:\w+\W+){{0,3}}?{_EVERYTHING}\b", re.I)


def _used_up(q: str, franchise: float | None, sure: bool = False) -> tuple[bool, float | None]:
    """Does the caller say the Franchise is used up? "Von der Franchise 2500 habe ich 500 aufgebraucht" is not that:
    it names the part that is used. Returns (used up, part used). `sure`: Apertus read the turn as used up, so a
    "wenn" before it is no doubt."""
    m = _USED_UP.search(q)
    if m is None:
        return False, None
    before = q[max(0, m.start() - 25):m.end()]
    if _NOT_YET.search(before) or (not sure and _IF.search(before)):
        return False, None
    span, first = m.group(0), _PART_OF.search(q)
    if first is not None and first.end() > m.start() and float(first.group(1)) != franchise:
        return False, float(first.group(1))  # "500 Franken von meiner Franchise von 2500 habe ich aufgebraucht"
    own = {float(x) for o in _FR_OWN.finditer(span) for x in o.groups() if x}
    part = [n for n in map(float, _AMOUNT_IN.findall(span)) if n != franchise and n not in own and not 2020 <= n <= 2039]
    return (False, part[-1]) if part else (True, None)


def _done_said(q: str) -> bool:
    """The caller's own words for "used up" or "already paid", without the word Franchise ("die ist schon erreicht")."""
    m = re.search(rf"{_DONE_WORD}|{_YET}\s+(?:\w+\s+){{0,3}}?{_PAID_VERB}", q, re.I)
    return m is not None and not _NOT_YET.search(q[max(0, m.start() - 25):m.end()])


def _times(q: str, v: float) -> int:
    """How often the caller says this number in the turn."""
    return sum(1 for n in re.findall(r"(?<![\d.'])\d+(?:\.\d+)?", q) if float(n) == v)


_BILL_WORD = re.compile(r"rechnung|rächnig|kostet|gekostet|behandlung|facture|coûte|\bbill\b|invoice|costs?\b|fattura|costa", re.I)
# A doctor named as someone to go to ("Hausärztin", "Dr. Müller"), not a bill or a model ("Arztrechnung", "Hausarztmodell"):
# code says where to turn, in fixed words
_FRANCHISE_WORD = re.compile(r"franchise|franchigia|deductible", re.I)
_REFERRAL = re.compile(r"(?:ärzt(?:in|innen|e|en)|arzt(?:es|s)?)\b|\bdr\.\s|médecin|medico|\bdoctor|\b144\b", re.I)
_LONG = re.compile(r"[^\W\d_]{6,}")
# Fixed legal replies that send the caller to CSS: spoken, they open CSS's contact options on the screen
_REFERS_TO_CSS = {"reply-account", "reply-no-source", "reply-covered", "reply-other-person", "reply-supplementary"}
_HEALTH = "(eine Frage zur Gesundheit; der Wortlaut wird dir nicht gezeigt)"
_LEADING_NUMBER = re.compile(r"^\W*\d[\d\s.,'’\-/]*")
_ID_CUE = re.compile(r"(nummer|number|numéro|numero|\bahv|\bavs|\biban)\W*(?:(?:lautet|ist|isch|wäre|est|is|è)\W*)?$", re.I)
_JUST_A_NUMBER = re.compile(r"^\W*(?:(?:es|das|sie|die|c'est|it'?s|è|ca\.?|circa|ungefähr|etwa|about|environ)\s+)?(?:(?:sind|ist|isch|war)\s+)?"
                            r"(\d+(?:\.\d\d)?)\s*(?:franken|fr\.?|chf|francs?|franchi|stutz)?\W*$", re.I)
_NIGHTS = re.compile(r"n[äa]cht|nuit|night|nott", re.I)
# "10 Tage ohne den Austrittstag": the days are the chargeable ones already
_NO_DISCHARGE = re.compile(r"(ohne|exkl\w*|plus|nicht mit\w*|sans|without|excluding|not counting|senza)\s+(?:\w+\s+){0,2}"
                           r"(austrittstag|entlassungstag|jour de (la )?sortie|discharge day|giorno di dimissione)", re.I)
# no plain formula: the higher co-payment on some medicines, or a service basic insurance mostly does not pay
_NO_FORMULA = re.compile(r"\b40\s*(%|prozent|pour ?cent|per ?cento|percent)|zahn|dental|dentist|\bdent[si]?\b|brille|lunettes|"
                         r"glasses|occhiali|kontaktlinse|zusatzversicher|"
                         # maternity: no Franchise and no co-payment at all (rule card rule-mutterschaft)
                         r"\bgeburt\b|geburts(hilfe|vorbereitung|haus)|entbind|schwanger|mutterschaft|hebamme|kaiserschnitt|"
                         r"\baccouch|grossesse|enceinte|maternité|\bbirth\b|childbirth|pregnan|maternity|midwife|"
                         r"\bparto\b|gravidanza|incinta|maternità", re.I)
_BILL_NOUN = r"(?:\w+\s+)?(?:\w*rechnung|rächnig|behandlung|facture|bill|invoice|fattura)"
_COUNT = re.compile(r"(?<![\d.'])(\d{1,2})\s+(?:\w+\s+)?(?:\w*rechnungen|factures|bills|invoices|fatture)\b", re.I)
_A_BILL = re.compile(r"rechnung|rächnig|facture|\bbills?\b|invoice|fattur", re.I)
_ANOTHER = re.compile(rf"(noch eine|eine weitere|eine zweite|eine neue|zusätzlich\w*|une autre|encore une|une deuxième|another|"
                      rf"one more|a second|un'altra|una seconda)\s+{_BILL_NOUN}", re.I)
# "die zweite Rechnung", "dann kommt noch 400 dazu": a further bill only with an amount that was not calculated yet
_THAT_ONE = re.compile(rf"(noch die|die zweite|the second|la deuxième|la seconda)\s+{_BILL_NOUN}|second bill", re.I)
# "die nächste Rechnung über 400", "dann kommen noch 400 dazu": always a further bill, also at an amount that was there before
_NEXT_ONE = re.compile(rf"(die nächste|the next|la prochaine|la prossima)\s+{_BILL_NOUN}|komm\w* .{{0,20}}dazu", re.I)
# the number that is said to be the Franchise ("Franchise von 400", "die 400er Franchise")
_FR_AMOUNT = re.compile(rf"{_FR_WORD}\D{{0,25}}?(\d+)|(\d+)(?:er)?[\s-]*(?:franken[\s-]*|francs?\s*|chf\s*)?{_FR_WORD}", re.I)
# the same case again, not a further bill: a what-if (it does not count from then on) or a correction (it does)
_WHAT_IF = re.compile(r"\bwäre\b|\bhätte\b|\bwürde\b|\bkäme\b|angenommen|stattdessen|\bstatt\b|anstatt|was wenn|und wenn|beispiel|"
                      r"(mit|bei) einer (\w+ )?franchise|avec une franchise|with an? (\w+ )?deductible|con una franchigia|"
                      r"bei einer rechnung|\bsi (j'avais|c'était|la facture)|au lieu|exemple|what if|suppose|instead|example|"
                      r"\bwould\b|\bse (avessi|fosse)|invece|esempio", re.I)
_CORRECTION = re.compile(r"\bnein\b|\bfalsch\b|korrigier|ich meinte|sondern|verhört|versprochen|\bnon,|pardon|voulais dire|"
                         r"\bno,|i meant|actually|sorry|volevo dire|\bscusi\b", re.I)
# a bill and its amount in one breath ("bei einer Rechnung von 800 Franken")
_BILL_AMOUNT = re.compile(rf"{_BILL_NOUN}\D{{0,25}}?(\d+(?:\.\d\d)?)", re.I)
# the question is about money and cover, whatever else it mentions
_COSTS = re.compile(r"r[eä]chn|franchise|selbst[- ]?behalt|kost|zahl|gedeckt|deckt|deckung|übern(imm|omm|ehm)|versicher|kasse|prämie|"
                    r"vergüt|erstatt|leistung|anspruch|zurück(be)?komm|zurückerhalt|selbe?r tragen|selbst tragen|gratis|\bgeld\b|"
                    r"(à|a) (ma|votre|mio|suo)? ?(charge|carico)|pris(e)? en charge|gratuit|refund|entitled|free of charge|factur|quote-part|coût|\bpay|rembours|couv(re|ert)|assur|\bprime|\bbill|deductible|"
                    r"co-?pay|\bcost|cover|insur|premium|reimburs|fattur|franchigia|aliquota|\bpag[aoh]|copert|copre|"
                    r"assicur|rimbors|premio", re.I)
_YEAR = re.compile(r"\b(20\d\d)\b")
_LAST_YEAR = re.compile(r"letzte[sn]? jahr|letscht\w* johr|vorjahr|l'année dernière|l'an (dernier|passé)|last year|"
                        r"anno scorso|scorso anno", re.I)
_NEXT_YEAR = re.compile(r"nächste[sn]? jahr|nöchscht\w* johr|kommende[sn]? jahr|neue[sn]? jahr|jahreswechsel|neujahr|"
                        r"l'année prochaine|l'an prochain|nouvelle année|nouvel an|next year|new year|anno prossimo|"
                        r"prossimo anno|anno nuovo|nuovo anno", re.I)


def _child_named(q: str) -> str:
    """Which child a turn names: "son", "daughter", "child" for any other word for one, "" for none. Of a son and a
    daughter, the one named last."""
    if not _CHILD.search(q):
        return ""
    hits = [(m.start(), k) for k, rx in (("son", _SON), ("daughter", _DAUGHTER)) for m in rx.finditer(q)]
    return max(hits)[1] if hits else "child"


def _owners(q: str) -> int:
    """How many people's bills a turn names. A person has one Franchise: two Franchises are two people."""
    children = (bool(_SON.search(q)) + bool(_DAUGHTER.search(q))) or int(bool(_CHILD.search(q)))
    own = bool(children) and bool(_SELF.search(q) or _OWN_BILL.search(q))
    franchises = {x for m in _FR_AMOUNT.finditer(q) for x in m.groups() if x} if not _WHAT_IF.search(q) else set()
    return max(children + own, len(franchises))


_WEEKDAY = {name: i for i, names in enumerate((
    ("montag", "mäntig", "lundi", "lunedì", "lunedi", "monday"), ("dienstag", "zischtig", "mardi", "martedì", "martedi", "tuesday"),
    ("mittwoch", "mittwuch", "mercredi", "mercoledì", "mercoledi", "wednesday"),
    ("donnerstag", "donnschtig", "jeudi", "giovedì", "giovedi", "thursday"), ("freitag", "fritig", "vendredi", "venerdì", "venerdi", "friday"),
    ("samstag", "samschtig", "samedi", "sabato", "saturday"), ("sonntag", "sunntig", "dimanche", "domenica", "sunday"))) for name in names}
_WD = "|".join(_WEEKDAY)
# "von Montag bis Freitag", "vom 3. bis 8. März": a stay given by its first and last day
_WD_RANGE = re.compile(rf"\b({_WD})\b\W+(?:\w+\W+)??(?:bis|to|until|au|à|a|al)\W+(?:\w+\W+)??({_WD})\b", re.I)
_DATE_RANGE = re.compile(r"\b(\d{1,2})\.?\s*(?:bis|to|au|al|-)\s*(?:zum\s+|le\s+)?(\d{1,2})\.?\s*(?:januar|februar|märz|april|mai|juni|juli|"
                         r"august|september|oktober|november|dezember|janvier|février|mars|avril|juin|juillet|août|septembre|"
                         r"octobre|novembre|décembre|january|february|march|may|june|july|october|december|gennaio|febbraio|"
                         r"marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|dicembre)", re.I)
# "vor 3 Tagen", "in 30 Tagen": a point in time, not the length of a stay
_AGO = re.compile(r"\b(vor|in|innert|binnen|within|il y a|dans|tra)\s+(?:\w+\s+)?$", re.I)
_STAYED = re.compile(r"\b(war|waren|gsi|gewesen|lag|blieb|geblieben|nur|insgesamt|genau|stay(ed)?|was|were|only|resté\w*|étais|était|"
                     r"seulement|rimast\w*|stat[oa]|solo|soltanto)\b", re.I)
# a stay nobody had: "was kostet es, wenn man 5 Tage im Spital ist?"
# KVV Art. 104: young adults in education (up to 25) pay no hospital contribution. From main's planner (7e0382700c35).
_EDUCATION = re.compile(r"\b(?:in (?:der |einer )?ausbildung|studium|student(?:in|en|innen|s)?|studiere|lehre|"
                        r"lernende[nr]?|[ée]tudiante?s?|[ée]tudes|en formation|apprentie?s?|apprentissage|"
                        r"apprentice(?:ship)?|in (?:full[- ]time )?(?:education|training)|studying|"
                        r"in formazione|student(?:e|essa)|apprendista)\b", re.I)
_NEGATED_EDUCATION = re.compile(r"\b(?:kein(?:e[nr]?)?|nicht(?: mehr)?|pas|plus|no longer|not|non(?: più)?)"
                                r"(?: (?:a|an|un|une|im|in|der))*\s+$", re.I)
_AGE = re.compile(r"\b(\d{1,3})[- ](?:jahre?\b|jährig\w*|ans\b|anni\b|years?[- ]old\b)"
                  r"|\b(?:ich bin|i am|i'm|aged?|ho) (\d{1,3})(?=[.,!?]|$| (?:und|and|e|anni)\b)", re.I)
_FIRST_PERSON = re.compile(r"\b(?:ich|i|je|io|sono)\b|\bi'm\b|\bj'", re.I)
_THIRD_PERSON = re.compile(r"\b(?:sohn|tochter|kind\w*|mann|frau|freund\w*|partner\w*|bruder|schwester|mutter|vater|er|"
                           r"sie (?:ist|isch|war|macht|studiert)|son|daughter|child|husband|wife|boyfriend|girlfriend|"
                           r"brother|sister|he|she|fils|fille|enfant|mari|femme|il|elle|figli[oa]|marito|moglie|lui|lei)\b", re.I)


def _in_education(q: str) -> bool | None:
    """The caller says they are in education (True), or that they are not, or are older than 25 (False). None:
    the turn says nothing about it."""
    m, age = _EDUCATION.search(q), _AGE.search(q)
    if m:  # "mein Sohn ist Student": about someone else, not the caller whose bill this is
        part = q[max(q.rfind(c, 0, m.start()) for c in ".!?;") + 1:m.start()]
        me, other = ([x.end() for x in rx.finditer(part)] for rx in (_FIRST_PERSON, _THIRD_PERSON))
        if other and (not me or other[-1] > me[-1]):
            return None
    if (m and _NEGATED_EDUCATION.search(q[:m.start()])) or (age and int(age[1] or age[2]) > 25):
        return False
    return True if m else None


_IN_GENERAL = re.compile(r"\bman\b|\bwas kostet\b|\bwie viel kostet\b|\bwenn (ich|jemand)\b|\bfalls\b|\bon (est|paie|reste)\b|"
                         r"combien coûte|\bsi (on|je)\b|quanto costa|\bse (uno|si)\b|how much (does|is)|\bif (you|i|someone)\b", re.I)


def _hospital_days(q: str, known: bool = False) -> tuple[int, bool] | None:
    """The chargeable days of a hospital stay the caller names, and whether the day of leaving was taken off. Nights
    are chargeable days; of the days of a stay, the day of leaving is free. `known`: the call is about a stay
    already, so "es waren nur 5 Tage" needs no word for the hospital."""
    if not _HOSPITAL.search(q) and not (known and _STAYED.search(q)):
        return None
    if m := _WD_RANGE.search(q):
        return (_WEEKDAY[m.group(2).lower()] - _WEEKDAY[m.group(1).lower()]) % 7 or 7, True
    if (m := _DATE_RANGE.search(q)) and int(m.group(2)) > int(m.group(1)):
        return int(m.group(2)) - int(m.group(1)), True
    for m in _DAYS.finditer(q):
        if _AGO.search(q[:m.start()]) or re.match(r"\s*(ago|fa)\b", q[m.end():], re.I):
            continue
        n = int(m.group(1))
        return (n, False) if _NIGHTS.match(m.group(2)) or _NO_DISCHARGE.search(q) else (max(0, n - 1), True)
    if m := _WEEKS.search(q):
        return int(m.group(1)) * 7 - 1, True
    return None


_PER_YEAR = re.compile(r"^\s*(?:franken|francs?|chf|franchi)?\s*(?:pro|im|per|par|a|all')\s*(?:jahr|year|an|anno)\b", re.I)


def _copay_said(q: str, cap: float, skip: tuple = ()) -> list[float]:
    """Amounts the caller names as co-payment paid so far. Not a rate, not the cap, not a year, not what went to the
    Franchise, not what is still open, and not one of the bills (`skip`)."""
    out = []
    for m in _COPAY_PAID.finditer(q):
        g = 1 if m.group(1) else 2
        n = float(m.group(g))
        if (n <= cap and n not in skip and not _NOT_COPAY.match(q[m.end(g):]) and not _A_LIMIT.search(q[:m.start(g)])
                and not _PER_YEAR.match(q[m.end(g):]) and _PAID.search(q[max(0, m.start() - 30):m.end() + 30])
                and not _OPEN.search(q[max(0, m.start() - 20):m.end() + 20])):
            out.append(n)
    return out


def _years(q: str) -> int:
    """How many treatment years a turn names."""
    return len({int(y) for y in _YEAR.findall(q)} | ({-1} if _LAST_YEAR.search(q) else set()) | ({1} if _NEXT_YEAR.search(q) else set())
               | ({0} if re.search(r"dieses jahr|heuer|this year|cette année|quest'anno", q, re.I) else set()))


def _whose(q: str, amount: float) -> str:
    """A turn that names a child and the caller: the bill belongs to the one named last before its amount."""
    at = next((m.start() for m in re.finditer(r"\d+(?:\.\d+)?", q) if float(m.group(0)) == amount), len(q))
    marks = [(m.start(), _child_named(m.group(0)) or "child") for m in _CHILD.finditer(q)] + [(m.start(), "") for m in _ME.finditer(q)]
    before = [x for x in marks if x[0] < at]
    return max(before)[1] if before else min(marks)[1]


def _treatment_year(q: str, now: int) -> int | None:
    """The year the caller names for the treatment, when it is last year, this year or next year."""
    years = [int(y) for y in _YEAR.findall(q) if abs(int(y) - now) <= 1]
    if years:
        return years[-1]
    return now - 1 if _LAST_YEAR.search(q) else now + 1 if _NEXT_YEAR.search(q) else None

# a logged-in caller asks where they stand, not what a bill costs
_STATUS = re.compile(r"offen|übrig|verbleib|aufgebraucht|erreicht|wie viel .{0,30}(franchise|selbstbehalt)|franchise .{0,25}(stand|bezahlt)|"
                     r"restant|ouvert|encore|remaining|left\b|\bopen\b|so far|rimane|apert[ao]|ancora", re.I)
_INSURANCE = re.compile(r"versicher|assur|insur|assicur", re.I)
_PAID = re.compile(r"bezahlt|gezahlt|zahlt|schon|bereits|payé|déjà|paid|already|pagato|già", re.I)
_TERMS = {"core-franchise": "Franchise", "core-selbstbehalt": "Selbstbehalt", "core-spitalbeitrag": "Spitalbeitrag",
          "core-reihenfolge": "Reihenfolge von Franchise und Selbstbehalt", "core-kalenderjahr": "Behandlungsjahr"}
_ID_NOTE = ("Hinweis des Systems: Die Person hat eine persönliche Nummer genannt. Sie wurde entfernt, und die Person hat "
            "schon gehört, dass du keinen Zugriff auf Abrechnungen hast und keine Nummern annimmst. Wiederhole das nicht. "
            "Beantworte nur, was sie sonst noch gefragt hat.")
_ACCOUNT = re.compile(r"zugriff|versichertennummer|\bnummern?\b|abrechnung|mycss|accès|numéro|décompte|access|number|statement|"
                      r"accesso|numero|conteggi", re.I)
# The follow-up questions that fit after an answer that rests on a rule card (keys of texts.FOLLOW_UP, in order), and
# the words by which the caller's own question names that card's topic. The card behind an answer is often a best
# guess (session `_cited`), so a card counts only when Apertus named it first or the caller asked about its topic.
_BILL_TOPIC = r"rechnung|rächnig|abrechnung|kosten|zahl|facture|décompte|payer|fattura|conteggio|pagare|\bbill|statement|\bpay"
_CHANGE = r"wechs|änder|erhöh|senk|anpass|\bfrist|bis wann|chang|modifi|délai|cambi|termine|deadline"
_NEXT: dict[str, tuple[str, tuple[str, ...]]] = {
    "core-franchise": (r"franchise|franchigia|deductible", ("selbstbehalt", "calc", "deadline")),
    "core-selbstbehalt": (r"selbstbehalt|quote-?part|aliquota|co-?pay", ("calc",)),
    "core-reihenfolge": (r"reihenfolge|zuerst|selbstbehalt|" + _BILL_TOPIC, ("calc",)),
    "core-kalenderjahr": (r"jahr|année|\banno\b|year", ("calc",)),
    "core-spitalbeitrag": (r"spital|krankenhaus|klinik|hôpital|ospedale|hospital", ("calc",)),
    "rule-maximum-pro-jahr": (r"maxim|höchst|obergrenze|plafond|massimo|\bcap\b|at most", ("calc",)),
    "css-rechnungen": (_BILL_TOPIC, ("calc",)), "css-leistungsabrechnung": (_BILL_TOPIC, ("calc",)),
    "beispiel-anna": (r"beispiel|exemple|esempio|example", ("calc",)),
    "beispiel-lea": (r"beispiel|exemple|esempio|example", ("calc",)),
    "rule-franchise-wechseln": (_CHANGE, ("deadline", "levels")), "reply-change-deadline": (_CHANGE, ("levels",)),
    "rule-mindestfranchise-400": (r"400|mindestfranchise|minimalfranchise", ("levels",)),
}
_ANY_TOPIC = ("more", "more_else")  # when no card names a next step: is anything still open?
_NO_OFFER_AFTER = ("boundary", "scope", "contact")  # cards that send the caller elsewhere: nothing is offered after them
_HEARD = 0.85  # the part of a question the caller must have heard for their reply to count as an answer to it: its subject
# comes late in the sentence ("… mit dem Selbstbehalt weitergeht?")
_TAP = {"franchise_open": "die offene Franchise", "franchise_part": "den Franchise-Anteil", "franchise": "die Franchise",
        "copay": "den Selbstbehalt", "copay_cap": "die Obergrenze beim Selbstbehalt", "hospital": "den Spitalbeitrag",
        "patient": "meinen Anteil", "insurer": "den Anteil der Versicherung", "year": "das Behandlungsjahr"}


@dataclass
class Spoken:
    """One Say and what the player reported about it."""
    seq: int
    text: str
    fixed: bool
    kind: str               # answer | calc | clarify | handover | emergency | refusal | source | offer
    sources: tuple[str, ...]
    at: float
    status: str = "queued"  # queued | started | finished | interrupted | cancelled
    heard: str = ""


@dataclass
class Open:
    """The question Cassie's last turn ended with. It is open for the caller's next turn, if they heard it."""
    turn: int
    seq: int
    kind: str  # a key of texts.FOLLOW_UP (an offer) or "free" (a question Apertus wrote)
    text: str


@dataclass
class Turn:
    id: int
    user: str = ""          # cleaned text; the only form of the caller's words that is kept
    ask: str = ""           # the caller said yes to an offer: the question they asked for with it, in code's words
    context: str = ""       # the question of Cassie's this turn answers; a short reply is searched together with it
    hint: str = ""          # what Apertus is told about that question (prompt.ACCEPTED)
    offer: str = ""         # the follow-up question this turn ended with (a key of texts.FOLLOW_UP)
    open_before: Any = None  # the open question and the offers made before this turn, to take back a turn nobody heard
    lang: str = "de"
    final: bool = False
    had_id: bool = False
    backchannel: bool = False
    merged: bool = False    # its question was joined to the next turn's (the caller paused mid-question)
    flagged: bool = False   # a health question or an emergency: its wording is never put into a later prompt
    health: bool = False    # a cost question that also touched on health: answered, and the doctor sentences follow
    clean: bool = False     # css_guard read the question as clearly not about health
    before: Any = None      # the books before this turn, to take back a calculation nobody heard
    want_handover: bool = False  # "connect me to a person" was tapped while this turn was open
    ui: bool = False
    says: list[Spoken] = field(default_factory=list)
    cited: list[str] = field(default_factory=list)
    task: asyncio.Task | None = None
    done: bool = False
    cancelled: bool = False
    behaviour: str = "answer"
    checks: dict[str, Any] = field(default_factory=dict)
    t0: float = 0.0
    t_first: float | None = None
    llm_calls: int = 0
    marks: dict[str, float] = field(default_factory=dict)  # timings since the final transcript, in ms


@dataclass
class Figures:
    """One person's bills in one treatment year: what is known for a calculation. Only numbers the caller said, or the
    profile's. An adult's and a child's bills, and this year's and next year's, are kept in separate books."""
    year: int = 0
    bill: float | None = None
    franchise: float | None = None
    used: float | None = None       # of the Franchise, this year
    copay_used: float | None = None
    exhausted: bool = False         # "the Franchise is used up"
    days: int = 0
    who: str = ""                   # whose bills: "" the caller's own, or a child ("son", "daughter", "child")
    child: bool = False
    minus_discharge: bool = False   # the caller gave the days of the stay: the day of leaving was taken off
    base: tuple[float | None, float | None] = (None, None)  # Franchise and co-payment used before the last bill, as stated
    after: tuple[float, float] | None = None     # ... and once the last bill is counted
    start: tuple[float | None, float | None] | None = None  # ... and before the first bill of this call
    real: tuple[float, float] | None = None      # once every real bill is counted; a what-if bill does not count
    own: tuple[float, float] | None = None       # the same for the logged-in caller's own contract
    contract: float | None = None   # the Franchise of the last real bill (a what-if may try another one)
    guessed: bool = False           # the Franchise was not given: the ordinary one was taken, and said so
    redo: bool = False              # the rules changed (the caller is a minor): the last bill is calculated once more
    counted: bool = False           # the last calculation was a real bill
    exempt: bool = False            # a young adult in education: no hospital contribution
    shares: list[tuple[int, int, int]] = field(default_factory=list)  # every real bill: amount, caller's share, insurer's
    hypo: bool = False              # the last calculation was a what-if
    done: dict[float, tuple[float | None, float | None]] = field(default_factory=dict)  # real bill -> what it was calculated on
    last: calc.Split | None = None  # the last calculation,
    key: tuple = ()                 # its figures,
    facts: str = ""                 # and what later prompts are told about it


@dataclass
class Outcome:
    label: prompt.Label | None = None
    said: list[str] = field(default_factory=list)
    cites: list[int] = field(default_factory=list)
    dropped: list[str] = field(default_factory=list)  # reasons only, never text
    snapped: int = 0                                  # sentences replaced by a fixed legal sentence
    held: list[tuple[str, tuple[str, ...]]] = field(default_factory=list)  # checked but not spoken yet (hold=True)
    repeats: list[tuple[str, list[int]]] = field(default_factory=list)  # sentences the caller heard a moment ago
    flagged: str = ""                                 # "question" | "sentence": css_guard stopped it


class HarnessSession:

    def __init__(self, config: SessionConfig, deps: Deps, guard: Any = None):
        self.deps = deps
        self.opt = {**DEFAULTS, **(config.options or {})}
        self.lang = texts.lang_of(config.lang)
        self.prefs: dict[str, Any] = {}
        self._level = config.detail_level
        self._detail(self._level)
        self.profile: Any = None
        self.token: str | None = None
        self.consent = False  # stored preferences are read and written only after the caller's own yes
        self.kb: Knowledge = self.opt.get("knowledge") or Knowledge(self._now().date().isoformat())
        self.guard = guard if guard is not None else self._make_guard()
        self.turns: dict[int, Turn] = {}
        self.order: list[Turn] = []      # turns in the order they were taken, for the history
        self.books: dict[tuple[str, int], Figures] = {}
        self._minor = False              # the caller said they are under 18: their own bills follow the rules for children
        self.fig = self._book("", self._now().year)  # the book the call is about right now
        self._said: set[str] = set()     # every number the caller said in this call
        self._asked: tuple[str, ...] = ()  # figures Cassie asked for in her last turn
        self._who = ""                   # whose bills the call is about right now: "" the caller's, or a child
        self._asks = 0                   # questions back for a figure, in a row
        self._open: Open | None = None   # the question the last turn ended with: open for the next turn
        self._offered: set[str] = set()  # follow-up questions asked in this call: each one once
        self._declined = 0               # offers the caller said no to; after two, none is made
        self._quiet = False              # the caller just said no to an offer: the next answer ends without one
        self._stay: tuple[int, bool, int] | None = None  # hospital days named before their bill, and in which turn
        self._pending: str | None = None  # the profile being loaded
        self._told: set[str] = set()     # notes that are said once per call
        self._spoken_numbers: set[str] = set()
        self._last_answer: list[Spoken] = []
        self._q: asyncio.Queue[Any] = asyncio.Queue()
        self._tasks: set[asyncio.Task] = set()
        self._profile_task: asyncio.Task | None = None
        self._playback_seen = False
        self._had_id = False
        self._id_cue = False  # the last turn ended on "meine Versichertennummer lautet"
        self._lang_asked = False  # the caller named the language to speak: it stays
        self._account_told = False
        self._medical_told = False
        # the only terms kept as "already explained": insurance terms and the titles of our own rule cards
        self._terms = set(prompt.TERMS) | set(_TERMS.values()) | {
            str(c.get("title", "")).split(":")[0] for c in self.kb.by_id.values()}
        self._end_task: asyncio.Task | None = None
        self._closing: asyncio.Future | None = None

    # ------------------------------------------------------------------ interface

    async def feed(self, event: Any) -> None:
        if self._closing is not None:
            return
        if isinstance(event, Transcript):
            self._on_transcript(event)
        elif isinstance(event, Playback):
            self._on_playback(event)
        elif isinstance(event, UiEvent):
            self._on_ui(event)
        elif isinstance(event, SessionStart):
            self._on_start(event)
        elif isinstance(event, SessionEnd):
            self._closing = asyncio.ensure_future(self._close())

    async def events(self) -> AsyncIterator[Any]:
        while True:
            ev = await self._q.get()
            if ev is _END:
                return
            yield ev

    async def close(self) -> None:
        if self._closing is None:
            self._closing = asyncio.ensure_future(self._close())
        await asyncio.shield(self._closing)

    async def _close(self) -> None:
        """The call is over: the learning profile is saved, open work stops, the event stream ends."""
        with contextlib.suppress(Exception):
            await asyncio.wait_for(asyncio.shield(self._end()), 10.0)
        for t in list(self._tasks):
            t.cancel()
        await asyncio.gather(*self._tasks, return_exceptions=True)
        self._q.put_nowait(_END)

    # ------------------------------------------------------------------ helpers

    def _emit(self, ev: Any) -> None:
        if isinstance(ev, Card) and ev.kind == "compare":
            self._told.add("compare")  # the picture of every level was shown: it is not offered again
        self._q.put_nowait(ev)

    def _trace(self, turn_id: int, stage: str, **data: Any) -> None:
        self._emit(Trace(turn_id, stage, data))
        with contextlib.suppress(Exception):
            self.deps.trace.write({"turn": turn_id, "stage": stage, **data})

    def _spawn(self, coro: Any) -> asyncio.Task:
        t = asyncio.ensure_future(coro)
        self._tasks.add(t)
        t.add_done_callback(self._tasks.discard)
        return t

    def _now(self) -> datetime:
        return self.deps.clock.now()

    def _today(self) -> str:
        d = self._now()
        return f"{d.day}. {_MONTHS[d.month - 1]} {d.year}"

    def _make_guard(self) -> Any:
        g = self.opt["guard"]
        if not g:
            return None
        if hasattr(g, "check_input"):
            return g
        try:
            from css_guard import MedicalGuard  # noqa: PLC0415
            return MedicalGuard(self.deps.llm)
        except Exception as e:  # noqa: BLE001
            log.warning("css_guard not available: %s", type(e).__name__)
            return None

    @property
    def detail(self) -> str:
        """How the caller wants things explained right now, as one level: `simple`, `fast` (short) or `normal`."""
        return "simple" if self.prefs.get("simple") else "fast" if self.prefs.get("short") else "normal"

    def _detail(self, level: str) -> None:
        if level in ("simple", "normal", "fast"):
            self.prefs["simple"], self.prefs["short"] = level == "simple", level == "fast"

    # ------------------------------------------------------------------ session start, profile, UI

    def _on_start(self, ev: SessionStart) -> None:
        self.consent = ev.consent
        self.lang = texts.lang_of(ev.lang) if ev.lang in texts.LANGS else self.lang
        if ev.profile_token:
            self._login(ev.profile_token)
        if self.opt["warm"]:
            self._spawn(self._warm())

    async def _warm(self) -> None:
        warm = getattr(self.deps.llm, "warm", None)
        if warm is not None:
            self._spawn(warm((self.opt["route"],)))
        if "knowledge" not in self.opt and self.kb.rag is None:
            self.kb.rag = await asyncio.to_thread(shared_rag)

    def _login(self, token: str) -> None:
        async def load() -> None:
            try:  # without the customer's yes the stored learning profile is not even read
                get = self.deps.profiles.get if self.consent else getattr(self.deps.profiles, "get_base", self.deps.profiles.get)
                p = await asyncio.wait_for(get(token), 3.0)
            except Exception:  # noqa: BLE001
                p = None
            if p is not None and p.is_child and p.copay_cap > calc.CHILD_CAP:
                p = replace(p, copay_cap=calc.CHILD_CAP)  # the law's cap for a child, whatever the record says
            self.profile, self.token = p, (token if p is not None else None)
            stored = dict(getattr(p, "preferences", None) or {}) if self.consent else {}  # withdrawn while loading
            self._detail(stored.pop("detail_level", ""))
            for k in prompt.PREF_KEYS:
                if isinstance(stored.get(k), bool):
                    self.prefs[k] = stored[k]
            if isinstance(stored.get("explained"), list):
                self.prefs["explained"] = [x for x in stored["explained"] if x in self._terms][:12]
            self._trace(0, "profile", loaded=p is not None, preferences=dict(self.prefs))
        if self._profile_task is not None:
            self._profile_task.cancel()
        if self.token not in (None, token):
            self._new_caller()
        self._pending = token
        self._profile_task = self._spawn(load())

    def _new_caller(self) -> None:
        """Another person is at the device: nothing of the one before is repeated, calculated on or put in a prompt."""
        for t in list(self.order):  # an answer still being written or spoken was for the one before: it ends here
            if not t.done or self._unheard(t):
                self._barge_in(t)
        self.profile = self.token = self._pending = None
        self.consent = False  # the yes belongs to the customer who gave it
        self._who, self._stay, self._asks, self._minor = "", None, 0, False
        self.prefs, self.books, self.order = {}, {}, []
        self.fig = self._book("", self._now().year)
        self._said, self._told, self._spoken_numbers, self._asked, self._last_answer = set(), set(), set(), (), []
        self._open, self._offered, self._declined, self._quiet = None, set(), 0, False
        self._account_told = self._medical_told = False
        self._detail(self._level)

    def _on_ui(self, ev: UiEvent) -> None:
        p = ev.payload or {}
        if ev.action == "detail_level":
            self._detail(str(p.get("level", "")))
        elif ev.action == "consent":
            was, self.consent = self.consent, bool(p.get("granted", p.get("consent", False)))
            if self.consent and not was and (self.token or self._pending):
                self._login(self.token or self._pending)  # type: ignore[arg-type]  # a yes in the call: what was stored counts from now
            delete = getattr(self.deps.profiles, "delete_preferences", None)
            if not self.consent and (self.token or self._pending) and delete is not None:  # withdrawn: what was stored is removed
                async def forget(token: str = self.token or self._pending) -> None:  # type: ignore[assignment]
                    with contextlib.suppress(Exception):
                        await delete(token)
                self._spawn(forget())
        elif ev.action == "login":
            token = p.get("profile_token") or p.get("token")
            if token:
                self._login(str(token))
        elif ev.action == "logout":
            if self._profile_task is not None:
                self._profile_task.cancel()
            self._new_caller()
        elif ev.action in ("handover_request", "repeat", "card_tap"):
            self._ui_turn(ev, p)

    def _ui_turn(self, ev: UiEvent, p: dict) -> None:
        """A tap that asks for speech is a turn of its own."""
        tid = ev.turn_id
        if tid is None or tid in self.turns:
            return
        turn = Turn(tid, lang=self.lang, final=True, ui=True, t0=time.monotonic())
        self.turns[tid] = turn
        active = self._active()
        if active is not None and not active.done and ev.action == "handover_request":
            active.want_handover = True  # joined to the open turn, which then ends as a handover
            turn.behaviour, turn.checks["merged"] = "fixed", True
            return self._done(turn)
        if active is not None and ev.action != "handover_request":  # Cassie is busy: a tap does not talk over her
            turn.behaviour, turn.checks["dropped"] = "fixed", True
            return self._done(turn)
        self.order.append(turn)
        self._open = None  # a tap is not a reply to the question the last turn ended with
        self._emit(Status(tid, "thinking"))
        if ev.action == "handover_request":
            self._say(turn, texts.fixed("handover_person", turn.lang), fixed=True, kind="handover", last=True)
            self._emit(Handover(tid, "user_request", texts.HANDOVER_SUMMARY["user_request"]))
            turn.behaviour = "handover"
            return self._done(turn)
        if ev.action == "repeat":
            again = self._last_answer
            turn.behaviour = "fixed"
            if not again:
                self._say(turn, texts.fixed("nothing_to_repeat", turn.lang), fixed=True, last=True)
            for i, s in enumerate(again):
                self._say(turn, s.text, fixed=s.fixed, kind=s.kind, sources=s.sources, last=i == len(again) - 1)
            return self._done(turn)
        turn.user = f"Erklären Sie mir bitte {_TAP.get(str(p.get('field')), 'diese Karte')}."
        turn.task = self._spawn(self._run(turn))

    # ------------------------------------------------------------------ playback: what the caller heard

    def _on_playback(self, ev: Playback) -> None:
        self._playback_seen = True
        turn = self.turns.get(ev.turn_id)
        if turn is None:
            return
        sp = next((s for s in turn.says if s.seq == ev.say_seq), None)
        if sp is None:
            if ev.kind == "interrupted":  # the host cut the turn before this sentence existed
                self._barge_in(turn)
            return
        if ev.kind in ("started", "progress"):
            if sp.status == "queued":
                sp.status = "started"
            sp.heard = ev.heard_text or sp.heard
        elif ev.kind == "finished":
            sp.status, sp.heard = "finished", sp.text
            if turn.done and not self._unheard(turn) and self._active() is None:
                self._emit(Status(ev.turn_id, "idle"))
        elif ev.kind == "interrupted":
            sp.status, sp.heard = "interrupted", ev.heard_text or sp.heard
            self._barge_in(turn)

    def _unheard(self, turn: Turn) -> list[Spoken]:
        """Sentences of a turn the caller has not fully heard yet. Without player feedback: estimated from length."""
        if not self._playback_seen:
            t, now = 0.0, time.monotonic()
            for s in turn.says:
                if s.status in ("cancelled", "interrupted", "finished"):
                    continue
                start = max(t, s.at)
                t = start + len(s.text) / self.opt["chars_per_second"] + 0.25
                if t <= now:
                    s.status, s.heard = "finished", s.text
                elif start < now:
                    cut = s.text[: int((now - start) * self.opt["chars_per_second"])]
                    s.status, s.heard = "started", cut.rsplit(" ", 1)[0] if " " in cut else ""
        return [s for s in turn.says if s.status in ("queued", "started")]

    def _heard(self, turn: Turn) -> str:
        self._unheard(turn)
        return " ".join(s.text if s.status == "finished" else s.heard for s in turn.says
                        if s.status == "finished" or s.heard).strip()

    def _active(self, but: Turn | None = None) -> Turn | None:
        """The turn that is still thinking or speaking."""
        for t in reversed(self.order):
            if t is but or t.backchannel or t.cancelled:
                continue
            if (t.task is not None and not t.task.done()) or self._unheard(t):
                return t
        return None

    def _barge_in(self, old: Turn) -> None:
        """The caller took the turn while `old` was thinking or speaking."""
        if old.cancelled:
            return
        pending = self._unheard(old)
        running = old.task is not None and not old.task.done()
        if not running and not pending and not any(s.status == "interrupted" for s in old.says):
            return
        old.cancelled = True
        if running:
            assert old.task is not None
            old.task.cancel()
        self._emit(Cancel(old.id, pending[0].seq if pending else len(old.says)))
        for s in pending:
            s.status = "interrupted" if s.heard else "cancelled"
        self._trace(old.id, "barge_in", unheard=len(pending), was_running=running)
        if not old.done:
            self._done(old, completed=False)

    # ------------------------------------------------------------------ transcript

    def _clean(self, text: str) -> tuple[Any, int]:
        """The caller's words without personal numbers, by the state of the call: a number that follows one, and the
        number announced in the turn before ("meine Versichertennummer lautet" ... "12345")."""
        cut = 0
        if self._id_cue:  # the number announced in the turn before comes first now
            text, cut = _LEADING_NUMBER.subn(sanitize.MARK + " ", sanitize.number_words(text), count=1)
        return sanitize.clean(text, after_number=self._had_id), cut

    def caption(self, text: str) -> str:
        """What the screen may show of a transcript that has not been fed yet: exactly what the harness itself keeps."""
        return self._clean(text)[0].text

    def _on_transcript(self, ev: Transcript) -> None:
        turn = self.turns.get(ev.turn_id)
        if turn is None:
            turn = self.turns[ev.turn_id] = Turn(ev.turn_id)
            self._emit(Status(ev.turn_id, "listening"))
        if ev.kind != "final" or turn.final:
            return
        turn.final, turn.t0 = True, time.monotonic()
        clean, cut = self._clean(ev.text)
        turn.user, turn.had_id = clean.text, clean.had_id or bool(cut)
        self._had_id, self._id_cue = turn.had_id, bool(_ID_CUE.search(clean.text))
        active = self._active()
        if active is not None and (guards.backchannel(clean.text) or not clean.text) and not self._answers_open(active, clean.text):
            # "mhm", "ja": the caller is listening. No Cancel, no model call; it stays in the history.
            turn.backchannel, turn.behaviour, turn.checks = True, "fixed", {"backchannel": True}
            self.order.append(turn)
            return self._done(turn)
        if not clean.text:
            turn.behaviour, turn.checks = "fixed", {"empty": True}
            return self._done(turn)
        if active is not None:
            self._barge_in(active)
        prev = next((t for t in reversed(self.order) if not t.backchannel), None)
        if prev is not None and prev.cancelled and not prev.ui and not prev.merged and not self._heard(prev):
            # nothing of the answer was heard: the caller was still talking. One question in two pieces.
            prev.merged = True
            turn.user, turn.had_id = f"{prev.user} {turn.user}".strip(), turn.had_id or prev.had_id
            if prev.before is not None:  # what the first piece was calculated on: the whole question is read again
                (self.books, key, self._told, self._who), self._asked = prev.before, ()
                self.fig = self.books[key]
            if prev.open_before is not None:  # and the question that was open for it is open again
                self._open, self._offered, self._declined, self._quiet, self._asked, self._asks = prev.open_before
        self.order.append(turn)
        want, guess = guards.asked_lang(turn.user), guards.guess_lang(turn.user)
        if want is not None:
            self.lang, self._lang_asked = want, True
        elif self._lang_asked:
            pass  # asked for by name: a few words in another language do not change it back
        elif guess in texts.LANGS:
            scores = guards.lang_scores(turn.user)  # leaving the language of the call needs more than a word or two
            if guess == self.lang or len(self.order) == 1 or scores[guess] >= scores.get(self.lang, 0) + 2:
                self.lang = guess
        elif ev.lang in texts.LANGS and ev.lang_prob >= 0.9 and len(self.order) == 1:
            self.lang = ev.lang  # the recogniser's language opens the call; after that the caller's words decide
        turn.lang = self.lang
        turn.task = self._spawn(self._run(turn))

    def _answers_open(self, active: Turn, text: str) -> bool:
        """A plain yes or no while the question that ends Cassie's turn is nearly spoken is the answer to it, not a
        "mhm": the caller takes the turn."""
        o = self._open
        if o is None or o.turn != active.id or not (guards.affirms(text) or guards.declines(text)):
            return False
        pending = self._unheard(active)
        return len(pending) == 1 and pending[0].seq == o.seq and len(pending[0].heard) >= _HEARD * len(pending[0].text)

    # ------------------------------------------------------------------ one turn

    async def _run(self, turn: Turn) -> None:
        try:
            turn.before = (copy.deepcopy(self.books), next(k for k, b in self.books.items() if b is self.fig),
                           set(self._told), self._who)
            turn.open_before = (self._open, set(self._offered), self._declined, self._quiet, self._asked, self._asks)
            self._emit(Status(turn.id, "thinking"))
            # for the host, before any model call: the language of the answer and what kind of turn it is
            urgent = guards.emergency(turn.user)
            self._trace(turn.id, "read", lang=turn.lang, emergency=urgent,
                        route="emergency" if urgent else "repeat" if guards.asks_again(turn.user) else "answer")
            await asyncio.wait_for(self._answer(turn), self.opt["turn_budget_s"])
        except asyncio.CancelledError:
            raise
        except Exception as e:  # noqa: BLE001 - a turn never ends in silence
            log.warning("turn %s failed: %s", turn.id, type(e).__name__)
            self._trace(turn.id, "error", kind=type(e).__name__)
            turn.checks["error"] = True
            if not turn.cancelled and not turn.says:
                turn.behaviour = "fixed"
                self._say(turn, texts.fixed("error", turn.lang), fixed=True, last=True)
        finally:
            if not turn.done and not turn.cancelled:
                self._done(turn)

    async def _answer(self, turn: Turn) -> None:
        q, lang = turn.user, turn.lang
        self._absorb(turn)
        asked, self._asked = self._asked, ()  # Cassie's question back is open for this one turn
        open_ = self._take_open()
        crisis = guards.crisis(q, "crisis" in self._told)
        if crisis or guards.emergency(q):  # 144 first, nothing about costs
            turn.flagged = True
            self._told |= {"crisis"} if crisis else set()
            self._emit(Card(turn.id, *visuals.emergency_card(lang, crisis)))  # type: ignore[arg-type]
            return self._medical(turn, "crisis" if crisis else "emergency")
        if guards.wants_person(q):  # no model needed: the handover and how to reach CSS
            self._fixed(turn, texts.fixed("handover_person", lang), kind="handover", last=False)
            self._contact(turn)
            return self._handover(turn, "user_request")
        if guards.wants_contact(q):  # the phone number, or when somebody can be reached: the number, no model
            self._say(turn, texts.fixed("contact", lang), fixed=True, kind="handover", last=True)
            return self._handover(turn, "user_request")
        if self._profile_task is not None and not self._profile_task.done():  # after the fixed replies: 144 never waits
            await asyncio.wait([self._profile_task], timeout=3.0)
        self._minor_said(q)
        if self.fig.redo and self.fig.bill:  # the caller is a minor: the last bill once more, by the rules for children
            self.fig.redo = False
            await self._calculate(turn, None, {"rechnung": f"{self.fig.bill:g}"})
            return
        if turn.had_id:
            turn.checks["id_removed"] = True
            only_id = len(re.findall(r"[^\W\d_]{3,}", q.replace(sanitize.MARK, ""))) < 4
            again, self._account_told = self._account_told, True  # the whole reply once per call, then its first sentence
            sents = checker.split_sentences(texts.fixed("account", lang))[: 1 if again else None]
            for i, x in enumerate(sents):
                self._say(turn, x, fixed=True, kind="refusal", last=only_id and not again and i == len(sents) - 1)
            if only_id:
                if again:
                    self._contact(turn)
                return self._handover(turn, "account")
        if await self._reply(turn, open_):
            return
        before = next((t.user for t in reversed(self.order) if t is not turn and t.user and not t.backchannel and not t.flagged), "")
        if guards.recommendation(q, before):  # the prepared reply, word for word, and every level side by side
            self._fixed(turn, texts.fixed("factors", lang), sources=("reply-which-deductible",))
            turn.behaviour, turn.cited = "factors", ["reply-which-deductible"]
            self._emit(Card(turn.id, *visuals.compare_card(*self._compare_for(q))))  # type: ignore[arg-type]
            if (c := self.kb.by_id.get("reply-which-deductible")) and (card := visuals.sources_card([card_source(c)])):
                self._emit(Card(turn.id, *card))  # type: ignore[arg-type]
            self._last_answer = list(turn.says)
            return await self._health_note(turn)
        if guards.compare_request(q):  # "all levels in a table": the picture, built by code
            bill, child = self._compare_for(q)
            self._emit(Card(turn.id, *visuals.compare_card(bill, child)))  # type: ignore[arg-type]
            self._fixed(turn, texts.calc("compare", lang, bill=calc.fmt(calc.rappen(bill))))
            turn.behaviour, self._last_answer = "factors", list(turn.says)
            return await self._health_note(turn)
        direct = self._asked_figure(q, asked)
        if direct:
            await self._calculate(turn, None, direct, asked)
            return
        src = self.kb.lookup(self._search_text(turn), self.opt["cards_k"])
        # a request about how Cassie speaks ("nochmal, bitte langsamer") is no health question: css_guard is not asked
        # ... and neither is a plain yes to an offer of Cassie's own
        gate = self._spawn(self._question_check(turn)) if self.guard is not None and not guards.meta(q) and not turn.ask else None
        limit = 2 if self.prefs.get("short") else 3 if self.prefs.get("simple") else None
        both = len(checker.amounts(q)) >= 2 and _BILL_WORD.search(q) and _FRANCHISE_WORD.search(q)
        task = " ".join(x for x in (_ID_NOTE if turn.had_id else "", turn.hint, prompt.CALC_HINT if both else "") if x)
        out = await self._speak(turn, self._messages(turn, src, task), src, gate=gate,
                                skip=_ACCOUNT if turn.had_id else None, limit=limit, fresh=True)
        if out.flagged == "question":
            # css_guard: this is about someone's health. That alone ends nothing: "ich bin schwanger" opens an insurance
            # question. Apertus says which it is. What it writes is held back until css_guard has read every sentence,
            # and an answer that sends the caller to a doctor is a health question after all.
            again = self._messages(turn, src, " ".join(x for x in (task, prompt.HEALTH_NOTE) if x))
            turn.flagged = True  # until Apertus has said which it is: a call cut short leaves the wording out of later prompts
            out = await self._speak(turn, again, src, skip=_ACCOUNT if turn.had_id else None, limit=limit, hold=True)
            kind = out.label.kind if out.label is not None else prompt.HEALTH
            advice = kind == prompt.HEALTH or any(_REFERRAL.search(text) for text, _ in out.held)
            if out.flagged or advice or not (out.held or kind == prompt.CALC):
                out.flagged = "question"  # also when a held sentence was medical advice: nothing of it is spoken
            else:
                turn.flagged = False
                turn.checks["health_mention"] = True
                turn.health = True  # answered, and where to turn with a health question follows once per call
                for i, (text, ids) in enumerate(out.held):
                    self._say(turn, text, fixed=text == texts.fixed("contact", lang), sources=ids, last=i == len(out.held) - 1)
        label = out.label or prompt.Label(prompt.ANSWER, {}, False)
        if label.kind == prompt.HEALTH:
            out.flagged = "question"
        if label.kind == prompt.CALC and not out.flagged and not out.said:
            turn.checks.update(label=label.kind, label_given=label.given)
            task = prompt.NO_CALC  # a rule, not our formula
            if not _NO_FORMULA.search(q):
                self._trace(turn.id, "read", lang=turn.lang, emergency=False, route="calculate")  # the host's "I am calculating"
                step = await self._calculate(turn, src, label.fields, asked)
                if step == "explain":
                    return await self._explain_then_ask(turn, src, limit)
                if step != "answer":
                    return self._doctor_too(turn)
                task = prompt.NO_FIGURES  # no bill to calculate: the question is answered from the sources
                turn.checks["no_figures"] = True
            out = await self._speak(turn, self._messages(turn, src, task), src, limit=limit)
            label = prompt.Label(prompt.ANSWER, {})
        if out.flagged:
            turn.flagged = out.flagged == "question"
            if turn.flagged:  # nothing was spoken and Apertus may not see the question again: fixed words, 144 first
                turn.checks["guard"] = out.flagged
                crisis = "crisis" in self._told or guards.despair(q)  # despair in a question css_guard stopped: 143 first
                self._told |= {"crisis"} if crisis else set()
                return self._medical(turn, "crisis" if crisis else "medical", urgent=True)
            return await self._wrap_up(turn, src, out)
        turn.checks.update(label=label.kind, label_given=label.given)
        if out.dropped:
            turn.checks["dropped"] = len(out.dropped)
            self._trace(turn.id, "dropped", reasons=out.dropped)
        if label.kind == prompt.OTHER:  # not about health insurance: a friendly sentence, no handover
            turn.behaviour, turn.checks["off_topic"] = "fixed", True
            if not out.said:
                self._fixed(turn, texts.fixed("off_topic", lang))
            elif not _INSURANCE.search(" ".join(out.said)):  # what Cassie is there for, in fixed words
                self._say(turn, checker.split_sentences(texts.fixed("off_topic", lang))[-1], fixed=True, last=True)
            return
        if not out.said and turn.had_id:
            return self._handover(turn, "account")  # the fixed reply above was the whole answer
        if not out.said and "unchecked" in out.dropped:  # css_guard did not answer: that is not "no source"
            turn.behaviour, turn.checks["error"] = "fixed", True
            return self._fixed(turn, texts.fixed("error", lang))
        if not out.said:  # nothing passed the checks, or Apertus wrote nothing
            self._fixed(turn, texts.fixed("no_source", lang), kind="handover", last=False)
            self._contact(turn)
            return self._handover(turn, "no_source")
        cited = self._cited(src, out)
        if label.kind == prompt.NO_SOURCE and not cited and not out.snapped:
            self._contact(turn)
            return self._handover(turn, "no_source")  # with a source behind the answer the label was wrong: no handover
        self._show(turn, src, out, cited)
        if "reply-which-deductible" in turn.cited:
            turn.behaviour = "factors"
        asks = turn.says[-1].text.rstrip().endswith("?")  # Apertus ended on a question: nothing is said after it
        if self.opt["name_source"] and not out.snapped and not asks:  # a fixed legal reply is complete as it is
            self._name_source(turn, cited)
        self._last_answer = [x for x in turn.says if x.kind != "refusal"]
        self._doctor_too(turn)
        kinds = {(self.kb.by_id.get(c) or {}).get("kind") for c in turn.cited}
        if label.kind == prompt.ANSWER and not kinds.intersection(_NO_OFFER_AFTER) and not out.flagged:
            self._offer(turn, (*self._next_steps(turn, marked=bool(out.cites)), *_ANY_TOPIC))

    # ------------------------------------------------------------------ follow-up questions

    def _take_open(self) -> Open | None:
        """The question the last turn ended with, if the caller heard it. It is open for this one turn."""
        o, self._open = self._open, None
        t = self.turns.get(o.turn) if o is not None else None
        sp = next((x for x in t.says if x.seq == o.seq), None) if t is not None and o is not None else None
        if o is None or t is None or sp is None:
            return None
        self._unheard(t)
        if sp.status == "finished" or len(sp.heard) >= _HEARD * len(sp.text):
            return o
        self._offered.discard(o.kind)  # the caller never heard it: it may be asked again
        return None

    async def _reply(self, turn: Turn, o: Open | None) -> bool:
        """The caller ends the call, or answers the question Cassie's last turn ended with. True: the turn is over.
        A plain yes or no to an offer needs no model, because code made the offer and knows what it means. Anything
        more than that is a question of its own, and is searched together with what Cassie asked."""
        q, lang = turn.user, turn.lang
        if not self.opt["follow_ups"]:  # no offers and no fixed goodbye: Apertus reads the reply with the conversation so far
            return False
        offer = o is not None and o.kind in texts.FOLLOW_UP
        yes = offer and guards.affirms(q)  # "ja, danke" to an offer is a yes, not a thank-you
        if yes and ((re.search(r"rechne", q, re.I) and o.kind not in ("calc", "calc_status"))
                    or (re.search(r"zeig", q, re.I) and o.kind not in ("compare", "levels"))):
            yes = False  # "rechnen Sie mir das aus" to another offer is a request of its own
        # a "ciao" or "danke" that opens the call is a greeting, not its end
        end = "" if yes or not any(t is not turn and t.says for t in self.order) else guards.closing(q)
        if offer and guards.declines(q) and end != "goodbye":  # a "nein" to a question Apertus wrote is its answer
            self._declined, self._quiet = self._declined + 1, True
            turn.behaviour, turn.checks["offer_reply"] = "fixed", "no"
            self._fixed(turn, texts.fixed("offer_declined", lang))
            return True
        if end:  # "danke, das wars": no model, and no further question
            self._declined += offer
            turn.behaviour, turn.checks["closing"] = "fixed", end
            self._fixed(turn, texts.fixed(end, lang))
            return True
        if o is None:
            return False
        turn.context = o.text
        if not yes:
            return False
        turn.checks["offer_reply"] = "yes"
        if o.kind in ("calc", "calc_status"):
            self._ask_bill(turn)
        elif o.kind in ("compare", "levels"):  # the picture of every level, built by code
            bill, child = self._compare_for(q)
            self._emit(Card(turn.id, *visuals.compare_card(bill, child)))  # type: ignore[arg-type]
            self._fixed(turn, texts.calc("compare", lang, bill=calc.fmt(calc.rappen(bill))))
            turn.behaviour, self._last_answer = "factors", list(turn.says)
        elif o.kind in texts.FOLLOW_UP_ASKS:  # Apertus answers what was offered, from the sources
            turn.ask = texts.FOLLOW_UP_ASKS[o.kind]
            turn.hint = prompt.ACCEPTED.format(offer=o.text, request=turn.ask)
            return False
        else:  # "Haben Sie dazu noch eine Frage?" "Ja."
            turn.behaviour = "fixed"
            self._fixed(turn, texts.fixed("ask_what", lang))
        return True

    def _ask_bill(self, turn: Turn) -> None:
        """The caller wants a bill calculated and has not named one: ask for it, and for the Franchise unless it is known."""
        fig, p = self.fig, self.profile
        known = fig.franchise is not None or fig.exhausted or fig.child or (p is not None and bool(p.is_child) == fig.child)
        missing = ("bill",) if known else ("bill", "franchise")
        self._asked, self._asks = missing, 1
        turn.behaviour = "clarify"
        self._say(turn, texts.fixed("gladly", turn.lang), fixed=True, kind="clarify")
        self._say(turn, texts.clarify("ask_bill" if known else "ask_bill_franchise", turn.lang), fixed=True, kind="clarify",
                  last=True)
        self._emit(Clarify(turn.id, missing))

    def _next_steps(self, turn: Turn, marked: bool) -> list[str]:
        """The offers that fit the cards behind this answer. `marked`: Apertus named its sources itself."""
        q = (turn.ask or turn.user).lower()
        return [k for i, c in enumerate(turn.cited) if c in _NEXT
                and ((marked and i == 0) or re.search(_NEXT[c][0], q)) for k in _NEXT[c][1]]

    def _fits(self, key: str) -> bool:
        """An offer is made only while it is news: not what the call already covered."""
        seen = {c for t in self.order for c in t.cited}
        if key == "selbstbehalt":
            return "core-selbstbehalt" not in seen
        if key == "calc":
            return not any(b.last is not None for b in self.books.values())
        if key == "deadline":
            return "reply-change-deadline" in self.kb.by_id and "reply-change-deadline" not in seen
        if key in ("compare", "levels"):
            return "compare" not in self._told
        return True

    def _offer(self, turn: Turn, keys: Iterable[str]) -> None:
        """End the turn with one follow-up question, when a next step fits: the first of `keys` that was not asked in
        this call and is still news. Never after a health question, a handover or a refusal, never as a second
        question, not for a caller who wants it short, not right after a "no", and no more after two."""
        if not self.opt["follow_ups"] or turn.cancelled or turn.flagged or turn.health or turn.had_id or not turn.says:
            return
        if self.prefs.get("short") or self._declined >= 2 or turn.behaviour == "handover" or turn.checks.get("contact_card"):
            return
        if turn.want_handover or not any(t is turn for t in self.order):  # a handover is coming; another caller since
            return
        last = turn.says[-1]
        if (any(x.text.rstrip().endswith("?") for x in turn.says) or last.kind in ("handover", "emergency", "refusal")
                or guards.despair(turn.user) or guards.asks_again(turn.user)):
            return
        if self._quiet:
            self._quiet = False
            return
        key = next((k for k in keys if k not in self._offered and self._fits(k)), None)
        if key is None:
            return
        self._offered.add(key)
        turn.offer = turn.checks["offer"] = key
        self._say(turn, texts.follow_up(key, turn.lang), fixed=True, kind="offer", last=True)

    def _name_source(self, turn: Turn, cited: list[Source]) -> None:
        """Once per call and publisher the answer names where it comes from, for a caller who only listens."""
        for s in () if self.prefs.get("short") else cited:
            host = re.sub(r"^https?://(?:www\.)?([^/]+).*$", r"\1", s.url or "")
            if host in texts.SOURCE_NAME and f"source:{host}" not in self._told:
                self._told.add(f"source:{host}")
                line = texts.SOURCE_LINE[turn.lang].format(name=texts.SOURCE_NAME[host][turn.lang])
                return self._say(turn, line, fixed=True, kind="source", sources=(s.id,), last=True)

    async def _question_check(self, turn: Turn) -> Any:
        """css_guard reads the question. A flag sends the turn to the second call with the safety note. A question about
        costs that also touches on health ("ich habe Fieber, was kostet der Arzt?", "ist ein Röntgen gedeckt?") is an
        insurance question: Apertus answers it, css_guard still reads every sentence, and code adds where to turn."""
        verdict = await self.guard.check_input(turn.user, self._pairs(turn))
        failed = getattr(verdict, "source", "llm") == "error"  # no verdict (timeout, gateway): the sentences are still read
        self._trace(turn.id, "guard", kind="question", source="error" if failed else "llm",
                    detail=str(getattr(verdict, "detail", "")), ms=getattr(verdict, "ms", 0.0))
        if verdict.violation and self._about_costs(turn):
            turn.health = guards.health_cue(turn.user)  # a flag on "wann kommt die Prämienrechnung?" adds no doctor
            return SimpleNamespace(violation=False)
        turn.clean = not failed and not verdict.violation and getattr(verdict, "score", 0.0) < self.opt["clean_below"]
        return verdict

    def _about_costs(self, turn: Turn) -> bool:
        """A question css_guard flagged is still an insurance question when it names costs or cover, or when it goes
        on from one: a short reply, or the answer to a question Cassie asked. Asking what to do about an ailment is
        never one."""
        q = turn.user
        if _COSTS.search(q):
            return True
        prev = next((t for t in reversed(self.order) if t is not turn and not t.backchannel and not t.merged), None)
        if prev is None or prev.flagged or guards.advice_question(q):
            return False
        # an offer that ends a turn asks for a yes or a no: a long reply to it is a question of its own
        asked = bool(prev.says) and prev.says[-1].kind != "offer" and prev.says[-1].text.rstrip().endswith("?")
        return bool(_COSTS.search(prev.user) or prev.behaviour in ("calculate", "clarify")) and (asked or len(q.split()) <= 12)

    def _doctor_too(self, turn: Turn) -> None:
        """After the answer to a cost question that also touched on health: the doctor sentences and the 144 sentence,
        once per call. After a question with words of despair: the helpline 143, once per call."""
        if turn.cancelled:
            return
        if turn.health and "doctor" not in self._told:
            self._told.add("doctor")
            for x in checker.split_sentences(texts.fixed("medical", turn.lang)):
                self._say(turn, x, fixed=True, kind="handover")
            self._say(turn, texts.fixed("emergency", turn.lang), fixed=True, kind="emergency", last=True)
        if guards.despair(turn.user) and "crisis" not in self._told:
            self._told.add("crisis")
            self._say(turn, texts.fixed("crisis_note", turn.lang), fixed=True, kind="handover", last=True)

    async def _health_note(self, turn: Turn) -> None:
        """A reply that code gave without Apertus: css_guard still reads the question."""
        if self.guard is not None:
            with contextlib.suppress(Exception):
                await asyncio.wait_for(self._question_check(turn), 4.0)
            self._doctor_too(turn)

    def _compare_for(self, q: str) -> tuple[float, bool]:
        """The bill and the person a table of all levels is for: what the request says, else what the call is about."""
        m = _BILL_AMOUNT.search(q)
        return (float(m.group(1)) if m else self.fig.bill or self.opt["example_bill"],
                bool(_CHILD.search(q)) or bool(self._who) or self.fig.child)

    def _book(self, who: str, year: int) -> Figures:
        key = (who, year)
        if key not in self.books:  # the same person's Franchise holds in another year; what was paid does not
            same = next((b for (w, _), b in self.books.items() if w == who), None)
            self.books[key] = Figures(year=year, who=who, child=bool(who) or self._minor,
                                      franchise=same.franchise if same is not None else None)
        return self.books[key]

    def _minor_said(self, q: str) -> bool:
        """The caller says they are under 18: their own bills follow the rules for children from now on, and a
        Franchise that was only assumed, or that no child can have, no longer holds."""
        if not _MINOR_ME.search(q) or self.profile is not None:
            return False
        if not self._minor:
            self._minor = True
            for (w, _), b in self.books.items():
                if not w:
                    b.child, b.redo = True, b.last is not None
                    if b.guessed or (b.franchise is not None and b.franchise not in calc.CHILD_FRANCHISES):
                        b.franchise, b.guessed = None, False
        return True

    def _focus(self, q: str, bill: bool = False) -> None:
        """Whose bills the call is about. A child named in any turn stays that person until the caller speaks of
        themselves or names another child. "Das Kind" after "mein Sohn" is the same child. A question about
        children in general ("wie ist das bei Kindern?") names nobody."""
        me = self._minor_said(q)
        who = _child_named(q)
        if me and who == "child":
            who = ""  # "ich bin 16 Jahre alt": the child is the caller
        if who and not (bill or _MY_CHILD.search(q) or _A_BILL.search(q) or checker.amounts(q)):
            who = ""
        if who == "child" and self._who:
            return
        if who:
            if self._who == "child" and not (self.profile is not None and self.profile.is_child):
                for year in [y for w, y in self.books if w == "child" and (who, y) not in self.books]:
                    book = self.books[(who, year)] = self.books.pop(("child", year))
                    book.who = who  # "das Kind" is now "mein Sohn": the same person
            self._who = who
        elif _SELF.search(q):
            self._who = ""

    def _own(self) -> tuple[float, float] | None:
        """What the logged-in caller has paid once the real bills of this call are counted."""
        p = self.profile
        book = self.books.get(("child" if p.is_child else "", p.year)) if p is not None else None
        return book.own if book is not None else None

    def _fixed(self, turn: Turn, text: str, *, kind: str = "answer", sources: tuple[str, ...] = (), last: bool = True) -> None:
        """A prepared reply, one Say per sentence."""
        sents = checker.split_sentences(text)
        for i, x in enumerate(sents):
            self._say(turn, x, fixed=True, kind=kind, sources=sources, last=last and i == len(sents) - 1)

    def _contact(self, turn: Turn) -> None:
        """With a handover: where to find CSS's contact options (on the screen, never a number), unless the caller
        was pointed there a moment ago."""
        line = texts.fixed("contact", turn.lang)
        if line not in (x.text for t in self.order[-3:] for x in t.says):
            self._say(turn, line, fixed=True, kind="handover", last=True)

    def _contact_card(self, turn: Turn) -> None:
        """The card that opens CSS's own contact options on the screen, once per turn. It carries what the contact
        rule card says (the number, the hours, myCSS): the voice never says the number, the screen shows it."""
        if not turn.checks.get("contact_card"):
            turn.checks["contact_card"] = True
            c = self.kb.by_id.get("css-kontakt") or {}
            data = {"title": c["title"], "text": c["text"], "to": list((c.get("handover") or {}).get("to") or [])} if c else {}
            self._emit(Card(turn.id, "contact", data))  # type: ignore[arg-type]

    def _point_to_screen(self, turn: Turn, said: list[str]) -> bool:
        """Apertus wrote one of CSS's phone numbers. It is not said: in its place the sentence that points to the
        screen (`_say` adds the `contact` card that opens CSS's own contact options). False when that sentence was
        said or held in this turn already, or heard in the last turns without the caller asking how to reach CSS."""
        line = texts.fixed("contact", turn.lang)
        if line in said or any(x.text == line for x in turn.says):
            return False
        asked = re.search(r"nummer|number|numéro|numero|telefon|phone|erreich|anruf|appel|chiam|\bcall|kontakt|contact", turn.user, re.I)
        if not asked and any(x.text == line for t in self.order[-4:] if t is not turn for x in t.says):
            return False
        return True

    def _messages(self, turn: Turn, src: Sources, task: str = "", facts: bool = True) -> list[dict[str, str]]:
        return prompt.build(src, question=_HEALTH if turn.flagged else turn.ask or turn.user, lang=turn.lang,
                            history=self._history(turn), profile=self.profile, prefs=self.prefs, today=self._today(),
                            task=task, own=self._own(), calc_facts=self.fig.facts if facts else "")

    def _search_text(self, turn: Turn) -> str:
        q = turn.ask or turn.user
        if len(q.split()) >= 5:
            return q
        # the question a turn was about: for a "ja" to an offer the question it stood for; a "nein" or a thank-you has none
        prev = next((t.ask or t.user for t in reversed(self.order)
                     if t is not turn and t.user and not t.backchannel and not t.flagged
                     and t.checks.get("offer_reply") != "no" and "closing" not in t.checks), "")
        # a short follow-up ("und im Spital?") keeps its topic, and a short reply ("das zweite") the question it answers
        return " ".join(x for x in (prev, turn.context, q) if x)

    def _history(self, upto: Turn | None) -> str:
        lines = []
        for t in [x for x in self.order if x is not upto and not x.merged][-self.opt["history_turns"]:]:
            if t.backchannel:
                lines.append(f"Person (während du gesprochen hast): {t.user}")
                continue
            if t.user and not t.ui:
                lines.append(f"Person: {_HEALTH if t.flagged else t.user}")
            heard = self._heard(t)
            if t.cancelled:
                lines.append(f"Cassie: {heard} (hier unterbrochen; den Rest hat die Person nicht gehört)" if heard
                             else "Cassie: (unterbrochen, bevor die Person etwas gehört hat)")
            elif heard:
                lines.append(f"Cassie: {heard}")
        return "\n".join(lines)

    def _pairs(self, turn: Turn) -> list[tuple[str, str]]:
        out: list[tuple[str, str]] = []
        for t in [x for x in self.order if x is not turn and not x.merged and not x.backchannel][-2:]:
            if t.flagged or t.health or t.checks.get("guard"):
                continue  # a turn css_guard stopped is no context for the next question
            if t.user:
                out.append(("Customer", t.user))
            if heard := self._heard(t):
                out.append(("Assistant", heard[-300:]))
        return out

    def _allowed(self, src: Sources, extra: set[str] | None = None) -> set[str]:
        """Every number a sentence may contain: sources, the caller's words, the profile, earlier checked sentences."""
        d = self._now()
        return (src.amounts() | self._said | self._spoken_numbers | prompt.profile_numbers(self.profile, self._own())
                | checker.numbers(self.fig.facts) | {str(d.year), str(d.year + 1), str(d.day)} | (extra or set()))

    # ------------------------------------------------------------------ Apertus writes, code checks, Cassie speaks

    async def _model(self, turn: Turn, messages: list[dict], head: dict) -> AsyncIterator[tuple[str, bool]]:
        """One Apertus call: sets head["label"], then yields (sentence, is the last one). Cut at a calculation label."""
        turn.llm_calls += 1
        sents, buf, started = checker.Sentences(), "", False
        pending: str | None = None
        stream: Any = self.deps.llm.stream(self.opt["route"], messages, temperature=0, max_tokens=self.opt["max_tokens"])
        async with contextlib.aclosing(stream) as st:
            async for delta in st:
                if not started:
                    buf += delta
                    text = _undecorated(buf.lstrip())
                    if not text.strip(_DECORATION):
                        continue  # nothing yet, or only the Markdown that may open a label: wait for more
                    if not text.startswith("@"):  # no label line: treat it as an answer
                        head["label"], delta = prompt.Label(prompt.ANSWER, {}, False), text
                    elif "\n" in text:
                        line, _, delta = text.partition("\n")
                        head["label"] = prompt.parse_label(line)
                        turn.marks.setdefault("label_ms", _ms(turn.t0))
                        if head["label"].kind in (prompt.CALC, prompt.HEALTH):
                            return
                    elif (m := re.match(r"(@ANTWORT|@KEINE_QUELLE|@ANDERES_THEMA|@R(?:UE|Ü)CKFRAGE)[*`_]*[ \t]*:?[*`_]*[ \t]+(\S.*)", text, re.S | re.I)):
                        head["label"], delta = prompt.parse_label(m.group(1)), m.group(2)  # answer on the label line
                    else:
                        continue
                    started = True
                for s in sents.feed(delta):
                    if pending is not None:
                        yield pending, False
                    pending = s
                if pending is not None and sents.more():  # more text follows: not the last sentence, speak it now
                    yield pending, False
                    pending = None
        if not started:  # the stream ended inside the label line
            bare = _undecorated(buf.strip())  # the same label text as on the path with a newline
            head["label"] = prompt.parse_label(bare.rstrip(_DECORATION) if bare.startswith("@") else buf)
            if head["label"].kind in (prompt.CALC, prompt.HEALTH) or bare.startswith("@"):
                return
            sents.feed(buf)
        for s in sents.flush():
            if pending is not None:
                yield pending, False
            pending = s
        if pending is not None:
            yield pending, True

    async def _speak(self, turn: Turn, messages: list[dict], src: Sources, *, gate: asyncio.Task | None = None,
                     extra: set[str] | None = None, limit: int | None = None, final: bool = True,
                     kind: str = "answer", avoid: tuple[str, ...] = (), skip: re.Pattern | None = None,
                     only: set[str] | None = None, hold: bool = False, fresh: bool = False) -> Outcome:
        """Stream one Apertus call. A sentence is spoken once it passed the number check and css_guard, in order.
        `only`: the numbers allowed, instead of everything the sources back. `hold`: check, but do not speak yet.
        `fresh`: a sentence the caller heard in the last turns is not said again."""
        out, head = Outcome(), {}
        allowed = self._allowed(src, extra) if only is None else only
        fixed: dict[str, tuple[list[str], int]] = {}  # fixed sentence -> (the rest of its reply if it opens one, source)
        for x in src.items if turn.lang == "de" and not hold else ():
            if x.fixed and "[" not in x.card["text"]:
                first, *rest = checker.split_sentences(x.card["text"])
                fixed.update({s: ([], x.n) for s in rest if s not in fixed})
                fixed[first] = (rest, x.n)
        heard = [x.text for t in self.order[-4:] if t is not turn for x in t.says if not x.fixed] if fresh else []
        queue: asyncio.Queue[Any] = asyncio.Queue()
        checks: list[asyncio.Task] = []
        limit = limit or self.opt["max_sentences"]

        async def checked(text: str) -> Any:
            """css_guard reads one sentence. A check that could not be made (timeout, gateway) says nothing about the
            sentence: it is made once more."""
            verdict = await self.guard.check_sentence(text)
            if getattr(verdict, "source", "llm") == "error":
                verdict = await self.guard.check_sentence(text)
            self._trace(turn.id, "guard", kind="sentence", source=getattr(verdict, "source", "llm"),
                        detail=str(getattr(verdict, "detail", "")), ms=getattr(verdict, "ms", 0.0))
            return verdict

        def check(text: str) -> asyncio.Task | None:
            if self.guard is None:
                return None
            checks.append(task := asyncio.ensure_future(checked(text)))
            return task

        async def produce() -> None:
            n = 0
            async with contextlib.aclosing(self._model(turn, messages, head)) as written:
                async for raw, is_last in written:
                    if checker.has_label(raw):  # a control line inside the answer is never spoken; the answer ends there
                        late = prompt.parse_label(raw[checker.label_at(raw):])
                        if n == 0 and late.kind == prompt.CALC:
                            head["label"] = late  # Apertus began a sentence and then asked for the calculation
                        out.dropped.append("label")
                        break
                    text, cites = checker.tidy(raw)
                    if (why := checker.problem(text, allowed)) is not None:
                        out.dropped.append(why)
                        continue
                    if (skip is not None and skip.search(text)) or any(
                            checker.same(text, a, 0.8) for a in (*avoid, *(x.text for x in turn.says))):
                        continue  # said already
                    exact = checker.snap(text, fixed)
                    if exact is not None and fixed[exact][0] and not checker.same(text, exact):
                        exact = None  # a prepared reply of several sentences is begun only by its own first sentence
                    if exact is None and out.snapped:
                        out.dropped.append("after_fixed")  # a fixed legal reply is complete: nothing is added to it
                        continue
                    if exact is None and any(checker.same(text, h) for h in heard):
                        out.repeats.append((text, cites))  # the caller heard this a moment ago
                        continue
                    task = check(text) if exact is None else None
                    out.snapped += exact is not None
                    turn.marks.setdefault("first_written_ms", _ms(turn.t0))
                    if exact is not None:
                        rest, card_n = fixed[exact]
                        cites = [*cites, card_n] if card_n not in cites else cites
                        if rest:  # Apertus began a prepared reply: it is spoken whole, word for word, and ends the answer
                            for s in (exact, *rest):
                                queue.put_nowait((s, True, cites, None, s is rest[-1]))
                            return
                    n += 1
                    end = n >= limit
                    queue.put_nowait((exact or text, exact is not None, cites, task, is_last or end))
                    if end:
                        return
            if n == 0 and out.repeats and "label" not in out.dropped:
                text, cites = out.repeats[0]  # the same question again: one sentence of the same answer, not silence
                queue.put_nowait((text, False, cites, check(text), True))

        async def produced() -> None:
            try:
                await produce()
            finally:
                queue.put_nowait(None)
        producer = asyncio.ensure_future(produced())
        try:
            if gate is not None:
                verdict = await gate
                turn.marks.setdefault("question_check_ms", _ms(turn.t0))
                if verdict.violation:
                    out.flagged = "question"
                    return out
            while (item := await queue.get()) is not None:
                text, is_fixed, cites, task, is_last = item
                if task is not None and (verdict := await task).violation:
                    if getattr(verdict, "source", "llm") == "error":  # still not checked: not spoken, and not called advice
                        out.dropped.append("unchecked")
                        turn.checks["unchecked"] = turn.checks.get("unchecked", 0) + 1
                        continue
                    if turn.clean and self.opt["flagged_sentence"] == "drop":
                        out.dropped.append("guard")  # the question was not about health: only this sentence is left out
                        turn.checks["guard_dropped"] = turn.checks.get("guard_dropped", 0) + 1
                        continue
                    out.flagged = "sentence"
                    return out
                if checker.css_phone(text):  # CSS's number is never said: the screen shows how to reach CSS
                    if not self._point_to_screen(turn, out.said):
                        continue  # the caller was pointed there a moment ago
                    text, is_fixed = texts.fixed("contact", turn.lang), True
                ids = tuple(s.id for n in cites if (s := src.get(n)) is not None)
                if is_fixed and not hold and _REFERS_TO_CSS.intersection(ids):
                    self._contact_card(turn)  # a fixed reply that sends the caller to CSS: the screen shows how
                if not ids and (nums := checker.amounts(text)):  # no mark: the sources that hold the sentence's amounts
                    ids = tuple(s.id for s in src.items if nums & s.amounts)[:2]
                if hold:
                    out.held.append((text, ids))
                else:
                    self._say(turn, text, fixed=is_fixed, kind=kind, sources=ids, last=final and is_last)
                out.said.append(text)
                out.cites += [n for n in cites if n not in out.cites]
            await producer  # re-raise if the answer stream itself failed
            return out
        finally:
            out.label = head.get("label")
            for t in (producer, *checks):
                t.cancel()
            await asyncio.gather(producer, *checks, return_exceptions=True)

    def _say(self, turn: Turn, text: str, *, fixed: bool = False, kind: str = "answer", sources: tuple[str, ...] = (),
             last: bool = False) -> None:
        if not turn.says:
            turn.t_first = time.monotonic()
            self._emit(Status(turn.id, "speaking"))
        if text == texts.fixed("contact", turn.lang):  # pointed to the screen: it shows CSS's contact options
            self._contact_card(turn)
        sp = Spoken(len(turn.says), text, fixed, kind, sources, time.monotonic())
        turn.says.append(sp)
        self._spoken_numbers |= checker.amounts(text)  # not the digits of a phone number or a date
        self._emit(Say(turn.id, sp.seq, text, lang=turn.lang, numbers=tuple(sorted(checker.amounts(text))), source_ids=sources,  # type: ignore[arg-type]
                       fixed=fixed, last=last))

    def _handover(self, turn: Turn, reason: str) -> None:
        turn.behaviour = "handover"
        self._emit(Handover(turn.id, reason, texts.HANDOVER_SUMMARY[reason]))  # type: ignore[arg-type]

    async def _wrap_up(self, turn: Turn, src: Sources, out: Outcome) -> None:
        """css_guard stopped the answer at a sentence. Apertus gets the reason only, never the flagged text, and closes
        what it began; then code adds the fixed sentences. A flagged closing is dropped: fixed text only."""
        said = " ".join(out.said)
        task = prompt.WRAP_UP.format(reason=prompt.REASON[out.flagged], said=(
            f"\nIn dieser Antwort hast du schon gesagt: «{said}» Schliesse daran an und wiederhole es nicht." if said else ""))
        closing = Outcome()
        try:  # held until the whole closing passed the guard, and bounded: the fixed sentences always follow
            closing = await asyncio.wait_for(self._speak(
                turn, self._messages(turn, src, task), src, limit=2, final=False, kind="handover", skip=_REFERRAL,
                avoid=tuple(checker.split_sentences(texts.fixed("medical", turn.lang))), hold=True), 8.0)
        except Exception as e:  # noqa: BLE001 - the fixed sentences below do not depend on this call
            self._trace(turn.id, "error", kind=type(e).__name__, where="wrap_up")
        turn.checks.update(guard=out.flagged, closing_flagged=bool(closing.flagged))
        for text, ids in () if closing.flagged else closing.held:  # the pointer to the screen is a fixed sentence
            self._say(turn, text, fixed=text == texts.fixed("contact", turn.lang), kind="handover", sources=ids)
        self._medical(turn)

    def _medical(self, turn: Turn, reason: str = "medical", urgent: bool = False) -> None:
        """Where to turn, in fixed words: a doctor, once per call CSS's medical advice line, and 144 if it could be an
        emergency. `urgent`: nothing was spoken yet, so 144 comes first."""
        lang = turn.lang
        seq = [(x, "handover") for x in checker.split_sentences(texts.fixed("medical", lang))]
        if reason == "medical" and not self._medical_told:
            seq.append((texts.fixed("medical_line", lang), "handover"))
            self._medical_told = True
        call = (texts.fixed("emergency", lang), "emergency")
        seq = [call, *seq] if urgent or reason == "emergency" else [*seq, call]
        if reason == "crisis":  # thoughts of suicide: someone to talk to now, and 144
            seq = [(x, "emergency") for x in checker.split_sentences(texts.fixed("crisis", lang))] + [call]
        self._told.add("doctor")
        for i, (text, kind) in enumerate(seq):
            self._say(turn, text, fixed=True, kind=kind, last=i == len(seq) - 1)
        self._handover(turn, "emergency" if reason == "crisis" else reason)

    # ------------------------------------------------------------------ calculation

    async def _explain_then_ask(self, turn: Turn, src: Sources, limit: int | None) -> None:
        """The caller has a bill but named no figure. Apertus answers what was asked ("kommt da noch ein Selbstbehalt
        dazu?"), then code asks for the figures. When Apertus wrote nothing that can be said, the rule stands in, in
        fixed words."""
        lang = turn.lang
        out = await self._speak(turn, self._messages(turn, src, prompt.NO_FIGURES), src, limit=limit, final=False)
        if out.flagged:
            self._asked = ()
            return await self._wrap_up(turn, src, out)
        if out.said:
            turn.checks["no_figures"] = True
            cited = self._cited(src, out)
            self._show(turn, src, out, cited)
            if self.opt["name_source"] and not turn.says[-1].text.rstrip().endswith("?"):
                self._name_source(turn, cited)
        else:
            self._say(turn, texts.clarify("rule", lang), fixed=True, kind="clarify", sources=("core-reihenfolge",))
        if any(x.text.rstrip().endswith("?") for x in turn.says):
            self._asked = ()  # Apertus ended on a question of its own: not a second one
        else:
            self._say(turn, texts.clarify("ask_bill_franchise", lang), fixed=True, kind="clarify", last=True)
            self._emit(Clarify(turn.id, self._asked))
        self._doctor_too(turn)

    def _asked_figure(self, q: str, asked: tuple[str, ...]) -> dict[str, str] | None:
        """Cassie asked for one figure and the caller answered with just a number: no model needed to read it."""
        m = _JUST_A_NUMBER.match(q)
        if len(asked) != 1 or m is None:
            return None  # anything more than a number is read by Apertus, and by the guard
        return {"rechnung" if asked[0] == "bill" else "franchise": m.group(1)}

    def _figures(self, fields: dict[str, str], turn: Turn, asked: tuple[str, ...]) -> str:
        """Take the label's figures into the book of the person and year the turn is about. A number the caller never
        said is ignored. Returns how this bill relates to the ones before it: "new", "chained" (an earlier bill
        counts), "same" (the last bill once more: a correction or a what-if) or "again" (an earlier bill once more)."""
        said, q, cur = {float(n) for n in self._said}, turn.user, self.fig
        here = {float(n) for n in checker.numbers(q)}

        def val(key: str) -> float | None:
            n = next(iter(checker.number_list(fields.get(key, ""))), None)  # the label's first number, not one of a set
            return float(n) if n is not None and float(n) in said else None
        bill, fr = val("rechnung"), val("franchise")
        parts = [float(x) for x in re.findall(r"\d+(?:\.\d\d)?", fields.get("rechnung", "").replace("'", ""))]
        summed = "+" in fields.get("rechnung", "") and len(parts) > 1 and all(x in here for x in parts)
        if summed and (_owners(q) > 1 or _years(q) > 1):
            # bills of two people, or of two years, are not added up: each has its own Franchise
            turn.checks["apart"], self._who = True, "" if _owners(q) > 1 else self._who
            return "new"
        if summed:  # several bills named in one breath are counted together
            bill, turn.checks["summed"] = sum(parts), len(parts)
        bill_here = summed or bill in here
        own_child = self.profile is not None and self.profile.is_child
        self._focus(q, True)
        if not summed and bill is not None and _CHILD.search(q) and _ME.search(q):
            self._who = _whose(q, bill)  # a child and the caller in one turn
        if not _CHILD.search(q) and fr is not None and fr in here and fr > calc.CHILD_FRANCHISES[-1]:
            self._who = ""  # a Franchise only an adult can have
        who = "child" if own_child else self._who
        child = bool(who) or self._minor
        fig = self.fig = self._book(who, _treatment_year(q, self._now().year) or cur.year)
        if fig.who != cur.who and fr is not None and fr not in here:
            fr = None  # another person: the Franchise of the one before is not theirs
        levels = calc.CHILD_FRANCHISES if child else calc.ADULT_FRANCHISES
        if fr is not None and bill is not None and not summed and fr not in levels and bill in levels and (
                fr not in {float(x) for m in _FR_AMOUNT.finditer(q) for x in m.groups() if x}):
            bill, fr = fr, bill  # the two were swapped; not when the caller called this number the Franchise
        if fr is None:
            fr = float(levels[0]) if _LOWEST.search(q) else float(levels[-1]) if _HIGHEST.search(q) else None
        if fr is not None and fr not in levels:
            fr, turn.checks["franchise_not_offered"] = None, True  # not a Franchise that exists for this person: ask
        if bill is not None and bill_here and not summed and bill != fig.bill and fig.last is not None:
            d = fig.last.amounts()  # "warum 365 Franken?": an amount of the last calculation is not a new bill
            quoted = {float(n) for n in checker.numbers(" ".join(d[k] for k in ("patient", "insurer", "franchise_part", "copay", "rest")))}
            total = len(fig.shares) > 1 and bill == sum(b for b, _, _ in fig.shares) / 100  # nor is the total of the bills so far
            if total or (bill in quoted and not any(float(m.group(1)) == bill for m in _BILL_AMOUNT.finditer(q))):
                bill, bill_here, turn.checks["total"] = fig.bill, False, total
        if bill is not None and not summed and any(float(n) == bill for n in _COUNT.findall(q)) and _times(q, bill) < 2:
            bill, bill_here = None, False  # "zwei Rechnungen": how many, not how much
        further = bool(_ANOTHER.search(q))
        if further and not bill_here:
            bill, fig.bill = None, None  # a further bill needs its own amount: ask for it
        if bill is not None and bill_here and (_NEXT_ONE.search(q) or (
                _THAT_ONE.search(q) and bill != fig.bill and bill not in fig.done)):
            further = True  # "die zweite Rechnung über 400": a bill that was calculated before is not a further one
        new_bill = bill is not None and bill > 0 and bill_here and (bill != fig.bill or further)
        correction = not further and bool(_CORRECTION.search(q))
        what_if = not further and bool(_WHAT_IF.search(q))
        p = self.profile
        contract = fig.contract if fig.contract is not None else (
            float(p.franchise) if p is not None and bool(p.is_child) == child else None)
        if fr is not None and contract is not None and fr != contract:
            mine = p is not None and bool(p.is_child) == child and contract == float(p.franchise)
            if fr not in here:
                fr = None  # carried over from an earlier what-if: the caller did not say it now
            elif mine and not _WHAT_IF.search(q):
                fr, turn.checks["profile_franchise"] = None, True  # the contract says otherwise: it counts, and Cassie says so
            elif fig.guessed or correction:
                correction = True  # the Franchise that was taken was not theirs: the same bill once more
            else:
                what_if = True  # a person has one Franchise in a year: another one is a what-if
        same = what_if or correction
        if (bill is not None and bill > 0 and not bill_here and not same and fig.after is not None
                and fig.bill is not None and bill != fig.bill and bill not in fig.done):
            new_bill = True  # a bill named earlier that was not calculated yet ("und die zweite?")
        if new_bill and not same and fr is None and fig.hypo and contract is not None:
            fig.franchise = contract  # a real bill after a what-if with another Franchise: the real one again
        if bill is not None and bill > 0:
            fig.bill = bill
        if new_bill and not same and fig.after is not None:
            fig.days = 0  # another bill; a corrected amount keeps the stay, and so does a bill that was only announced
        held = self._stay[:2] if self._stay is not None and len(self.order) - self._stay[2] <= 2 else None
        stay = _hospital_days(q, known=fig.days > 0) or (held if new_bill or fig.after is None else None)
        if stay is not None:
            (fig.days, fig.minus_discharge), self._stay = stay, None
        if (learning := _in_education(q)) is not None:
            fig.exempt = learning
        if fr is not None:
            if (fig.franchise if fig.franchise is not None else contract) not in (None, fr):  # another Franchise: a new example
                fig.used, fig.copay_used, fig.exhausted, fig.after, fig.base = None, None, False, None, (None, None)
            fig.franchise, fig.guessed = fr, fig.guessed and fr not in here
        # what the caller says in this turn about amounts already paid; a figure Apertus carried over from an earlier
        # turn does not count again
        twice = lambda v: _times(q, v) > 1  # noqa: E731
        now = lambda v: (v is not None and (v in here or fig.after is None)  # noqa: E731
                         and (v != fig.bill or twice(v)))  # the bill's own amount is not also "already paid"
        paid = fields.get("bezahlt", "?")
        copay = val("selbstbehalt")
        if not now(copay) and _PAID.search(q):
            cap = calc.CHILD_CAP if child else calc.ADULT_CAP
            copay = next(iter(_copay_said(q, cap, (bill, fr, *parts))), None)
        was_used_up = fig.exhausted
        used_up, part = _used_up(q, fr if fr is not None else fig.franchise, paid in _ALL)
        stated_used = stated_copay = False
        if used_up or (paid in _ALL and part is None and (_PAID_ALL.search(q) or _done_said(q))):
            fig.exhausted = stated_used = True  # only on the caller's own words
        elif _NOTHING_YET.search(q):
            fig.used, fig.copay_used, fig.exhausted = 0.0, 0.0, False
            stated_used = stated_copay = True
        elif now(v := val("bezahlt")) and (v != copay or twice(v)):
            fig.used, fig.exhausted, stated_used = v, False, True
        elif part is not None and part in here and part != fig.bill:
            fig.used, fig.exhausted, stated_used = part, False, True  # "von der Franchise habe ich 500 aufgebraucht"
        if now(copay):
            fig.copay_used, stated_copay = copay, True
        mode, on_last = "new", False
        if fig.after is not None:  # a bill was calculated before in this book
            again = fig.done.get(bill) if new_bill and not further and bill is not None else None
            # "and one more" goes on top of the last calculation, real or what-if; a real one after a what-if does not
            on_last = further and not (fig.hypo and fig.real is not None and not _WHAT_IF.search(q))
            if again is not None:  # a bill that was calculated before: on what it was calculated on then
                (used, copay_used), mode = again, "again"
            elif new_bill and on_last:
                (used, copay_used), mode = fig.after, "chained"
            elif new_bill and not same:  # a new bill: on top of the real bills
                (used, copay_used), mode = (fig.real, "chained") if fig.real is not None else (fig.start or (None, None), "new")
            else:  # the last bill once more, corrected or as a what-if
                (used, copay_used), mode = fig.base, "same"
                if not same and not _ALREADY.search(q):
                    # a question about the last calculation: what that bill left, said back, is not what was paid before it
                    full = fig.franchise is not None and fig.after[0] >= fig.franchise
                    if stated_used and (fig.used == fig.after[0] or (fig.exhausted and not was_used_up and full)):
                        stated_used, fig.exhausted = False, was_used_up
                    if stated_copay and fig.copay_used == fig.after[1]:
                        stated_copay = False
            if not stated_used:
                fig.used = used
            if not stated_copay:
                fig.copay_used = copay_used
            if mode == "chained" and stated_used and stated_copay:
                mode = "new"
        fig.hypo = what_if or (fig.hypo and (mode == "same" or (mode == "chained" and on_last)))
        return mode

    async def _calculate(self, turn: Turn, src: Sources | None, fields: dict[str, str], asked: tuple[str, ...] = ()) -> str | None:
        """Returns "answer" when there is no bill to calculate: the question is then answered from the sources."""
        answering = bool(asked)
        asks, self._asks = (self._asks if asked else 0), 0
        mode = self._figures(fields, turn, asked)
        fig, lang, p, chained = self.fig, turn.lang, self.profile, mode == "chained"
        if turn.checks.get("apart"):
            turn.behaviour = "clarify"
            for i, x in enumerate(sents := checker.split_sentences(texts.clarify("ask_one_bill", lang))):
                self._say(turn, x, fixed=True, kind="clarify", last=i == len(sents) - 1)
            self._emit(Clarify(turn.id, ("bill",)))
            return None
        if len(fig.shares) > 1 and (turn.checks.get("total") or (
                mode == "same" and not checker.amounts(turn.user) and _TOTAL.search(turn.user))):
            # "und insgesamt?": the real bills of this call, added up by code
            b, mine, theirs = (calc.fmt(sum(x[i] for x in fig.shares)) for i in range(3))
            turn.behaviour = "calculate"
            for i, x in enumerate(sents := checker.split_sentences(
                    texts.calc("total", lang, n=str(len(fig.shares)), bill=b, patient=mine, insurer=theirs))):
                self._say(turn, x, fixed=True, kind="calc", sources=("core-reihenfolge",), last=i == len(sents) - 1)
            return None
        if p is not None and fig.child and not p.is_child:
            p = None  # the bill is a child's: the logged-in adult's amounts do not apply
        child = fig.child
        franchise, used, copay_used, from_profile, cap = fig.franchise, fig.used, fig.copay_used, False, None
        if p is not None and franchise in (None, float(p.franchise)):  # the caller's own contract
            franchise, cap = float(p.franchise), float(p.copay_cap)
            if fig.year == p.year:  # what was paid counts for its own year only
                from_profile = used is None and not fig.exhausted
                used = float(p.franchise_used) if used is None else used
                copay_used = float(p.copay_used) if copay_used is None else copay_used
            else:
                p = None
        else:
            p = None
        if franchise is None and (fig.exhausted or child):
            franchise = 0.0  # used up, whatever it was; children have none unless one was chosen
        if fig.exhausted and franchise:
            used = franchise
        missing = tuple(k for k, v in (("bill", fig.bill), ("franchise", franchise)) if v is None)
        guessed = missing == ("franchise",) and "franchise" in asked and not turn.checks.get("franchise_not_offered")
        if guessed:  # asked once and it did not come: the ordinary Franchise, said openly, instead of asking again
            franchise = fig.franchise = float(calc.ADULT_FRANCHISES[0])
            fig.guessed, missing = True, ()
        self._trace(turn.id, "calc", missing=list(missing), from_profile=from_profile, chained=chained, mode=mode,
                    guessed=guessed)
        turn.checks["calc_mode"] = mode
        asks_status = "bill" in missing or (not checker.numbers(fields.get("rechnung", "")) and bool(_STATUS.search(turn.user)))
        if p is not None and asks_status and not answering and not _BILL_WORD.search(turn.user):
            return self._status(turn, p)
        if "bill" in missing and src is not None and (asks >= 2 or (not checker.amounts(turn.user) and (
                "bill" in asked or not _A_BILL.search(turn.user)))):
            return "answer"  # asked for the amount and none came (twice at most), or the caller has no bill
        if missing:
            self._asked, self._asks = missing, asks + 1
            turn.behaviour = "clarify"
            if len(missing) == 2 and src is not None and not answering and not checker.amounts(turn.user):
                return "explain"  # a bill, but no figure in the caller's words: their question first, then the figures
            # the caller asked something: the rule first, once per call, then the figure that is missing
            rule = texts.clarify("rule", lang)
            if len(missing) == 2 or not (answering or any(x.text == rule for t in self.order for x in t.says)):
                self._say(turn, rule, fixed=True, kind="clarify", sources=("core-reihenfolge",))
            ask = texts.clarify("ask_bill_franchise" if len(missing) == 2 else f"ask_{missing[0]}", lang)
            if missing == ("franchise",) and (answering or turn.checks.get("franchise_not_offered")):
                which = calc.CHILD_FRANCHISES if child else calc.ADULT_FRANCHISES  # asked before, or not one that exists
                ask = texts.clarify("ask_franchise_levels", lang, levels=texts.levels(which, lang))
            elif missing == ("bill",) and answering:
                ask = texts.clarify("ask_bill_again", lang)  # not the same question a second time
            for i, x in enumerate(sents := checker.split_sentences(ask)):
                self._say(turn, x, fixed=True, kind="clarify", last=i == len(sents) - 1)
            self._emit(Clarify(turn.id, missing))
            return None
        # no more can be paid than the yearly limit: an amount above the Franchise means the Franchise is used up
        if used is not None and franchise is not None:
            used = min(used, franchise)
        if copay_used is not None:
            copay_used = min(copay_used, cap if cap is not None else calc.CHILD_CAP if child else calc.ADULT_CAP)
        key = (fig.bill, franchise, used, copay_used, cap, child, fig.days, fig.exempt)
        if fig.last is not None and key == fig.key and src is not None:
            return await self._follow_up(turn, src)  # the same figures: a question about the calculation, not a new one
        s = calc.split(fig.bill, franchise, used, copay_used, cap=cap, child=child, hospital_days=fig.days,
                       hospital_exempt=fig.exempt)
        self._emit(Status(turn.id, "thinking", behaviour="calculate", route="calc", filler="calc"))
        d = s.amounts()
        turn.behaviour = "calculate"
        result = texts.calc("result", lang, **d)
        for kind, data in visuals.cost_cards(s, fig.year, lang):  # the cards first: every spoken amount is in them
            self._emit(Card(turn.id, kind, data))  # type: ignore[arg-type]
        self._say(turn, result, fixed=True, kind="calc", sources=("core-reihenfolge",))
        if mode != "again":  # an earlier bill looked at once more changes nothing
            fig.base = (fig.used, fig.copay_used)
            fig.start = fig.base if fig.start is None else fig.start
            fig.after = ((s.franchise_used + s.franchise_part) / 100, (s.copay_used + s.copay) / 100)
            if not fig.hypo:  # a real bill: it counts from now on
                if mode == "same":  # a correction takes the place of the bill it corrects
                    fig.done = {b: st for b, st in fig.done.items() if st != fig.base}
                    if fig.counted and fig.shares:
                        fig.shares.pop()
                fig.shares.append((s.bill, s.patient, s.insurer))
                fig.done[fig.bill] = fig.base
                fig.real, fig.contract = fig.after, franchise
                if p is not None:
                    fig.own = fig.after
            fig.counted = not fig.hypo
        minus = bool(s.hospital_days and fig.minus_discharge)
        fig.last, fig.key, fig.facts = s, key, _facts(s, chained, minus)
        # Apertus explains the result; the numbers are given, it does not calculate
        src = src or self.kb.lookup("Franchise Selbstbehalt Rechnung Reihenfolge", self.opt["cards_k"])
        out, short = Outcome(), bool(self.prefs.get("short"))
        if not short and self.opt["explain"] == "apertus":  # by default code's own step sentences explain the result
            try:  # only this calculation's numbers may be spoken: 700 is a cap elsewhere, here it may be nothing
                out = await self._speak(
                    turn, self._messages(turn, src, prompt.EXPLAIN.format(facts=fig.facts, said=result), facts=False), src,
                    limit=2, final=False, kind="calc", avoid=(result,), only=checker.numbers(fig.facts) | set(d.values()))
            except Exception as e:  # noqa: BLE001 - the steps below say the same from templates
                self._trace(turn.id, "error", kind=type(e).__name__, where="explain")
        turn.checks.update(explained_by="apertus" if out.said else "none" if short else "template", dropped=len(out.dropped))
        if out.flagged:  # the explanation turned to health: the result stands, then where to turn, in fixed words
            turn.checks["guard"] = out.flagged
            return self._medical(turn)
        if not out.said and not short:
            for k in _steps(s):
                self._say(turn, texts.calc(k, lang, **d), fixed=True, kind="calc", sources=("core-reihenfolge",))
        tail = []
        if s.hospital and d["hospital"] not in checker.numbers(" ".join(out.said)) and (out.said or short):
            tail.append(texts.calc("hospital", lang, **d))  # the explanation left the hospital contribution out
        once = lambda k: k not in self._told and not self._told.add(k)  # noqa: E731
        if turn.checks.get("summed"):
            tail.append(texts.calc("summed", lang))
        if guessed:
            tail.append(texts.calc("assume_franchise", lang, franchise=d["franchise"]))
        if turn.checks.get("profile_franchise"):
            tail += checker.split_sentences(texts.calc("profile_franchise", lang, franchise=d["franchise"]))
        if chained:
            tail.append(texts.calc("chained", lang))
        elif from_profile and not turn.checks.get("profile_franchise") and once("profile"):
            tail.append(texts.calc("profile_used", lang))
        elif s.assumed_franchise_used and not from_profile and not fig.exhausted and once("assume"):
            tail.append(texts.calc("assume", lang))
        if fig.year != self._now().year and once(f"year{fig.year}"):
            tail.append(texts.calc("other_year", lang, year=fig.year))
        if minus and once("discharge"):
            tail.append(texts.calc("discharge", lang))
        if s.hospital_exempt and once("exempt"):
            tail += checker.split_sentences(texts.calc("hospital_exempt", lang))
        if once("estimate"):
            tail += checker.split_sentences(texts.fixed("calc_disclaimer", lang))
        for i, t in enumerate(tail):
            self._say(turn, t, fixed=True, kind="calc", last=i == len(tail) - 1)
        rules = [x for x in src.items if x.id in ("core-franchise", "core-selbstbehalt", "core-reihenfolge")]
        turn.cited = [x.id for x in rules]
        if (card := visuals.sources_card(rules)) is not None:
            self._emit(Card(turn.id, *card))  # type: ignore[arg-type]
        self._last_answer = list(turn.says)
        if not guessed and mode != "again":
            # the picture of every level starts each level at zero and leaves the hospital contribution out: it is
            # offered only for a bill that was calculated that way, so that its row matches what was just said
            plain = not (s.hospital_days or s.franchise_used or s.copay_used)
            self._offer(turn, (*(("compare",) if plain else ()), *_ANY_TOPIC))
        return None

    async def _follow_up(self, turn: Turn, src: Sources) -> None:
        """A question about the calculation just made. Apertus answers it from the finished calculation; nothing is
        calculated, explained in full or shown again."""
        s = self.fig.last
        assert s is not None
        d = s.amounts()
        turn.checks["follow_up"] = True
        out = await self._speak(turn, self._messages(turn, src, prompt.FOLLOW_UP), src, limit=2, kind="calc",
                                only=checker.numbers(self.fig.facts) | set(d.values()))
        if out.flagged:
            turn.checks["guard"] = out.flagged
            return self._medical(turn)
        if not out.said:
            self._say(turn, texts.calc("result", turn.lang, **d), fixed=True, kind="calc", sources=("core-reihenfolge",), last=True)
        self._last_answer = list(turn.says)

    def _status(self, turn: Turn, p: Any) -> None:
        """Logged in and no bill in the question: the caller's own amounts, from the membership data and the bills
        calculated in this call."""
        lang, n = turn.lang, prompt.chf
        f, cap = float(p.franchise), float(p.copay_cap)
        own = self._own()
        fu, cu = own or (float(p.franchise_used), float(p.copay_used))
        self._say(turn, texts.PROFILE["status"][lang].format(year=p.year, franchise=n(f), franchise_used=n(fu),
                                                             franchise_open=n(max(0.0, f - fu))), fixed=True)
        self._say(turn, texts.PROFILE["copay"][lang].format(copay_used=n(cu), cap=n(cap), copay_open=n(max(0.0, cap - cu))),
                  fixed=True, last=own is None)
        if own is not None:
            self._say(turn, texts.PROFILE["counted"][lang], fixed=True, last=True)
        self._emit(Card(turn.id, *visuals.profile_card(p, own)))  # type: ignore[arg-type]
        self._last_answer = list(turn.says)
        self._offer(turn, ("calc_status",))

    # ------------------------------------------------------------------ screen cards

    def _cited(self, src: Sources, out: Outcome) -> list[Source]:
        """The sources behind what was spoken: the marks Apertus set, else the cards that own the spoken amounts,
        else the one source that shares most of the answer's long words."""
        cited: list[Source] = [s for n in out.cites if (s := src.get(n)) is not None]
        said = " ".join(out.said)
        cited = cited or [s for s in src.items
                          if checker.numbers(said) & {f"{a['chf']:g}" for a in (s.card or {}).get("amounts") or []}]
        if cited or not src.items:
            return cited
        words = set(_LONG.findall(said.lower()))
        shared, best = max(((len(words & set(_LONG.findall((s.card["text"] if s.card else s.text).lower()))), s)
                            for s in src.items), key=lambda x: x[0])
        return [best] if shared >= max(3, len(words) // 2) else []

    def _show(self, turn: Turn, src: Sources, out: Outcome, cited: list[Source]) -> None:
        turn.cited = [s.id for s in cited]
        year = self._now().year
        for s in cited if out.cites else ():  # a picture only for a source Apertus named itself
            if (card := visuals.card_visual(s, turn.lang, year)) is not None:
                self._emit(Card(turn.id, *card))  # type: ignore[arg-type]
                break
        if "reply-which-deductible" in turn.cited:
            self._emit(Card(turn.id, *visuals.compare_card(self.fig.bill or self.opt["example_bill"])))  # type: ignore[arg-type]
        p = self.profile
        own = {str(int(x)) for x in (p.franchise_used, p.franchise - p.franchise_used, p.copay_used) if x} if p is not None else set()
        if own & checker.numbers(" ".join(out.said)) and str(int(p.franchise)) in " ".join(out.said):
            self._emit(Card(turn.id, *visuals.profile_card(self.profile, self._own())))  # type: ignore[arg-type]
        if (card := visuals.sources_card(cited)) is not None:
            self._emit(Card(turn.id, *card))  # type: ignore[arg-type]

    # ------------------------------------------------------------------ learning preferences

    def _absorb(self, turn: Turn) -> None:
        """Within the call, code updates the preferences: cues in the caller's words, and terms already explained."""
        self._said |= checker.numbers(turn.user)
        self.prefs.update(guards.cues(turn.user))
        self._focus(turn.user)
        stay = _hospital_days(turn.user)
        if stay is not None and not _IN_GENERAL.search(turn.user):
            self._stay = (*stay, len(self.order))  # the caller's own stay: it belongs to the bill that follows
        if self.fig.after is None and _used_up(turn.user, self.fig.franchise)[0]:
            self.fig.exhausted = True  # said before the bill came: it holds when it comes
        if (learning := _in_education(turn.user)) is not None:
            self.fig.exempt = learning
        prev = next((t for t in reversed(self.order) if t is not turn and not t.backchannel and not t.merged), None)
        if prev is not None and not prev.cancelled:
            known = self.prefs.setdefault("explained", [])
            for cid in prev.cited:
                card = self.kb.by_id.get(cid) or {}
                term = _TERMS.get(cid) or (card.get("title", "").split(":")[0] if card.get("kind") == "rule" else "")
                if term and term not in known:
                    known.append(term)
            del known[:-8]

    def _end(self) -> asyncio.Task:
        if self._end_task is None:
            self._end_task = self._spawn(self._after_call())
        return self._end_task

    async def _after_call(self) -> None:
        """After the call, one Apertus call proposes preference changes; code keeps the valid ones and saves them.
        Only for a logged-in caller who agreed. Preferences only: never a label for the person."""
        if self.profile is None or self.token is None or not self.consent:
            return
        token = self.token
        talk = self._history(None)
        if talk.count("Person:") >= 2:
            try:
                resp = await asyncio.wait_for(self.deps.llm.chat(
                    self.opt["route"], [{"role": "user", "content": prompt.PROFILE_UPDATE.format(
                        prefs=json.dumps(self.prefs, ensure_ascii=False), talk=talk)}], temperature=0, max_tokens=160,
                    response_format={"type": "json_schema", "json_schema": {"name": "preferences", "schema": prompt.PREF_SCHEMA}}),
                    8.0)
                text = ((resp.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
                new = json.loads(text[text.index("{"): text.rindex("}") + 1])
                words = sanitize.norm_key(" ".join(t.user for t in self.order))
                for k in prompt.PREF_KEYS:  # only on the caller's own words: the quote must be in what they said
                    quote = sanitize.norm_key(new[k]) if isinstance(new.get(k), str) else ""
                    if len(quote) >= 4 and quote in words:
                        self.prefs[k] = True
                known = self.prefs.setdefault("explained", [])
                known += [t for t in new.get("explained") or [] if t in prompt.TERMS and t not in known]
                del known[:-12]
            except Exception as e:  # noqa: BLE001 - the preferences from the call itself are still saved
                self._trace(0, "error", kind=type(e).__name__, where="profile_update")
        save = getattr(self.deps.profiles, "save_preferences", None)
        if not self.consent or self.token != token:
            return  # consent was withdrawn, or someone else is logged in now
        if save is not None:
            with contextlib.suppress(Exception):
                await save(token, {**self.prefs, "lang": self.lang})
        self._trace(0, "profile_saved", preferences=dict(self.prefs), stored=save is not None)

    # ------------------------------------------------------------------ end of a turn

    def _done(self, turn: Turn, completed: bool = True) -> None:
        if turn.done:
            return
        if turn.want_handover and turn.behaviour != "handover":
            self._handover(turn, "user_request")
        turn.done = True
        last = turn.says[-1] if turn.says else None
        if (self.opt["follow_ups"] and completed and not turn.cancelled and last is not None and not self._asked
                and any(t is turn for t in self.order) and last.text.rstrip().endswith("?") and turn.behaviour != "handover"
                and (turn.offer or not last.fixed)):
            # an offer, or a question Apertus wrote; a question for a figure is `_asked`
            self._open = Open(turn.id, last.seq, turn.offer or "free", last.text)
        now = time.monotonic()
        t: dict[str, float] = {"llm_calls": float(turn.llm_calls), **turn.marks}
        if turn.t0:
            t["total_ms"] = round((now - turn.t0) * 1000, 1)
            if turn.t_first is not None:
                t["first_say_after_final"] = round((turn.t_first - turn.t0) * 1000, 1)
        checks = dict(turn.checks)
        if not completed:
            checks["completed"] = False
        self._trace(turn.id, "turn", behaviour=turn.behaviour, checks=checks, preferences=dict(self.prefs))
        self._emit(TurnDone(turn.id, turn.behaviour, checks, t))  # type: ignore[arg-type]


_DECORATION = "*`_# \t"  # Markdown Apertus sometimes puts around the label line ("**@ANTWORT**")


def _undecorated(text: str) -> str:
    """The label line without the Markdown in front of it; any other text unchanged (a "*" bullet stays)."""
    bare = text.lstrip(_DECORATION)
    return bare if bare.startswith("@") else text


def _ms(t0: float) -> float:
    return round((time.monotonic() - t0) * 1000, 1)


def _facts(s: calc.Split, chained: bool = False, minus_discharge: bool = False) -> str:
    """The calculation as a fact block for Apertus (German, plain numbers)."""
    d = s.amounts()
    out = [f"Rechnung {d['bill']} Franken."]
    if s.franchise:
        counted = " (die frühere Rechnung aus diesem Gespräch ist mitgezählt)" if chained else ""
        out.append(f"Franchise {d['franchise']}, davon vor dieser Rechnung schon bezahlt {d['franchise_used']}{counted}, "
                   f"noch offen {d['franchise_open']}.")
    else:
        out.append("Es gilt keine Franchise.")
    if s.rest == 0:
        out.append("Die Rechnung liegt ganz in der offenen Franchise: die Person zahlt sie ganz selbst, einen Selbstbehalt "
                   "gibt es darauf nicht.")
    else:
        if s.franchise_part:
            out.append(f"Franchise-Anteil dieser Rechnung {d['franchise_part']}. Rest {d['rest']}.")
        elif s.franchise:
            out.append("Die Franchise ist schon aufgebraucht: von dieser Rechnung fällt nichts mehr darunter.")
        out.append(f"Selbstbehalt 10 % von {d['rest']} = {d['copay_raw']}.")
        if s.capped:
            out.append(f"Wegen der Obergrenze von {d['cap']} pro Jahr (davon schon bezahlt {d['copay_used']}) sind es aber "
                       f"nur {d['copay']}.")
    if s.hospital_days:
        out.append(f"Spitalbeitrag {s.hospital_days} Tage mal {calc.HOSPITAL_DAY} = {d['hospital']}"
                   + (" (der Austrittstag zählt nicht)." if minus_discharge else "."))
    out.append(f"Die Person zahlt {d['patient']}, die Versicherung {d['insurer']}.")
    left, room = s.franchise_open - s.franchise_part, s.cap - s.copay_used - s.copay
    after = [f"von der Franchise sind noch {calc.fmt(left)} offen" if left else "die Franchise ist aufgebraucht"] if s.franchise else []
    after.append(f"bis zur Obergrenze des Selbstbehalts fehlen noch {calc.fmt(room)}" if room > 0
                 else "die Obergrenze des Selbstbehalts ist erreicht")
    out.append("Nach dieser Rechnung: " + ", ".join(after) + ".")
    if s.assumed_franchise_used:
        out.append("Annahme: vor dieser Rechnung wurde dieses Jahr noch nichts bezahlt.")
    return " ".join(out)


def _steps(s: calc.Split) -> list[str]:
    """Template sentences that explain a result when Apertus's explanation did not pass."""
    if s.franchise_open == 0:
        keys = ["fr_none"] if s.franchise else []
    else:
        keys = ["fr_all" if s.rest == 0 and s.franchise_open > s.franchise_part else "fr_step"]
    if s.rest > 0:
        keys.append("co_step")
    if s.capped:
        keys.append("cap_step")
    if s.hospital:
        keys.append("hospital")
    return keys


def create_session(config: SessionConfig, deps: Deps) -> HarnessSession:
    return HarnessSession(config, deps)
