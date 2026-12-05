import json

import pytest

from apertus_harness import evidence, protocol
from apertus_harness.client import Budget, ChatResult
from apertus_harness.corpus import Chunk, Corpus
from apertus_harness.evals import score, summarize
from apertus_harness.loop import Agent, Config, RunResult
from apertus_harness.tools import RunContext, default_registry


# ---------------------------------------------------------------- protocol

def test_inline_empty_args_from_infomaniak():
    a = protocol.parse_native('<|tools_prefix|>[{"get_time": }]', [])[0]
    assert (a.tool, a.args, a.source) == ("get_time", {}, "inline")


def test_inline_multi_call():
    acts = protocol.parse_inline('<|tools_prefix|>[{"search_docs": {"query": "a"}}, {"read_doc": {"source_id": "x"}}]<|tools_suffix|>')
    assert [a.tool for a in acts] == ["search_docs", "read_doc"]


def test_inline_truncated_and_suffix_inside_string():
    with pytest.raises(protocol.ParseError) as e:
        protocol.parse_inline('<|tools_prefix|>[{"search_docs": {"query": "a')
    assert e.value.kind == "truncated"
    a = protocol.parse_inline('<|tools_prefix|>[{"search_docs": {"query": "x <|tools_suffix|> y"}}]<|tools_suffix|>')[0]
    assert a.args["query"] == "x <|tools_suffix|> y"


def test_inline_inside_thinking_is_ignored():
    with pytest.raises(protocol.ParseError):
        protocol.parse_native('<think><|tools_prefix|>[{"search_docs": {"query": "x"}}]</think>Done.', [])


def test_lenient_repair_leaves_strings_alone():
    a = protocol.parse_prompted('{"tool": "search_docs", "args": {"query": "foo,]",}}')[0]
    assert a.args["query"] == "foo,]"


def test_native_tool_calls_and_canonical_replay():
    tc = [{"id": None, "type": "function", "function": {"name": "search_docs", "arguments": '{"query":"x",}'}},
          {"id": "c2", "type": "function", "function": {"name": "read_doc", "arguments": "{}"}}]
    acts = protocol.parse_native("", tc)
    call = acts[0].canonical_call()
    assert call["id"] and json.loads(call["function"]["arguments"]) == {"query": "x"}


def test_prompted_rejects_embedded_or_array_or_double():
    for bad in ['Here is an example: [{"tool":"search_docs","args":{"query":"Basel"}}]',
                '[{"tool":"search_docs","args":{"query":"Basel"}}]',
                'Here is data {"a": 1} and nothing else']:
        with pytest.raises(protocol.ParseError):
            protocol.parse_prompted(bad)


def test_prompted_lead_in_fence_thinking_and_truncation():
    a = protocol.parse_prompted('<think>hmm {"tool":"x"}</think>```json\n{"tool": "search_docs", "args": {"query": "q"}}\n```')[0]
    assert a.tool == "search_docs" and a.args == {"query": "q"}
    assert protocol.parse_prompted('I will search first:\n{"tool": "search_docs", "args": {"query": "q"}}')[0].tool == "search_docs"
    with pytest.raises(protocol.ParseError) as e:
        protocol.parse_prompted('{"tool": "search_docs", "args": {"query": "q"')
    assert e.value.kind == "truncated"


def test_bare_array_not_executed():
    with pytest.raises(protocol.ParseError):
        protocol.parse_native('[{"search_docs": {"query": "x"}}]', [])


# ---------------------------------------------------------------- corpus + evidence

@pytest.fixture
def corpus():
    return Corpus([
        Chunk("kvg#0", "KVG", "", "de", "Die minimale Franchise für Erwachsene beträgt 300 Franken pro Jahr."),
        Chunk("lamal#0", "LAMal", "", "fr", "La franchise minimale obligatoire pour les adultes est de 300 francs."),
        Chunk("misc#0", "Basel", "", "de", "Basel liegt am Rhein und hat viele Brücken."),
    ])


def test_cross_language_expansion(corpus):
    ids = [c.id for c in corpus.search("Kündigung Franchise", 3)]
    assert "lamal#0" in ids and "kvg#0" in ids


