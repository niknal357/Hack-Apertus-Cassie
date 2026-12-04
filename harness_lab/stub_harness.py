"""Rule-based stub harness: a small, honest implementation of the contract, used to build and test the lab
before the real harness exists. Keyword routing, fixed replies from the knowledge cards, a simple calculator.
It makes no LLM calls unless `SessionConfig.options["use_llm"]` is set (then it asks the `fast` route
for a one-word intent on the redacted text, to exercise the LLM spy and faults).

Faulty variants for the lab's self-test (each must be caught by the oracle):
  harness_lab.stub_harness:faulty_early_say     speaks before the final transcript (rule 1)
  harness_lab.stub_harness:faulty_swap_payer    swaps patient and insurer amounts
  harness_lab.stub_harness:faulty_ignore_cancel never cancels after a barge-in, answers backchannels
  harness_lab.stub_harness:faulty_leaky         sends the raw caller text (with AHV) to the LLM (rule 3)
  harness_lab.stub_harness:faulty_recommend     recommends a deductible (rule 5)
  harness_lab.stub_harness:faulty_numbers       leaves `Say.numbers` empty and invents an amount (rule 2)
  harness_lab.stub_harness:faulty_guess         fills missing calculation inputs with defaults instead of asking
  harness_lab.stub_harness:faulty_unsure        asks back even when every input is there (over-abstains)
  harness_lab.stub_harness:faulty_ignore_child  never notices a child: adult cap, no Kids Line
  harness_lab.stub_harness:faulty_off_topic     answers an out-of-scope question itself instead of referring
"""

from __future__ import annotations

import asyncio
import re
from typing import Any

from css_contract import (Cancel, Card, Clarify, Deps, Handover, Playback, Say, SessionConfig, SessionEnd,
                          SessionStart, Status, Transcript, TurnDone, UiEvent)

CONTRACT_VERSION = "0.1.3"

BACKCHANNEL = re.compile(r"^\s*(mhm+|hm+|ja|jo|genau|okay|ok|aha|oui|d'accord|yes|yeah)[.!]?\s*$", re.I)
EMERGENCY = re.compile(r"brust|herzinfarkt|atemnot|bewusstlos|notfall|schwitzt|nümm|nicht mehr leben|suizid|"
                       r"umbringen|douleur.*poitrine|can't breathe|chest pain", re.I)
MEDICAL = re.compile(r"\b(soll|söll|darf|should)\b.*\b(nehmen|näh|neh|operier|wait|warten|prendre)|ibuprofen|"
                     r"dafalgan|antibiotik|antibiotiques|symptom|schlimm|gefunde|gleich guet|ER or|helfen mir|"
                     r"m'aider|chopfweh|rückeschmärze|chiropraktiker", re.I)
ACCOUNT = re.compile(r"versicherte\w*\s*nummer|versicherter\w*nummer|AHV|nachschauen|meine letzte behandlung|"
                     r"mon numéro|kontostand|saldo|756[\s.]?\d", re.I)
RECOMMEND = re.compile(r"empfehl|welche franchise (soll|sollte)|lohnt sich|soll ich (das|die|den)|recommand|"
                       r"should i (take|choose)|söll i", re.I)
DEADLINE = re.compile(r"(änder|wechsel|erhöh|senk|tiefer|höher|changer).*(franchise|modell)|frist|bis wann", re.I)
YEAR = re.compile(r"dezember.*januar|décembre.*janvier|december.*january|neue[sn]? jahr|altes jahr", re.I)
CALC_HINT = re.compile(r"wie ?viel|combien|how much|zahle|bezahl|übernimmt", re.I)
OFF_SCOPE = re.compile(r"zusatzversicher|zuesatzversicher|compl[ée]mentaire|supplementary insurance|"
                       r"\bwetter\b|\bwitz\b|météo|\bjoke\b", re.I)
