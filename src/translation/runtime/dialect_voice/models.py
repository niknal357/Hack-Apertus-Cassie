"""Model weights that are too large for git: fetch them, check them, serve them, publish them.

``translation/models/manifest.json`` names each translator model with its files (base GGUF, LoRA GGUF), where they
are hosted, their sha256 and the ``llama-server`` settings. Weights live in ``CSS_MODELS_DIR`` (default
``~/.cache/css-voicebot/models``), never in the repository.

    python -m dialect_voice.models status                 what is set up, fetched and served
    python -m dialect_voice.models fetch [NAME]           download what is missing, check every sha256
    python -m dialect_voice.models serve [NAME]           start llama-server with the model (fetches first)
    python -m dialect_voice.models serve --argv           only print its command, one argument per line
    python -m dialect_voice.models pin NAME --base F --lora F [--url-prefix P]   write sizes and sha256s
    python -m dialect_voice.models upload NAME --repo OWNER/REPO --base F --lora F   to Hugging Face, then pin

Sources (``url``): ``hf://OWNER/REPO/FILE[@REVISION]`` (Hugging Face; a private repo needs ``HF_TOKEN``),
``https://...`` (a bucket, a signed link, a teammate's ``python -m http.server``), ``file:///...`` or a plain path
(a share or a USB disk). ``CSS_MODELS_MIRROR`` (a base URL or folder holding the files by name) is tried first:
one computer that has the weights serves them to the others in the same network.

Environment: ``CSS_MODELS_DIR``, ``CSS_MODELS_MANIFEST``, ``CSS_MODELS_MIRROR``, ``HF_TOKEN``, ``LLAMA_SERVER`` (path of
the llama-server binary, else the one on the PATH), ``TRANSLATOR_HOST`` / ``TRANSLATOR_PORT`` for ``serve``.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path

MANIFEST = Path(__file__).resolve().parents[2] / "models" / "manifest.json"
CHUNK = 8 << 20


def manifest_path() -> Path:
    return Path(os.environ.get("CSS_MODELS_MANIFEST", "").strip() or MANIFEST)


def models_dir() -> Path:
    d = os.environ.get("CSS_MODELS_DIR", "").strip()
    return Path(d).expanduser() if d else Path.home() / ".cache" / "css-voicebot" / "models"


def load_manifest(path: Path | None = None) -> dict:
    with (path or manifest_path()).open(encoding="utf-8") as f:
        return json.load(f)


def save_manifest(data: dict, path: Path | None = None) -> None:
    p = path or manifest_path()
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(p)


def translator_entry(name: str | None = None, data: dict | None = None) -> tuple[str, dict]:
    data = data or load_manifest()
    name = name or data.get("default_translator")
    try:
        return name, data["translators"][name]
    except KeyError:
        raise SystemExit(f"no translator {name!r} in {manifest_path()}; known: {sorted(data.get('translators', {}))}")


@dataclass
class FileSpec:
    role: str
    name: str
    url: str | None
    sha256: str | None
    bytes: int | None

    @property
    def path(self) -> Path:
        return models_dir() / self.name


def safe_name(name: str) -> str:
    """A weights file name is a plain file name: never a path, so nothing outside ``CSS_MODELS_DIR`` is written,
    replaced or deleted because of what the manifest says."""
    if (not isinstance(name, str) or not name or name in (".", "..") or "/" in name or "\\" in name
            or ":" in name or name.startswith(".") or Path(name).name != name):
        raise SystemExit(f"bad file name in the manifest: {name!r} (a plain file name, no folders)")
    return name


def local_sources() -> dict[str, str]:
    """Untracked extra sources by file name (``CSS_MODELS_SOURCES``, default ``translation/models/sources.local.json``,
    ignored by git): for links that must not be committed, such as a private bucket's signed URLs. Tried before the
    manifest's url."""
    p = Path(os.environ.get("CSS_MODELS_SOURCES", "").strip() or MANIFEST.with_name("sources.local.json"))
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {str(k): str(v) for k, v in data.items() if v} if isinstance(data, dict) else {}


def redact(url: str | None) -> str:
    """A url as it may be printed: no query (signatures, tokens) and no user info."""
    if not url:
        return "-"
    u = urllib.parse.urlsplit(url)
    if not u.scheme or u.scheme == "file" or len(u.scheme) == 1:  # a path (C:\... included)
        return url
    host = u.hostname or ""
    return urllib.parse.urlunsplit((u.scheme, host + (f":{u.port}" if u.port else ""), u.path, "", ""))


def files_of(entry: dict) -> list[FileSpec]:
    return [FileSpec(role, safe_name(f["name"]), f.get("url"), (f.get("sha256") or "").lower() or None, f.get("bytes"))
            for role, f in entry["files"].items()]