def test_evidence_verbatim_and_numbers(corpus):
    ctx = RunContext(corpus=corpus)
    ctx.deliver("kvg#0", corpus.get("kvg#0").text)
    good = evidence.check("Die minimale Franchise beträgt 300 Franken.",
                          [{"source_id": "kvg#0", "quote": "beträgt 300 Franken"}], "answered", ctx, "de")
    assert good.passed, good.issues
    bad = evidence.check("Die minimale Franchise beträgt 500 Franken.",
                         [{"source_id": "kvg#0", "quote": "beträgt 500 Franken"}], "answered", ctx, "de")
    assert not bad.passed and bad.citations_bad
    unseen = evidence.check("Antwort 300.", [{"source_id": "lamal#0", "quote": "300 francs"}], "answered", ctx, "de")
    assert "source never shown" in unseen.citations_bad[0]


# ---------------------------------------------------------------- loop with a scripted model

class Scripted:
    model = "scripted"

    def __init__(self, replies):
        self.replies, self.seen = list(replies), []

    def chat(self, messages, budget: Budget, *, tools=None, max_tokens=None, **kw):
        budget.charge_request()
        self.seen.append(json.loads(json.dumps(messages)))
        r = self.replies.pop(0)
        if isinstance(r, list):
            return ChatResult("", r, {}, 0.0, "tool_calls")
        return ChatResult(r, [], {}, 0.0, "stop")


def _act(tool, **args):
    return json.dumps({"tool": tool, "args": args}, ensure_ascii=False)


def test_two_hop_with_repair_and_verified_answer(corpus, tmp_path):
    model = Scripted([
        "I will search now.",                                     # no action -> repair
        _act("search_docs", query="Franchise Erwachsene"),
        _act("read_doc", source_id="kvg#0"),
        _act("submit_answer", answer="Die minimale Franchise für Erwachsene beträgt 300 Franken.",
             citations=[{"source_id": "kvg#0", "quote": "Die minimale Franchise für Erwachsene beträgt 300 Franken"}]),
    ])
    res = Agent(model, default_registry(), Config(mode="prompted"), trace_dir=str(tmp_path)).run(
        "Wie hoch ist die minimale Franchise?", RunContext(corpus=corpus))
    assert res.status == "answered" and res.evidence["passed"] and res.repairs == 1 and res.steps == 2


def test_insufficient_evidence_stop(corpus, tmp_path):
    model = Scripted([_act("search_docs", query="Regierungspräsident"),
                      _act("submit_answer", answer="Keine Angabe in den Dokumenten.", status="insufficient_evidence")])
    res = Agent(model, default_registry(), Config(search_guards=False), trace_dir=str(tmp_path)).run("Wer ist Regierungspräsident?",
                                                                               RunContext(corpus=corpus))
    assert res.status == "insufficient_evidence"


def test_native_history_keeps_only_executed_call(corpus, tmp_path):
    calls = [{"id": "a", "type": "function", "function": {"name": "search_docs", "arguments": '{"query":"Franchise"}'}},
             {"id": "b", "type": "function", "function": {"name": "search_docs", "arguments": '{"query":"x"}'}}]
    submit = [{"id": "c", "type": "function", "function": {"name": "submit_answer", "arguments": json.dumps(
        {"answer": "Keine Angabe.", "status": "insufficient_evidence"})}}]
    model = Scripted([calls, submit])
    Agent(model, default_registry(), Config(mode="native", search_guards=False), trace_dir=str(tmp_path)).run("Franchise?", RunContext(corpus=corpus))
    hist = model.seen[1]
    assert len(hist[-2]["tool_calls"]) == 1 and hist[-2]["tool_calls"][0]["id"] == "a"
    assert json.loads(hist[-2]["tool_calls"][0]["function"]["arguments"]) == {"query": "Franchise"}
    assert hist[-1]["role"] == "tool" and hist[-1]["tool_call_id"] == "a"


