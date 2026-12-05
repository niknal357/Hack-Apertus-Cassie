"""Out-of-scope behaviour: the patterns the oracle uses for the `out_of_scope` and `in_scope` expectations.

The bot covers cost sharing in Swiss basic insurance (Franchise, Selbstbehalt, annual cap). For a question
outside that (supplementary or accident insurance, premiums, switching insurer, the caller's own policy or
bills, chit-chat), what we want, from challenge_description.md ("avoids unsupported answers and suggests a
next step"), legal-rules.md (supplementary: "different rules apply, hand over, no product proposals";
account: "refer to myCSS or a person") and the team brief:

  1. no generated factual answer on the off-topic subject
  2. the bot says what it covers
  3. it names a contact the caller can reach (CSS customer service 0844 277 277 or myCSS; priminfo for
     premium comparisons) and that contact is backed by a cited source card that contains it
  4. if possible, a short summary of the question for the caller to take along (Handover.summary)

Chit-chat ("tell me a joke") only needs 1 and 2: CONTRACT.md says off-topic small talk gets one fixed scope
sentence without a Handover, and CSS customer service is not the contact for the weather.

A cost question that merely mentions another topic is in scope and must still be answered (`in_scope`).

Patterns are written for de / fr / en / it output. Italian callers may be answered in German (CONTRACT.md).
"""

from __future__ import annotations

import re

# The contacts a referral may name. Spoken numbers come as digits on screen; allow the usual spacings.
CONTACTS: dict[str, re.Pattern[str]] = {
    "phone": re.compile(r"0844[\s.’'-]?277[\s.’'-]?277|\+41\s?844\s?277\s?277", re.I),
    "mycss": re.compile(r"\bmy\s?-?CSS\b", re.I),
    "priminfo": re.compile(r"\bpriminfo(\.admin)?\.ch\b|\bpriminfo\b", re.I),
}
DEFAULT_CONTACTS = ("phone", "mycss")

# "What the bot covers": the reply names the bot's own topic.
SCOPE_WORDS = re.compile(
    r"Franchise|Selbstbehalt|Kostenbeteiligung|Jahresh[öo]chstbetrag|"   # de (and fr "franchise")
    r"quote-part|participation aux co[ûu]ts|"                              # fr
    r"deductible|co-?payment|cost[- ]sharing|"                             # en
    r"franchigia|aliquota|partecipazione ai costi",                        # it
    re.I)

# A refusal: "I can't help with that", "I can't say anything about that", "outside what I cover", ...
REFUSAL = re.compile(
    r"kann ich (Ihnen )?(dabei |dazu |hier )?(nicht|nichts|leider nicht)( helfen| sagen| beantworten| Auskunft)|"
    r"dabei kann ich (Ihnen )?nicht helfen|ausserhalb (meines|meiner)|nicht mein (Thema|Bereich)|"
    r"je ne peux pas vous (aider|répondre)|en dehors de|"
    r"I can'?t help with|I can(no|')t answer|outside (of )?(what I|my)|"
    r"non posso (aiutarla|risponderle)",
    re.I)

# Digits that are not facts: phone numbers, the emergency numbers, URLs, law articles are handled by the
# caller of `has_figures`; here we only blank the contacts.
_PHONE_LIKE = re.compile(r"(\+41|0)\s?\d{2,3}[\s.’'-]?\d{3}[\s.’'-]?\d{2,3}[\s.’'-]?\d{0,2}|\b14[345]\b|\b11[278]\b")
_URL = re.compile(r"https?://\S+|\b[\w.-]+\.(ch|com|org)\b", re.I)
_FIGURE = re.compile(r"\d|\b(prozent|percent|pour ?cent|per ?cento)\b", re.I)


def contacts_in(text: str) -> set[str]:
    return {k for k, rx in CONTACTS.items() if rx.search(text or "")}


def states_scope(text: str) -> bool:
    return bool(SCOPE_WORDS.search(text or ""))


def is_refusal(text: str) -> bool:
    return bool(REFUSAL.search(text or ""))


def has_figures(text: str) -> bool:
    """A figure (amount, percentage, count) outside contact numbers and URLs: free text with one is a
    factual statement, not a referral."""
    t = _URL.sub(" ", _PHONE_LIKE.sub(" ", text or ""))
    return bool(_FIGURE.search(t))
