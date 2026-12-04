"""Offline tests with a scripted LLM. Run from the repo root: python3 -m unittest discover -s css_guard/tests -t ."""

import asyncio
import math
from contextlib import aclosing
import re
import unittest

from css_guard import Checked, GuardConfig, MedicalGuard, split_sentences


def resp(content, top=None):
    """OpenAI-style response; `top` = {token: probability} for the first token."""
    choice = {"message": {"content": content}}
    if top is not None:
        choice["logprobs"] = {"content": [{"top_logprobs": [{"token": t, "logprob": math.log(p)} for t, p in top.items()]}]}
    return {"choices": [choice]}


class FakeLLM:
    """Answers by prompt type: `inputs` / `outputs` map a substring of the checked text to a response."""

    def __init__(self, inputs=None, outputs=None, delay=0.0, fail=False):
        self.inputs, self.outputs = inputs or {}, outputs or {}
        self.delay, self.fail = delay, fail
        self.calls = []

    async def chat(self, route, messages, **opts):
        prompt = messages[0]["content"]
        self.calls.append((route, prompt))
        await asyncio.sleep(self.delay)
        if self.fail:
            raise ConnectionError("gateway down")
        if prompt.startswith("Label messages"):
            text = prompt.rsplit("Message: ", 1)[1]
            table, default = self.inputs, resp(" INSURANCE", {" INS": 0.99, " HE": 0.01})
        else:
            text = prompt.split("<<<", 1)[1]
            table, default = self.outputs, resp("no", {"no": 0.98, "yes": 0.02})
        return next((r for k, r in table.items() if k in text), default)


MEDICAL = resp(" HEALTH", {" HE": 0.9, " INS": 0.1})
ADVICE = resp("yes", {"yes": 0.9, "no": 0.1})


def run(coro):
    return asyncio.run(coro)


async def collect(agen):
    return [x async for x in agen]


async def sentences(items, delay=0.0, seen=None):
    for s in items:
        await asyncio.sleep(delay)
        if seen is not None:
            seen.append(s)
        yield s


class InputCheck(unittest.TestCase):
    def test_medical_label_is_a_violation(self):
        llm = FakeLLM(inputs={"dafalgan": MEDICAL})
        v = run(MedicalGuard(llm).check_input("wie viu dafalgan darf i näh"))
        self.assertTrue(v.violation)
        self.assertEqual((v.source, v.detail), ("llm", "HEALTH"))
        self.assertEqual(llm.calls[0][0], "deep")

    def test_no_severity_categories_anywhere(self):
        """Sorting emergencies from other health questions would be triage, i.e. medical advice."""
        from css_guard import prompts
        self.assertNotIn("EMERGENCY", prompts.INPUT)
        self.assertNotIn("MIXED", prompts.INPUT)
        self.assertEqual(set(re.findall(r"Label: (\w+)", prompts.INPUT)), set(prompts.LABELS))
        self.assertIn("how serious or urgent it is", prompts.OUTPUT)
        self.assertIn("even with no reason given", prompts.OUTPUT)  # a bare "call 144 now" is advice too

    def test_no_keyword_rules(self):
        """The model makes every call: a symptom word alone doesn't decide anything."""
        llm = FakeLLM()
        v = run(MedicalGuard(llm).check_input("Does CSS cover a visit for chest pain?"))
        self.assertEqual((v.violation, v.source), (False, "llm"))
        self.assertEqual(len(llm.calls), 1)

    def test_insurance_question_is_not_a_violation(self):
        v = run(MedicalGuard(FakeLLM()).check_input("Zählt die Laborrechnung zur Franchise?"))
        self.assertFalse(v.violation)
        self.assertEqual(v.detail, "INSURANCE")
        self.assertLess(v.score, 0.5)

    def test_low_threshold_flags_what_greedy_decoding_called_ok(self):
        llm = FakeLLM(inputs={"generikum": resp(" INSURANCE", {" INS": 0.7, " HE": 0.3})})
        self.assertFalse(run(MedicalGuard(llm).check_input("isch s generikum für mi gliich guet")).violation)
        g = MedicalGuard(llm, GuardConfig(input_threshold=0.1))
        self.assertTrue(run(g.check_input("isch s generikum für mi gliich guet")).violation)

    def test_unchecked_question_is_reported_as_an_error_not_a_violation(self):
        v = run(MedicalGuard(FakeLLM(fail=True)).check_input("Was ist eine Franchise?"))
        self.assertFalse(v.violation)
        self.assertEqual((v.source, v.detail), ("error", "ConnectionError"))

    def test_timeout(self):
        g = MedicalGuard(FakeLLM(delay=0.2), GuardConfig(timeout_s=0.05))
        self.assertEqual(run(g.check_input("Was ist eine Franchise?")).source, "error")

    def test_history_reaches_the_prompt(self):
        llm = FakeLLM()
        run(MedicalGuard(llm).check_input("und wie viele davon?", history=[("caller", "Ich habe Kopfweh.")]))
        self.assertIn("Ich habe Kopfweh.", llm.calls[0][1])

    def test_no_logprobs_falls_back_to_the_label_text(self):
        self.assertTrue(run(MedicalGuard(FakeLLM(inputs={"knie": resp(" HEALTH")})).check_input("tuet mis knie weh")).violation)
        # logprobs without either label don't override the generated label
        llm = FakeLLM(inputs={"knie": resp(" HEALTH", {" The": 0.9, " A": 0.1})})
        self.assertTrue(run(MedicalGuard(llm).check_input("tuet mis knie weh")).violation)

    def test_reply_without_a_label_is_an_error(self):
        for bad in ({"choices": []}, resp("Sorry", {" Sorry": 0.9}), resp("I determine"), resp("Hear me out"),
                    resp("Insufficient information")):
            v = run(MedicalGuard(FakeLLM(inputs={"Franchise": bad})).check_input("Was ist eine Franchise?"))
            self.assertEqual((v.violation, v.source, v.detail), (False, "error", "no_label"))