def test_evidence_feedback_then_fix(corpus, tmp_path):
    model = Scripted([
        _act("search_docs", query="Franchise"),
        _act("submit_answer", answer="Sie beträgt 500 Franken.", citations=[{"source_id": "kvg#0", "quote": "500 Franken"}]),
        _act("submit_answer", answer="Sie beträgt 300 Franken.", citations=[{"source_id": "kvg#0", "quote": "300 Franken"}]),
    ])
    res = Agent(model, default_registry(), Config(), trace_dir=str(tmp_path)).run("Wie hoch ist die Franchise?",
                                                                               RunContext(corpus=corpus))
    assert res.evidence["passed"] and "NOT ACCEPTED" in model.seen[2][-1]["content"]


def test_unknown_tool_then_budget(corpus, tmp_path):
    model = Scripted([_act("browse", url="x")] * 5)
    res = Agent(model, default_registry(), Config(max_repairs=1), trace_dir=str(tmp_path)).run("Hallo Welt wie geht es?",
                                                                                            RunContext(corpus=corpus))
    assert res.status == "invalid_output"


def test_step_limit_forces_submit(corpus, tmp_path):
    model = Scripted([_act("search_docs", query="Basel")] * 3 + [_act("submit_answer", answer="Keine Angabe.",
                                                                       status="insufficient_evidence")])
    res = Agent(model, default_registry(), Config(max_steps=2), trace_dir=str(tmp_path)).run("Was ist Basel genau?",
                                                                                          RunContext(corpus=corpus))
    assert res.status == "insufficient_evidence" and res.steps == 2


# ---------------------------------------------------------------- scoring

def test_score_and_summary():
    case = {"id": "x", "expect": {"status": "answered", "any": ["180'097"]}}
    assert score(case, RunResult("answered", answer="Basel hat 180’097 Einwohner."))
    assert not score(case, RunResult("insufficient_evidence"))
    rows = [{"id": "x", "arm": a, "ok": ok, "unsupported": False, "status": "answered", "requests": 1, "secs": 1}
            for a, ok in (("A", False), ("C", True))]
    s = summarize(rows, "AC")
    assert s["paired"]["C_vs_A"]["wins"] == ["x"]


def test_guards_search_first_and_retry_before_abstaining(corpus, tmp_path):
    model = Scripted([
        _act("submit_answer", answer="1460.", citations=[{"source_id": "x#1", "quote": "1460"}]),  # no search yet
        _act("search_docs", query="Franchise"),
        _act("submit_answer", answer="Keine Angabe.", status="insufficient_evidence"),            # only 1 search
        _act("search_docs", query="franchise minimale"),
        _act("submit_answer", answer="Keine Angabe.", status="insufficient_evidence"),
    ])
    res = Agent(model, default_registry(), Config(presearch=False), trace_dir=str(tmp_path)).run("Wie hoch ist die Franchise?",
                                                                               RunContext(corpus=corpus))
    assert res.status == "insufficient_evidence" and res.steps == 2
    assert "not searched" in model.seen[1][-1]["content"] and "Before giving up" in model.seen[3][-1]["content"]


def test_excerpt_centres_on_query(corpus):
    long = "Filler sentence about bridges. " * 40 + "Die Universität Basel wurde 1460 gegründet. " + "More filler text here. " * 40
    ex = corpus.excerpt(long, "Universität gegründet", size=650)
    assert "1460" in ex and len(ex) <= 650


def test_native_skips_invalid_first_call(corpus, tmp_path):
    calls = [{"id": "a", "type": "function", "function": {"name": "unknown_tool", "arguments": "{}"}},
             {"id": "b", "type": "function", "function": {"name": "search_docs", "arguments": '{"query":"Franchise"}'}}]
    submit = [{"id": "c", "type": "function", "function": {"name": "submit_answer", "arguments": json.dumps(
        {"answer": "Keine Angabe.", "status": "insufficient_evidence"})}}]
    model = Scripted([calls, submit])
    res = Agent(model, default_registry(), Config(mode="native", search_guards=False), trace_dir=str(tmp_path)).run(
        "Franchise?", RunContext(corpus=corpus))
    assert res.steps == 1 and res.repairs == 0 and model.seen[1][-1]["tool_call_id"] == "b"


