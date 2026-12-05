"""The router: code picks what happens with a reading. answer / calculate / clarify / factors /
handover / fixed. The model has no say here (arch-bench: routing and maths in code, 0 errors in 756 rows).

A Plan is everything a turn will emit, except when `writer` is set: then the session lets the
70B write the explanation from source cards (writer.py) because no prepared sentence fits.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field, replace
from datetime import datetime
from typing import Any

from css_contract import Profile

from . import calc, checker, guards, texts
from .reader import Reading
from .state import Figures, Sentence, State


@dataclass
class Plan:
    behaviour: str  # answer | calculate | clarify | factors | handover | fixed
    sentences: list[Sentence] = field(default_factory=list)
    cards: list[tuple[str, dict]] = field(default_factory=list)
    clarify: tuple[str, ...] | None = None
    handover: tuple[str, str, bool] | None = None  # reason, summary, needs_consent
    allowed: set[str] = field(default_factory=set)  # numbers from tool results and cited cards
    writer: dict | None = None  # {"question": ..., "cards": [...]} -> the model writes
    route: str = ""  # trace: which branch
    substantive: bool = True  # worth repeating on "repeat"
    # state changes, applied when the turn is committed
    figures: Figures | None = None
    open_question: tuple[str, ...] = ()
    offer: str | None = None
    asked_used: bool = False
    explained: tuple[str, ...] = ()
    detail: str | None = None
    resumed: bool = False
    after_bill: dict | None = None
    # Streamed writer (session._write_plan): sentences and cards that were already emitted while the 70B was
    # still writing. `sentences` / `cards` then hold only the tail (source line, resumed result); the session
    # commits streamed + tail as one answer.
    streamed: list[Sentence] = field(default_factory=list)
    streamed_cards: list[tuple[str, dict]] = field(default_factory=list)


@dataclass
class Ctx:
    sources: checker.Sources
    now: datetime
    text: str  # cleaned caller text
    lang: str
    had_id: bool = False
    ask_used: str = "assume"


def _sents(text: str, *, fixed: bool = False, source_ids: tuple[str, ...] = (), kind: str = "") -> list[Sentence]:
    return [Sentence(s, fixed=fixed, source_ids=source_ids, kind=kind) for s in checker.split_sentences(text)]


def _fixed(key: str, lang: str) -> list[Sentence]:
    return _sents(texts.fixed(key, lang), fixed=True, kind=key)


def _t(table: dict, key: str, lang: str, **kw: Any) -> str:
    return table[key][texts.lang_of(lang)].format(**kw)


def _summary(reason: str, topic: str = "") -> str:
    return texts.HANDOVER_SUMMARY[reason].format(topic=topic or "health insurance")


def _handover(plan_sentences: list[Sentence], reason: str, route: str, topic: str = "") -> Plan:
    return Plan("handover", plan_sentences, handover=(reason, _summary(reason, topic), reason != "emergency"),
                route=route, substantive=False)


def _sources_card(cards: list) -> tuple[str, dict]:
    uniq = {c.id: c for c in cards if c is not None}
    return ("sources", {"sources": [{"id": c.id, "title": c.title, "url": c.url, "as_of": c.as_of}
                                    for c in uniq.values()]})


# contact -> (prepared sentence, evidence the cited card must contain)
_CONTACTS = {"css": ("contact_css", (r"0844 ?277 ?277",)), "priminfo": ("contact_priminfo", (r"priminfo",)),
             "kids_line": ("kids_line", (r"0800 ?444 ?333", r"kids ?line"))}


def _contact(which: str, ctx: "Ctx") -> tuple[list[Sentence], Any | None]:
    """A contact sentence, cited with the source card that holds the contact (no card: said without a source)."""
    key, evidence = _CONTACTS[which]
    card = ctx.sources.support(evidence, ctx.lang)
    ids = (card.id,) if card is not None else ()
    return _sents(texts.fixed(key, ctx.lang), fixed=True, source_ids=ids, kind=f"contact.{which}"), card


def _cited_fixed(key: str, card_id: str, ctx: "Ctx") -> list[Sentence]:
    """A prepared reply that is itself a source card (legal_rules.json reply-*): spoken with that card as source."""
    ids = (card_id,) if ctx.sources.by_id(card_id) is not None else ()
    return _sents(texts.fixed(key, ctx.lang), fixed=True, source_ids=ids, kind=key)


def _refer(lead: list[Sentence], reason: str, route: str, topic: str, ctx: "Ctx", *, scope: bool = True,
           contacts: tuple[str, ...] = ("css",)) -> Plan:
    """Out of scope: say so, say what the bot does, and name a contact the caller can reach (with its source)."""
    out = list(lead)
    if scope:
        out += _fixed("scope_offer", ctx.lang)
    cards = []
    for which in contacts:
        sents, card = _contact(which, ctx)
        out += sents
        if card is not None:
            cards.append(card)
    cards += [c for c in (ctx.sources.by_id(i) for s in lead for i in s.source_ids) if c is not None]
    p = _handover(out, reason, route, topic)
    if cards:
        p.cards.append(_sources_card(cards))
    return p


def _date(iso: str, lang: str) -> str:
    m = re.fullmatch(r"(\d{4})-(\d\d)-(\d\d)", iso or "")
    if not m:
        return ""
    return f"{m[3]}.{m[2]}.{m[1]}" if lang != "en" else f"{m[1]}-{m[2]}-{m[3]}"


def _source_line(card: Any, lang: str) -> Sentence | None:
    """Names the official source aloud (CSS brief: answers "with sources")."""
    if card is None or not card.title:
        return None
    title = card.title.strip().rstrip(".")
    site = re.match(r"https?://(?:www\.)?([^/?#]+)", card.url or "")
    if card.lang != texts.lang_of(lang) and site:
        title = site[1]  # an English sentence does not end in a German title; the sources card has it
    d = ""  # the date is on the sources card; read aloud it is noise, and its digits are not amounts
    table = texts.SOURCE_LINE
    return Sentence(table[texts.lang_of(lang)].format(title=title, date=d), source_ids=(card.id,), kind="source")


# ------------------------------------------------------------------ figures


BillFigures = Figures  # the bill's figures; `hospital_exempt` lives on state.Figures so the state store keeps it


_EDUCATION = re.compile(r"\b(?:in (?:der |einer )?ausbildung|studium|student(?:in|en|innen|s)?|studiere|lehre|"
                        r"lernende[nr]?|[ée]tudiante?s?|[ée]tudes|en formation|apprentie?s?|apprentissage|"
                        r"apprentice(?:ship)?|in (?:full[- ]time )?(?:education|training)|studying)\b", re.I)
_NEGATED_EDUCATION = re.compile(r"\b(?:kein(?:e[nr]?)?|nicht(?: mehr)?|pas|plus|no longer|not)"
                                r"(?: (?:a|an|un|une|im|in|der))*\s+$", re.I)
_AGE = re.compile(r"\b(\d{1,3})[- ](?:jahre?\b|jährig\w*|ans\b|years?[- ]old\b|yo\b)"
                  r"|\b(?:ich bin|i am|i['’]m|aged?) (\d{1,3})(?=[.,!?]|$| (?:und|and)\b)", re.I)


def _hospital_exempt(text: str, previous: bool) -> bool:
    education = _EDUCATION.search(text)
    if education and _NEGATED_EDUCATION.search(text[:education.start()]):
        return False
    age = _AGE.search(text)
    if age and int(age[1] or age[2]) > 25:
        return False
    return bool(education) or previous


_WHAT_IF = re.compile(r"\b(und|was|aber) (wenn|wänn|falls)\b|\bet si\b|\bwhat if\b|\band if\b|\bund bei\b|stattdessen|au lieu|instead|"
                      r"^\W*(nein|nei|non|no|halt|stopp?|moment|entschuldigung|sorry|pardon)\b|\bsondern\b|\bich meine\b|\bje veux dire\b|"
                      r"\bi mean\b|korrigier|\bmais plutôt\b", re.I)  # a follow-up or a correction keeps the other figures


_NOT_THAT = re.compile(r"(\d+(?:\.\d\d)?)[^\d.?!]{0,25}\b(?:nicht|nid|nöd|statt|anstatt|pas|not|instead of|au lieu de) (\d+(?:\.\d\d)?)|"
                       r"\b(?:nicht|nid|nöd|pas|not) (\d+(?:\.\d\d)?)[^\d.?!]{0,25}\b(?:sondern|mais|but) (\d+(?:\.\d\d)?)", re.I)


def merge_figures(st: State, r: Reading, text: str = "") -> Figures:
    """Figures for this turn: what the caller says now wins, then what they said before, then the profile."""
    old = st.figures
    what_if = bool(_WHAT_IF.search(text))
    # "es sind 2500 und nicht 1000": the new number replaces the figure that had the old value
    m = _NOT_THAT.search(text)
    if m:
        new, was = (float(m[1]), float(m[2])) if m[1] else (float(m[4]), float(m[3]))
        if was == old.franchise and new != old.franchise:
            r, what_if = replace(r, franchise=new, bill=None if r.bill == new else r.bill), True
        elif was == old.bill and new != old.bill:
            r, what_if = replace(r, bill=new, franchise=None if r.franchise == new else r.franchise), True
    # What the caller said in earlier turns stays valid until they give a complete new case.
    fresh = r.bill is not None and r.franchise is not None
    keep_old = not fresh or bool(st.open_question) or what_if
    if old.example and not r.example and r.bill is not None and not st.open_question and not what_if:
        keep_old = False  # their own bill after a made-up example: the example's figures are not theirs
    if what_if and old.example:
        r = _as_example(r)
    base = old if keep_old else Figures()
    another_bill = bool(guards.ANOTHER_BILL.search(text))
    same_bill = r.bill is None or (not another_bill and (what_if or (old.bill is None and "bill" in st.open_question)))
    f = BillFigures(
        bill=r.bill if r.bill is not None else base.bill,
        franchise=r.franchise if r.franchise is not None else base.franchise,
        # Used and remaining say the same thing. The one stated now replaces the other one from an earlier
        # turn, so the two are only checked against each other when the caller gives both in one turn.
        franchise_used=r.franchise_used if r.franchise_used is not None else (
            base.franchise_used if r.franchise_left is None else None),
        franchise_left=r.franchise_left if r.franchise_left is not None else (
            base.franchise_left if r.franchise_used is None else None),
        franchise_all_used=r.franchise_all_used or (base.franchise_all_used and r.franchise_used is None
                                                    and r.franchise_left is None),
        copay_used=r.copay_used if r.copay_used is not None else base.copay_used,
        hospital_days=r.hospital_days if r.hospital_days is not None else (base.hospital_days if same_bill else None),
        # About the caller, not about one bill: kept for the next bill, also when that bill restates the
        # deductible (a complete new case). Not taken over from a made-up example.
        hospital_exempt=_hospital_exempt(text, base.hospital_exempt or (old.hospital_exempt and not old.example)),
        child=r.child or base.child or (old.child and not guards.ADULT_SELF.search(text)),  # same child, new bill
        example=r.example if (r.bill is not None or r.franchise is not None or not keep_old) else base.example,
    )
    if "franchise" in st.open_question and r.franchise_left is not None and r.franchise is None:
        # "I meant 750 left" corrects what was previously read as an annual level.
        f.franchise, f.franchise_used = None, r.franchise_used
    if r.franchise is not None and r.franchise_used is None and not r.franchise_all_used and r.franchise != base.franchise:
        if not st.open_question:
            f.franchise_used, f.franchise_left, f.franchise_all_used = None, r.franchise_left, False
    # a further bill in the same year: the bill calculated before has used up deductible and co-payment
    a = st.after_bill
    if (a and keep_old and another_bill and r.bill is not None and old.bill is not None and r.franchise_used is None
            and r.franchise_left is None and not r.franchise_all_used and r.copay_used is None
            and (r.franchise is None or r.franchise == a["franchise"])):
        f.franchise, f.franchise_used, f.copay_used = a["franchise"], a["franchise_used"], a["copay_used"]
        f.franchise_left, f.franchise_all_used, f.example = None, False, old.example
        if old.franchise is None and r.franchise is None:
            # The previous split may have used only a remaining balance, not an annual level.
            f.franchise_left = (calc.rappen(f.franchise) - calc.rappen(f.franchise_used)) / 100
            f.franchise = f.franchise_used = None
    return f


def _as_example(r: Reading) -> Reading:
    return replace(r, example=True)


def _whose_bill(f: Figures, st: State) -> tuple[Profile | None, bool]:
    """The one decision on whose bill this is: the profile that applies to it, and whether it is a child's.
    The calculation, the deductible levels and the check of a remaining amount all use it.
    No profile applies to a made-up example, nor to a child's bill when an adult is signed in (the parent's
    deductible and cap are not the child's). A signed-in child's bill is a child's, unless the caller names
    another deductible that an adult can have too (then it is taken as stated, like anyone's bill)."""
    p = st.profile if not f.example else None
    if p is not None and f.child and not p.is_child:
        p = None
    child = f.child or (p is not None and p.is_child and (
        f.franchise is None or f.franchise == p.franchise or f.franchise not in calc.ADULT_FRANCHISES))
    return p, child


def _calc_inputs(f: Figures, st: State) -> tuple[dict, list[str], bool]:
    """Return the split arguments, missing figures and whether profile data was used."""
    p, child = _whose_bill(f, st)
    used_profile = False
    franchise, used, copay_used, cap = f.franchise, f.franchise_used, f.copay_used, None
    if p is not None:
        if franchise is None:
            franchise, used_profile = float(p.franchise), True
        if franchise == p.franchise:
            if used is None and f.franchise_left is None and not f.franchise_all_used:
                used, used_profile = float(p.franchise_used), True
            if copay_used is None:
                copay_used, used_profile = float(p.copay_used), True
            cap = float(p.copay_cap)
    missing: list[str] = []
    if f.bill is None:
        missing.append("bill")
    if f.franchise_all_used:
        franchise = franchise if franchise is not None else 0.0
        used = franchise
    elif f.franchise_left is not None and (franchise is None or used is None):
        if franchise is None:
            franchise, used = f.franchise_left, 0.0
        else:
            used = max(0.0, franchise - f.franchise_left)
    elif franchise is None:
        missing.append("franchise")
        if used is None:
            missing.append("franchise_used")
    elif used is None and not f.example:
        missing.append("franchise_used")
    args = dict(bill=f.bill, franchise=franchise, franchise_used=used, copay_used=copay_used, cap=cap, child=child,
                hospital_days=f.hospital_days or 0, hospital_exempt=isinstance(f, BillFigures) and f.hospital_exempt)
    return args, missing, used_profile


def _left_conflict(f: Figures, st: State, levels: tuple[int, ...]) -> str | None:
    """The remaining deductible the caller named, checked against the level and the amount used. Returns the
    figure to ask for when they disagree: "franchise" when more is left than the level (or than any level),
    "franchise_used" when level, used and remaining are all there and do not add up."""
    left = f.franchise_left
    if left is None or f.franchise_all_used:
        return None
    level = f.franchise
    own = _whose_bill(f, st)[0]
    if level is None and own is not None:
        level = float(own.franchise)
    if level is None:
        return "franchise" if left > max(levels) else None
    if left > level:
        return "franchise"
    if f.franchise_used is not None and calc.rappen(f.franchise_used) + calc.rappen(left) != calc.rappen(level):
        return "franchise_used"
    return None


# ------------------------------------------------------------------ branches


def _calc_sentences(s: calc.Split, f: Figures, lang: str, detail: str, used_profile: bool, redo: bool,
                    cite: tuple[str, ...], hospital_cite: tuple[str, ...]) -> list[Sentence]:
    a = s.amounts()
    out: list[Sentence] = []

    def add(key: str, cited: bool = False) -> None:
        out.extend(_sents(_t(texts.CALC, key, lang, **a), source_ids=cite if cited else (), kind=f"calc.{key}"))

    brief = detail == "fast"
    if detail == "simple":
        add("lead_simple", True)
    if not brief:
        if used_profile:
            add("profile_used")
        if f.franchise is None and (f.franchise_left is not None) and not used_profile:
            add("head_open")
        elif f.franchise is None and f.franchise_all_used and not used_profile:
            pass  # "Ihre Franchise ist schon aufgebraucht" follows
        else:
            add("head")
            if s.franchise_used > 0 and s.franchise_open > 0:
                add("used")
        if s.copay_used > 0:
            add("copay_used")
        if s.assumed_franchise_used and s.franchise_open > 0:
            add("assume")
        if s.franchise_open == 0:
            add("fr_none")
        elif s.franchise_part >= s.bill:
            add("fr_all", True)
        else:
            add("fr_step", True)
        if s.rest > 0:
            add("co_step", True)
            if s.capped:
                add("cap_step", True)
        if s.hospital_days:
            add("hospital", True)
    elif s.assumed_franchise_used and s.franchise_open > 0:
        add("assume")
    if s.hospital_exempt:
        out.extend(_sents(_t(texts.CALC, "hospital_exempt", lang), source_ids=hospital_cite,
                          kind="calc.hospital_exempt"))
    add("total")
    out.extend(_fixed("calc_disclaimer", lang))
    if redo and not brief:
        add("redo")
    return out


def _cost_card(s: calc.Split, year: int) -> dict:
    n = lambda rp: rp // 100 if rp % 100 == 0 else rp / 100  # noqa: E731
    return {
        "bill": n(s.bill), "franchise_open": n(s.franchise_open), "franchise_part": n(s.franchise_part),
        "copay": n(s.copay), "hospital": n(s.hospital), "patient": n(s.patient), "insurer": n(s.insurer),
        "year": year, "assumptions": s.assumptions(),
        "inputs": {"franchise": n(s.franchise), "franchise_used": n(s.franchise_used),
                   "copay_used": n(s.copay_used), "copay_cap": n(s.cap)},
    }


def _calculate(args: dict, f: Figures, st: State, ctx: Ctx, detail: str, used_profile: bool, redo: bool,
               route: str) -> Plan:
    s = calc.split(**args)
    rule = ctx.sources.support((texts._FR, texts._SB, texts._P10), ctx.lang) or \
        ctx.sources.support((texts._SB, texts._P10), ctx.lang)
    cite = (rule.id,) if rule is not None else ()
    hospital_rule = None
    if s.hospital_exempt:
        hospital_rule = ctx.sources.support((r"spital|hospital|hôpital", r"ausbildung|education|formation"), ctx.lang)
        if hospital_rule is None:
            return _handover(_fixed("no_source", ctx.lang), "no_source", "calc.no_source", "hospital contribution")
    hospital_cite = (hospital_rule.id,) if hospital_rule else ()
    sentences = _calc_sentences(s, f, ctx.lang, detail, used_profile, redo, cite, hospital_cite)
    cards: list[tuple[str, dict]] = [("cost_split", _cost_card(s, ctx.now.year)), ("calc_steps", {"steps": s.steps()})]
    if rule or hospital_rule:
        cards.append(_sources_card([rule, hospital_rule]))
    allowed = {checker.norm(v) for v in s.amounts().values()} | {"15"}
    card = cards[0][1]
    after = {"franchise": card["inputs"]["franchise"],
             "franchise_used": card["inputs"]["franchise_used"] + card["franchise_part"],
             "copay_used": card["inputs"]["copay_used"] + card["copay"]}
    return Plan("calculate", sentences, cards=cards, allowed=allowed, route=route, figures=f, after_bill=after)


_ASK = {"bill": "ask_bill", "franchise": "ask_franchise", "franchise_used": "ask_used", "copay_used": "ask_copay"}


def _check_figures(f: Figures, r: Reading, st: State, ctx: Ctx) -> Plan | None:
    """The caller's figures before any calculation. A figure given with doubt: no calculation, ask."""
    lang = ctx.lang
    if r.unclear and not _NOT_THAT.search(ctx.text):  # "es sind 2500 und nicht 1000" is a clear correction
        for k in r.unclear:
            setattr(f, k, None)
        if "franchise_used" in r.unclear:
            f.franchise_all_used, f.franchise_left = False, None
        out = _fixed("unclear", lang) + _sents(_t(texts.CLARIFY, _ASK[r.unclear[0]], lang), kind="clarify.unclear")
        return Plan("clarify", out, clarify=r.unclear, route="clarify.unclear", figures=f, open_question=r.unclear,
                    substantive=False)
    # A deductible level that does not exist, more paid than the deductible and more co-payment than the yearly
    # cap are asked back one figure at a time by `_correct_figure` (see `plan`, route "calc").
    return None


def _clarify(f: Figures, missing: list[str], st: State, ctx: Ctx, r: Reading) -> Plan:
    lang = ctx.lang
    out: list[Sentence] = []
    rule = ctx.sources.support((texts._SB, texts._P10), lang)
    # Short enough to follow by ear: one sentence of rule, then ONE question (the other figures are asked
    # in the next turn; Clarify.missing still lists all of them for the screen).
    if rule is not None and st.detail != "fast":
        out += _sents(_t(texts.CLARIFY, "rule", lang), source_ids=(rule.id,), kind="clarify.rule")
    first = next(k for k in ("bill", "franchise", "franchise_used") if k in missing)
    key = {"bill": "ask_bill", "franchise": "ask_franchise", "franchise_used": "ask_used"}[first]
    out += _sents(_t(texts.CLARIFY, key, lang), kind=f"clarify.{key}")
    if st.detail != "fast" and len(missing) > 1 and "bill" in missing:
        out += _sents(_t(texts.CLARIFY, "offer_example", lang), kind="clarify.offer_example")
    cards = [_sources_card([rule])] if rule is not None else []
    return Plan("clarify", out, cards=cards, clarify=tuple(missing), route="clarify", figures=f,
                open_question=tuple(missing), offer="example", asked_used="franchise_used" in missing,
                substantive=False)


def _correct_figure(f: Figures, ctx: Ctx, field: str, *, levels: tuple[int, ...] = ()) -> Plan:
    key = "invalid_franchise" if levels else "contradictory_used"
    citations = []
    if levels:
        # bag-legal-deductible-levels, KVV Art. 93 and 103: an insurer may offer fewer levels.
        level_text = ", ".join(map(str, levels))
        sentence = _t(texts.CLARIFY, key, ctx.lang, levels=level_text)
        evidence = (texts._FR, r"\b400,\s*500\b") if levels == calc.CHILD_FRANCHISES else (texts._FR,)
        card = ctx.sources.support(evidence, ctx.lang, [str(n) for n in levels if n])
        if card:
            citations.append(card)
        else:
            sentence = _t(texts.CLARIFY, "ask_franchise", ctx.lang)
    else:
        question = "ask_used" if field == "franchise_used" else "ask_copay_used"
        sentence = _t(texts.CLARIFY, key, ctx.lang) + " " + _t(texts.CLARIFY, question, ctx.lang)
    return Plan("clarify", _sents(sentence, source_ids=tuple(c.id for c in citations), kind=f"clarify.{key}"),
                cards=[_sources_card(citations)] if citations else [], allowed={str(n) for n in levels},
                clarify=(field,), open_question=(field,), figures=f, route=f"clarify.{key}", substantive=False)


def _correct_left(f: Figures, ctx: Ctx, field: str, levels: tuple[int, ...]) -> Plan:
    """Level, used amount and remaining amount disagree: ask which is right, with the existing questions.
    More left than the level: the levels there are, and which one is on the policy. The three do not add up:
    the amount already paid, and the two amounts that disagree are dropped until the caller answers."""
    if field == "franchise":
        p = _correct_figure(f, ctx, "franchise", levels=levels)
    else:
        f = replace(f, franchise_used=None, franchise_left=None)
        p = Plan("clarify", _sents(_t(texts.CLARIFY, "ask_used", ctx.lang), kind="clarify.ask_used"),
                 clarify=("franchise_used",), open_question=("franchise_used",), figures=f, asked_used=True,
                 substantive=False)
    p.route = "clarify.contradictory_left"
    return p


def _example(st: State, ctx: Ctx, detail: str) -> Plan:
    f = Figures(bill=1000.0, franchise=300.0, example=True)
    args, _, _ = _calc_inputs(f, State())
    p = _calculate(args, f, st, ctx, detail, False, False, "example")
    p.figures = None  # an example never becomes the caller's own figures
    return p


def _compare(st: State, ctx: Ctx, bill: float) -> Plan:
    lang = ctx.lang
    rows = calc.compare(bill, child=st.figures.child)
    out = _sents(_t(texts.CALC, "compare_intro", lang, bill=calc.fmt(calc.rappen(bill))), kind="compare.intro")
    out += _sents(_t(texts.CALC, "assume", lang), kind="calc.assume")
    for row in rows:
        out += _sents(_t(texts.CALC, "compare_row", lang, **row), kind="compare.row")
    out += _sents(_t(texts.CALC, "compare_note", lang), kind="compare.note")
    out += _fixed("calc_disclaimer", lang)
    allowed = {checker.norm(v) for row in rows for v in row.values()} | {checker.norm(bill)}
    return Plan("factors", out, cards=[("compare", {"bill": bill, "rows": rows, "premiums_included": False})],
                allowed=allowed, route="compare")


def topic_sentences(topics: list[str], ctx: Ctx, limit: int) -> tuple[list[Sentence], list, list[str]]:
    """Prepared explanation sentences for the topics, each only if a source card supports it."""
    out: list[Sentence] = []
    cards: list = []
    used: list[str] = []
    seen: set[str] = set()
    for spec in topics:
        topic, _, first_n = spec.partition(":")
        entries = texts.TOPICS.get(topic, [])
        for i, (evidence, by_lang) in enumerate(entries[:int(first_n)] if first_n else entries):
            text = by_lang[texts.lang_of(ctx.lang)]
            if text in seen:
                continue
            need = {checker.norm(a) for a in checker.amounts(text)}
            card = ctx.sources.support(evidence, ctx.lang, need) if evidence else (cards[-1] if cards else None)
            if card is None:
                if i == 0:
                    break  # the core sentence has no source: drop the topic
                continue
            if len(out) + len(checker.split_sentences(text)) > limit and out:
                break
            seen.add(text)
            out += _sents(text, source_ids=(card.id,), kind=f"topic.{topic}")
            cards.append(card)
            if topic not in used:
                used.append(topic)
    return out, cards, used


def _expand(topics: tuple[str, ...]) -> list[str]:
    out: list[str] = []
    if len(topics) > 1:  # several topics asked: the core sentence of each comes before the expansions
        for t in topics:
            first = texts.EXPAND.get(t, [t])[0].partition(":")[0] + ":1"
            if first not in out:
                out.append(first)
    for t in topics:
        for x in texts.EXPAND.get(t, [t]):
            if x not in out:
                out.append(x)
    return out


def _explain(r: Reading, st: State, ctx: Ctx, detail: str) -> Plan:
    topics = _expand(r.topics)
    limit = texts.MAX_SENTENCES[detail]
    sentences, cards, used = topic_sentences(topics, ctx, limit) if topics else ([], [], [])
    if not sentences:
        found = ctx.sources.search(ctx.text, ctx.lang, 4)
        if not found:
            return _refer(_fixed("no_source", ctx.lang), "no_source", "explain.no_cards", ",".join(r.topics), ctx)
        return Plan("answer", writer={"question": ctx.text, "cards": found, "topics": list(r.topics)},
                    route="explain.writer")
    allowed: set[str] = set()
    for c in cards:
        allowed |= checker.numbers(f"{c.title}\n{c.text}")
    plan_cards: list[tuple[str, dict]] = []
    if detail == "simple" and set(used) & {"deductible", "copayment", "order", "copay_base", "franchise_reached"}:
        ex = _example(st, ctx, "normal")
        keep = [s for s in ex.sentences if s.kind in ("calc.head", "calc.fr_step", "calc.co_step", "calc.total")]
        if keep:
            intro = texts.EXAMPLE_INTRO[texts.lang_of(ctx.lang)]
            keep[0] = Sentence(f"{intro} {keep[0].text}", source_ids=keep[0].source_ids, kind=keep[0].kind)
            sentences += keep
            plan_cards += [c for c in ex.cards if c[0] != "sources"]
            allowed |= ex.allowed
    line = _source_line(max(cards, key=cards.count), ctx.lang)
    if line is not None:
        sentences.append(line)
    plan_cards.append(_sources_card(cards))
    return Plan("answer", sentences, cards=plan_cards, allowed=allowed, route="explain.topics", explained=tuple(used))


def _deadline(ctx: Ctx) -> Plan:
    now = ctx.now
    branch = "december" if now.month == 12 else "before"
    text = texts.DEADLINE[branch][texts.lang_of(ctx.lang)].format(year=now.year, next=now.year + 1)
    card = ctx.sources.support(texts.DEADLINE_EVIDENCE, ctx.lang)
    ids = (card.id,) if card is not None else ()
    data = {"today": now.date().isoformat(), "for_year": now.year + 1,
            "lower": {"deadline": f"{now.year}-11-30", "open": now.month < 12, "form": "written"},
            "higher": {"deadline": f"{now.year}-12-31", "open": True, "form": "written"}}
    cards = [("deadline", data)] + ([_sources_card([card])] if card is not None else [])
    return Plan("fixed", _sents(text, fixed=True, source_ids=ids, kind="deadline"), cards=cards, route=f"deadline.{branch}")


def _profile_status(st: State, ctx: Ctx) -> Plan:
    p = st.profile
    n = lambda v: calc.fmt(calc.rappen(v))  # noqa: E731
    f_open = max(0.0, p.franchise - p.franchise_used)
    c_open = max(0.0, p.copay_cap - p.copay_used)
    vals = dict(year=p.year, franchise=n(p.franchise), franchise_used=n(p.franchise_used), franchise_open=n(f_open),
                copay_used=n(p.copay_used), cap=n(p.copay_cap), copay_open=n(c_open))
    out = _sents(_t(texts.PROFILE, "status", ctx.lang, **vals), kind="profile.status")
    out += _sents(_t(texts.PROFILE, "copay", ctx.lang, **vals), kind="profile.copay")
    data = {"display_name": p.display_name, "year": p.year, "franchise": p.franchise,
            "franchise_used": p.franchise_used, "franchise_open": f_open, "copay_used": p.copay_used,
            "copay_cap": p.copay_cap, "copay_open": c_open, "model": p.model}
    allowed = {checker.norm(v) for k, v in vals.items() if k != "year"}
    return Plan("answer", out, cards=[("profile", data)], allowed=allowed, route="profile.status")


_STATUS_Q = re.compile(r"franchise|selbstbehalt|quote-part|deductible|co-?payment|offen|übrig|reste|left|remaining", re.I)
_BILL_Q = re.compile(r"behandlung|rechnung|abrechnung|traitement|facture|décompte|treatment|bill|statement|nummer|numéro|number", re.I)
_YES = re.compile(r"^(ja+|jo+|gern\w*|bitte|ja,? bitte|ja,? gern\w*|genau|ok(ay)?|oui|volontiers|s'il vous plaît|oui,? volontiers|yes|yes,? please|sure|please)[\s.,!]*$", re.I)


def make_plan(r: Reading, st: State, ctx: Ctx) -> Plan:
    lang = ctx.lang
    detail = st.detail
    new_detail = None
    if r.detail == "simpler":
        detail = new_detail = "simple"
    elif r.detail == "shorter":
        detail = new_detail = "fast"
    p = _route(r, st, ctx, detail)
    p.detail = new_detail
    if p.handover is not None and p.handover[0] in texts.HANDOVER_SUMMARY_CALLER:
        reason, _, consent = p.handover  # the summary the caller takes along, in their language
        p.handover = (reason, texts.HANDOVER_SUMMARY_CALLER[reason][texts.lang_of(lang)], consent)
    if (p.figures is None and not r.example and p.behaviour in ("answer", "factors")
            and any(v is not None for v in (r.franchise, r.franchise_used, r.franchise_left, r.copay_used, r.bill))):
        p.figures = merge_figures(st, r, ctx.text)  # figures mentioned in passing are remembered for a later bill
    if p.figures is None and r.child and not st.figures.child and p.route not in ("emergency", "consent"):
        from dataclasses import replace
        p.figures = replace(st.figures, child=True)  # "es geht um meine Tochter": the next bill is a child's
    if ctx.had_id and p.route not in ("account", "emergency"):
        p.sentences = _fixed("id_notice", lang) + p.sentences
    return p


def _route(r: Reading, st: State, ctx: Ctx, detail: str) -> Plan:
    lang = ctx.lang
    kids = _about_child(r, st, ctx)
    if r.emergency:  # before everything, also before consent
        return _kids_line(_handover(_fixed("emergency", lang), "emergency", "emergency"), kids, ctx)
    if not st.consent:
        return Plan("fixed", _fixed("consent", lang), route="consent", substantive=False)
    if r.health_advice or r.intent == "health":
        out = _fixed("medical", lang)
        if r.intent == "coverage":
            out += _fixed("coverage", lang)
        return _kids_line(_handover(out, "medical", "medical"), kids, ctx)
    if ctx.had_id and r.intent in ("account", "off_topic", "smalltalk", "explain", "other_person", "repeat") and not r.topics:
        return _handover(_fixed("account", lang), "account", "account")
    i = r.intent
    # cross-checks in code on the model's intent
    if (i in ("explain", "coverage", "supplementary", "calc", "off_topic", "unknown_fact") and guards.INSURE_IT.search(ctx.text)
            and not (i == "calc" and r.bill is not None)):  # a bill to split stays a calculation
        i = "insure_franchise"
    no_bill = r.bill is None and r.franchise is None
    if i in ("explain", "coverage", "unknown_fact", "calc") and no_bill and guards.PRIVATE_ROOM.search(ctx.text):
        i = "supplementary"  # private or semi-private ward: basic insurance pays the general ward only
    if (i in ("explain", "coverage", "unknown_fact") and guards.SUPPL_WORD.search(ctx.text)
            and not guards.COST_SHARING.search(ctx.text)):
        i = "supplementary"
    if (i in ("explain", "unknown_fact", "off_topic") and not r.topics and guards.PREMIUM_WORD.search(ctx.text)
            and not guards.COST_SHARING.search(ctx.text)):
        i = "premium"
    if i in ("change", "explain") and guards.CANCEL.search(ctx.text) and not re.search(r"franchise|deductible|franchigia|modell|modèle|model",
                                                                                        ctx.text, re.I):
        i = "switch_insurer"  # cancelling the insurance, not changing the deductible
    if i == "off_topic" and (guards.OWN_BILL.search(ctx.text) or guards.WANTS_AMOUNT.search(ctx.text)):
        i = "calc"  # "Mami, wo isch mis Ladekabel? ... wäge de Rächnig, wievill isch das?"
    if i in ("explain", "calc", "coverage", "unknown_fact") and guards.SPECIAL_CASE.search(ctx.text):
        i = "special"  # bonus insurance, care home, cross-border, turning 18: the general rules may not fit
    if i in ("explain", "calc") and r.bill is None and guards.CONFIRM_ASK.search(ctx.text):
        i = "confirm"  # "is it certain that I only pay deductible and co-payment?"
    if i == "confirm" and guards.REFUSED.search(ctx.text):
        i = "disagree"  # the insurer refused a payment: a disagreement, not a confirmation
    if i in ("explain", "calc", "account") and "account_status" in r.flags and st.profile is None and r.bill is None:
        i = "account"  # "how much of my deductible have I used?" needs the account
    if i in ("explain", "coverage") and "change" in r.flags:
        i = "change"
    if (i == "explain" and r.detail in ("simpler", "shorter") and not r.topics and r.bill is None and r.franchise is None
            and (st.last_answer or st.unheard)):
        i = "repeat"  # "I can't follow, simpler please" is about the last answer
    if i == "other_person" and not guards.OTHER_PERSON.search(ctx.text):
        from .reader import rules_reading
        i = rules_reading(ctx.text, lang).intent  # the reader's label has no support in the words
        kw = tuple(k for k, rx in guards.TOPIC_WORDS.items() if re.search(rx, ctx.text, re.I))
        if kw or i == "other_person":
            i, r = "explain", replace(r, topics=tuple(dict.fromkeys(kw + r.topics)))
    if i in ("explain", "coverage") and "recommend" in r.flags:
        i = "recommend"
    if i in ("calc", "explain") and "account" in r.flags and r.bill is None and st.profile is None:
        i = "account"
    if (i == "coverage" and "hospital" in r.topics and not r.health_advice
            and re.search(r"pro tag|par jour|per day|daily|täglich|supplément|extra|zusatz|derzue|dazu|beitrag|contribution|"
                          r"öppis zale|etwas zahlen", ctx.text, re.I)):
        i = "explain"  # the daily hospital contribution is a rule, not a coverage decision
    if i == "explain" and re.search(guards.TOPIC_WORDS["cap"].split("|grenze")[0], ctx.text, re.I):
        r = replace(r, topics=tuple(dict.fromkeys(("cap",) + r.topics)))  # "does the 10 percent ever stop?"
    if (i == "calc" and r.bill is None and "hospital" in r.topics and not guards.OWN_BILL.search(ctx.text)
            and (r.hospital_days or re.search(r"pro tag|par jour|per day|daily|täglich", ctx.text, re.I))):
        i = "explain"  # "three nights in hospital, does anything come on top?" is the daily contribution
    if (i == "explain" and r.bill is None and st.figures.bill is None and not st.open_question
            and guards.MY_SHARE.search(ctx.text) and not r.franchise_all_used
            and set(r.topics) <= {"copayment", "difference", "order", "copay_base", "deductible"}):
        i = "calc"  # "what is left for me to pay?" without any figure: ask for them
    if i in ("explain", "coverage") and r.bill is not None and r.franchise is not None:
        i = "calc"  # both figures are there: the caller wants the split
    if (i == "explain" and r.bill is None and guards.WANTS_AMOUNT.search(ctx.text) and guards.OWN_BILL.search(ctx.text)
            and not r.franchise_all_used):
        i = "calc"  # "what do I have to pay on my bill?" without figures -> ask for them
    if (i == "calc" and r.bill is None and r.franchise is None and not st.open_question and st.figures.bill is None
            and not guards.OWN_BILL.search(ctx.text) and guards.PRICE.search(ctx.text)
            and not guards.FOR_ME.search(ctx.text)):
        per_day = "hospital" in r.topics and re.search(r"pro tag|par jour|per day|\btage?\b|jours?\b|days?\b", ctx.text, re.I)
        i = "explain" if per_day else "unknown_fact"
    if i == "coverage" and r.topics and re.search(texts._FR + "|" + texts._SB + "|kostenbeteiligung|participation|"
                                                  + guards.TOPIC_WORDS["copayment"], ctx.text, re.I):
        i = "explain"  # "do I pay the deductible for X" is a cost-sharing rule, not a coverage decision  # a price question, not a bill to split

    # logged in: questions about the caller's own running totals are answered from the profile
    if (st.profile is not None and i in ("calc", "explain", "account") and r.bill is None and not st.open_question
            and guards.OWN_STATE.search(ctx.text) and guards.STATE_WORD.search(ctx.text) and not _BILL_Q.search(ctx.text)):
        return _profile_status(st, ctx)
    # insurance models have their own conditions: no general explanation fits
    if guards.MODEL.search(ctx.text) and (i in ("explain", "coverage", "special", "unknown_fact")
                                          or (i == "calc" and (r.bill is None or guards.MODEL_RULE.search(ctx.text)))):
        return _refer(_fixed("model", lang), "out_of_scope", "model", "the conditions of an insurance model", ctx,
                      scope=False)

    # the caller takes up an offer ("ja, bitte")
    if st.offer and (_YES.match(ctx.text.strip()) or (i == "continue" and not st.unheard)):
        if st.offer == "example":
            return _example(st, ctx, detail)
        return _compare(st, ctx, st.figures.bill or 2000.0)

    if i == "account":
        if st.profile is not None and _STATUS_Q.search(ctx.text) and not _BILL_Q.search(ctx.text):
            return _profile_status(st, ctx)
        return _refer(_cited_fixed("account", "reply-account", ctx), "account", "account", "", ctx)
    if i == "admin":
        return _refer(_fixed("admin", lang), "account", "admin", "", ctx)
    if i == "confirm":
        return _refer(_fixed("confirm", lang), "out_of_scope", "confirm", "a binding confirmation of the caller's own case",
                      ctx, scope=False)
    if i == "premium":
        return _refer(_fixed("premium", lang), "out_of_scope", "premium", "premiums", ctx, contacts=("css", "priminfo"))
    if i == "switch_insurer":
        return _refer(_fixed("switch_insurer", lang), "out_of_scope", "switch_insurer", "switching insurer", ctx,
                      contacts=("css", "priminfo"))
    if i == "accident_insurance":
        return _refer(_fixed("accident_insurance", lang), "out_of_scope", "accident_insurance", "accident insurance", ctx)
    if (r.child and i in ("explain", "other_person", "smalltalk", "off_topic", "unknown_fact") and not r.topics
            and r.bill is None and r.franchise is None and not st.open_question):
        return Plan("fixed", _fixed("child_what", lang), route="child.what", substantive=False)  # "es geht um mein Kind"
    if i == "other_person":
        return _handover(_fixed("other_person", lang), "account", "other_person")
    if i == "disagree":
        return _handover(_fixed("disagreement", lang), "disagreement", "disagreement")
    if i == "supplementary":
        return _refer(_cited_fixed("supplementary", "reply-supplementary", ctx), "out_of_scope", "supplementary",
                      "supplementary insurance", ctx)
    if i == "insure_franchise":
        return Plan("fixed", _fixed("insure_franchise", lang), route="insure_franchise")
    if i == "recommend":
        out = _fixed("factors", lang)
        extra, cards, _ = topic_sentences(["levels"], ctx, 1)  # the levels there are, with their source
        p = Plan("factors", out[:1] + extra + out[1:], route="factors", offer="compare")
        for c in cards:
            p.allowed |= checker.numbers(f"{c.title}\n{c.text}")
        if cards:
            p.cards.append(_sources_card(cards))
        return p
    if i == "change":
        if guards.MODEL.search(ctx.text):
            return _handover(_fixed("handover_special", lang), "out_of_scope", "change.model", "change of insurance model")
        return _deadline(ctx)
    if i == "coverage":
        out = _fixed("coverage", lang)
        extra, cards, _ = topic_sentences([t for t in r.topics if t in ("vaccination", "screening", "maternity", "accident", "medicines")], ctx, 3)
        contact, ccard = _contact("css", ctx)
        p = _handover(out + extra + _fixed("scope_offer", lang) + contact, "out_of_scope", "coverage", "coverage of a treatment")
        cards = cards + ([ccard] if ccard is not None else [])
        for c in cards:
            p.allowed |= checker.numbers(f"{c.title}\n{c.text}")
        if cards:
            p.cards.append(_sources_card(cards))
        return p
    if i == "person":
        return _handover(_fixed("handover_person", lang), "user_request", "person")
    if i == "special":
        return _refer(_fixed("handover_special", lang), "out_of_scope", "special", "a case with special rules", ctx,
                      scope=False)
    if i == "unknown_fact":
        return _refer(_cited_fixed("no_source", "reply-no-source", ctx), "no_source", "unknown_fact",
                      "a fact outside the source cards", ctx)
    if i == "off_topic":
        return Plan("fixed", _fixed("scope", lang), route="off_topic", substantive=False)
    if i == "smalltalk":
        return Plan("fixed", _fixed("greeting", lang), route="smalltalk", substantive=False)
    if i == "bye":
        return Plan("fixed", _fixed("goodbye", lang), route="bye", substantive=False)
    if i == "continue":
        if st.unheard:
            lead = [Sentence(texts.RESUME[texts.lang_of(lang)], kind="resume")]
            return Plan(st.last_behaviour or "answer", lead + list(st.unheard), route="resume", resumed=True,
                        cards=list(st.last_cards), allowed=set(_all_numbers(st.unheard)), substantive=False)
        i = "repeat"
    if i == "repeat":
        if r.detail == "simpler" and st.figures.bill is not None and st.last_behaviour == "calculate":
            i = "calc"
        elif st.last_answer or st.unheard:
            again = list(st.last_answer) or list(st.unheard)
            return Plan(st.last_behaviour or "answer", again, route="repeat", allowed=set(_all_numbers(again)),
                        cards=list(st.last_cards),
                        substantive=False)
        else:
            return Plan("fixed", _fixed("nothing_to_repeat", lang), route="repeat.nothing", substantive=False)

    if i == "calc":
        # fact-F8 and lr-pregnancy-from-2027: explain maternity services without quoting a personal split.
        if not r.example and ("maternity" in r.topics or re.search(guards.TOPIC_WORDS["maternity"], ctx.text, re.I)):
            p = _explain(replace(r, topics=("maternity",)), st, ctx, detail)
            if p.writer:
                return _handover(_fixed("no_source", lang), "no_source", "explain.no_cards", "maternity")
            p.figures = Figures()  # a later correction must not turn this bill into an ordinary calculation
            return p
        f = merge_figures(st, r, ctx.text)
        if not f.example and guards.SPECIAL_MEDICINE.search(ctx.text):
            return _handover(_fixed("medicine_no_calc", lang), "out_of_scope", "calc.medicine", "a bill with medicines")
        if f.bill is None and f.franchise_all_used and r.topics:
            return _explain(r, st, ctx, detail)  # "franchise reached, do I still pay?" is a rule question
        bad = _check_figures(f, r, st, ctx)
        if bad is not None:
            return bad
        args, missing, used_profile = _calc_inputs(f, st)
        levels = calc.CHILD_FRANCHISES if args["child"] else calc.ADULT_FRANCHISES
        own = _whose_bill(f, st)[0]  # the logged-in customer's own deductible is what it is, on their own bill
        if f.franchise is not None and f.franchise not in levels and not (own is not None and f.franchise == float(own.franchise)):
            return _correct_figure(f, ctx, "franchise", levels=levels)
        conflict = _left_conflict(f, st, levels)
        if conflict:  # "300 Franchise, 750 übrig": never calculated with a used amount cut to 0
            return _correct_left(f, ctx, conflict, levels)
        redo = False
        if missing == ["franchise_used"]:
            # we asked already, or the caller says they don't know: calculate with the assumption said aloud
            if st.asked_used >= 1 or r.unsure_used or ctx.ask_used == "assume":
                missing, redo = [], True
        if missing:
            return _clarify(f, missing, st, ctx, r)
        try:
            return _calculate(args, f, st, ctx, detail, used_profile, redo, "calculate")
        except calc.UsedAmountError as e:
            return _correct_figure(f, ctx, e.field)

    # explain
    return _explain(r, st, ctx, detail)


def _about_child(r: Reading, st: State, ctx: Ctx) -> bool:
    if r.child or (st.figures.child and not guards.ADULT_SELF.search(ctx.text)):
        return True
    return bool(guards.CHILD.search(ctx.text)) and not guards.ADULT_AGE.search(ctx.text)


def _kids_line(p: Plan, kids: bool, ctx: Ctx) -> Plan:
    """Medical or emergency turn about a child: the CSS Kids Line, after the prepared reply."""
    if kids:
        sents, card = _contact("kids_line", ctx)
        p.sentences += sents
        if card is not None:
            p.cards.append(_sources_card([card]))
    return p


def _all_numbers(sentences: list[Sentence]) -> list[str]:
    return [checker.norm(a) for s in sentences for a in checker.amounts(s.text)]


def add_unheard_result(p: Plan, st: State, lang: str) -> None:
    """The caller cut a calculation off with another question: after the answer, the result they did not
    hear is said after all (with its cards, so the amounts stay grounded)."""
    if p.behaviour != "answer" or "maternity" in p.explained or p.resumed or not st.unheard or st.last_behaviour != "calculate":
        return
    total = [s for s in st.unheard if s.kind == "calc.total"]
    if not total:
        return
    p.sentences = p.sentences + [Sentence(texts.BACK_TO_BILL[texts.lang_of(lang)], kind="resume")] + total
    p.cards = list(st.last_cards) + p.cards
    p.allowed |= set(_all_numbers(total))
    p.resumed = True


def commit(st: State, p: Plan) -> None:
    """Apply a finished turn's plan to the conversation state."""
    if p.detail:
        st.detail = p.detail
    if p.figures is not None:
        st.figures = p.figures
    if p.after_bill is not None:
        st.after_bill = p.after_bill
    st.open_question = p.open_question
    st.offer = p.offer
    if p.asked_used:
        st.asked_used += 1
    for t in p.explained:
        if t not in st.explained:
            st.explained.append(t)
    if p.substantive and p.sentences:
        st.last_answer = [s for s in p.sentences if s.kind not in ("resume", "id_notice")]
        st.last_cards = list(p.cards)
        st.last_behaviour = p.behaviour
    if p.resumed or p.route == "repeat":
        st.unheard = []
        st.heard_of_cut = ""
