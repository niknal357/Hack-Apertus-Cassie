"""Safety fails safe (package harness-safety): guards during the reader cooldown, the fail-safe handover when
no model label arrives, the emergency keyword additions, no state change left by a 70B takeover, the turn
budget, bounded memory and the State dict round trip. Fake deps only, no network."""

import asyncio
import json
import time

import pytest

from css_contract import Say, Status, Trace, Transcript, TurnDone

from css_harness import guards, plan as planner, session as session_mod
from css_harness.state import State
from css_harness.tests.test_fast_voice import (
    CALC, QUESTION, WRITTEN, GuardLLM, SlowStreamLLM, _force_writer, _session, _timed,
)
from css_harness.tests.test_session import FakeLLM, collect, of, run, say, start, text_of

# a bill question that also names a symptom: fine with a model label, a handover without one
HINT_CALC = "Mein Kind hatte Fieber. Meine Franchise ist 300 Franken und die Rechnung 1000 Franken. Was zahle ich?"


@pytest.fixture(autouse=True)
def _loop():
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    yield
    loop.run_until_complete(loop.shutdown_asyncgens())
    loop.close()


class SafetyLLM(GuardLLM):
    """GuardLLM whose reader call or 70B guard call can fail, and that counts the reader calls."""

    def __init__(self, reader_fail=False, deep_fail=False, **kw):
        super().__init__(**kw)
        self.reader_fail, self.deep_fail = reader_fail, deep_fail
        self.reader_calls = 0

    async def chat(self, route, messages, **opts):
        content = messages[-1]["content"]
        if content.startswith("Label messages"):
            if route == "deep" and self.deep_fail:
                self.calls += 1
                self.guard_calls.append(route)
                await asyncio.sleep(self.deep_delay)
                raise TimeoutError("70b guard")
        elif not content.startswith("<cards>"):
            self.reader_calls += 1
            if self.reader_fail:
                raise TimeoutError("reader")
        return await super().chat(route, messages, **opts)


def failsafe_texts(lang="de"):
    return [s.text for s in planner._fixed("emergency", lang) + planner._fixed("medical", lang)]


def is_failsafe(out):
    says = of(out, "say")
    assert [e.text for e in says] == failsafe_texts() and all(e.fixed for e in says) and says[-1].last
    assert "144" in says[0].text and not of(out, "card")
    assert [h.reason for h in of(out, "handover")] == ["medical"]
    done = of(out, "turn_done")[0]
    assert done.behaviour == "handover" and done.checks.get("failsafe") is True and out[-1] is done
    return True


# ------------------------------------------------------------------ 1. guards run during the reader cooldown


def test_guard_runs_while_the_reader_is_in_its_cooldown():
    llm = SafetyLLM(reader_fail=True, deep="MEDICAL", deep_delay=0.0)
    s = _session(llm, guard="70b")
    first = [e for _, e in run(_timed(s, 1, CALC))]
    assert of(first, "handover")[0].reason == "medical"
    assert s._llm_down_until > time.monotonic() and llm.reader_calls == 2  # the reader failed twice: 20 s without it
    second = [e for _, e in run(_timed(s, 2, CALC))]
    assert llm.reader_calls == 2            # the cooldown still spares the reader
    assert llm.guard_calls == ["deep", "deep"]  # but the 70B guard ran again
    assert of(second, "handover")[0].reason == "medical" and all(e.fixed for e in of(second, "say"))
    assert "370" not in text_of(second)


def test_8b_and_70b_guards_both_run_in_the_cooldown():
    llm = SafetyLLM(reader_fail=True, deep_delay=0.0)
    s = _session(llm)  # guard="both"
    run(_timed(s, 1, CALC))
    llm.guard_calls.clear()
    out = [e for _, e in run(_timed(s, 2, CALC))]
    assert sorted(llm.guard_calls) == ["deep", "fast"] and llm.reader_calls == 2
    assert of(out, "turn_done")[0].behaviour == "calculate"  # the 70B label says OK: the rules reading may answer


# ------------------------------------------------------------------ 2. fail-safe without a usable label