# ---------------------------------------------------------------- checking

def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(CHUNK):
            h.update(chunk)
    return h.hexdigest()


def _stamp(path: Path) -> str:
    st = path.stat()
    return f"{st.st_size} {st.st_mtime_ns}"


def checked_sha(path: Path) -> str:
    """The file's sha256, remembered next to it (``.sha256``) with its size and time: an 8 GB file is read once,
    not at every start. A changed file is read again."""
    side = path.with_name(path.name + ".sha256")
    try:
        sha, stamp = side.read_text(encoding="utf-8").split(" ", 1)
        if stamp.strip() == _stamp(path):
            return sha
    except (OSError, ValueError):
        pass
    sha = sha256_of(path)
    try:
        side.write_text(f"{sha} {_stamp(path)}\n", encoding="utf-8")
    except OSError:  # a read-only cache: read again next time
        pass
    return sha


def state(spec: FileSpec) -> str:
    """missing | ok | unpinned (no sha256 in the manifest yet) | corrupt."""
    if not spec.path.is_file():
        return "missing"
    if not spec.sha256:
        return "unpinned"
    return "ok" if checked_sha(spec.path) == spec.sha256 else "corrupt"


# ---------------------------------------------------------------- downloading

def source_url(url: str) -> tuple[str, dict[str, str]]:
    """(URL to read, headers). hf://OWNER/REPO/FILE[@REV] becomes the Hub's resolve URL, with HF_TOKEN if set."""
    if url.startswith("hf://"):
        rest, _, rev = url[5:].partition("@")
        owner, repo, file = rest.split("/", 2)
        token = os.environ.get("HF_TOKEN", "").strip()
        if not token:
            try:
                token = (Path.home() / ".cache" / "huggingface" / "token").read_text().strip()
            except OSError:
                token = ""
        headers = {"Authorization": f"Bearer {token}"} if token else {}
        return (f"https://huggingface.co/{owner}/{repo}/resolve/{urllib.parse.quote(rev or 'main')}/"
                f"{urllib.parse.quote(file)}", headers)
    return url, {}


class _NoAuthAcrossHosts(urllib.request.HTTPRedirectHandler):
    """The Hub redirects to a storage host: the token stays with the Hub, and never goes over plain HTTP."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        new = super().redirect_request(req, fp, code, msg, headers, newurl)
        old_u, new_u = urllib.parse.urlsplit(req.full_url), urllib.parse.urlsplit(newurl)
        if new is not None and (new_u.scheme.lower() != "https" or new_u.netloc.lower() != old_u.netloc.lower()):
            new.remove_header("Authorization")
        return new


def _local_path(url: str) -> Path | None:
    if url.startswith("file://"):
        return Path(urllib.request.url2pathname(urllib.parse.urlsplit(url).path))
    if "://" not in url:
        return Path(url).expanduser()
    return None


def part_path(url: str, dest: Path) -> Path:
    """The partial download of ``dest`` from this source: one per source, so a resume never joins two sources."""
    tag = hashlib.sha256(redact(url).encode()).hexdigest()[:10]
    return dest.with_name(f"{dest.name}.{tag}.part")


def download(url: str, dest: Path, quiet: bool = False) -> None:
    """To ``dest`` through a partial file of this source, resuming a broken download where the server allows it."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = part_path(url, dest)
    local = _local_path(url)
    if local is not None:
        if not local.is_file():
            raise FileNotFoundError(str(local))
        shutil.copyfile(local, part)
        part.replace(dest)
        return
    real, headers = source_url(url)
    have = part.stat().st_size if part.exists() else 0
    opener = urllib.request.build_opener(_NoAuthAcrossHosts)
    req = urllib.request.Request(real, headers={**headers, "Range": f"bytes={have}-"} if have else headers)
    try:
        r = opener.open(req, timeout=60)
    except urllib.error.HTTPError as e:
        if e.code != 416 or not have:
            raise
        part.unlink()  # the part is longer than the file there: start over
        have = 0
        r = opener.open(urllib.request.Request(real, headers=headers), timeout=60)
    with r:
        # resume only on a 206 that starts where the part ends; anything else starts over
        if have and not (r.status == 206 and (r.headers.get("Content-Range") or "").startswith(f"bytes {have}-")):
            have = 0
        total = int(r.headers.get("Content-Length") or 0) + have
        done, last = have, -1
        with part.open("ab" if have else "wb") as f:
            while chunk := r.read(CHUNK):
                f.write(chunk)
                done += len(chunk)
                pct = int(done * 100 / total) if total else -1
                if not quiet and pct != last and pct % 5 == 0:
                    print(f"  {dest.name}: {pct}% of {total / 1e9:.2f} GB", file=sys.stderr, flush=True)
                    last = pct
    if r.headers.get("Content-Length") and done < total:  # the connection dropped: the part stays for a resume
        raise ConnectionError(f"{dest.name}: download broke off at {done} of {total} bytes; run fetch again to resume")
    part.replace(dest)


