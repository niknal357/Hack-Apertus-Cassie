"""Evidence-checked structured extraction: fill a schema from a document, every value backed by a quote.

For each field the model returns {"value": ..., "quote": "<verbatim text from the document>"} or
{"value": null, "quote": null} when the document does not contain it. Each field is then checked
deterministically:
  - the quote must appear verbatim in the document (whitespace/typographic quotes normalised; "..." may
    skip text between verbatim parts),
  - the value must be readable from the quote: a number among the quote's numbers, a date among the
    quote's dates, a string whose tokens appear in the quote.
Fields that fail get one targeted repair turn. A field that still fails is returned as null with status
"unverified" (the proposal is kept for the UI), so the output never contains a value nobody can check.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any

from . import evidence, normalize, protocol
from .client import Budget, BudgetExceeded, ProviderError
from .trace import Trace

LANG_NAMES = {"de": "German", "fr": "French", "it": "Italian", "en": "English"}
MAX_DOC_CHARS = 24000


@dataclass
class FieldResult:
    value: Any = None
    quote: str | None = None
    status: str = "absent"          # verified | quoted (evidence shown, judgment not machine-checked) | absent | unverified | missing
    proposed: Any = None            # what the model said, when it could not be verified
    issue: str = ""


@dataclass
class ExtractResult:
    status: str                     # ok | provider_error | invalid_output | budget_exhausted
    fields: dict[str, FieldResult] = field(default_factory=dict)
    requests: int = 0
    repairs: int = 0
    tokens_in: int = 0
    tokens_out: int = 0
    trace_path: str | None = None

    def values(self) -> dict[str, Any]:
        return {k: f.value for k, f in self.fields.items()}

    def as_dict(self) -> dict:
        return {"status": self.status, "requests": self.requests, "repairs": self.repairs,
                "tokens_in": self.tokens_in, "tokens_out": self.tokens_out, "trace_path": self.trace_path,
                "fields": {k: f.__dict__ for k, f in self.fields.items()}}


def _schema_text(schema: dict[str, dict]) -> str:
    lines = []
    for name, spec in schema.items():
        t = spec.get("type", "string")
        if t == "enum":
            lines.append(f'- "{name}": one of {", ".join(spec.get("options", []))} — {spec.get("description", "")} '
                         "(quote the passage that justifies the choice)")
            continue
        fmt = {"date": " (ISO YYYY-MM-DD)", "number": " (plain number, no currency or thousands separators)",
               "boolean": " (true/false)"}.get(t, "")
        lines.append(f'- "{name}": {t}{fmt} — {spec.get("description", "")}')
    return "\n".join(lines)


PROMPT = """Extract the fields below from the document. Use ONLY the document.

Fields:
{fields}

Rules:
- For every field give {{"value": ..., "quote": "..."}} where quote is a short passage copied character-for-character from the document that contains the value (keep its original language and formatting).
- If the document does not state the field, give {{"value": null, "quote": null}}. Never guess or compute unless the description asks for it.
- Watch for look-alikes (invoice date vs due date, net vs gross, sender vs recipient).
{task}
Reply with ONE JSON object and nothing else:
{{{example}}}