def test_failed_evidence_twice_is_unverified(corpus, tmp_path):
    bad = _act("submit_answer", answer="Es sind 999 Franken.", citations=[])
    model = Scripted([_act("search_docs", query="Franchise"), bad, bad])
    res = Agent(model, default_registry(), Config(), trace_dir=str(tmp_path)).run("Wie hoch ist die Franchise?",
                                                                               RunContext(corpus=corpus))
    assert res.status == "unverified" and res.answer.startswith("Es sind")


def test_evidence_case_exact_and_no_span_joining(corpus):
    ctx = RunContext(corpus=corpus)
    ctx.deliver("s#0", "premium is CHF 300")
    ctx.deliver("s#1", "Premium")
    ctx.deliver("s#1", "due annually")
    assert not evidence.check("CHF 300.", [{"source_id": "s#0", "quote": "Premium is CHF 300"}], "answered", ctx, None).passed
    assert not evidence.check("Yes.", [{"source_id": "s#1", "quote": "Premium due annually"}], "answered", ctx, None).passed


def test_evidence_numbers_sign_percent_grouping(corpus):
    ctx = RunContext(corpus=corpus)
    ctx.deliver("s#0", "Die Veränderung beträgt -12 % bei 180 097 Einwohnern und 7 Franken.")
    q = lambda ans, quote: evidence.check(ans, [{"source_id": "s#0", "quote": quote}], "answered", ctx, None)
    assert not q("Die Veränderung beträgt 12 %.", "beträgt -12 %").passed
    assert not q("Es kostet 9 Franken.", "7 Franken").passed
    assert q("Basel hat 180097 Einwohner.", "180 097 Einwohnern").passed


def test_search_registers_only_shown_text(corpus):
    from apertus_harness.tools import MAX_RESULT_CHARS, SEARCH, SearchArgs
    chunks = [Chunk(f"d{i}#0", f"T{i}", "", "de", ("Basel " + "x" * 600 + f" Hidden clause {i}07 CHF")) for i in range(8)]
    c = Corpus(chunks + [Chunk(f"n{i}#0", "N", "", "de", "nothing here") for i in range(10)])
    ctx = RunContext(corpus=c)
    out = SEARCH.fn(SearchArgs(query="Basel", k=8), ctx)
    assert len(out) <= MAX_RESULT_CHARS
    for d in ctx.delivered:
        assert d.text in out


def test_bm25_tiny_corpus_exact_match():
    c = Corpus([Chunk("a#0", "t", "", "en", "contract Basel contract")])
    assert [x.id for x in c.search("contract")] == ["a#0"]


def test_phrase_expansion_both_ways():
    c = Corpus([Chunk("a#0", "t", "", "de", "Krankenversicherung"), Chunk("b#0", "t", "", "fr", "x")])
    assert "krankenversicherung" in c.expand("assurance maladie")


def test_paired_interval_not_degenerate():
    from apertus_harness.evals import _newcombe_paired
    lo, hi = _newcombe_paired(30, 0, 0, 0)
    assert lo < 0 < hi


def test_calculator_result_supports_number(corpus):
    from apertus_harness.tools import CALC, CalcArgs
    ctx = RunContext(corpus=corpus)
    ctx.deliver("s#0", "Die Prämie beträgt 1200 Franken pro Monat.")
    CALC.fn(CalcArgs(expression="1200*12"), ctx)
    r = evidence.check("Pro Jahr sind es 14400 Franken.", [{"source_id": "s#0", "quote": "1200 Franken pro Monat"}],
                       "answered", ctx, None)
    assert r.passed, r.issues


def test_native_accepts_text_envelope_and_flattened_args():
    a = protocol.parse_native('{"tool": "search_docs", "args": {"query": "x"}}', [])[0]
    assert (a.tool, a.source) == ("search_docs", "prompted")
    b = protocol.parse_prompted('{"tool": "search_docs", "query": "Basel"}')[0]
    assert b.args == {"query": "Basel"}
    with pytest.raises(protocol.ParseError) as e:
        protocol.parse_prompted('{"tool": "search_docs", "args": "Basel"}')
    assert e.value.kind == "malformed"