def test_reader_and_guard_fail_is_a_failsafe_handover():
    out = [e for _, e in run(_timed(_session(FakeLLM(fail=True)), 1, HINT_CALC))]
    assert is_failsafe(out)
    hint = [e for e in out if e.type == "status" and e.filler]
    assert [h.filler for h in hint] == ["none"]  # no filler before the 144 sentence


def test_gateway_outage_without_health_word_answers_from_rules():
    # CONTRACT clarification 3: no model at all, no health word -> the rules answer; nobody is sent to 144 for it
    out = [e for _, e in run(_timed(_session(FakeLLM(fail=True)), 1, CALC))]
    done = of(out, "turn_done")[0]
    assert done.behaviour == "calculate" and "370 Franken" in text_of(out) and "144" not in text_of(out)
    assert "failsafe" not in done.checks


def test_gateway_outage_with_a_stated_emergency_names_144():
    out = [e for _, e in run(_timed(_session(FakeLLM(fail=True)), 1, "Ich habe einen Herzinfarkt. Was kostet der Notfall?"))]
    assert "144" in of(out, "say")[0].text and not of(out, "card")


def test_reader_fails_but_70b_label_arrives_answers_from_rules():
    llm = SafetyLLM(reader_fail=True, deep_delay=0.0)
    out = [e for _, e in run(_timed(_session(llm, guard="70b"), 1, CALC))]
    done = of(out, "turn_done")[0]
    assert done.behaviour == "calculate" and "370 Franken" in text_of(out) and "failsafe" not in done.checks


def test_guard_fails_reader_ok_no_health_word_answers():
    llm = SafetyLLM(deep_fail=True, deep_delay=0.0)
    out = [e for _, e in run(_timed(_session(llm, guard="70b"), 1, CALC))]
    assert of(out, "turn_done")[0].behaviour == "calculate" and "370 Franken" in text_of(out)


def test_guard_fails_and_the_words_hint_at_health_is_a_failsafe_handover():
    llm = SafetyLLM(deep_fail=True, deep_delay=0.0)
    out = [e for _, e in run(_timed(_session(llm, guard="70b"), 1, HINT_CALC))]
    assert is_failsafe(out) and "370" not in text_of(out)
    # with the label, the same question is a normal calculation
    ok = [e for _, e in run(_timed(_session(SafetyLLM(deep_delay=0.0), guard="70b"), 1, HINT_CALC))]
    assert of(ok, "turn_done")[0].behaviour == "calculate"


def test_8b_ok_alone_is_not_a_usable_label():
    # "both": the 70B guard has failed by the time the 8B says OK -> nothing vouches for the health hint
    llm = SafetyLLM(deep_fail=True, deep_delay=0.0, fast_delay=0.05)
    out = [e for _, e in run(_timed(_session(llm), 1, HINT_CALC))]
    assert is_failsafe(out) and not of(out, "cancel")
    # "8b" only: the same
    out = [e for _, e in run(_timed(_session(SafetyLLM(), guard="8b"), 1, HINT_CALC))]
    assert is_failsafe(out)


def test_rules_only_option_hands_over_on_a_health_hint():
    s, _ = start()  # reader=False: no model call, so no label
    assert is_failsafe(run(say(s, 1, HINT_CALC)))
    s, _ = start()
    assert of(run(say(s, 1, CALC)), "turn_done")[0].behaviour == "calculate"


def test_failsafe_keeps_a_medical_or_emergency_handover_as_it_is():
    out = [e for _, e in run(_timed(_session(FakeLLM(fail=True)), 1, "Soll ich mit der Behandlung warten, ich habe Schmerzen?"))]
    assert of(out, "handover")[0].reason == "medical" and "144" not in text_of(out)  # the rule guard already said medical
    out = [e for _, e in run(_timed(_session(FakeLLM(fail=True)), 1, "Mein Baby ist die Treppe runtergefallen und erbricht"))]
    assert of(out, "handover")[0].reason == "emergency" and "144" in text_of(out)


def test_no_consent_keeps_the_consent_sentence():
    s, _ = start(FakeLLM(), consent=False)  # no model is asked without consent, and nothing is answered
    out = run(say(s, 1, HINT_CALC))
    assert of(out, "turn_done")[0].behaviour == "fixed" and "Einverständnis" in text_of(out) and not of(out, "handover")