Document:
<<<
{doc}
>>>"""


def check_field(spec: dict, value: Any, quote: Any, doc_norm: str) -> tuple[str, Any, str]:
    """-> (status, normalised value, issue)."""
    t = spec.get("type", "string")
    if value is None or (isinstance(value, str) and not value.strip()):
        return "absent", None, ""
    if not isinstance(quote, str) or len(quote.strip()) < 2:
        return "unverified", value, "no quote given"
    q = evidence._ws(evidence.quote_lines(quote))
    q = q.strip().strip('"').strip()
    if len(q) > 300:
        return "unverified", value, "quote too long: copy only the short passage (one line) that contains the value"
    if not evidence._in_order(q, doc_norm):
        hint = evidence.closest(q, [doc_norm])
        return "unverified", value, "quote is not verbatim in the document" + (
            f' (closest text: "{hint}")' if hint else "")
    if t == "number":
        v = normalize.to_number(value)
        if v is None:
            return "unverified", value, "value is not a number"
        in_quote = normalize.numbers_in(q)
        if any(normalize.same_number(v, n) for n in in_quote):
            return "verified", v, ""
        # formatting slip only: an integer proposal whose digits equal one quoted decimal of the same sign
        # (1'351.25 written as 135125). Sign or decimal-placement disagreements go to the repair turn.
        digits = lambda x: f"{abs(x):.6f}".rstrip("0").rstrip(".").replace(".", "")
        cents = lambda x: f"{abs(x):.2f}".replace(".", "")  # 1'832.30 -> "183230"
        dv = digits(v)
        same = [n for n in in_quote if dv in (digits(n), cents(n)) and (n < 0) == (v < 0) and v == int(v)
                and n != int(n) and len(dv) >= 4]
        if len(same) == 1:
            return "verified", same[0], ""
        shown = ", ".join(f"{n:g}" for n in in_quote) or "none"
        return "unverified", v, f"{value} does not appear in the quote (numbers in your quote: {shown})"
    if t == "date":
        v = normalize.to_date(value)
        if v is None:
            return "unverified", value, "value is not a date (use YYYY-MM-DD)"
        if v not in normalize.dates(q):
            shown = ", ".join(normalize.dates(q)) or "none"
            return "unverified", v, f"{v} is not a date written in the quote (dates in your quote: {shown})"
        return "verified", v, ""
    if t == "enum":
        # classification is a judgment. "verified" only when an indicator word of the chosen option
        # (spec["indicators"][option], any language, or the option name) is in the quote and no other
        # option's indicator is; otherwise "quoted": evidence shown, mapping not machine-checked.
        opts = {" ".join(normalize.tokens(o)): o for o in spec.get("options", []) if normalize.tokens(o)}
        v = opts.get(" ".join(normalize.tokens(str(value))))
        if v is None:
            return "unverified", value, f"value must be one of: {', '.join(spec.get('options', []))}"
        qt = " " + " ".join(normalize.tokens(q)) + " "
        ind = spec.get("indicators", {})
        hit = lambda o: any(f" {' '.join(normalize.tokens(w))} " in qt for w in [*ind.get(o, []), o] if normalize.tokens(w))
        others = [o for o in spec.get("options", []) if o != v and hit(o)]
        if others and not hit(v):
            return "unverified", v, f"the quote points to {others[0]}, not {v}"
        return ("verified" if hit(v) and not others else "quoted"), v, ""
    if t == "boolean":
        v = normalize.to_bool(value)
        if v is None:
            return "unverified", value, "value is not true/false"
        qt = set(normalize.tokens(q))
        yes = qt & {"ja", "yes", "oui", "si", "vrai", "true", "inklusive", "inbegriffen", "inclus", "incluso", "included"}
        no = qt & {"nein", "no", "non", "kein", "keine", "not", "pas", "none", "nicht", "false", "faux", "falso",
                   "exklusive", "exclu", "escluso", "excluded", "aucun", "aucune", "nessuno"}
        if (v and no and not yes) or (not v and yes and not no):
            return "unverified", v, "the quote appears to say the opposite"
        return ("verified" if (v and yes and not no) or (not v and no and not yes) else "quoted"), v, ""
    v = str(value).strip()
    vt, qt = normalize.tokens(v), normalize.tokens(q)
    # contiguous token run, so identifiers stay exact ("2026-0412-B" is not "2026-0412-A")
    if not vt or f" {' '.join(vt)} " not in f" {' '.join(qt)} ":
        return "unverified", v, "value is not written in the quote"
    return "verified", v, ""


def _parse(text: str) -> dict | None:
    text = protocol.strip_thinking(text)
    i = text.find("{")
    if i < 0:
        return None
    j = protocol._balanced(text, i)
    if j is None:
        return None
    try:
        obj = protocol.loads_lenient(text[i:j])
    except json.JSONDecodeError:
        return None
    return obj if isinstance(obj, dict) else None


def _unpack(entry: Any) -> tuple[Any, Any]:
    if isinstance(entry, dict):
        return entry.get("value"), entry.get("quote")
    return entry, None  # bare value: will fail "no quote given" unless null


class Extractor:
    def __init__(self, client, trace_dir: str | None = "runs", max_repairs: int = 1, verify: bool = True,
                 budget_factory=None, task_prompt: str = ""):
        budget_factory = budget_factory or (lambda: Budget(max_output_tokens=2400, max_total_output_tokens=9000))
        self.client, self.trace_dir, self.max_repairs, self.verify = client, trace_dir, max_repairs, verify
        self.budget_factory, self.task_prompt = budget_factory, task_prompt

    def run(self, doc: str, schema: dict[str, dict], user_lang: str | None = None) -> ExtractResult:
        budget, tr = self.budget_factory(), Trace(self.trace_dir)
        if len(doc) > MAX_DOC_CHARS:
            doc = doc[:MAX_DOC_CHARS]  # TODO per-field retrieval for long documents
            tr.log("note", message=f"document truncated to {MAX_DOC_CHARS} chars")
        doc_norm = evidence._ws(doc)
        example = ", ".join(f'"{k}": {{"value": ..., "quote": "..."}}' for k in list(schema)[:2]) + ", ..."
        prompt = PROMPT.format(fields=_schema_text(schema), example=example, doc=doc,
                               task=("Context: " + self.task_prompt.strip() + "\n") if self.task_prompt else "")
        msgs: list[dict] = [{"role": "user", "content": prompt}]
        tr.log("start", task="extract", model=self.client.model, fields=list(schema), verify=self.verify)
        res = ExtractResult("ok")

        def done(status: str) -> ExtractResult:
            res.status, res.requests = status, budget.requests
            res.tokens_in, res.tokens_out, res.trace_path = budget.tokens_in, budget.tokens_out, (
                str(tr.path) if tr.path else None)
            tr.log("final", status=status, fields={k: f.__dict__ for k, f in res.fields.items()})
            return res

        pending = dict(schema)
        format_repair_used = False
        parsed_once = False
        while True:
            try:
                r = self.client.chat(msgs, budget, max_tokens=min(1800, 120 + 110 * len(pending)))
            except BudgetExceeded as e:
                tr.log("budget", message=str(e))
                return done("budget_exhausted" if not res.fields else "ok")
            except ProviderError as e:
                tr.log("provider_error", message=str(e))
                return done("provider_error")
            tr.log("model", content=r.content, latency_s=round(r.latency_s, 2), finish=r.finish_reason)
            obj = _parse(r.content)
            if obj is None:
                if format_repair_used or self.max_repairs == 0:  # baseline: one call, no format repair
                    for k in pending:
                        res.fields.setdefault(k, FieldResult(status="missing", issue="no parsable output"))
                    return done("ok" if parsed_once else "invalid_output")
                format_repair_used = True
                res.repairs += 1
                msgs += [{"role": "assistant", "content": r.content or "(empty)"},
                         {"role": "user", "content": "Reply with ONE JSON object only, keys = the field names, "
                                                     'each {"value": ..., "quote": "..."}.'}]
                continue
            parsed_once = True
            failed: dict[str, str] = {}
            for name, spec in pending.items():
                if name not in obj:  # omitted: not the same as an explicit null
                    if name not in res.fields or res.fields[name].status == "missing":
                        res.fields[name] = FieldResult(status="missing", issue="field missing from the reply")
                    if self.verify:
                        failed[name] = "field missing from your reply"
                    continue
                value, quote = _unpack(obj.get(name))
                if isinstance(value, str) and value.strip().lower() in ("", "null", "none", "n/a", "-"):
                    value = None  # "" / "null" mean "not stated" in every arm
                if not self.verify:
                    res.fields[name] = FieldResult(value, quote, "absent" if value is None else "verified")
                    continue
                status, v, issue = check_field(spec, value, quote, doc_norm)
                if status == "unverified":
                    failed[name] = issue
                    res.fields[name] = FieldResult(None, None, "unverified", proposed=v, issue=issue)
                else:
                    res.fields[name] = FieldResult(v, quote if status in ("verified", "quoted") else None, status)
            tr.log("check", verified=[k for k, f in res.fields.items() if f.status == "verified"], failed=failed)
            if not failed or res.repairs >= self.max_repairs + int(format_repair_used):
                return done("ok")
            res.repairs += 1
            pending = {k: schema[k] for k in failed}
            issues = "\n".join(f'- "{k}": {why}' for k, why in failed.items())
            msgs += [{"role": "assistant", "content": r.content},
                     {"role": "user", "content": "These fields could not be verified against the document:\n"
                      f"{issues}\nFor ONLY these fields, reply with one JSON object. Copy the quote exactly from "
                      "the document so that it contains the value; use null if the document does not state it."}]
