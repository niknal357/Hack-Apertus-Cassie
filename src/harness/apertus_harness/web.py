"""Local web demo: ask a question, watch the agent work live, inspect every citation against its source.

Stdlib only (http.server + threading). One run at a time; a second concurrent POST gets 409.

    serve("127.0.0.1", 8765, "corpus/dev", "infomaniak", "fast", None, None, None)

For tests, `make_app(agent_factory, corpus)` builds the server without any network client.
"""

from __future__ import annotations

import json
import tempfile
import threading
import time
import traceback
import uuid
from collections import Counter, OrderedDict
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Callable
from urllib.parse import parse_qs, unquote, urlparse

from . import evidence, trace
from .loop import LANG_NAMES, RunResult
from .tools import RunContext

MAX_BODY = 16_000
MAX_QUESTION = 2_000
KEEP_RUNS = 20


# ------------------------------------------------------------------ state

class _Run:
    def __init__(self, run_id: str, question: str, user_lang: str | None, trace_dir: Path):
        self.id, self.question, self.user_lang, self.trace_dir = run_id, question, user_lang, trace_dir
        self.state = "running"  # running | done | error
        self.result: dict[str, Any] | None = None
        self.error: str | None = None
        self.started = time.time()
        self.elapsed_s: float | None = None

    def events(self) -> list[dict[str, Any]]:
        """Events written so far: the agent appends one JSON line per event to its trace file."""
        files = sorted(self.trace_dir.glob("*.jsonl"))
        if not files:
            return []
        out = []
        for line in files[0].read_text(encoding="utf-8").split("\n"):
            if not line.strip():
                continue
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:  # a line still being written
                break
        return out


def _doc_index(corpus: Any) -> list[dict[str, Any]]:
    docs: "OrderedDict[str, dict[str, Any]]" = OrderedDict()
    for c in corpus.chunks:
        stem = c.id.rsplit("#", 1)[0]
        d = docs.setdefault(stem, {"id": stem, "title": c.title, "url": c.url, "langs": Counter(),
                                   "chunks": 0, "first_chunk": c.id})
        d["chunks"] += 1
        d["langs"][c.lang] += 1
    out = []
    for d in docs.values():
        langs = d.pop("langs")
        known = [l for l, _ in langs.most_common() if l != "?"]
        d["lang"] = known[0] if known else "?"
        out.append(d)
    return out


def _citation_verdicts(citations: list[dict], ctx: RunContext) -> list[dict[str, Any]]:
    """Check each citation on its own against the spans the model was shown (same rule as evidence.check)."""
    out = []
    for c in citations:
        rep = evidence.check("", [c], "insufficient_evidence", ctx, None, "")
        out.append({"source_id": str(c.get("source_id", "")), "quote": str(c.get("quote", "")),
                    "ok": rep.citations_ok == 1,
                    "reason": rep.citations_bad[0].split(": ", 1)[-1] if rep.citations_bad else ""})
    return out