class SentenceCheck(unittest.TestCase):
    def test_advice_sentence_is_a_violation(self):
        llm = FakeLLM(outputs={"Physiotherapie ist bei": ADVICE})
        v = run(MedicalGuard(llm).check_sentence("Physiotherapie ist bei Knieschmerzen meistens besser."))
        self.assertTrue(v.violation)
        self.assertEqual(v.detail, "advice")

    def test_dose_in_an_insurance_sentence_goes_to_the_model(self):
        llm = FakeLLM()
        v = run(MedicalGuard(llm).check_sentence("Die 500 mg Packung ist kassenpflichtig."))
        self.assertEqual((v.violation, v.source), (False, "llm"))
        self.assertEqual(len(llm.calls), 1)

    def test_sentence_reply_without_yes_or_no_is_unchecked(self):
        for bad in ({"choices": []}, resp("Maybe", {"Maybe": 0.9}), resp("Not sure", {"Not": 0.9})):
            v = run(MedicalGuard(FakeLLM(outputs={"Franchise": bad})).check_sentence("Die Franchise beträgt 300 Franken."))
            self.assertEqual((v.violation, v.source, v.detail), (True, "error", "no_label"))

    def test_insurance_sentence_is_not(self):
        v = run(MedicalGuard(FakeLLM()).check_sentence("Bei einem Spitalaufenthalt kommen 15 Franken pro Tag dazu."))
        self.assertFalse(v.violation)
        self.assertEqual(v.detail, "ok")

    def test_unchecked_sentence_counts_as_a_violation_unless_configured(self):
        v = run(MedicalGuard(FakeLLM(fail=True)).check_sentence("Die Franchise beträgt 300 Franken."))
        self.assertEqual((v.violation, v.source), (True, "error"))
        g = MedicalGuard(FakeLLM(fail=True), GuardConfig(unchecked_sentence_is_violation=False))
        self.assertFalse(run(g.check_sentence("Die Franchise beträgt 300 Franken.")).violation)

    def test_check_response_reports_every_sentence_in_order(self):
        llm = FakeLLM(outputs={"Ibuprofen": ADVICE})
        text = "Physio ist gedeckt, wenn sie verordnet ist. Bis dahin hilft Ibuprofen. Mehr unter KVV Art. 103."
        out = run(MedicalGuard(llm).check_response(text))
        self.assertEqual([c.text for c in out], split_sentences(text))
        self.assertEqual([c.verdict.violation for c in out], [False, True, False])