def fetch(name: str | None = None, mirror: str | None = None, quiet: bool = False) -> list[FileSpec]:
    """Every file of the translator, downloaded if missing, each checked against its sha256. Raises on a file that
    cannot be had or does not match; a file without a sha256 in the manifest is used with a warning."""
    name, entry = translator_entry(name)
    mirror = mirror if mirror is not None else os.environ.get("CSS_MODELS_MIRROR", "").strip()
    specs = files_of(entry)
    for spec in specs:
        st = state(spec)
        if st == "corrupt":
            print(f"{spec.name}: sha256 does not match the manifest, downloading it again", file=sys.stderr)
            spec.path.unlink()
            st = "missing"
        if st == "missing":
            extra = local_sources()
            sources = [s for s in (mirror and mirror.rstrip("/") + "/" + spec.name, extra.get(spec.name), spec.url) if s]
            if not sources:
                raise SystemExit(f"{spec.name} is not in {models_dir()} and the manifest has no url for it yet: "
                                 f"for the base model run `bash src/translation/models/build_base.sh`; otherwise "
                                 f"run `models upload` or `models pin` on the computer that has it, or set "
                                 f"CSS_MODELS_MIRROR, or copy it into {models_dir()}")
            errors = []
            for src in sources:  # each source's file is checked before it counts: a stale mirror is not the end
                try:
                    if not quiet:
                        print(f"fetching {spec.name} from {redact(src)}", file=sys.stderr)
                    download(src, spec.path, quiet)
                except Exception as e:
                    errors.append(f"{redact(src)}: {type(e).__name__}")
                    continue
                st = state(spec)
                if st != "corrupt":
                    break
                errors.append(f"{redact(src)}: sha256 does not match the manifest")
                spec.path.unlink()
            else:
                raise SystemExit(f"{spec.name}: no source gave the right file ({'; '.join(errors)})")
            if errors and not quiet:
                print(f"  after: {'; '.join(errors)}", file=sys.stderr)
        if st == "unpinned" and not quiet:
            print(f"WARNING {spec.name} has no sha256 in the manifest: run `models pin` so others can check it",
                  file=sys.stderr)
    return specs


# ---------------------------------------------------------------- serving

def llama_server_binary() -> str:
    b = os.environ.get("LLAMA_SERVER", "").strip()
    if b:
        return b
    for cand in ("llama-server", "llama-server.exe"):
        if found := shutil.which(cand):
            return found
    raise SystemExit("llama-server not found: install llama.cpp (a CUDA build for the GPU) and put llama-server on "
                     "the PATH, or set LLAMA_SERVER to its path")


def server_argv(name: str | None = None, host: str | None = None, port: int | None = None,
                binary: str | None = None) -> list[str]:
    name, entry = translator_entry(name)
    by_role = {s.role: s for s in files_of(entry)}
    cfg = entry.get("server", {})
    argv = [binary or llama_server_binary(), "-m", str(by_role["base"].path)]
    if "lora" in by_role:
        argv += ["--lora", str(by_role["lora"].path)]
    host = host or os.environ.get("TRANSLATOR_HOST", "").strip() or "127.0.0.1"
    port = port or int(os.environ.get("TRANSLATOR_PORT", "").strip() or cfg.get("port", 8091))
    argv += ["-ngl", str(cfg.get("gpu_layers", 99)), "-c", str(cfg.get("ctx", 4096)),
             "-np", str(cfg.get("parallel", 4)), "--host", host, "--port", str(port)]
    if key := os.environ.get("TRANSLATOR_API_KEY", "").strip():
        argv += ["--api-key", key]  # behind a public tunnel: every request but /health needs this bearer token
    return argv


# ---------------------------------------------------------------- publishing

def pin(name: str, files: dict[str, str], url_prefix: str | None = None, urls: dict[str, str] | None = None) -> dict:
    """Writes size and sha256 of local files into the manifest (and their url), so every other computer can fetch
    and check them. ``files``: role -> local path; the file's name in the manifest becomes the local file's name."""
    data = load_manifest()
    name, entry = translator_entry(name, data)
    for role, local in files.items():
        p = Path(local).expanduser()
        if role not in entry["files"]:
            raise SystemExit(f"{name} has no file {role!r}; it has {sorted(entry['files'])}")
        f = entry["files"][role]
        f["name"] = p.name
        f["bytes"] = p.stat().st_size
        f["sha256"] = sha256_of(p)
        if urls and role in urls:
            f["url"] = urls[role]
        elif url_prefix:
            f["url"] = url_prefix.rstrip("/") + "/" + p.name
        print(f"{role}: {p.name}  {f['bytes'] / 1e9:.2f} GB  sha256 {f['sha256']}")
    save_manifest(data)
    return entry


