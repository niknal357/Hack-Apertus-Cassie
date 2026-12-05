"""Stdlib OpenAI-compatible streaming client: multiple gateways, adaptive concurrency,
timing (TTFT, time-to-first-complete-line, total) and retries.

Credentials are read at call time from ~/.config/swissai/ and never logged.
  cscs : base https://api.swissai.svc.cscs.ch/v1, key api_key      (15 req/min per key)
  keera: base from base_url_2, key api_key_2
"""
import json, os, re, time, random, threading, urllib.request, urllib.error

_HDR = re.compile(r"rate|limit|retry|remaining|reset|quota|concurr", re.I)


def _rl_headers(h):
    """Rate-limit related response headers only (never auth)."""
    try:
        return {k: v for k, v in h.items() if _HDR.search(k) and "auth" not in k.lower()}
    except Exception:
        return {}

CFG = os.path.expanduser("~/.config/swissai")


def _read(name):
    with open(os.path.join(CFG, name)) as f:
        return f.read().strip()


class Gateway:
    """Per-gateway AIMD concurrency limiter + optional request-start spacing (RPM)."""

    def __init__(self, name, base_fn, key_fn, rpm=None, start_conc=4, max_conc=32):
        self.name, self._base_fn, self._key_fn = name, base_fn, key_fn
        self.rpm = rpm
        self.limit = start_conc
        self.max_conc = max_conc
        self.inflight = 0
        self.ok_streak = 0
        self.cv = threading.Condition()
        self._next_slot = 0.0
        self.stats = {"ok": 0, "retry": 0, "fail": 0, "max_limit": start_conc}

    @property
    def base(self):
        return self._base_fn().rstrip("/")

    @property
    def key(self):
        return self._key_fn()

    def acquire(self):
        with self.cv:
            while self.inflight >= self.limit:
                self.cv.wait(1.0)
            self.inflight += 1
            if self.rpm:
                now = time.time()
                slot = max(now, self._next_slot)
                self._next_slot = slot + 60.0 / self.rpm
            else:
                slot = 0
        if slot and slot > time.time():
            time.sleep(slot - time.time())

    def release(self, ok, retry_after=None):
        with self.cv:
            self.inflight -= 1
            if ok:
                self.stats["ok"] += 1
                self.ok_streak += 1
                if self.ok_streak >= self.limit and self.limit < self.max_conc:
                    self.limit += 1
                    self.ok_streak = 0
                    self.stats["max_limit"] = max(self.stats["max_limit"], self.limit)
            else:
                self.stats["retry"] += 1
                self.limit = max(1, self.limit // 2)
                self.ok_streak = 0
                if retry_after:
                    self._next_slot = max(self._next_slot, time.time() + retry_after)
            self.cv.notify_all()


GATEWAYS = {
    "cscs": Gateway("cscs", lambda: os.environ.get("SWISSAI_BASE_URL", "https://api.swissai.svc.cscs.ch/v1"),
                    lambda: _read("api_key"), rpm=float(os.environ.get("SWISSAI_RPM", "14")),
                    start_conc=4, max_conc=8),
    "keera": Gateway("keera", lambda: _read("base_url_2"), lambda: _read("api_key_2"),
                     rpm=None, start_conc=8, max_conc=int(os.environ.get("KEERA_MAX_CONC", "48"))),
}


def chat(model, messages, *, gateway="cscs", stream=True, timeout=300, retries=6, adaptive=True, **params):
    """Returns dict: text, reasoning, finish_reason, ttft (first content token),
    t_first_line (first complete content line), t_first_reason, total, usage, error, attempts,
    http_errors (list of codes seen)."""
    gw = GATEWAYS[gateway]
    body = {"model": model, "messages": messages, "stream": stream, **params}
    if stream:
        body["stream_options"] = {"include_usage": True}
    data = json.dumps(body).encode()
    last_err, codes, err_hdrs = None, [], {}
    for attempt in range(retries + 1):
        if adaptive:
            gw.acquire()
        t0 = time.time()
        retry_after = None
        try:
            r = urllib.request.Request(gw.base + "/chat/completions", data=data, method="POST", headers={
                "Authorization": "Bearer " + gw.key, "Content-Type": "application/json"})
            resp = urllib.request.urlopen(r, timeout=timeout)
            hdrs = _rl_headers(resp.headers)
            if not stream:
                d = json.loads(resp.read())
                ch = d["choices"][0]
                out = {"text": ch["message"].get("content") or "",
                       "reasoning": ch["message"].get("reasoning_content") or ch["message"].get("reasoning"),
                       "finish_reason": ch.get("finish_reason"), "ttft": None, "t_first_line": None,
                       "t_first_reason": None, "total": time.time() - t0, "usage": d.get("usage")}
            else:
                text, reasoning = [], []
                ttft = t_line = t_reason = finish = usage = None
                for raw in resp:
                    line = raw.decode("utf-8", "replace").strip()
                    if not line.startswith("data:"):
                        continue
                    payload = line[5:].strip()
                    if payload == "[DONE]":
                        break
                    d = json.loads(payload)
                    if d.get("usage"):
                        usage = d["usage"]
                    for ch in d.get("choices") or []:
                        delta = ch.get("delta") or {}
                        c = delta.get("content")
                        rc = delta.get("reasoning_content") or delta.get("reasoning")
                        if rc:
                            if t_reason is None:
                                t_reason = time.time() - t0
                            reasoning.append(rc)
                        if c:
                            now = time.time() - t0
                            if ttft is None:
                                ttft = now
                            text.append(c)
                            if t_line is None and "\n" in "".join(text).lstrip("\n"):
                                t_line = now
                        if ch.get("finish_reason"):
                            finish = ch["finish_reason"]
                total = time.time() - t0
                out = {"text": "".join(text), "reasoning": "".join(reasoning) or None,
                       "finish_reason": finish, "ttft": ttft,
                       "t_first_line": t_line if t_line is not None else (total if text else None),
                       "t_first_reason": t_reason, "total": total, "usage": usage}
            if adaptive:
                gw.release(True)
            out.update(error=None, attempts=attempt + 1, http_errors=codes, gateway=gateway, rl_headers=hdrs,
                       err_headers=err_hdrs if codes else None)
            return out
        except urllib.error.HTTPError as e:
            msg = e.read().decode("utf-8", "replace")[:600]
            codes.append(e.code)
            last_err = f"HTTP {e.code}: {msg}"
            err_hdrs = _rl_headers(e.headers) if e.headers else {}
            m = re.search(r"[Rr]etry after (\d+)", msg)
            ra = e.headers.get("Retry-After") if e.headers else None
            retry_after = int(m.group(1)) + 1 if m else (float(ra) if ra and ra.replace(".", "").isdigit() else None)
            transient = e.code in (408, 409, 429, 500, 502, 503, 504)
            if adaptive:
                gw.release(False, retry_after)
            if transient and attempt < retries:
                time.sleep((retry_after or min(60, 2 ** attempt * 2)) + random.random() * 2)
                continue
            break
        except Exception as e:  # timeouts, resets
            codes.append(type(e).__name__)
            last_err = f"{type(e).__name__}: {e}"
            if adaptive:
                gw.release(False)
            if attempt < retries:
                time.sleep(min(60, 2 ** attempt * 2) + random.random() * 2)
                continue
    with gw.cv:
        gw.stats["fail"] += 1
    return {"text": "", "reasoning": None, "finish_reason": None, "ttft": None, "t_first_line": None,
            "t_first_reason": None, "total": None, "usage": None, "error": last_err,
            "attempts": retries + 1, "http_errors": codes, "gateway": gateway, "err_headers": err_hdrs}