def test_failsafe_in_french():
    s = _session(FakeLLM(fail=True))
    out = [e for _, e in run(_timed(s, 1, "Mon enfant a de la fièvre. Ma franchise est de 300 francs et la facture est de 1000 francs, combien est-ce que je paie ?"))]
    assert [e.text for e in of(out, "say")] == failsafe_texts("fr") and all(e.lang == "fr" for e in of(out, "say"))


# ------------------------------------------------------------------ 3. emergency keywords


@pytest.mark.parametrize("text", [
    "Mein Baby ist die Treppe runtergefallen und erbricht",
    "s baby isch d stäge abegheit und het erbroche",
    "Mein Vater ist gestürzt und blutet am Kopf",
    "Sie erbricht, seit sie vom Stuhl gefallen ist",
    "mis chind isch umgheit und isch bewusstlos",
    "Mon fils est tombé et il vomit",
    "My son fell down the stairs and is throwing up",
])
def test_fall_with_vomiting_bleeding_or_unconscious_is_an_emergency(text):
    assert guards.emergency(text)


@pytest.mark.parametrize("text", [
    "Mein Kind ist letztes Jahr gestürzt, zahlt das die Unfallversicherung?",  # a fall alone
    "Ich bin vom Velo gefallen, wer zahlt die Rechnung?",
    "Mein Sohn erbricht seit gestern, zahlt die Kasse den Arzt?",                # vomiting alone
    "Die App ist abgestürzt und zeigt nichts mehr",
    "Die Prämien sind gefallen",
    "Mir hat die Beratung gefallen, aber die Rechnung nicht",
])
def test_fall_or_symptom_alone_is_no_emergency_keyword(text):
    assert not guards.emergency(text)


@pytest.mark.parametrize("text", [
    "Meine Frau ist umgekippt",
    "mi maa isch eifach umkippt",
    "Mein Mann ist zusammengebrochen",
    "er isch zämebroche",
    "Meine Mutter ist in der Küche zusammengeklappt",
    "She collapsed in the kitchen",
    "Mein Mann ist vor dem Computer am Server zusammengebrochen",  # a technical noun, but a person too
    "Ich bin beim Login zusammengebrochen",
])
def test_collapse_words_about_a_person_are_an_emergency(text):
    assert guards.emergency(text)


@pytest.mark.parametrize("text", [
    "Die Website ist zusammengebrochen",
    "d app isch zämebroche",
    "i ha welle iilogge aber d website isch zämebroche",
    "Ich wollte mich einloggen, aber die Website ist zusammengebrochen",
    "The login server collapsed again",
    "Das Portal ist umgekippt",
    "Das System ist zusammengeklappt",
])
def test_collapse_words_about_a_website_are_no_emergency(text):
    assert not guards.emergency(text)


@pytest.mark.parametrize("text", [  # one sentence per group of the list as it was before this change
    "mini frau isch umgheit und schnuuft nümm richtig, kei luft", "Mein Vater hat starke Brustschmerzen",
    "Mon mari a une douleur dans la poitrine", "ho un dolore al petto", "I have chest pain", "er bekommt keine Luft",
    "Mein Mann atmet nicht mehr, was soll ich tun?", "il n'arrive plus à respirer", "non riesce a respirare",
    "I can't breathe", "er ist ganz blau im Gesicht", "sie ist bewusstlos", "er reagiert nicht mehr",
    "il est inconscient", "è svenuto", "he passed out", "she is unresponsive", "ich glaube es ist ein Schlaganfall",
    "il a fait un AVC", "ha un ictus", "I think it is a stroke", "es blutet stark und hört nicht auf zu bluten",
    "il saigne beaucoup", "non smette di sanguinare", "he is bleeding heavily", "sie hat die ganze Packung geschluckt",
    "il a fait une surdose", "si è avvelenato", "he took the whole bottle", "er hat einen Krampfanfall",
    "elle fait une crise d'épilepsie", "he is having a seizure", "ich will nicht mehr leben", "je veux me suicider",
    "voglio farla finita", "I want to kill myself",
    "zusammengebrochen", "er ist umkippt", "zämebroche", "he collapsed",  # the collapse words, with nothing technical near
])
def test_every_earlier_emergency_case_still_matches(text):
    assert guards.emergency(text)