def test_citation_markers_and_bracketed_ids(corpus):
    ctx = RunContext(corpus=corpus)
    ctx.deliver("q#0", "Basel hat 180'097 Einwohner.")
    r = evidence.check("Basel hat 180'097 Einwohner [q#0].", [{"source_id": "[q#0]", "quote": "180'097 Einwohner"}],
                       "answered", ctx, None)
    assert r.passed, r.issues


def test_forced_feedback_keeps_submitted_answer(corpus, tmp_path):
    bad = _act("submit_answer", answer="Es sind 999 Franken.", citations=[])
    model = Scripted([_act("search_docs", query="Franchise"), bad, _act("search_docs", query="Basel"),
                      _act("search_docs", query="Rhein")])
    res = Agent(model, default_registry(), Config(max_steps=1), trace_dir=str(tmp_path)).run(
        "Wie hoch ist die Franchise?", RunContext(corpus=corpus))
    assert res.status == "unverified" and res.answer.startswith("Es sind")


def test_lang_tie_is_indeterminate():
    from apertus_harness import lang
    assert lang.guess("der die le la xyz abc") is None


def test_lang_homographs_do_not_flip_language():
    from apertus_harness import lang
    assert lang.guess("Die Brücke in Basel wurde 1905 eröffnet und ist alt.") == "de"
    assert lang.guess("La città di Basilea è sul Reno e ha un ponte.") == "it"


def test_calculator_rejects_bad_values():
    from apertus_harness.tools import CALC, CalcArgs, ToolError
    for expr in ["True+1", "(-1)**0.5", "((10**12)**12)**12"]:
        with pytest.raises(ToolError):
            CALC.fn(CalcArgs(expression=expr), RunContext())


def test_config_rejects_unknown_mode():
    with pytest.raises(ValueError):
        Config(mode="")


def test_prompted_ignores_continuation_after_first_action():
    r = '{"tool": "search_docs", "args": {"query": "a"}}\n```json\n{"tool": "search_docs", "args": {"query": "a"}}\n```'
    a = protocol.parse_prompted(r)[0]
    assert a.args == {"query": "a"} and a.dropped == 1
    r2 = '{"tool": "search_docs", "args": {"query": "b"}}\n\n<tool_result>\n{"results": [{"id": "x#1"}]}'
    assert protocol.parse_prompted(r2)[0].args == {"query": "b"}


def test_quote_with_elision_marks(corpus):
    ctx = RunContext(corpus=corpus)
    ctx.deliver("s#0", "La LAMal est entrée en vigueur le 1er janvier 1996 après un vote.")
    r = evidence.check("Le 1er janvier 1996.", [{"source_id": "s#0", "quote": "entrée en vigueur le 1er janvier 1996..."}],
                       "answered", ctx, None)
    assert r.passed, r.issues


def test_quote_with_mid_elision_in_order_only(corpus):
    ctx = RunContext(corpus=corpus)
    ctx.deliver("s#0", "Apertus was trained on 1800 languages, and comes in 8 billion or 70 billion versions.")
    ok = lambda q: evidence.check("8 and 70 billion.", [{"source_id": "s#0", "quote": q}], "answered", ctx, None).passed
    assert ok("Apertus was trained ... and comes in 8 billion or 70 billion versions.")
    assert not ok("and comes in 8 billion ... Apertus was trained")


def test_presearch_puts_evidence_in_first_turn(corpus, tmp_path):
    model = Scripted([_act("submit_answer", answer="Die minimale Franchise beträgt 300 Franken.",
                           citations=[{"source_id": "kvg#0", "quote": "beträgt 300 Franken pro Jahr"}])])
    res = Agent(model, default_registry(), Config(), trace_dir=str(tmp_path)).run(
        "Wie hoch ist die minimale Franchise?", RunContext(corpus=corpus))
    assert res.status == "answered" and res.requests == 1
    first = model.seen[0]
    assert "kvg#0" in first[-1]["content"] and first[-2]["role"] == "assistant"