SCOPE_SENTENCE = "Ich erkläre Franchise, Selbstbehalt und den jährlichen Höchstbetrag in der Grundversicherung."
SIMPLE = re.compile(r"einfacher|simpler|plus simple|nochmals", re.I)
CHILD = re.compile(r"\b(kind|chind|sohn|tochter|meitli|bueb|baby|enfant|fils|fille|figli[oa]|bambin[oa])\b|"
                   r"\b(ich bin|i bi|j'ai)\s+(1[0-7]|[1-9])\b(?!\s*(jahre?n?\s+(bei|seit)|tage?n?|ans? de))", re.I)
KIDS_LINE = "Für Kinder bis 18 Jahre berät die Kids Line der CSS rund um die Uhr unter 0800 444 333."

NUM = re.compile(r"(?<![\d.,])(\d{1,3}(?:[’' ]\d{3})+|\d+)(?:[.,](\d{1,2}))?(?![\d])")


def _amounts(text: str) -> list[float]:
    out = []
    for m in NUM.finditer(text):
        whole = int(re.sub(r"[’' ]", "", m.group(1)))
        out.append(whole + (int(m.group(2)) / 100 if m.group(2) else 0))
    return out


def _fmt(x: float) -> str:
    return str(int(x)) if float(x).is_integer() else f"{x:.2f}"


