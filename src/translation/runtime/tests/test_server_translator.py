"""The llama-server translator client, against a small stand-in server (no model, no GPU)."""
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from dialect_voice.server_translator import (GSW_NAMES, LlamaServerTranslator, ServerUnavailable, apertus_8b_gsw,
                                             output_limit)
from dialect_voice.translator import DIALECTS


class FakeLlama(BaseHTTPRequestHandler):
    """/health, /lora-adapters and /completion the way llama-server answers them."""
    status = 200
    reply = {"content": " Grüezi mitenand.\n", "stop_type": "word", "tokens_evaluated": 61,
             "timings": {"predicted_n": 7, "cache_n": 50}}
    seen: list = []
    auth: list = []
    key = ""  # llama-server --api-key: /completion needs the bearer token, /health does not

    def log_message(self, *a):
        pass

    def _send(self, code, body):
        data = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if type(self).status == 503:
            return self._send(503, {"error": {"code": 503, "message": "Loading model", "type": "unavailable_error"}})
        if self.path == "/health":
            return self._send(200, {"status": "ok"})
        if self.path == "/lora-adapters":
            return self._send(200, [{"id": 0, "path": "v2-lora-f16.gguf", "scale": 1.0}])
        self._send(404, {})

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        type(self).seen.append((self.path, body))
        type(self).auth.append(self.headers.get("Authorization"))
        if type(self).key and self.headers.get("Authorization") != f"Bearer {type(self).key}":
            return self._send(401, {"error": {"code": 401, "message": "Invalid API Key"}})
        if type(self).status != 200:
            return self._send(type(self).status, {"error": {"code": type(self).status}})
        self._send(200, type(self).reply)


@pytest.fixture
def server():
    FakeLlama.status, FakeLlama.seen, FakeLlama.auth, FakeLlama.key = 200, [], [], ""
    srv = ThreadingHTTPServer(("127.0.0.1", 0), FakeLlama)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()


def test_prompt_is_the_training_format():
    # byte for byte as apertus-local swiss-german/pipeline/translate_local.py builds it; llama-server adds the one BOS
    assert apertus_8b_gsw("Guten Tag.", "zh") == (
        "<|system_start|>Du übersetzt Hochdeutsch in gesprochenes Schweizerdeutsch.<|system_end|>"
        "<|developer_start|>Deliberation: disabled\nTool Capabilities: disabled<|developer_end|>"
        "<|user_start|>Übersetze ins Schweizerdeutsche (ZH, Züritüütsch):\nGuten Tag.<|user_end|><|assistant_start|>")


def test_every_dialect_of_the_voicebot_has_a_name():
    assert set(GSW_NAMES) == set(DIALECTS)
    with pytest.raises(ValueError):
        apertus_8b_gsw("Hallo.", "xx")


def test_translation_request_and_result(server):
    tr = LlamaServerTranslator(server)
    r = tr.translate_ex("Guten Tag zusammen.", "zh")
    assert r.text == "Grüezi mitenand." and r.finish_reason == "stop"
    assert r.prompt_tokens == 61 and r.output_tokens == 7 and r.cached_prefix
    path, body = FakeLlama.seen[-1]
    assert path == "/completion" and body["temperature"] == 0 and body["cache_prompt"] is True
    assert body["stop"] == ["<|assistant_end|>"] and body["n_predict"] == output_limit("Guten Tag zusammen.")
    assert body["prompt"].endswith("Guten Tag zusammen.<|user_end|><|assistant_start|>")


def test_only_the_first_line_is_the_translation(server):
    FakeLlama.reply = {"content": "\nSi zahle 300 Franke.\nUnd no öppis anders.", "stop_type": "eos"}
    try:
        assert LlamaServerTranslator(server).translate("Sie zahlen 300 Franken.", "be") == "Si zahle 300 Franke."
    finally:
        FakeLlama.reply = {"content": " Grüezi mitenand.\n", "stop_type": "word", "tokens_evaluated": 61,
                           "timings": {"predicted_n": 7, "cache_n": 50}}


def test_cut_by_the_output_limit_is_length(server):
    old = FakeLlama.reply
    FakeLlama.reply = {"content": "Si zahle", "stop_type": "limit"}
    try:
        assert LlamaServerTranslator(server).translate_ex("Sie zahlen.", "be").finish_reason == "length"
    finally:
        FakeLlama.reply = old


def test_loading_server_is_unavailable(server):
    FakeLlama.status = 503
    tr = LlamaServerTranslator(server)
    assert tr.health() == "loading"
    with pytest.raises(ServerUnavailable):
        tr.translate("Guten Tag.", "be")


def test_other_http_errors_are_errors_not_unavailable(server):
    FakeLlama.status = 500
    with pytest.raises(RuntimeError) as e:
        LlamaServerTranslator(server).translate("Guten Tag.", "be")
    assert not isinstance(e.value, ServerUnavailable)


def test_no_server_is_down():
    tr = LlamaServerTranslator("http://127.0.0.1:9")  # discard port: nothing listens
    assert tr.health() == "down"
    with pytest.raises(ServerUnavailable):
        tr.translate("Guten Tag.", "be")


def test_health_and_adapters(server):
    tr = LlamaServerTranslator(server)
    assert tr.health() == "ok"
    assert tr.adapters()[0]["path"] == "v2-lora-f16.gguf"


def test_output_limit_bounds():
    assert output_limit("Ja.") == 48 and output_limit("x" * 2000) == 512


def test_unknown_prompt_format():
    with pytest.raises(ValueError):
        LlamaServerTranslator("http://x", prompt="nope")


def test_a_server_that_trickles_is_cut_at_the_deadline():
    import time

    class Trickle(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_POST(self):
            self.rfile.read(int(self.headers["Content-Length"]))
            self.send_response(200)
            self.send_header("Content-Length", "100000")
            self.end_headers()
            try:
                for _ in range(100):
                    self.wfile.write(b" " * 1000)
                    self.wfile.flush()
                    time.sleep(0.1)
            except OSError:
                pass

    srv = ThreadingHTTPServer(("127.0.0.1", 0), Trickle)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        t0 = time.monotonic()
        with pytest.raises(TimeoutError):
            LlamaServerTranslator(f"http://127.0.0.1:{srv.server_address[1]}").translate_ex("Hallo.", "be", timeout=0.5)
        assert time.monotonic() - t0 < 1.5
    finally:
        srv.shutdown()


def test_api_key_is_sent_as_a_bearer_token(server, monkeypatch):
    FakeLlama.key = "s3cret"
    monkeypatch.delenv("TRANSLATOR_API_KEY", raising=False)
    with pytest.raises(RuntimeError, match="401.*TRANSLATOR_API_KEY"):
        LlamaServerTranslator(server).translate("Guten Tag.", "zh")
    assert LlamaServerTranslator(server).health() == "ok"  # /health stays open, as on llama-server
    assert LlamaServerTranslator(server, api_key="s3cret").translate("Guten Tag.", "zh") == "Grüezi mitenand."
    monkeypatch.setenv("TRANSLATOR_API_KEY", "s3cret")
    assert LlamaServerTranslator(server).translate("Guten Tag.", "zh") == "Grüezi mitenand."
    assert FakeLlama.auth == [None, "Bearer s3cret", "Bearer s3cret"]


def test_no_key_sends_no_authorization(server, monkeypatch):
    monkeypatch.delenv("TRANSLATOR_API_KEY", raising=False)
    LlamaServerTranslator(server).translate("Guten Tag.", "zh")
    assert FakeLlama.auth == [None]