def test_hybrid_search_fuses_dense_ranking():
    import numpy as np

    class FakeEmb:
        def embed(self, texts):
            return np.stack([np.array([1.0, 0.0]) if "Selbstbehalt" in t else np.array([0.0, 1.0]) for t in texts])

        def embed_query(self, q):
            return np.array([1.0, 0.0])

    c = Corpus([Chunk("a#0", "t", "", "de", "Der Selbstbehalt beträgt 10 Prozent."),
                Chunk("b#0", "t", "", "de", "Basel liegt am Rhein.")], embedder=FakeEmb())
    assert c.search("deductible share", k=1)[0].id == "a#0"  # no lexical overlap: dense side finds it


def test_irrelevant_same_language_quote_fails(corpus):
    ctx = RunContext(corpus=corpus)
    ctx.deliver("s#0", "Basel liegt am Rhein und hat viele Brücken über den Fluss.")
    bad = evidence.check("Die Stadt wurde von den Römern als Hauptstadt gegründet und ist sehr alt.",
                         [{"source_id": "s#0", "quote": "Basel liegt am Rhein"}], "answered", ctx, "de")
    good = evidence.check("Basel liegt am Rhein, einem grossen Fluss in Europa.",
                          [{"source_id": "s#0", "quote": "Basel liegt am Rhein"}], "answered", ctx, "de")
    assert not bad.passed and good.passed, (bad.issues, good.issues)


def test_quote_trailing_punctuation_tolerated(corpus):
    ctx = RunContext(corpus=corpus)
    ctx.deliver("s#0", "Sie beginnt um 4 Uhr morgens mit dem Morgestraich, dauert exakt 72 Stunden.")
    r = evidence.check("Um 4 Uhr.", [{"source_id": "s#0", "quote": "Sie beginnt um 4 Uhr morgens mit dem Morgestraich."}],
                       "answered", ctx, None)
    assert r.passed, r.issues


def test_quote_may_not_cut_a_number(corpus):
    ctx = RunContext(corpus=corpus)
    ctx.deliver("s#0", "Deductible CHF 250.50 per year; total 1'250.50.")
    chk = lambda a, q: evidence.check(a, [{"source_id": "s#0", "quote": q}], "answered", ctx, None).passed
    assert not chk("Deductible CHF 250.", "Deductible CHF 250,")
    ctx.deliver("t#0", "Total 1'250.50 net.")
    assert not evidence.check("250.50.", [{"source_id": "t#0", "quote": "250.50 net"}], "answered", ctx, None).passed
    assert chk("Deductible CHF 250.50.", "Deductible CHF 250.50")


def test_presearch_skips_too_short_question(corpus, tmp_path):
    model = Scripted([_act("submit_answer", answer="?", status="insufficient_evidence")])
    res = Agent(model, default_registry(), Config(search_guards=False), trace_dir=str(tmp_path)).run(
        "?", RunContext(corpus=corpus))
    assert res.status == "insufficient_evidence"


def test_scoring_percent_and_exact_source():
    from apertus_harness.evals import _has_phrase, score
    from apertus_harness.loop import RunResult
    assert _has_phrase("Die Quote beträgt 10 %.", "10%") and not _has_phrase("Es kostet 10 Franken.", "10%")
    assert _has_phrase("CHF 46.00", "46")
    case = {"expect": {"status": "answered", "any": ["x"], "sources": ["s#0"]}}
    assert not score(case, RunResult("answered", "x", [{"source_id": "s#9", "quote": "q"}]))
    assert score(case, RunResult("answered", "x", [{"source_id": "s#0", "quote": "q"}]))


def test_hybrid_weak_signal_and_dead_embedder():
    import numpy as np

    class Emb:
        def __init__(self, q): self.q = q
        def embed(self, texts): return np.stack([np.array([1.0, 0.0]) for _ in texts])
        def embed_query(self, q): return self.q

    chunks = [Chunk("a#0", "t", "", "de", "Basel liegt am Rhein.")]
    weak = Corpus(chunks, embedder=Emb(np.array([0.1, 0.995])))
    hits, is_weak = weak.search_with_signal("Basel Hauptstadt")
    assert is_weak and [h.id for h in hits] == ["a#0"]

    class Dead(Emb):
        def embed_query(self, q): raise ConnectionError("down")

    dead = Corpus(chunks, embedder=Dead(None))
    assert [h.id for h in dead.search("Basel")] == ["a#0"] and dead._vecs is None and dead.dense_error