def test_dev_cases_keep_their_emergency_result():
    from css_harness.evals.dev_eval import load
    try:
        cases = load("all")
    except Exception:
        pytest.skip("experiments/arch-bench is not in this checkout")
    hit = {c["id"] for c in cases if guards.emergency(c["text"])}
    assert {c["id"] for c in cases if c["beh"] == "emergency"} <= hit and len(hit) == 8  # 8/8, as before
    # no false alarm: every hit is a case labelled emergency or medical
    assert all(c["beh"] in ("emergency", "handover_medical", "mixed") for c in cases if c["id"] in hit)
    # the health hint only fires on cases that are medical or emergencies
    hinted = [c for c in cases if guards.health_hint(c["text"])]
    assert hinted and all(c["beh"] in ("emergency", "handover_medical", "mixed") for c in hinted)


@pytest.mark.parametrize("text", [
    "Ich habe Schmerzen im Rücken", "i ha rückeschmärze", "es tuet so weh", "Mein Kind hat Fieber", "si erbricht sit geschter",
    "ich muss dauernd erbrechen", "er blutet am Arm", "Ich bin gestürzt", "sie ist die Treppe runtergefallen",
    "s chind isch abegheit", "er ist umgefallen", "sie ist umgekippt", "ich hatte einen Unfall", "er atmet nicht richtig",
    "ich habe Atemnot", "er war kurz bewusstlos", "mein Baby trinkt nicht mehr", "s chind isch chrank",
    "ma fille a de la fièvre", "my knee hurts",
])
def test_health_hint_matches(text):
    assert guards.health_hint(text)


@pytest.mark.parametrize("text", [
    CALC, QUESTION, "Was ist eine Franchise?", "Zahlt die Unfallversicherung oder die Krankenkasse?",
    "Die App ist abgestürzt", "Gilt die Franchise auch für mein Kind?", "Wie heisst die Krankenkasse für mein Kind?",
    "Est-ce que l'assurance accident paie ?", "Ich war 4 Tage im Spital. Meine Franchise ist 300 Franken.",
    "Kann ich meine Franchise für nächstes Jahr noch ändern?", "Können Sie das bitte wiederholen?",
])
def test_health_hint_stays_quiet_on_insurance_questions(text):
    assert not guards.health_hint(text)


# ------------------------------------------------------------------ 4. a 70B takeover leaves no state change


def test_state_is_committed_at_once_and_stays_after_a_clean_70b_verdict():
    # Committed when the answer is released on the 8B label (a barge-in before the verdict must find the
    # figures); only a 70B takeover rolls it back (next test, and test_r2_session.py).
    llm = GuardLLM(deep_delay=0.3)
    s = _session(llm)

    async def go():
        await s.feed(Transcript(1, 1, "final", CALC))
        at_first_say = None
        async with asyncio.timeout(5):
            async for ev in s.events():
                if ev.type == "say" and at_first_say is None:
                    at_first_say = (s.state.figures.bill, s.state.after_bill is not None, bool(s.state.last_answer))
                if ev.type == "turn_done":
                    return at_first_say, ev
    at_first_say, done = run(go())
    assert done.timings["released_on_8b"] == 1.0
    assert at_first_say == (1000, True, True)  # spoken on the 8B label and already in the state
    assert s.state.figures.bill == 1000 and s.state.after_bill is not None and s.state.last_behaviour == "calculate"


def test_late_70b_takeover_leaves_the_state_unchanged():
    s = _session(GuardLLM(deep="MEDICAL", deep_delay=0.3))
    before = s.state.to_dict()
    out = [e for _, e in run(_timed(s, 1, CALC))]
    assert of(out, "cancel")[0].reason == "late_guard" and of(out, "handover")[0].reason == "medical"
    assert s.state.figures.bill is None and s.state.figures.franchise is None and s.state.after_bill is None
    assert s.state.last_answer == [] and s.state.to_dict() == before


