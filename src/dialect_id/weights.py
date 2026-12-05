"""Where the classifier's weights come from.

- The phoneme recogniser (front end, ``facebook/wav2vec2-xlsr-53-espeak-cv-ft``, Apache-2.0, 1.26 GB) is loaded by
  ``transformers`` from the Hugging Face cache at the revision pinned in the manifest.
- Our head (``dialect-id-v5.npz`` + ``.json``, 2.8 MB) is in this repository, in ``dialect_id/models/``:
  covered by the repository's Apache-2.0 licence. ``translation/models/manifest.json`` (section ``dialect_id``) names the files
  with sha256; ``repo:<path>`` is read in place (checked, not copied). Other sources (``git:<commit>:<path>``, a
  mirror, ``sources.local.json``, hf://, https://, paths) are fetched into ``CSS_MODELS_DIR``
  (default ``~/.cache/css-voicebot/models``) with the translator's tool (``dialect_voice.models``).
"""
from __future__ import annotations

import os
import subprocess
import uuid
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_RUNTIME = ROOT / "translation" / "runtime"
if str(_RUNTIME) not in sys.path:
    sys.path.append(str(_RUNTIME))

from dialect_voice import models as _m  # noqa: E402  (the translator's weights tool, used read-only)

SECTION = "dialect_id"


@dataclass(frozen=True)
class FrontEnd:
    repo: str
    revision: str | None


@dataclass(frozen=True)
class Entry:
    name: str
    front_end: FrontEnd
    head: Path        # the .npz
    meta: Path        # the .json
    specs: tuple       # dialect_voice.models.FileSpec of the head files
    license: str


def file_path(spec) -> Path:
    """Where a head file is read: ``repo:<path>`` in this repository, anything else in ``CSS_MODELS_DIR``."""
    url = spec.url or ""
    if url.startswith("repo:"):
        rel = Path(url[5:])
        if rel.is_absolute() or ".." in rel.parts:
            raise ValueError(f"repo: path must stay inside the repository: {url!r}")
        return ROOT / rel
    return spec.path


def _state(spec) -> str:
    """missing | ok | unpinned | corrupt, at ``file_path``."""
    p = file_path(spec)
    if not p.is_file():
        return "missing"
    if not spec.sha256:
        return "unpinned"
    return "ok" if _m.checked_sha(p) == spec.sha256 else "corrupt"


def entry(name: str | None = None, data: dict | None = None) -> Entry:
    data = data or _m.load_manifest()
    sec = data.get(SECTION) or {}
    name = name or os.environ.get("DIALECT_ID_MODEL", "").strip() or sec.get("default")
    try:
        e = sec["models"][name]
    except (KeyError, TypeError):
        raise LookupError(f"no dialect-ID model {name!r} in {_m.manifest_path()} (section {SECTION!r})")
    specs = {s.role: s for s in _m.files_of(e)}
    fe = e["front_end"]
    return Entry(name=name, front_end=FrontEnd(fe["repo"], fe.get("revision")), head=file_path(specs["weights"]),
                 meta=file_path(specs["meta"]), specs=tuple(specs.values()), license=str(e.get("license", "")))


def _git_blob(url: str, dest: Path) -> None:
    """``git:<commit>:<path>``: the file as it is in that commit of this repository (fetch the branch first)."""
    rev = url[4:]
    part = dest.with_name(f"{dest.name}.{os.getpid()}.{uuid.uuid4().hex[:8]}.git.part")  # one per fetch: two starts never share it
    dest.parent.mkdir(parents=True, exist_ok=True)
    try:
        with part.open("wb") as f:
            r = subprocess.run(["git", "-C", str(ROOT), "cat-file", "blob", rev], stdout=f, stderr=subprocess.PIPE)
    except BaseException:  # no git, or stopped: no partial file left behind
        part.unlink(missing_ok=True)
        raise
    if r.returncode != 0:
        part.unlink(missing_ok=True)
        raise FileNotFoundError(f"{rev} is unavailable in this clone "
                                f"({r.stderr.decode(errors='replace').strip()[:200]})")
    part.replace(dest)


def state(name: str | None = None) -> dict[str, str]:
    """File name -> missing | ok | unpinned | corrupt."""
    return {s.name: _state(s) for s in entry(name).specs}


def fetch(name: str | None = None, quiet: bool = False) -> Entry:
    """The head's files, fetched if missing and checked against the manifest's sha256. Raises when none of the
    sources gives the right file. Sources in order: CSS_MODELS_MIRROR, sources.local.json, the manifest's url."""
    e = entry(name)
    mirror = os.environ.get("CSS_MODELS_MIRROR", "").strip()
    for spec in e.specs:
        if (spec.url or "").startswith("repo:"):  # in this repository: checked in place, never replaced
            st = _state(spec)
            if st in ("missing", "corrupt"):
                raise FileNotFoundError(f"{file_path(spec)}: {st} (this checkout's copy; git checkout -- {spec.url[5:]})")
            continue
        st = _m.state(spec)
        if st == "corrupt":
            spec.path.unlink()
            st = "missing"
        if st != "missing":
            continue
        sources = [s for s in (mirror and mirror.rstrip("/") + "/" + spec.name, _m.local_sources().get(spec.name),
                               spec.url) if s]
        errors = []
        for src in sources:
            try:
                if not quiet:
                    print(f"fetching {spec.name} from {_m.redact(src)}", file=sys.stderr)
                _git_blob(src, spec.path) if src.startswith("git:") else _m.download(src, spec.path, quiet)
            except Exception as ex:
                errors.append(f"{_m.redact(src)}: {type(ex).__name__}: {str(ex)[:200]}")
                continue
            if _m.state(spec) != "corrupt":
                break
            errors.append(f"{_m.redact(src)}: sha256 does not match the manifest")
            spec.path.unlink()
        else:
            raise FileNotFoundError(f"{spec.name}: no source gave the right file ({'; '.join(errors) or 'no source'})")
    return e