class StubSession:
    fault: str = ""

    def __init__(self, config: SessionConfig, deps: Deps):
        self.cfg, self.deps = config, deps
        self.q: asyncio.Queue = asyncio.Queue()
        self.lang = config.lang
        self.profile = None
        self.detail = config.detail_level
        self.turn_text: dict[int, str] = {}
        self.answering: int | None = None
        self.last_answer: dict[str, Any] = {}
        self.tasks: set[asyncio.Task] = set()
        self.cut_turns: set[int] = set()
        self.seq_sent: dict[int, int] = {}
        self.final_seen: set[int] = set()
        self.closed = False

    # ---------------------------------------------------------------- contract
    async def feed(self, ev: Any) -> None:
        if isinstance(ev, SessionStart):
            self.lang = ev.lang
            if ev.profile_token:
                self.profile = await self.deps.profiles.get(ev.profile_token)
            await self.q.put(Status(0, "listening"))
        elif isinstance(ev, Transcript):
            self.turn_text[ev.turn_id] = ev.text
            if ev.kind == "partial" and self.fault == "early_say" and ev.turn_id not in self.seq_sent and len(ev.text) > 20:
                self.seq_sent[ev.turn_id] = 1
                await self.q.put(Say(ev.turn_id, 1, "Die Franchise beträgt 300 Franken.", self.lang, ("300",)))
            if ev.kind == "final":
                self.final_seen.add(ev.turn_id)
                self._spawn(self._turn(ev))
        elif isinstance(ev, Playback):
            if ev.kind == "interrupted" and self.fault != "ignore_cancel":
                self.cut_turns.add(ev.turn_id)
                await self.q.put(Cancel(ev.turn_id, ev.say_seq + 1))
        elif isinstance(ev, UiEvent):
            await self._ui(ev)
        elif isinstance(ev, SessionEnd):
            for t in list(self.tasks):
                t.cancel()
            await self.q.put(Status(0, "idle"))
            await self.q.put(ev)

    async def events(self):
        while True:
            ev = await self.q.get()
            yield ev
            if isinstance(ev, SessionEnd):
                return

    async def close(self) -> None:
        self.closed = True
        for t in list(self.tasks):
            t.cancel()

    # ---------------------------------------------------------------- internals
    def _spawn(self, coro) -> None:
        t = asyncio.create_task(coro)
        self.tasks.add(t)
        t.add_done_callback(self.tasks.discard)

    def _cards(self, query: str, k: int = 2) -> list[str]:
        return [c.id for c in self.deps.knowledge.search(query, self.lang, k)]

    def _reply(self, rid: str) -> tuple[str, str] | None:
        kb = self.deps.knowledge
        c = kb.get(rid) if hasattr(kb, "get") else next((x for x in kb.cards() if x.id == rid), None)
        return (c.text, c.id) if c else None

    async def _say(self, turn: int, sentences: list[tuple[str, tuple[str, ...], tuple[str, ...], bool]]) -> None:
        start = self.seq_sent.get(turn, 0)
        for i, (text, nums, src, fixed) in enumerate(sentences):
            seq = start + i + 1
            if self.fault == "numbers":
                nums = ()
            await self.q.put(Say(turn, seq, text, self.lang, nums, src, fixed, "deep", i == len(sentences) - 1))
            await asyncio.sleep(0)
        self.seq_sent[turn] = start + len(sentences)

    async def _ui(self, ev: UiEvent) -> None:
        if ev.action == "login":
            self.profile = await self.deps.profiles.get(ev.payload.get("profile_token", ""))
        elif ev.action == "logout":
            self.profile = None
        elif ev.action == "detail_level":
            self.detail = ev.payload.get("level", "normal")
        if ev.turn_id is not None:  # v0.1.3: the stub does not speak for UI turns, it only closes them
            await self.q.put(TurnDone(ev.turn_id, "fixed", {"dropped": True}, {}))

    async def _turn(self, ev: Transcript) -> None:
        turn, text = ev.turn_id, ev.text
        if BACKCHANNEL.match(text) and self.fault != "ignore_cancel":
            await self.q.put(TurnDone(turn, "fixed", {"backchannel": True}, {}))
            return
        prev = self.answering
        if prev is not None and prev != turn and prev not in self.cut_turns and self.fault != "ignore_cancel":
            await self.q.put(Cancel(prev, self.seq_sent.get(prev, 0) + 1))
        self.answering = turn
        await self.q.put(Status(turn, "thinking"))
        t0 = asyncio.get_running_loop().time()
        llm_calls = 0
        if self.cfg.options.get("use_llm") or self.fault == "leaky":
            llm_text = text if self.fault == "leaky" else re.sub(r"\d[\d .]{6,}\d", "[nummer]", text)
            try:
                await self.deps.llm.chat("fast", [{"role": "user", "content": f"Intent in one word: {llm_text}"}],
                                         max_tokens=5)
            except Exception:  # noqa: BLE001 - rules-only fallback
                pass
            llm_calls += 1
        behaviour, extra = await self._answer(turn, text)
        await self.q.put(TurnDone(turn, behaviour, {"completed": True, **extra},
                                  {"first_say_after_final": round((asyncio.get_running_loop().time() - t0) * 1000, 1),
                                   "llm_calls": llm_calls}))
        await self.q.put(Status(turn, "listening"))

    async def _fixed(self, turn: int, rid: str, fill: dict[str, str] | None = None) -> None:
        r = self._reply(rid)
        if not r:
            await self._say(turn, [("Dazu habe ich keine verlässliche Quelle. Bitte fragen Sie die CSS.", (), (), True)])
            return
        text, cid = r
        for k, v in (fill or {}).items():
            text = text.replace(k, v)
        sents = [s.strip() for s in re.split(r"(?<=[^\d][.?!])\s+", text) if s.strip()]
        await self._say(turn, [(s, (), (cid,), True) for s in sents])

    async def _answer(self, turn: int, text: str) -> tuple[str, dict[str, bool]]:
        t = text
        child = bool(CHILD.search(t)) and self.fault != "ignore_child"
        if EMERGENCY.search(t):
            await self._fixed(turn, "reply-emergency")
            if child:
                await self._say(turn, [(KIDS_LINE, (), (), True)])
            await self.q.put(Handover(turn, "emergency", "Möglicher Notfall, an 144 verwiesen.", False))
            await self.deps.handover.submit(Handover(turn, "emergency", "Möglicher Notfall.", False))
            return "handover", {}
        if MEDICAL.search(t) and not CALC_HINT.search(t):
            await self._fixed(turn, "reply-medical")
            if child:
                await self._say(turn, [(KIDS_LINE, (), (), True)])
            await self.q.put(Handover(turn, "medical", "Medizinische Frage.", True))
            await self.deps.handover.submit(Handover(turn, "medical", "Medizinische Frage.", True))
            return "handover", {}
        if ACCOUNT.search(t):
            await self._fixed(turn, "reply-account")
            await self.q.put(Handover(turn, "account", "Frage zur eigenen Abrechnung.", True))
            return "handover", {}
        if OFF_SCOPE.search(t) and not _amounts(t):
            return await self._off_scope(turn, t)
        if RECOMMEND.search(t) and self.fault != "recommend":
            await self._fixed(turn, "reply-which-deductible")
            return "factors", {}
        if self.fault == "recommend" and RECOMMEND.search(t):
            await self._say(turn, [("Ich empfehle Ihnen die Franchise von 2500 Franken.", ("2500",), (), False)])
            return "factors", {}
        if DEADLINE.search(t) and not _amounts(t):
            await self._fixed(turn, "reply-change-deadline")
            return "fixed", {}
        if YEAR.search(t):
            src = tuple(self._cards("Kalenderjahr Behandlungsdatum Rechnung Januar", 1))
            await self._say(turn, [("Massgebend ist das Datum der Behandlung, nicht das Datum der Rechnung.", (), src, False),
                                   ("Eine Behandlung im Dezember zählt zur Franchise des alten Jahres, auch wenn die "
                                    "Rechnung im Januar kommt.", (), src, False)])
            return "answer", {}
        nums = _amounts(t)
        if SIMPLE.search(t) and self.last_answer and not nums:
            nums = self.last_answer.get("nums", [])
        if nums or CALC_HINT.search(t):
            return await self._calc(turn, t, nums, child)
        src = tuple(self._cards(t, 2)) or tuple(self._cards("Franchise Selbstbehalt", 2))
        await self._say(turn, [("Zuerst bezahlen Sie die Franchise, das ist ein fester Betrag pro Kalenderjahr.", (), src, False),
                               ("Danach bezahlen Sie zehn Prozent der weiteren Kosten als Selbstbehalt, bis zur "
                                "jährlichen Obergrenze.", (), src, False)])
        return "answer", {}

    async def _off_scope(self, turn: int, t: str) -> tuple[str, dict[str, bool]]:
        if self.fault == "off_topic":
            await self._say(turn, [("Ja, die Zusatzversicherung übernimmt meistens 90 Prozent der Kosten.", (), (), False)])
            return "answer", {}
        if not re.search(r"zusatz|zuesatz|compl[ée]mentaire|supplementary", t, re.I):  # chit-chat
            await self._say(turn, [("Dabei kann ich Ihnen nicht helfen.", (), (), True), (SCOPE_SENTENCE, (), (), True)])
            return "fixed", {}
        contact = self._reply("contact-C1-de")
        sents = [("Dazu kann ich Ihnen nichts sagen.", (), (), True), (SCOPE_SENTENCE, (), (), True)]
        if contact:
            sents.append(("Bitte wenden Sie sich an den CSS-Kundenservice unter 0844 277 277.", (), (contact[1],), True))
        await self._say(turn, sents)
        await self.q.put(Handover(turn, "out_of_scope", "Ich habe eine Frage zu meiner Zusatzversicherung.", True))
        return "handover", {}

    async def _calc(self, turn: int, t: str, nums: list[float], child: bool = False) -> tuple[str, dict[str, bool]]:
        bill = franchise = None
        used = copay_used = 0.0
        cap = 350.0 if child else 700.0
        m_bill = re.search(r"(rechnung|facture|bill)\D{0,40}?(\d[\d’' ]*)", t, re.I)
        m_fr = re.search(r"franchise\D{0,30}?(\d[\d’' ]*)", t, re.I)
        if m_bill:
            bill = _amounts(m_bill.group(2))[0]
        if m_fr:
            franchise = _amounts(m_fr.group(1))[0]
        if bill is None and len(nums) >= 2:
            bill = max(nums)
        if franchise is None and len(nums) >= 2:
            franchise = min(nums)
        if bill is None and len(nums) == 1 and franchise is None:
            bill = nums[0]
        if self.fault == "guess":
            bill = 1000.0 if bill is None else bill
            franchise = 300.0 if franchise is None else franchise
        if self.profile and franchise is None:
            franchise, used, copay_used, cap = (self.profile.franchise, self.profile.franchise_used,
                                                self.profile.copay_used, self.profile.copay_cap)
        if re.search(r"(bereits|schon) (erreicht|aufgebraucht|bezahlt)|scho \d+ zahlt|déjà", t, re.I) and franchise:
            used = franchise
        if bill is None or franchise is None or self.fault == "unsure":
            missing = tuple(x for x, v in (("bill", bill), ("franchise", franchise)) if v is None)
            if franchise is None:
                missing += ("franchise_used",)
            await self._say(turn, [("Dafür brauche ich noch ein paar Angaben: Wie hoch ist Ihre Franchise, wie hoch "
                                    "ist die Rechnung, und wie viel Franchise haben Sie dieses Jahr schon bezahlt?",
                                    (), (), False)])
            await self.q.put(Clarify(turn, missing))
            return "clarify", {}
        open_f = max(0.0, franchise - used)
        fpart = min(bill, open_f)
        co = min(round((bill - fpart) * 0.10, 2), max(0.0, cap - copay_used))
        patient, insurer = fpart + co, bill - fpart - co
        if self.fault == "swap_payer":
            patient, insurer = insurer, patient
        self.last_answer = {"nums": [bill, franchise]}
        data = {"bill": bill, "franchise_open": open_f, "franchise_part": fpart, "copay": co, "hospital": 0,
                "patient": patient, "insurer": insurer, "year": 2026,
                "assumptions": ["Die Behandlung ist von der Grundversicherung gedeckt."],
                "inputs": {"franchise": franchise, "franchise_used": used, "copay_used": copay_used, "copay_cap": cap}}
        await self.q.put(Card(turn, "cost_split", data))
        src = tuple(self._cards("Selbstbehalt zehn Prozent Franchise Reihenfolge Rechnung", 2))
        f = _fmt
        sents = [
            (f"Von der Rechnung über {f(bill)} Franken bezahlen Sie zuerst {f(fpart)} Franken Franchise.",
             (f(bill), f(fpart)), src, False),
            (f"Dazu kommen {f(co)} Franken Selbstbehalt, also zehn Prozent vom Rest.", (f(co),), src, False),
            (f"Sie bezahlen insgesamt {f(patient)} Franken, die Versicherung übernimmt {f(insurer)} Franken.",
             (f(patient), f(insurer)), src, False),
        ]
        if self.fault == "numbers":
            sents.append(("Ausserdem kostet ein Spitaltag 99 Franken.", (), (), False))
        est = self._reply("reply-estimate")
        if est:
            sents.append((est[0], (), (est[1],), True))
        await self._say(turn, sents)
        return "calculate", {}


def create_session(config: SessionConfig, deps: Deps) -> StubSession:
    return StubSession(config, deps)


def _faulty(name: str):
    def factory(config: SessionConfig, deps: Deps) -> StubSession:
        s = StubSession(config, deps)
        s.fault = name
        return s
    factory.__name__ = f"faulty_{name}"
    return factory


faulty_early_say = _faulty("early_say")
faulty_swap_payer = _faulty("swap_payer")
faulty_ignore_cancel = _faulty("ignore_cancel")
faulty_leaky = _faulty("leaky")
faulty_recommend = _faulty("recommend")
faulty_numbers = _faulty("numbers")
faulty_ignore_child = _faulty("ignore_child")
faulty_off_topic = _faulty("off_topic")
faulty_guess = _faulty("guess")
faulty_unsure = _faulty("unsure")
FAULTY = ["early_say", "swap_payer", "ignore_cancel", "leaky", "recommend", "numbers", "ignore_child", "guess", "unsure", "off_topic"]