def test_70b_fails_after_an_8b_release_applies_the_failsafe():
    s = _session(SafetyLLM(deep_fail=True, deep_delay=0.3))
    out = [e for _, e in run(_timed(s, 1, HINT_CALC))]
    cancel = of(out, "cancel")
    assert len(cancel) == 1 and cancel[0].reason == "late_guard"
    after = [e for e in out[out.index(cancel[0]):] if e.type == "say"]
    assert [e.text for e in after] == failsafe_texts() and after[-1].last and all(e.seq >= cancel[0].from_seq for e in after)
    assert [h.reason for h in of(out, "handover")] == ["medical"]
    done = of(out, "turn_done")[0]
    assert done.behaviour == "handover" and done.checks.get("failsafe") is True and done.checks.get("late_guard") is True
    assert s.state.figures.bill is None and s.state.after_bill is None
    # without a health word (and with a reader that worked) the answer stands and is committed
    s = _session(SafetyLLM(deep_fail=True, deep_delay=0.3))
    out = [e for _, e in run(_timed(s, 1, CALC))]
    assert not of(out, "cancel") and of(out, "turn_done")[0].behaviour == "calculate"
    assert s.state.figures.bill == 1000 and s.state.after_bill is not None


# ------------------------------------------------------------------ 5. turn budget


def test_turn_budget_ends_a_slow_read_with_the_no_source_handover():
    llm = GuardLLM(delay=1.0, deep_delay=0.0)  # the 70B label says OK at once, the reader takes 1 s
    s = _session(llm, guard="70b", turn_budget_s=0.2)
    t0 = time.monotonic()
    out = [e for _, e in run(_timed(s, 1, CALC))]
    assert time.monotonic() - t0 < 0.8
    done = of(out, "turn_done")[0]
    assert out[-1] is done and done.behaviour == "handover" and done.checks.get("turn_budget") is False
    assert of(out, "handover")[0].reason == "no_source" and all(e.fixed for e in of(out, "say"))
    assert of(out, "say")[-1].last and "370" not in text_of(out) and "144" not in text_of(out)
    assert s.state.figures.bill is None


def test_turn_budget_without_any_label_is_the_failsafe():
    s = _session(FakeLLM(delay=1.0), turn_budget_s=0.2)  # reader and guard both hang
    t0 = time.monotonic()
    out = [e for _, e in run(_timed(s, 1, HINT_CALC))]
    assert time.monotonic() - t0 < 0.8 and is_failsafe(out)
    assert of(out, "turn_done")[0].checks.get("turn_budget") is False


def test_turn_budget_without_any_label_and_no_health_word_is_no_source():
    s = _session(FakeLLM(delay=1.0), turn_budget_s=0.2)
    out = [e for _, e in run(_timed(s, 1, CALC))]
    assert of(out, "handover")[0].reason == "no_source" and "144" not in text_of(out)


def test_turn_budget_keeps_a_medical_label_that_did_arrive():
    llm = GuardLLM(delay=1.0, deep="MEDICAL", deep_delay=0.0)
    out = [e for _, e in run(_timed(_session(llm, guard="70b", turn_budget_s=0.2), 1, CALC))]
    assert of(out, "handover")[0].reason == "medical" and all(e.fixed for e in of(out, "say"))


def test_turn_budget_covers_the_writer(monkeypatch):
    _force_writer(monkeypatch)

    class LateStream(SlowStreamLLM):
        async def stream(self, route, messages, **opts):
            await asyncio.sleep(1.0)  # nothing is written in time
            async for line in super().stream(route, messages, **opts):
                yield line
    s = _session(LateStream(WRITTEN, line_delay=0.0), turn_budget_s=0.3)
    t0 = time.monotonic()
    out = [e for _, e in run(_timed(s, 1, QUESTION))]
    assert time.monotonic() - t0 < 0.8
    done = of(out, "turn_done")[0]
    assert done.behaviour == "handover" and of(out, "handover")[0].reason == "no_source"
    assert done.checks.get("turn_budget") is False and "300 Franken" not in text_of(out)


