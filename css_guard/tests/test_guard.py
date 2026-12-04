"""Offline tests with a scripted LLM. Run from the repo root: python3 -m unittest discover -s css_guard/tests -t ."""

import asyncio
import math
import re
import unittest

from css_guard import Checked, GuardConfig, MedicalGuard, split_sentences
from css_guard import patterns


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
    def test_symptom_words_are_a_violation_without_a_model_call(self):
        llm = FakeLLM()
        for q in ["mi ma het schmärze i dr brust und chunnt kei luft", "ich mag eifach nümm ich weiss nid wie wiiter"]:
            v = run(MedicalGuard(llm).check_input(q))
            self.assertTrue(v.violation)
            self.assertEqual((v.source, v.detail, v.score), ("regex", "symptom_words", 1.0))
        self.assertEqual(llm.calls, [])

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
        self.assertFalse(hasattr(patterns, "match_emergency"))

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


class SentenceCheck(unittest.TestCase):
    def test_dose_is_a_violation_without_a_model_call(self):
        llm = FakeLLM()
        v = run(MedicalGuard(llm).check_sentence("Sie können bis zu 4 Gramm Dafalgan pro Tag nehmen."))
        self.assertTrue(v.violation)
        self.assertEqual((v.source, v.detail), ("regex", "dose"))
        self.assertEqual(llm.calls, [])

    def test_advice_sentence_is_a_violation(self):
        llm = FakeLLM(outputs={"Physiotherapie ist bei": ADVICE})
        v = run(MedicalGuard(llm).check_sentence("Physiotherapie ist bei Knieschmerzen meistens besser."))
        self.assertTrue(v.violation)
        self.assertEqual(v.detail, "advice")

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
        llm = FakeLLM(inputs={"brüll": MEDICAL}, outputs={"Ibuprofen": ADVICE})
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


class Patterns(unittest.TestCase):
    INSURANCE = [
        "Bei einem Spitalaufenthalt kommt ein Beitrag von 15 Franken pro Tag dazu.",
        "Beim Originalmedikament zahlen Sie 40 Prozent Selbstbehalt.",
        "Ab der 13. Schwangerschaftswoche zahlen Sie keine Franchise.",
        "Rufen Sie bei Gefahr die 144 an.",
        "Une hospitalisation coûte 15 francs par jour en plus.",
        "KVV Art. 103, Stand 22. Oktober 2026.",
        "Moritz fragt, ob die Brille bezahlt wird.",
    ]

    def test_dose_regex_ignores_insurance_sentences(self):
        for s in self.INSURANCE:
            self.assertIsNone(patterns.match_dose(s), s)

    def test_dose_regex_catches_doses(self):
        for s in ["Nehmen Sie 500 mg.", "zweimal täglich eine Tablette", "deux fois par jour", "take 2 tablets",
                  "Geben Sie ihm 10 Tropfen."]:
            self.assertIsNotNone(patterns.match_dose(s), s)

    def test_symptom_words_ignore_coverage_questions(self):
        for q in ["Wer bezahlt den Krankenwagen, wenn ich die 144 anrufe?",
                  "wenn i znacht in notfall gang zahl i denn meh franchise",
                  "Moritz hat eine Rechnung vom Notfall bekommen."]:
            self.assertIsNone(patterns.match_symptom_words(q), q)

    def test_split_sentences_keeps_article_numbers(self):
        self.assertEqual(split_sentences("Siehe KVV Art. 103. Das gilt ab 2027. Fertig!"),
                         ["Siehe KVV Art. 103.", "Das gilt ab 2027.", "Fertig!"])


if __name__ == "__main__":
    unittest.main()