class WebApp:
    def __init__(self, agent_factory: Callable[[], Any], corpus: Any, *, host: str = "127.0.0.1", port: int = 0,
                 runs_dir: str | Path | None = None, profile_name: str = "", info: dict[str, Any] | None = None,
                 examples: list[str] | None = None):
        self.agent_factory, self.corpus, self.profile_name = agent_factory, corpus, profile_name
        self.runs_dir = Path(runs_dir) if runs_dir else Path(tempfile.mkdtemp(prefix="apertus-web-"))
        self.info = {"profile": profile_name, **(info or {})}
        self.examples = examples or []
        self.docs = _doc_index(corpus)
        self.runs: "OrderedDict[str, _Run]" = OrderedDict()
        self.lock = threading.Lock()
        self.active: str | None = None
        self.server = ThreadingHTTPServer((host, port), _make_handler(self))
        self.server.daemon_threads = True
        self._thread: threading.Thread | None = None

    @property
    def url(self) -> str:
        host, port = self.server.server_address[:2]
        return f"http://{host}:{port}"

    def start(self) -> "WebApp":
        self._thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self._thread.start()
        return self

    def serve_forever(self) -> None:
        self.server.serve_forever()

    def shutdown(self) -> None:
        self.server.shutdown()
        self.server.server_close()

    # ---------------------------------------------------------------- runs
    def submit(self, question: str, user_lang: str | None) -> _Run | None:
        with self.lock:
            if self.active is not None:
                return None
            run_id = time.strftime("%H%M%S-") + uuid.uuid4().hex[:6]
            run = _Run(run_id, question, user_lang, self.runs_dir / f"web-{run_id}")
            run.trace_dir.mkdir(parents=True, exist_ok=True)
            self.runs[run_id] = run
            while len(self.runs) > KEEP_RUNS:
                self.runs.popitem(last=False)
            self.active = run_id
        threading.Thread(target=self._work, args=(run,), daemon=True).start()
        return run

    def _work(self, run: _Run) -> None:
        try:
            agent = self.agent_factory()
            agent.trace_dir = str(run.trace_dir)  # one trace file per web run, read live by the poller
            ctx = RunContext(corpus=self.corpus)
            res: RunResult = agent.run(run.question, ctx, profile_name=self.profile_name, user_lang=run.user_lang)
            run.result = {
                "status": res.status, "answer": res.answer, "citations": res.citations,
                "citation_checks": _citation_verdicts(res.citations, ctx), "evidence": res.evidence,
                "steps": res.steps, "repairs": res.repairs, "requests": res.requests,
                "tokens_in": res.tokens_in, "tokens_out": res.tokens_out, "trace_path": res.trace_path,
            }
            run.state = "done"
        except Exception as e:  # never kill the server; show the error in the UI
            run.error = f"{type(e).__name__}: {e}"
            run.state = "error"
            traceback.print_exc()
        finally:
            run.elapsed_s = round(time.time() - run.started, 2)
            with self.lock:
                self.active = None

    def run_json(self, run: _Run, since: int = 0) -> dict[str, Any]:
        state = run.state  # read state before events so a "done" response always has the final event
        evs = run.events()
        return {"id": run.id, "state": state, "question": run.question, "user_lang": run.user_lang,
                "total_events": len(evs), "events": evs[since:], "result": run.result if state == "done" else None,
                "error": run.error, "elapsed_s": run.elapsed_s if state != "running" else round(time.time() - run.started, 2)}


# ------------------------------------------------------------------ HTTP