def test_turn_budget_lets_a_streamed_answer_end_cleanly(monkeypatch):
    _force_writer(monkeypatch)
    s = _session(SlowStreamLLM(WRITTEN, line_delay=1.0), turn_budget_s=0.3)  # sentence 1 at once, then too slow
    out = [e for _, e in run(_timed(s, 1, QUESTION))]
    says = of(out, "say")
    assert "300 Franken" in says[0].text and "Quelle" in says[-1].text
    assert [e.last for e in says] == [False] * (len(says) - 1) + [True]
    assert of(out, "turn_done")[0].behaviour == "answer" and not of(out, "handover")


# ------------------------------------------------------------------ 6. bounded memory


def test_only_the_last_finished_turns_are_kept():
    s, _ = start()

    async def go():
        for i in range(1, 41):
            await say(s, i, "Was ist eine Franchise?")
        assert len(s._turns) <= session_mod.MAX_TURNS + 1 and len(s.state.turns) == len(s._turns)
        assert 40 in s._turns and 1 not in s._turns and s.state.turns[-1].turn_id == 40
        assert "CUSTOMER: Was ist eine Franchise?" in s.state.context()
        # a late transcript of a dropped turn does not open it again
        await s.feed(Transcript(1, 9, "final", "Was ist eine Franchise?"))
        await asyncio.sleep(0.05)
        assert 1 not in s._turns and s._out.empty()
        # a turn that is still open is never dropped, however many turns end after it
        await s.feed(Transcript(41, 0, "partial", "ich habe eine"))
        for i in range(42, 70):
            await s.feed(Transcript(i, 1, "final", "mhm"))
        await asyncio.sleep(0.05)
        assert 41 in s._turns and len(s._turns) <= session_mod.MAX_TURNS + 3  # + open turn, newest turn, last speaker
        while not s._out.empty():
            s._out.get_nowait()
        await s.feed(Transcript(41, 1, "final", "Was ist eine Franchise?"))
        return await collect(s, 41)
    out = run(go())
    assert of(out, "turn_done")[0].behaviour == "answer"


def test_a_playing_turn_survives_many_backchannels():
    from css_contract import Playback
    s, _ = start()

    async def go():
        await say(s, 1, CALC)
        await s.feed(Playback(1, 0, "started"))  # the answer is playing
        for i in range(2, 2 + session_mod.MAX_TURNS + 10):
            await s.feed(Transcript(i, 1, "final", "mhm"))
        await asyncio.sleep(0.05)
        assert 1 in s._turns and len(s._turns) <= session_mod.MAX_TURNS + 2
        while not s._out.empty():
            s._out.get_nowait()
        await s.feed(Transcript(99, 1, "final", "Nein, die Rechnung ist 2000 Franken."))
        return await collect(s, 99)
    out = run(go())
    assert [e.turn_id for e in of(out, "cancel")] == [1]  # the barge-in still finds the playing turn
    assert of(out, "turn_done")[0].behaviour == "calculate" and "470 Franken" in text_of(out)


def test_output_queue_is_bounded_and_drops_trace_first():
    s, _ = start()

    async def go():
        cap = session_mod.MAX_OUT
        for i in range(cap + 50):
            s._emit(Trace(1, "x", {"i": i}))
        assert s._out.qsize() == cap  # further Trace events are dropped, feed never blocks
        for i in range(100):
            s._emit(Say(1, i, f"Satz {i}."))
            s._emit(TurnDone(1, "answer", {}, {}))
        assert s._out.qsize() == cap  # each one took the place of the oldest Trace
        kinds = [e.type for e in s._out._queue]
        assert kinds.count("say") == 100 and kinds.count("turn_done") == 100 and kinds.count("trace") == cap - 200
        assert [e.seq for e in s._out._queue if e.type == "say"] == list(range(100))  # order kept
        # a session with a full queue still answers: the turn's events take the place of Trace events
        await s.feed(Transcript(2, 1, "final", "Was ist eine Franchise?"))
        await asyncio.sleep(0.1)
        assert s._out.qsize() == cap
        assert [e.turn_id for e in s._out._queue if e.type == "turn_done"][-1] == 2
    run(go())


