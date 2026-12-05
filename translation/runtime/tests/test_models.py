"""Weights outside git: manifest, fetch with sha256 check and resume, llama-server command, pin."""
import hashlib
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from dialect_voice import models as M

BASE = b"base-weights-" * 1000
LORA = b"lora-weights-" * 100


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


@pytest.fixture
def setup(tmp_path, monkeypatch):
    """A manifest in tmp with one translator whose files sit in a 'remote' folder."""
    remote = tmp_path / "remote"
    remote.mkdir()
    (remote / "base.gguf").write_bytes(BASE)
    (remote / "lora.gguf").write_bytes(LORA)
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps({
        "default_translator": "t",
        "translators": {"t": {"prompt": "apertus-8b-gsw", "files": {
            "base": {"name": "base.gguf", "url": (remote / "base.gguf").as_uri(), "sha256": sha(BASE), "bytes": len(BASE)},
            "lora": {"name": "lora.gguf", "url": str(remote / "lora.gguf"), "sha256": sha(LORA), "bytes": len(LORA)}},
            "server": {"port": 8099, "ctx": 2048, "parallel": 2, "gpu_layers": 99}}}}))
    monkeypatch.setenv("CSS_MODELS_MANIFEST", str(manifest))
    monkeypatch.setenv("CSS_MODELS_DIR", str(tmp_path / "cache"))
    monkeypatch.delenv("CSS_MODELS_MIRROR", raising=False)
    monkeypatch.delenv("TRANSLATOR_PORT", raising=False)
    monkeypatch.delenv("TRANSLATOR_HOST", raising=False)
    return tmp_path


def test_the_repository_manifest_is_valid():
    data = json.loads(M.MANIFEST.read_text(encoding="utf-8"))
    name, entry = M.translator_entry(None, data)
    from dialect_voice.server_translator import PROMPTS
    assert entry["prompt"] in PROMPTS and {"base", "lora"} <= set(entry["files"])
    for f in entry["files"].values():
        assert f["name"].endswith(".gguf")
        assert f["sha256"] is None or len(f["sha256"]) == 64


def test_fetch_copies_and_checks(setup):
    specs = M.fetch(quiet=True)
    assert [s.path.read_bytes() for s in specs] == [BASE, LORA]
    assert all(M.state(s) == "ok" for s in specs)
    assert (setup / "cache" / "base.gguf.sha256").read_text().startswith(sha(BASE))


def test_a_corrupt_file_is_fetched_again(setup):
    M.fetch(quiet=True)
    (setup / "cache" / "lora.gguf").write_bytes(b"broken")
    M.fetch(quiet=True)
    assert (setup / "cache" / "lora.gguf").read_bytes() == LORA


def test_a_wrong_download_is_refused(setup):
    (setup / "remote" / "lora.gguf").write_bytes(b"something else")
    with pytest.raises(SystemExit, match="does not match"):
        M.fetch(quiet=True)


def test_no_url_and_no_file_says_what_to_do(setup):
    data = M.load_manifest()
    data["translators"]["t"]["files"]["base"]["url"] = None
    M.save_manifest(data)
    with pytest.raises(SystemExit, match="no url"):
        M.fetch(quiet=True)


def test_the_mirror_is_tried_first(setup):
    mirror = setup / "mirror"
    mirror.mkdir()
    (mirror / "base.gguf").write_bytes(BASE)
    (mirror / "lora.gguf").write_bytes(LORA)
    for f in (setup / "remote").iterdir():
        f.unlink()  # the manifest's sources are gone: only the mirror has them
    M.fetch(mirror=str(mirror), quiet=True)
    assert (setup / "cache" / "base.gguf").read_bytes() == BASE