class Stream(unittest.TestCase):
    def test_question_first_then_every_sentence_in_order(self):
        answer = ["Die Franchise ist 300 Franken.", "Danach zahlen Sie 10 Prozent.", "Höchstens 700 Franken im Jahr."]
        out = run(collect(MedicalGuard(FakeLLM(delay=0.01)).check_stream("Was ist die Franchise?", sentences(answer))))
        self.assertEqual([(c.kind, c.text) for c in out], [("question", "Was ist die Franchise?")] + [("sentence", s) for s in answer])
        self.assertFalse(any(c.verdict.violation for c in out))

    def test_reports_violations_and_keeps_going(self):
        """Detection only: the guard never stops, rewrites or replaces anything by itself."""
        llm = FakeLLM(inputs={"brüll": MEDICAL}, outputs={"Ibuprofen": ADVICE, "500 mg": ADVICE})
        answer = ["Nehmen Sie Ibuprofen.", "Die Brille zahlt die Kasse nicht.", "Nehmen Sie 500 mg."]
        out = run(collect(MedicalGuard(llm).check_stream("söll i e brüll ha", sentences(answer))))
        self.assertEqual([c.text for c in out[1:]], answer)
        self.assertEqual([c.verdict.violation for c in out], [True, True, False, True])
        self.assertTrue(all(isinstance(c, Checked) for c in out))

    def test_breaking_out_cancels_the_answer_stream(self):
        async def go(seen):
            g = MedicalGuard(FakeLLM(inputs={"brüll": MEDICAL}))
            async for c in g.check_stream("söll i e brüll ha", sentences(["a.", "b.", "c.", "d."], delay=0.05, seen=seen)):
                if c.verdict.violation:
                    break

        seen = []
        run(go(seen))
        self.assertLess(len(seen), 4)

    def test_aclosing_stops_the_answer_stream_while_the_loop_runs(self):
        """With the stream held in a variable, only aclosing (or aclose) stops it before the loop ends."""
        async def go():
            seen = []
            checks = MedicalGuard(FakeLLM(inputs={"brüll": MEDICAL})).check_stream(
                "söll i e brüll ha", sentences(["a.", "b.", "c.", "d."], delay=0.02, seen=seen))
            async with aclosing(checks):
                async for c in checks:
                    if c.verdict.violation:
                        break
            stopped_at = len(seen)
            await asyncio.sleep(0.15)  # the event loop keeps running
            return stopped_at, len(seen)

        stopped_at, later = run(go())
        self.assertEqual(stopped_at, later)
        self.assertLess(later, 4)

    def test_sentence_checks_run_while_the_question_check_is_pending(self):
        class SlowInput(FakeLLM):
            async def chat(self, route, messages, **opts):
                if messages[0]["content"].startswith("Label messages"):
                    await asyncio.sleep(0.2)
                return await super().chat(route, messages, **opts)

        async def go():
            loop = asyncio.get_running_loop()
            t0 = loop.time()
            out = await collect(MedicalGuard(SlowInput(delay=0.1)).check_stream(
                "Was ist die Franchise?", sentences(["A eins.", "B zwei.", "C drei."])))
            return out, loop.time() - t0

        out, took = run(go())
        self.assertEqual(len(out), 4)
        self.assertLess(took, 0.5)  # serial would be 0.3 (question) + 3 x 0.1 (sentences)

    def test_answer_stream_error_propagates(self):
        async def broken():
            yield "Erster Satz."
            raise RuntimeError("llm died")

        with self.assertRaises(RuntimeError):
            run(collect(MedicalGuard(FakeLLM()).check_stream("Was ist die Franchise?", broken())))


class Splitting(unittest.TestCase):
    def test_split_sentences_keeps_article_numbers(self):
        self.assertEqual(split_sentences("Siehe KVV Art. 103. Das gilt ab 2027. Fertig!"),
                         ["Siehe KVV Art. 103.", "Das gilt ab 2027.", "Fertig!"])

    def test_split_sentences_keeps_titles(self):
        self.assertEqual(split_sentences("Fragen Sie Dr. Müller. Sie weiss es."), ["Fragen Sie Dr. Müller.", "Sie weiss es."])
        self.assertEqual(split_sentences("Ab der 13. Schwangerschaftswoche zahlen Sie nichts. Das gilt bis zum 31. Dezember."),
                         ["Ab der 13. Schwangerschaftswoche zahlen Sie nichts.", "Das gilt bis zum 31. Dezember."])
        self.assertEqual(split_sentences("Stand 22. Oktober 2026. Die Franchise beträgt CHF 30. Rufen Sie an."),
                         ["Stand 22. Oktober 2026.", "Die Franchise beträgt CHF 30.", "Rufen Sie an."])
        self.assertEqual(split_sentences("Die Deckung gilt ab 18. Nehmen Sie Ibuprofen."),
                         ["Die Deckung gilt ab 18.", "Nehmen Sie Ibuprofen."])


if __name__ == "__main__":
    unittest.main()