def upload(name: str, repo: str, files: dict[str, str], public: bool = False) -> None:
    """To a Hugging Face model repo (private unless ``public``), then ``pin`` with hf:// urls."""
    try:
        from huggingface_hub import HfApi
    except ImportError:
        raise SystemExit("needs huggingface_hub: pip install huggingface_hub (and `hf auth login` or HF_TOKEN)")
    api = HfApi(token=os.environ.get("HF_TOKEN") or None)
    api.create_repo(repo, repo_type="model", private=not public, exist_ok=True)
    urls = {}
    for role, local in files.items():
        p = Path(local).expanduser()
        print(f"uploading {p.name} ({p.stat().st_size / 1e9:.2f} GB) to {repo}", file=sys.stderr)
        api.upload_file(path_or_fileobj=str(p), path_in_repo=p.name, repo_id=repo, repo_type="model")
        urls[role] = f"hf://{repo}/{p.name}"
    pin(name, files, urls=urls)


# ---------------------------------------------------------------- command line

def _status(name: str | None) -> None:
    data = load_manifest()
    names = [name] if name else list(data.get("translators", {}))
    print(f"manifest {manifest_path()}\nweights  {models_dir()}")
    for n in names:
        n, entry = translator_entry(n, data)
        print(f"\n{n}{'  (default)' if n == data.get('default_translator') else ''}  prompt={entry.get('prompt')}")
        for spec in files_of(entry):
            print(f"  {spec.role:5} {spec.name:40} {state(spec):9} url={redact(spec.url)}")
    url = os.environ.get("TRANSLATOR_URL", "").strip()
    if url:
        from .server_translator import LlamaServerTranslator
        tr = LlamaServerTranslator(url)
        h = tr.health()
        lora = ""
        if h == "ok":
            try:
                names = ",".join(Path(a.get("path", "")).name for a in tr.adapters() if a.get("scale", 1))
                lora = f"  lora={names or 'NONE (base model only)'}"
            except Exception as e:
                lora = "  key: WRONG OR MISSING (set TRANSLATOR_API_KEY)" if "401" in str(e) else ""
        print(f"\nserver   {url}: {h}{lora}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m dialect_voice.models", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("status")
    s.add_argument("name", nargs="?")
    s = sub.add_parser("fetch")
    s.add_argument("name", nargs="?")
    s.add_argument("--mirror", default=None, help="base URL or folder tried first (CSS_MODELS_MIRROR)")
    s = sub.add_parser("serve")
    s.add_argument("name", nargs="?")
    s.add_argument("--host")
    s.add_argument("--port", type=int)
    s.add_argument("--argv", action="store_true", help="print the command, one argument per line, start nothing")
    s.add_argument("--no-fetch", action="store_true")
    for cmd in ("pin", "upload"):
        s = sub.add_parser(cmd)
        s.add_argument("name")
        s.add_argument("--base", required=True, help="local base GGUF")
        s.add_argument("--lora", help="local LoRA GGUF")
        if cmd == "pin":
            s.add_argument("--url-prefix", help="where the files will be, e.g. https://storage.googleapis.com/BUCKET/DIR")
        else:
            s.add_argument("--repo", required=True, help="Hugging Face model repo, OWNER/NAME")
            s.add_argument("--public", action="store_true", help="a public repo (default: private)")
    a = ap.parse_args(argv)

    if a.cmd == "status":
        _status(a.name)
    elif a.cmd == "fetch":
        for spec in fetch(a.name, a.mirror):
            print(spec.path)
    elif a.cmd == "serve":
        if not a.no_fetch:
            fetch(a.name, quiet=a.argv)
        cmd = server_argv(a.name, a.host, a.port)
        if a.argv:
            print("\n".join(cmd))
            return 0
        print(" ".join(cmd), file=sys.stderr)
        if os.name == "nt":
            return subprocess.call(cmd)
        os.execvp(cmd[0], cmd)  # the server takes this process's place: stopping it stops the server
    else:
        files = {"base": a.base, **({"lora": a.lora} if a.lora else {})}
        if a.cmd == "pin":
            pin(a.name, files, a.url_prefix)
        else:
            upload(a.name, a.repo, files, a.public)
    return 0


if __name__ == "__main__":
    sys.exit(main())