class RangeServer(BaseHTTPRequestHandler):
    """Serves BASE with Range support; the first full request breaks off halfway, as a dropped download does."""
    requests: list = []

    def log_message(self, *a):
        pass

    def do_GET(self):
        rng = self.headers.get("Range")
        RangeServer.requests.append((self.path, rng, self.headers.get("Authorization")))
        if rng:
            start = int(rng.split("=")[1].split("-")[0])
            data = BASE[start:]
            self.send_response(206)
            self.send_header("Content-Range", f"bytes {start}-{len(BASE) - 1}/{len(BASE)}")
        else:
            data = BASE
            self.send_response(200)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        if not rng and len(RangeServer.requests) == 1:
            self.wfile.write(data[: len(data) // 2])
            self.wfile.flush()
            self.connection.close()
            return
        self.wfile.write(data)


def test_http_download_resumes(setup):
    RangeServer.requests = []
    srv = ThreadingHTTPServer(("127.0.0.1", 0), RangeServer)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    dest = setup / "cache" / "base.gguf"
    url = f"http://127.0.0.1:{srv.server_address[1]}/base.gguf"
    try:
        with pytest.raises(Exception):
            M.download(url, dest, quiet=True)  # breaks off: the part stays
        assert M.part_path(url, dest).stat().st_size == len(BASE) // 2
        M.download(url, dest, quiet=True)
    finally:
        srv.shutdown()
    assert dest.read_bytes() == BASE
    assert RangeServer.requests[-1][1] == f"bytes={len(BASE) // 2}-"


def test_hugging_face_urls(monkeypatch):
    monkeypatch.setenv("HF_TOKEN", "hf_x")
    url, headers = M.source_url("hf://team/apertus-gsw/v2-lora-f16.gguf@abc123")
    assert url == "https://huggingface.co/team/apertus-gsw/resolve/abc123/v2-lora-f16.gguf"
    assert headers == {"Authorization": "Bearer hf_x"}
    assert M.source_url("hf://team/repo/dir/f.gguf")[0].endswith("/resolve/main/dir/f.gguf")
    assert M.source_url("https://storage.googleapis.com/b/f.gguf") == ("https://storage.googleapis.com/b/f.gguf", {})


def test_server_command(setup, monkeypatch):
    monkeypatch.delenv("TRANSLATOR_API_KEY", raising=False)
    argv = M.server_argv(binary="llama-server")
    cache = setup / "cache"
    assert argv == ["llama-server", "-m", str(cache / "base.gguf"), "--lora", str(cache / "lora.gguf"),
                    "-ngl", "99", "-c", "2048", "-np", "2", "--host", "127.0.0.1", "--port", "8099"]
    monkeypatch.setenv("TRANSLATOR_PORT", "9001")
    assert M.server_argv(binary="x")[-1] == "9001"
    monkeypatch.setenv("LLAMA_SERVER", "/opt/llama/llama-server")
    assert M.server_argv()[0] == "/opt/llama/llama-server"


def test_main_prints_the_server_command(setup, capsys):
    M.fetch(quiet=True)
    import os
    os.environ["LLAMA_SERVER"] = "llama-server"
    try:
        assert M.main(["serve", "--argv"]) == 0
    finally:
        del os.environ["LLAMA_SERVER"]
    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == "llama-server" and "--lora" in lines


def test_pin_writes_sizes_and_hashes(setup):
    new = setup / "v3-lora.gguf"
    new.write_bytes(b"v3")
    M.pin("t", {"lora": str(new)}, url_prefix="https://example.test/w/")
    f = M.load_manifest()["translators"]["t"]["files"]["lora"]
    assert f == {"name": "v3-lora.gguf", "url": "https://example.test/w/v3-lora.gguf", "sha256": sha(b"v3"), "bytes": 2}


def test_unknown_translator(setup):
    with pytest.raises(SystemExit, match="no translator"):
        M.translator_entry("nope")


def test_checked_sha_is_remembered_and_renewed(setup):
    p = setup / "f.bin"
    p.write_bytes(b"one")
    assert M.checked_sha(p) == sha(b"one")
    p.write_bytes(b"two!")  # another size: read again
    assert M.checked_sha(p) == sha(b"two!")


def test_a_stale_mirror_does_not_block_the_real_source(setup):
    mirror = setup / "mirror"
    mirror.mkdir()
    (mirror / "base.gguf").write_bytes(b"stale")  # wrong file on the mirror, the manifest's source is right
    M.fetch(mirror=str(mirror), quiet=True)
    assert (setup / "cache" / "base.gguf").read_bytes() == BASE


@pytest.mark.parametrize("bad", ["../evil.gguf", "/etc/passwd", "a/b.gguf", "..", ".hidden", "C:x.gguf", "a\\b.gguf"])
def test_file_names_cannot_leave_the_cache(setup, bad):
    data = M.load_manifest()
    data["translators"]["t"]["files"]["base"]["name"] = bad
    M.save_manifest(data)
    with pytest.raises(SystemExit, match="bad file name"):
        M.fetch(quiet=True)


def test_untracked_sources_come_first_and_urls_are_printed_without_secrets(setup, monkeypatch):
    other = setup / "private"
    other.mkdir()
    (other / "lora.gguf").write_bytes(LORA)
    (setup / "remote" / "lora.gguf").unlink()
    local = setup / "sources.local.json"
    local.write_text(json.dumps({"lora.gguf": str(other / "lora.gguf")}))
    monkeypatch.setenv("CSS_MODELS_SOURCES", str(local))
    M.fetch(quiet=True)
    assert (setup / "cache" / "lora.gguf").read_bytes() == LORA
    assert M.redact("https://user:pw@storage.googleapis.com/b/f.gguf?X-Goog-Signature=abc") == \
        "https://storage.googleapis.com/b/f.gguf"
    assert M.redact("/data/f.gguf") == "/data/f.gguf"


def test_a_part_longer_than_the_file_starts_over(setup):
    class Short(RangeServer):
        def do_GET(self):
            if self.headers.get("Range"):
                self.send_response(416)
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            self.send_response(200)
            self.send_header("Content-Length", str(len(BASE)))
            self.end_headers()
            self.wfile.write(BASE)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), Short)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    dest = setup / "cache" / "base.gguf"
    url = f"http://127.0.0.1:{srv.server_address[1]}/base.gguf"
    dest.parent.mkdir(parents=True, exist_ok=True)
    M.part_path(url, dest).write_bytes(BASE + b"extra")
    try:
        M.download(url, dest, quiet=True)
    finally:
        srv.shutdown()
    assert dest.read_bytes() == BASE


def test_the_token_never_follows_a_redirect_to_plain_http_or_another_host():
    import urllib.request
    h = M._NoAuthAcrossHosts()
    for target, keeps in (("https://huggingface.co/x", True), ("http://huggingface.co/x", False),
                          ("https://cas-bridge.xethub.hf.co/x", False)):
        req = urllib.request.Request("https://huggingface.co/a", headers={"Authorization": "Bearer t"})
        new = h.redirect_request(req, None, 302, "Found", {}, target)
        assert new.has_header("Authorization") is keeps, target


def test_a_read_only_cache_still_checks(setup, monkeypatch):
    p = setup / "f.bin"
    p.write_bytes(b"x")
    def refuse(*a, **k):
        raise PermissionError("read-only")
    monkeypatch.setattr(type(p), "write_text", refuse)
    assert M.checked_sha(p) == sha(b"x")


def test_server_command_with_an_api_key(setup, monkeypatch):
    monkeypatch.setenv("TRANSLATOR_API_KEY", "s3cret")
    argv = M.server_argv(binary="llama-server")
    assert argv[-2:] == ["--api-key", "s3cret"]