def _make_handler(app: WebApp) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        server_version = "apertus-harness"
        protocol_version = "HTTP/1.1"

        def log_message(self, fmt: str, *args: Any) -> None:  # quiet: polling every 500 ms
            pass

        def _send(self, code: int, body: bytes, ctype: str) -> None:
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy",
                             "default-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; "
                             "img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'")
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)

        def _json(self, code: int, obj: Any) -> None:
            if code >= 400:
                self.close_connection = True  # an unread request body must not be parsed as the next request
            self._send(code, json.dumps(obj, ensure_ascii=False, default=str).encode(), "application/json; charset=utf-8")

        def do_GET(self) -> None:  # noqa: N802
            u = urlparse(self.path)
            p = u.path
            if p in ("/", "/index.html"):
                return self._send(200, PAGE.encode(), "text/html; charset=utf-8")
            if p == "/api/corpus":
                return self._json(200, {"docs": app.docs, "chunks": len(app.corpus.chunks), "info": app.info,
                                        "examples": app.examples, "active": app.active})
            if p.startswith("/api/source/"):
                c = app.corpus.get(unquote(p[len("/api/source/"):]))
                if c is None:
                    return self._json(404, {"error": "unknown source id"})
                return self._json(200, {"id": c.id, "title": c.title, "url": c.url, "lang": c.lang, "text": c.text})
            if p.startswith("/api/run/"):
                rest = p[len("/api/run/"):]
                rid, _, sub = rest.partition("/")
                run = app.runs.get(rid)
                if run is None:
                    return self._json(404, {"error": "unknown run"})
                if sub == "trace.html":
                    return self._send(200, trace.to_html(run.events()).encode(), "text/html; charset=utf-8")
                try:
                    since = max(0, int(parse_qs(u.query).get("since", ["0"])[0]))
                except ValueError:
                    since = 0
                return self._json(200, app.run_json(run, since))
            return self._json(404, {"error": "not found"})

        do_HEAD = do_GET

        def do_POST(self) -> None:  # noqa: N802
            if urlparse(self.path).path != "/api/ask":
                return self._json(404, {"error": "not found"})
            try:
                n = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                n = -1
            if n <= 0 or n > MAX_BODY:
                return self._json(400, {"error": "body missing or too large"})
            try:
                body = json.loads(self.rfile.read(n))
                if not isinstance(body, dict) or not isinstance(body.get("question"), str):
                    raise ValueError
                question = body["question"].strip()
                user_lang = body.get("lang") if isinstance(body.get("lang"), str) else None
            except (ValueError, UnicodeDecodeError):  # JSONDecodeError is a ValueError
                return self._json(400, {"error": 'invalid JSON: expected {"question": "...", "lang"?: "de|fr|it|en"}'})
            if len(question) < 2 or len(question) > MAX_QUESTION:
                return self._json(400, {"error": f"question must be 1–{MAX_QUESTION} characters"})
            if user_lang not in LANG_NAMES:
                user_lang = None  # auto: the agent guesses from the question
            run = app.submit(question, user_lang)
            if run is None:
                return self._json(409, {"error": "a run is already in progress", "active": app.active})
            return self._json(202, {"id": run.id})

    return Handler


# ------------------------------------------------------------------ entry points

def make_app(agent_factory: Callable[[], Any], corpus: Any, *, host: str = "127.0.0.1", port: int = 0,
             runs_dir: str | Path | None = None, profile_name: str = "", info: dict[str, Any] | None = None,
             examples: list[str] | None = None) -> WebApp:
    """Build (not start) the app. agent_factory() must return a fresh loop.Agent; its trace_dir is overridden."""
    return WebApp(agent_factory, corpus, host=host, port=port, runs_dir=runs_dir, profile_name=profile_name,
                  info=info, examples=examples)


def serve(host: str = "127.0.0.1", port: int = 8765, corpus_path: str = "corpus/dev", profile_name: str = "infomaniak",
          model_role: str = "fast", mode: str | None = None, terms: str | None = None, task: str | None = None, *,
          max_steps: int = 5, embed_model: str | None = None, calc: bool = False, runs_dir: str = "runs", examples: list[str] | None = None) -> None:
    from .client import Client, load_env, profiles
    from .corpus import Corpus
    from .loop import Agent, Config
    from .tools import default_registry

    load_env()
    prof = profiles()[profile_name]
    if model_role.startswith("think"):
        raise SystemExit("thinking models cannot call tools on Apertus 1.5 routes; use fast or strong")
    client = Client(prof, model_role)
    from .embed import from_profile

    corpus = Corpus.from_path(corpus_path, terms_file=terms,
                              embedder=None if embed_model == "none" else from_profile(prof, embed_model))
    cfg_mode = mode or prof.default_mode
    task_prompt = Path(task).read_text() if task else ""

    def factory() -> Agent:
        cfg = Config(mode=cfg_mode, max_steps=max_steps, task_prompt=task_prompt)
        return Agent(client, default_registry(calc), cfg=cfg, trace_dir=runs_dir)

    app = make_app(factory, corpus, host=host, port=port, runs_dir=runs_dir, profile_name=prof.name,
                   info={"model": client.model, "mode": cfg_mode, "corpus": str(corpus_path)}, examples=examples)
    print(f"Apertus demo on {app.url}  (corpus {corpus_path}: {len(corpus.chunks)} chunks, "
          f"{prof.name}/{client.model}, {cfg_mode})  Ctrl-C to stop")
    try:
        app.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        app.server.server_close()


