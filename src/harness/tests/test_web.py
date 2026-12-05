import json
import threading
import time
import urllib.error
import urllib.request

import pytest

from apertus_harness.client import Budget, ChatResult
from apertus_harness.corpus import Chunk, Corpus
from apertus_harness.loop import Agent, Config
from apertus_harness.tools import default_registry
from apertus_harness.web import PAGE, make_app


class Scripted:
    model = "scripted"

    def __init__(self, replies, gate: threading.Event | None = None):
        self.replies, self.gate = list(replies), gate

    def chat(self, messages, budget: Budget, *, tools=None, max_tokens=None, **kw):
        if self.gate is not None:
            self.gate.wait(5)
        budget.charge_request()
        return ChatResult(self.replies.pop(0), [], {}, 0.01, "stop")


def _act(tool, **args):
    return json.dumps({"tool": tool, "args": args}, ensure_ascii=False)


QUOTE = "Die minimale Franchise für Erwachsene beträgt 300 Franken"


@pytest.fixture
def corpus():
    return Corpus([
        Chunk("kvg#0", "KVG Franchise", "https://example.ch/kvg", "de",
              f"Krankenversicherung. {QUOTE}. Kinder haben keine Franchise."),
        Chunk("lex#0", "Loi sur le bail", "", "fr", "Le délai de résiliation est de trois mois."),
    ])


def _app(corpus, tmp_path, replies, gate=None):
    def factory():
        return Agent(Scripted(replies, gate), default_registry(), cfg=Config(mode="prompted"), trace_dir=None)
    return make_app(factory, corpus, runs_dir=tmp_path, profile_name="test").start()


def _req(app, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(app.url + path, data=data, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=5) as r:
            raw = r.read()
            return r.status, (json.loads(raw) if "json" in r.headers["Content-Type"] else raw.decode())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


def _wait(app, rid):
    for _ in range(100):
        code, body = _req(app, f"/api/run/{rid}")
        assert code == 200
        if body["state"] != "running":
            return body
        time.sleep(0.05)
    raise AssertionError("run did not finish")


def test_answered_run_end_to_end(corpus, tmp_path):
    app = _app(corpus, tmp_path, [
        _act("search_docs", query="Franchise Erwachsene"),
        _act("submit_answer", answer="Die minimale Franchise für Erwachsene beträgt 300 Franken.",
             citations=[{"source_id": "kvg#0", "quote": QUOTE}]),
    ])
    try:
        code, page = _req(app, "/")
        assert code == 200 and "<title>Apertus Harness</title>" in page

        code, c = _req(app, "/api/corpus")
        assert code == 200 and c["chunks"] == 2
        assert {d["id"]: d["lang"] for d in c["docs"]} == {"kvg": "de", "lex": "fr"}
        assert all({"id", "title", "lang"} <= d.keys() for d in c["docs"])

        code, b = _req(app, "/api/ask", {"question": "Wie hoch ist die minimale Franchise?"})
        assert code == 202
        run = _wait(app, b["id"])
        assert run["state"] == "done" and run["error"] is None
        kinds = [e["kind"] for e in run["events"]]
        assert kinds[0] == "start" and kinds[-1] == "final" and "observation" in kinds
        r = run["result"]
        assert r["status"] == "answered" and r["evidence"]["passed"]
        assert r["citation_checks"] == [{"source_id": "kvg#0", "quote": QUOTE, "ok": True, "reason": ""}]
        assert r["steps"] == 1 and r["requests"] == 2
        assert {"tokens_in", "tokens_out", "repairs", "answer", "citations"} <= r.keys()

        # incremental polling returns only new events
        code, again = _req(app, f"/api/run/{b['id']}?since={run['total_events']}")
        assert again["events"] == [] and again["total_events"] == run["total_events"]

        code, s = _req(app, "/api/source/kvg%230")
        assert code == 200 and s["id"] == "kvg#0" and QUOTE in s["text"] and s["title"] == "KVG Franchise"
        assert _req(app, "/api/source/nope%230")[0] == 404

        code, html = _req(app, f"/api/run/{b['id']}/trace.html")
        assert code == 200 and "Franchise" in html
    finally:
        app.shutdown()


def test_unverified_citation_gets_a_cross(corpus, tmp_path):
    bad = _act("submit_answer", answer="Die Franchise beträgt 500 Franken.",
               citations=[{"source_id": "kvg#0", "quote": "Die Franchise beträgt 500 Franken"}])
    app = _app(corpus, tmp_path, [_act("search_docs", query="Franchise"), bad, bad])
    try:
        rid = _req(app, "/api/ask", {"question": "Wie hoch ist die Franchise?"})[1]["id"]
        run = _wait(app, rid)
        r = run["result"]
        assert r["status"] == "unverified" and not r["evidence"]["passed"]
        assert r["evidence"]["citations_bad"]
        assert r["citation_checks"][0]["ok"] is False and "verbatim" in r["citation_checks"][0]["reason"]
        assert "evidence_feedback" in [e["kind"] for e in run["events"]]
    finally:
        app.shutdown()


def test_second_concurrent_run_rejected_and_bad_input(corpus, tmp_path):
    gate = threading.Event()
    app = _app(corpus, tmp_path, [
        _act("search_docs", query="Franchise"),
        _act("submit_answer", answer="Die Dokumente enthalten keine Angabe dazu.", citations=[],
             status="insufficient_evidence"),
        _act("search_docs", query="Selbstbehalt Kinder"),
        _act("submit_answer", answer="Die Dokumente enthalten keine Angabe dazu.", citations=[],
             status="insufficient_evidence"),
    ], gate)
    try:
        assert _req(app, "/api/ask", {"question": ""})[0] == 400
        rid = _req(app, "/api/ask", {"question": "Wie hoch ist die Prämie?"})[1]["id"]
        code, body = _req(app, "/api/ask", {"question": "Noch eine Frage?"})
        assert code == 409 and body["active"] == rid
        gate.set()
        run = _wait(app, rid)
        assert run["result"]["status"] == "insufficient_evidence"
        assert _req(app, "/api/ask", {"question": "Jetzt wieder frei?"})[0] == 202  # slot released
    finally:
        gate.set()
        app.shutdown()


def test_agent_crash_reported_not_fatal(corpus, tmp_path):
    def factory():
        raise RuntimeError("boom")
    app = make_app(factory, corpus, runs_dir=tmp_path).start()
    try:
        rid = _req(app, "/api/ask", {"question": "Hallo?"})[1]["id"]
        run = _wait(app, rid)
        assert run["state"] == "error" and "boom" in run["error"] and run["result"] is None
        assert _req(app, "/api/run/unknown")[0] == 404
    finally:
        app.shutdown()


def test_page_never_uses_innerhtml():
    import re
    assert not re.search(r"\.(inner|outer)HTML\s*=|insertAdjacentHTML|document\.write", PAGE)