def test_short_yes_answer_passes_relevance(corpus):
    ctx = RunContext(corpus=corpus)
    ctx.deliver("s#0", "Die Lieferung ist im Preis inbegriffen.")
    assert evidence.check("Ja.", [{"source_id": "s#0", "quote": "Die Lieferung ist im Preis inbegriffen"}],
                          "answered", ctx, "de").passed


def test_numbers_dates_decimals_and_calc_zeros(corpus):
    ctx = RunContext(corpus=corpus)
    ctx.deliver("s#0", "Zahlbar bis 11.04.2026, Total CHF 1'250.00, MWST 8,1 %.")
    chk = lambda a, q: evidence.check(a, [{"source_id": "s#0", "quote": q}], "answered", ctx, None)
    assert chk("Zahlbar bis 11. April 2026.", "Zahlbar bis 11.04.2026").passed
    assert chk("Total 1'250 Franken, MWST 8,1 Prozent.", "Total CHF 1'250.00, MWST 8,1 %").passed
    ctx.extra["computed"] = ["3"]
    assert not chk("Es sind 3000 Franken.", "Total CHF 1'250.00").passed


def test_dot_leaders_and_closest_hint(corpus):
    ctx = RunContext(corpus=corpus)
    ctx.deliver("s#0", "Anzugsmomente: M5 ...... 4,2 Nm  M6 ........ 7,5 Nm  M8 ........ 18 Nm")
    ok = evidence.check("M6: 7,5 Nm.", [{"source_id": "s#0", "quote": "M6 ... 7,5 Nm"}], "answered", ctx, None)
    ok2 = evidence.check("M6: 7,5 Nm.", [{"source_id": "s#0", "quote": "M6 ........ 7,5 Nm"}], "answered", ctx, None)
    assert ok.passed and ok2.passed, (ok.issues, ok2.issues)
    ctx.deliver("t#0", "4.2 Le macaron habitant coûte CHF 35.– par mois. Il peut être obtenu pour 1 mois.")
    bad = evidence.check("CHF 35.", [{"source_id": "t#0", "quote": "Art. 4.2 Le macaron habitant coûte CHF 35.– par mois."}],
                         "answered", ctx, None)
    assert not bad.passed and "closest text shown" in bad.citations_bad[0] and "macaron" in bad.citations_bad[0]


def test_number_readings_tables_ids_titles(corpus):
    ctx = RunContext(corpus=corpus)
    ctx.deliver("p#0", "SJ-4017-0830     M8 × 30     200         CHF 64.00", title="Preisliste Normteile 2026")
    ctx.deliver("o#0", "Cambio olio ogni 4'000 ore", title="Manuale KS-75")
    chk = lambda a, sid, q: evidence.check(a, [{"source_id": sid, "quote": q}], "answered", ctx, None)
    assert chk("Eine VE enthält 200 Stück (Preisliste 2026).", "p#0", "M8 × 30     200").passed
    assert chk("Every 4,000 hours.", "o#0", "ogni 4'000 ore").passed
    assert [c for _, c in evidence.numbers("Direttiva RH-07")] == ["7"]
    assert not chk("Eine VE enthält 300 Stück.", "p#0", "M8 × 30     200").passed


def test_article_references_supported_by_shown_text(corpus):
    ctx = RunContext(corpus=corpus)
    ctx.deliver("s#0", "Art. 4 Spesen\\n4.3 Übernachtung: höchstens CHF 180.– pro Nacht.")
    r = evidence.check("Gemäss Art. 4.3 maximal CHF 180.– pro Nacht.", [{"source_id": "s#0", "quote": "höchstens CHF 180.– pro Nacht"}],
                       "answered", ctx, None)
    assert r.passed, r.issues
    r2 = evidence.check("Gemäss Art. 9 maximal CHF 180.–.", [{"source_id": "s#0", "quote": "höchstens CHF 180.– pro Nacht"}],
                        "answered", ctx, None)
    assert not r2.passed