# ------------------------------------------------------------------ page

PAGE = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Apertus Harness</title>
<style>
:root{--bg:#f6f5f1;--fg:#1b1b19;--muted:#5f5e58;--card:#fff;--line:#dcd9cf;--soft:#efede6;
--ok:#17663f;--okbg:#e2f3e9;--bad:#a8201a;--badbg:#fbe6e4;--warn:#8a5a00;--warnbg:#fdf0d5;
--grey:#4d4d4a;--greybg:#e9e8e3;--acc:#c8102e;--mark:#ffe58a}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
header{display:flex;align-items:center;gap:14px;padding:12px 20px;border-bottom:1px solid var(--line);background:var(--card)}
header h1{font-size:19px;margin:0;font-weight:700}
header h1 span{color:var(--acc)}
.chips{display:flex;gap:6px;flex-wrap:wrap;margin-left:auto}
.chip{font-size:13px;padding:2px 9px;border-radius:999px;background:var(--soft);color:var(--muted);border:1px solid var(--line)}
.wrap{display:grid;grid-template-columns:minmax(0,1fr) 270px;gap:18px;padding:16px 20px;max-width:1400px;margin:auto}
@media (max-width:900px){.wrap{grid-template-columns:1fr}}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px 16px;margin-bottom:14px}
form{display:flex;gap:8px;flex-wrap:wrap}
#q{flex:1 1 420px;font:inherit;font-size:17px;padding:10px 12px;border:1px solid var(--line);border-radius:8px;min-width:0}
#q:focus,select:focus,button:focus-visible{outline:3px solid #9cc3ff;outline-offset:1px}
select,button{font:inherit;padding:9px 12px;border-radius:8px;border:1px solid var(--line);background:var(--card)}
button.primary{background:var(--fg);color:#fff;border-color:var(--fg);font-weight:600;padding:9px 20px;cursor:pointer}
button.primary:disabled{opacity:.5;cursor:default}
.examples{margin-top:8px;display:flex;gap:6px;flex-wrap:wrap}
.examples button{font-size:13px;padding:3px 10px;cursor:pointer;color:var(--muted)}
.status{display:inline-flex;align-items:center;gap:6px;font-weight:700;font-size:14px;padding:4px 12px;border-radius:999px;letter-spacing:.02em}
.s-answered{background:var(--okbg);color:var(--ok)}.s-insufficient{background:var(--greybg);color:var(--grey)}
.s-unverified{background:var(--warnbg);color:var(--warn)}.s-error{background:var(--badbg);color:var(--bad)}
.s-running{background:#e5eefc;color:#1f4f99}
.answer{font-size:20px;line-height:1.5;margin:12px 0 4px;white-space:pre-wrap}
.answer.withheld{color:var(--muted)}
.stats{display:flex;gap:18px;flex-wrap:wrap;color:var(--muted);font-size:14px;margin-top:10px}
.stats b{color:var(--fg);font-variant-numeric:tabular-nums}
h2{font-size:15px;text-transform:uppercase;letter-spacing:.06em;color:var(--muted);margin:0 0 10px}
.cite{border:1px solid var(--line);border-left:5px solid var(--line);border-radius:8px;padding:10px 12px;margin:10px 0;background:var(--card)}
.cite.ok{border-left-color:var(--ok)}.cite.bad{border-left-color:var(--bad)}
.cite .top{display:flex;gap:8px;align-items:baseline;flex-wrap:wrap}
.tick{font-weight:800;font-size:18px}.ok .tick{color:var(--ok)}.bad .tick{color:var(--bad)}
.cite .title{font-weight:650}.cite .sid{font:13px ui-monospace,Menlo,monospace;color:var(--muted)}
.cite .why{color:var(--bad);font-size:14px}
.quote{font-style:italic;margin:6px 0;color:var(--fg)}
.src{font-size:14.5px;line-height:1.55;background:var(--soft);border-radius:6px;padding:8px 10px;max-height:190px;overflow:auto;white-space:pre-wrap;color:#33332f}
mark{background:var(--mark);color:var(--fg);padding:0 1px;border-radius:2px;font-weight:600}
.issues{margin:8px 0 0;padding-left:20px;color:var(--bad)}
.issues.okmsg{list-style:none;padding:0;color:var(--ok)}
details.timeline>summary{cursor:pointer;font-weight:650;font-size:15px}
.ev{display:grid;grid-template-columns:62px 150px minmax(0,1fr);gap:10px;padding:7px 0;border-top:1px solid var(--soft);font-size:14.5px}
.ev .t{color:var(--muted);font-variant-numeric:tabular-nums;font-size:13px;padding-top:2px}
.kind{font-weight:700;font-size:12.5px;text-transform:uppercase;letter-spacing:.04em;padding:2px 8px;border-radius:5px;align-self:start;text-align:center;background:var(--soft);color:var(--muted)}
.k-action{background:#e5eefc;color:#1f4f99}.k-observation{background:var(--soft);color:var(--grey)}
.k-guard{background:var(--warnbg);color:var(--warn)}.k-evidence_feedback{background:var(--warnbg);color:var(--warn)}
.k-parse_error,.k-tool_error,.k-provider_error,.k-budget{background:var(--badbg);color:var(--bad)}
.k-final{background:var(--okbg);color:var(--ok)}
code,pre{font:13px/1.45 ui-monospace,Menlo,Consolas,monospace}
pre{white-space:pre-wrap;word-break:break-word;margin:4px 0 0;background:var(--soft);padding:6px 8px;border-radius:6px;max-height:260px;overflow:auto}
.ev details summary{cursor:pointer;color:var(--muted);font-size:13px}
.muted{color:var(--muted)}
aside .doc{padding:7px 0;border-top:1px solid var(--soft);font-size:14px}
aside .doc .dt{font-weight:600}
aside .doc .dm{color:var(--muted);font-size:12.5px;font-family:ui-monospace,Menlo,monospace}
.lang{display:inline-block;font-size:11.5px;font-weight:700;text-transform:uppercase;padding:0 6px;border-radius:4px;background:var(--soft);color:var(--muted);margin-left:4px}
.hidden{display:none}
.spinner{width:12px;height:12px;border:2px solid currentColor;border-right-color:transparent;border-radius:50%;animation:spin .8s linear infinite}
@keyframes spin{to{transform:rotate(360deg)}}
.err{color:var(--bad);font-weight:600}
</style></head>
<body>
<header><h1>Apertus <span>Harness</span></h1><div class="muted" style="font-size:14px">answers you can check</div><div class="chips" id="chips"></div></header>
<div class="wrap">
<main>
  <div class="card">
    <form id="f">
      <input id="q" autocomplete="off" placeholder="Ask a question about the documents (DE / FR / IT / EN)…" maxlength="2000" aria-label="Question">
      <select id="lang" aria-label="Answer language"><option value="">Language: auto</option><option value="de">Deutsch</option><option value="fr">Français</option><option value="it">Italiano</option><option value="en">English</option></select>
      <button class="primary" id="go" type="submit">Ask</button>
    </form>
    <div class="examples" id="examples"></div>
    <div id="formerr" class="err hidden" style="margin-top:8px"></div>
  </div>

  <div class="card hidden" id="resultCard">
    <div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap">
      <span id="badge" class="status"></span><span id="qecho" class="muted"></span>
    </div>
    <div id="answer" class="answer"></div>
    <ul id="issues" class="issues"></ul>
    <div class="stats" id="stats"></div>
  </div>

  <div class="card hidden" id="citeCard"><h2>Citations, checked against the source</h2><div id="cites"></div></div>

  <div class="card hidden" id="tlCard">
    <details class="timeline" id="tl" open><summary>Step timeline <span id="tlcount" class="muted"></span>
      <a id="tracelink" class="hidden" target="_blank" style="font-weight:400;font-size:13px;margin-left:10px">full trace ↗</a></summary>
      <div id="events" style="margin-top:8px"></div></details>
  </div>
</main>
<aside><div class="card"><h2>Loaded documents</h2><div id="docsum" class="muted" style="font-size:13px"></div><div id="docs"></div></div></aside>
</div>
<script>
"use strict";
const $ = id => document.getElementById(id);
function el(tag, cls, text){ const e=document.createElement(tag); if(cls) e.className=cls; if(text!==undefined&&text!==null) e.textContent=String(text); return e; }
function clear(n){ while(n.firstChild) n.removeChild(n.firstChild); }
function trunc(s,n){ s=String(s==null?"":s); return s.length>n? s.slice(0,n)+"…" : s; }

const STATUS = {
  answered:["s-answered","✓ Answered — evidence verified"],
  insufficient_evidence:["s-insufficient","Not in the documents"],
  unverified:["s-unverified","⚠ Withheld: could not verify"],
  budget_exhausted:["s-error","Budget exhausted"], provider_error:["s-error","Provider error"],
  invalid_output:["s-error","Invalid model output"], error:["s-error","Server error"],
  running:["s-running","Working…"]
};
function setBadge(status){
  const [cls,label] = STATUS[status] || ["s-error", status];
  const b=$("badge"); b.className="status "+cls; clear(b);
  if(status==="running") b.appendChild(el("span","spinner"));
  b.appendChild(document.createTextNode(label));
}

async function api(path, opts){ let r; try{ r = await fetch(path, opts); }catch(e){ return {status:0, body:null}; } let j=null; try{ j=await r.json(); }catch(e){} return {status:r.status, body:j}; }
let pollFailures=0;

async function loadCorpus(){
  const {body} = await api("/api/corpus"); if(!body) return;
  const chips=$("chips"); clear(chips);
  for(const k of ["profile","model","mode"]) if(body.info && body.info[k]) chips.appendChild(el("span","chip",k+": "+body.info[k]));
  $("docsum").textContent = body.docs.length+" documents · "+body.chunks+" chunks";
  const box=$("docs"); clear(box);
  for(const d of body.docs){
    const row=el("div","doc"); const t=el("div","dt",d.title||d.id); t.appendChild(el("span","lang",d.lang)); row.appendChild(t);
    row.appendChild(el("div","dm",d.id+" · "+d.chunks+" chunk"+(d.chunks===1?"":"s"))); box.appendChild(row);
  }
  const ex=$("examples"); clear(ex);
  for(const q of (body.examples||[])){ const b=el("button","",q); b.type="button"; b.onclick=()=>{ $("q").value=q; $("q").focus(); }; ex.appendChild(b); }
}

let runId=null, events=[], polling=null;
const sourceCache = new Map();

$("f").addEventListener("submit", async ev => {
  ev.preventDefault();
  const q=$("q").value.trim(); if(!q) return;
  $("formerr").classList.add("hidden");
  $("go").disabled=true;
  const {status, body} = await api("/api/ask",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({question:q, lang:$("lang").value})});
  if(status!==202){ $("go").disabled=false; $("formerr").textContent = status===409? "Another question is still running — wait for it to finish." : ((body&&body.error)||("HTTP "+status)); $("formerr").classList.remove("hidden"); return; }
  runId=body.id; events=[];
  clear($("events")); clear($("cites")); clear($("issues")); clear($("stats"));
  $("answer").textContent=""; $("answer").className="answer"; $("qecho").textContent="“"+trunc(q,160)+"”";
  setBadge("running");
  for(const c of ["resultCard","tlCard"]) $(c).classList.remove("hidden");
  $("citeCard").classList.add("hidden"); $("tracelink").classList.add("hidden");
  $("tl").open=true; poll();
});

async function poll(){
  const id=runId;
  const {status, body} = await api("/api/run/"+encodeURIComponent(id)+"?since="+events.length);
  if(id!==runId) return;
  if(status===0 && pollFailures<10){ pollFailures++; polling=setTimeout(poll,1000); return; }  // flaky network: retry
  pollFailures=0;
  if(status!==200 || !body){ setBadge("error"); $("answer").textContent="Lost contact with the server."; $("go").disabled=false; return; }
  for(const e of body.events){ events.push(e); renderEvent(e); }
  $("tlcount").textContent="("+events.filter(e=>e.kind==="action").length+" actions)";
  if(body.state==="running"){ $("stats").textContent = body.elapsed_s+" s elapsed"; polling=setTimeout(poll,500); return; }
  $("go").disabled=false;
  $("tracelink").href="/api/run/"+encodeURIComponent(id)+"/trace.html"; $("tracelink").classList.remove("hidden");
  if(body.state==="error"){ setBadge("error"); $("answer").textContent=body.error||"error"; return; }
  renderFinal(body.result, body.elapsed_s);
}

function stat(label, value){ const s=el("span"); s.appendChild(document.createTextNode(label+" ")); s.appendChild(el("b","",value)); return s; }

function renderFinal(r, elapsed){
  setBadge(r.status);
  const a=$("answer");
  if(r.status==="unverified"){
    a.className="answer withheld";
    a.textContent="The model proposed an answer, but its citations or numbers could not be verified against the documents, so it is withheld.";
    const d=el("details"); d.appendChild(el("summary","muted","show the unverified proposal")); d.appendChild(el("div","",r.answer)); d.style.fontSize="15px"; a.appendChild(d);
  } else a.textContent = r.answer || (r.status==="answered"?"":"(no answer)");
  const iss=$("issues"); clear(iss); const ev=r.evidence||{};
  if(ev.issues && ev.issues.length){ iss.className="issues"; for(const i of ev.issues) iss.appendChild(el("li","",i)); }
  else if(ev.passed){ iss.className="issues okmsg"; iss.appendChild(el("li","","✓ All evidence checks passed (verbatim quotes, numbers, language)")); }
  const st=$("stats"); clear(st);
  const lat = events.filter(e=>e.kind==="model").reduce((s,e)=>s+(+e.latency_s||0),0);
  st.append(stat("steps",r.steps), stat("repairs",r.repairs), stat("requests",r.requests),
            stat("model time",lat.toFixed(1)+" s"), stat("total",(elapsed||0)+" s"), stat("tokens",r.tokens_in+" in / "+r.tokens_out+" out"));
  const checks=r.citation_checks||[];
  if(checks.length){ $("citeCard").classList.remove("hidden"); const box=$("cites"); clear(box); checks.forEach(c=>box.appendChild(citeCard(c))); }
  $("tl").open = false;
}

function citeCard(c){
  const card=el("div","cite "+(c.ok?"ok":"bad"));
  const top=el("div","top"); top.appendChild(el("span","tick",c.ok?"✓":"✗"));
  const title=el("span","title","…"); top.appendChild(title); top.appendChild(el("span","sid",c.source_id));
  if(!c.ok) top.appendChild(el("span","why","— "+(c.reason||"not verifiable")));
  card.appendChild(top);
  card.appendChild(el("div","quote","“"+c.quote+"”"));
  const src=el("div","src","loading source…"); card.appendChild(src);
  getSource(c.source_id).then(s=>{
    if(!s){ title.textContent="(unknown source)"; src.textContent="Source id not in the corpus."; return; }
    title.textContent=s.title||s.id; clear(src);
    const found = highlight(src, s.text, c.quote);
    if(!found){ const n=el("div","why",c.ok?"(quote matched a shown passage after whitespace normalisation)":"Quote not found in this source."); src.prepend(n); }
    const m=src.querySelector("mark"); if(m) src.scrollTop = Math.max(0, m.offsetTop - src.offsetTop - 30);
  });
  return card;
}

async function getSource(id){
  if(!sourceCache.has(id)) sourceCache.set(id, api("/api/source/"+encodeURIComponent(id)).then(r=>r.status===200?r.body:null));
  return sourceCache.get(id);
}

function reEsc(s){ return s.replace(/[.*+?^${}()|[\]\\]/g,"\\$&"); }
// Highlight each part of the quote (split on ellipses) inside text, whitespace-tolerant. DOM-only, no innerHTML.
function highlight(node, text, quote){
  const parts = String(quote).split(/\s*(?:\.\.\.|…|\[\.\.\.\]|\[…\])\s*/).map(p=>p.trim()).filter(p=>p.length>=3);
  const ranges=[]; let from=0;
  for(const p of parts){
    const words=p.split(/\s+/).map(reEsc); const re=new RegExp(words.join("\\s+"),"g");
    re.lastIndex=from; let m=re.exec(text);
    if(!m){ const ri=new RegExp(words.join("\\s+"),"gi"); ri.lastIndex=from; m=ri.exec(text); }
    if(m){ ranges.push([m.index, m.index+m[0].length]); from=m.index+m[0].length; }
  }
  let pos=0;
  for(const [s,e] of ranges){ node.appendChild(document.createTextNode(text.slice(pos,s))); node.appendChild(el("mark","",text.slice(s,e))); pos=e; }
  node.appendChild(document.createTextNode(text.slice(pos)));
  return ranges.length>0;
}

function pre(text){ return el("pre","",text); }
function renderEvent(e){
  const k=e.kind; if(k==="start") return;
  const row=el("div","ev"); row.appendChild(el("span","t",(+e.t).toFixed(1)+" s"));
  const LABEL={model:"model reply",action:"action",observation:"observation",guard:"guard",parse_error:"format repair",
               tool_error:"tool error",evidence_feedback:"evidence check",budget:"budget",provider_error:"provider",final:"final"};
  row.appendChild(el("span","kind k-"+k, LABEL[k]||k));
  const body=el("div");
  if(k==="model"){
    body.appendChild(el("span","muted",(e.latency_s!=null?e.latency_s+" s":"")+(e.finish?" · finish "+e.finish:"")));
    const d=el("details"); d.appendChild(el("summary","","raw reply"));
    d.appendChild(pre((e.content||"")+(e.tool_calls&&e.tool_calls.length? "\n"+JSON.stringify(e.tool_calls,null,1):""))); body.appendChild(d);
  } else if(k==="action"){
    const line=el("div"); line.appendChild(el("code","",e.tool)); line.appendChild(document.createTextNode(" "));
    line.appendChild(el("code","muted",trunc(JSON.stringify(e.args||{}),400))); body.appendChild(line);
    if(e.dropped) body.appendChild(el("div","muted",e.dropped+" extra call(s) ignored — one action per step"));
  } else if(k==="observation"){
    const t=String(e.text||""); const d=el("details"); d.appendChild(el("summary","",(e.tool||"")+" → "+t.length+" chars: "+trunc(t.replace(/\s+/g," "),120)));
    d.appendChild(pre(t)); body.appendChild(d);
  } else if(k==="guard"){
    const msg={search_first:"Answer rejected: the model had not searched yet — told to search first.",
               search_again_before_abstaining:"Abstention rejected after one search — told to try other keywords / languages."};
    body.appendChild(el("div","",msg[e.rule]||e.rule));
  } else if(k==="parse_error"||k==="tool_error"){
    body.appendChild(el("div","",(e.error?"["+e.error+"] ":"")+(e.message||""))); body.appendChild(el("div","muted","sent back to the model as a typed error"));
  } else if(k==="evidence_feedback"){
    body.appendChild(el("div","","Submission rejected: "+(e.issues||[]).join("; "))); body.appendChild(el("div","muted","the model gets one chance to fix it"));
  } else if(k==="final"){
    body.appendChild(el("div","",(e.status||"")+(e.evidence&&e.evidence.passed!==undefined?(e.evidence.passed?" · evidence passed":" · evidence failed"):"")));
  } else {
    body.appendChild(el("div","",e.message||JSON.stringify(e)));
  }
  row.appendChild(body); $("events").appendChild(row);
}

loadCorpus();
</script>
</body></html>
"""