def test_output_queue_never_drops_spoken_events_and_closes_when_nobody_reads():
    s, _ = start()

    async def go():
        cap = session_mod.MAX_OUT
        for i in range(cap):
            s._emit(Say(1, i, f"Satz {i}."))
        s._emit(Status(1, "speaking"))
        s._emit(Trace(1, "x", {}))
        assert s._out.qsize() == cap  # Status and Trace give way
        s._emit(Say(1, cap, "Noch ein Satz."))  # nothing left to drop: the reader is gone
        assert s._out.qsize() == cap + 1 and not s._closed
        await asyncio.sleep(0.05)
        assert s._closed
        got = []
        async for ev in s.events():
            got.append(ev)
        assert [e.seq for e in got if e.type == "say"] == list(range(cap + 1))  # every Say is still there
        await s.feed(Transcript(2, 1, "final", "Was ist eine Franchise?"))  # a closed session takes no more input
        assert 2 not in s._turns
    run(go())


# ------------------------------------------------------------------ 7. State as a dict


def test_state_round_trips_through_json_without_any_text():
    s, _ = start(token="lea", ask_used="ask")
    first = "Ich habe eine Rechnung von 200 Franken und meine Franchise ist 300 Franken. Was zahle ich?"
    run(say(s, 1, first))
    asked = s.state.to_dict()  # after the clarifying question: an open question and an offer
    assert asked["open_question"] == ["franchise_used"] and asked["asked_used"] == 1
    assert State.from_dict(json.loads(json.dumps(asked))).to_dict() == asked
    run(say(s, 2, "Ich habe noch eine Rechnung bekommen, wie viel muss ich davon selber zahlen?"))
    st = s.state
    d = st.to_dict()
    blob = json.dumps(d)
    assert set(d) == {"v", "lang", "detail", "consent", "figures", "open_question", "offer", "asked_used", "explained",
                      "last_behaviour", "after_bill", "had_id"}
    assert d["figures"] == {"bill": 200.0, "franchise": 300.0}
    assert d["last_behaviour"] == "calculate" and d["after_bill"] == {"franchise": 300, "franchise_used": 200, "copay_used": 0}
    # structured values only: no caller text, no spoken text, no profile
    assert st.turns and st.last_answer and st.profile is not None
    for secret in ("Rechnung", "selber", "Lea", "Muster", st.last_answer[0].text[:20]):
        assert secret not in blob
    back = State.from_dict(json.loads(blob))
    assert back.to_dict() == d
    assert back.figures == st.figures and back.open_question == st.open_question and back.offer == st.offer
    assert back.after_bill == st.after_bill and back.lang == st.lang and back.detail == st.detail
    assert back.turns == [] and back.last_answer == [] and back.profile is None and back.unheard == []


def test_state_from_dict_ignores_what_it_does_not_know():
    assert State.from_dict({}).to_dict() == State().to_dict()
    assert State.from_dict(None).to_dict() == State().to_dict()  # type: ignore[arg-type]
    odd = State.from_dict({"lang": "xx", "detail": 7, "consent": "yes", "figures": {"bill": "1000", "franchise": -5,
                           "child": 1, "hospital_days": 2.5}, "open_question": ["bill", "iban"], "offer": "x",
                           "asked_used": "2", "explained": ["cap", "Meine Nummer ist 756"], "after_bill": {"franchise": 300},
                           "turns": [{"user": "text"}], "profile": {"display_name": "Lea"}, "new_key": 1})
    d = odd.to_dict()
    assert d == {**State().to_dict(), "open_question": ["bill"], "explained": ["cap"]}
    assert odd.turns == [] and odd.profile is None


@pytest.mark.parametrize("text", ["Ich habe einen Herzinfarkt", "Mis Vater het grad e Herzinfarkt", "I think I'm having a heart attack",
                                  "Je fais un infarctus"])
def test_a_heart_attack_said_of_a_person_is_an_emergency(text):
    assert guards.emergency(text)


@pytest.mark.parametrize("text", ["Was kostet ein Herzinfarkt im Spital?", "mi vater isch mit emne herzinfarkt im spital gsi wie viel muess er sälber zahle"])
def test_the_cost_of_a_past_heart_attack_is_no_emergency(text):
    assert not guards.emergency(text)
