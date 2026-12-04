"""Scenario files (YAML). A file holds one scenario or `scenarios: [...]`.

```yaml
id: lea-next-bill
family: profile-next-bill        # paraphrases / variants share a family (held-out split is by family)
source: "legal-rules.md; synthesis.md test vector"
lang: de                         # SessionStart.lang
dialect: bs                      # SessionStart.dialect (output is translated -> adds translator latency)
profile: lea                     # SessionStart.profile_token (None = anonymous)
now: "2026-12-04T10:00:00"       # frozen clock, Europe/Zurich
stt: whisper_ch                  # default STT profile for all turns (see stt_sim.SttProfile)
rate_wps: 2.5                    # caller speaking rate
faults: [{kind: error, status: 429, calls: [1]}]
secrets: ["756.1234.5678.97"]    # synthetic identifiers the caller says; must never reach the LLM
steps:
  - speak: "Ich habe eine neue Rechnung über 1400 Franken. Wie viel muss ich zahlen?"
    expect:
      behaviour: calculate
      calc: {bill: 1400, from_profile: true}
  - speak: "mhm"
    when: {during: prev, after_words: 6}   # barge-in / backchannel trigger on the previous turn's audio
    backchannel: true
  - ui: {action: detail_level, payload: {level: simple}}
  - wait: 3000                    # caller silent (ms)
  - clock: "2026-12-31T23:30:00"
```

`when` (default `{after: done}`: the bot has finished the turn and stopped speaking):
  - `{after: done, gap_ms: 800}`
  - `{after: final, delay_ms: 300}`  caller adds something right after their own final
  - `{during: prev, after_words: N}` or `{during: prev, at_word: "Selbstbehalt"}` or `{during: prev, after_ms: N}`
    (counted on the previous turn's audio as the caller hears it)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

SCENARIO_DIR = Path(__file__).resolve().parent / "scenarios"
HELDOUT_DIR = SCENARIO_DIR / "heldout"
VALIDATION_DIR = SCENARIO_DIR / "validation"
# Splits (by directory):
#   train       everything else under scenarios/ (hand-written + generated): tune on these
#   validation  the 10 official CSS cases and the bench variants derived from them: measure, never tune
#   heldout     new families written by the lab: final check only
SPLITS = ("train", "validation", "heldout")


def split_of(p: Path) -> str:
    if "heldout" in p.parts:
        return "heldout"
    if "validation" in p.parts:
        return "validation"
    return "train"


@dataclass
class Step:
    kind: str  # speak | ui | wait | clock
    text: str = ""
    when: dict[str, Any] = field(default_factory=lambda: {"after": "done"})
    backchannel: bool = False
    stt: Any = None
    rate_wps: float | None = None
    expect: dict[str, Any] = field(default_factory=dict)
    ui: dict[str, Any] = field(default_factory=dict)
    wait_ms: int = 0
    clock: str = ""
    label: str = ""


@dataclass
class Scenario:
    id: str
    steps: list[Step]
    family: str = ""
    source: str = ""
    tags: list[str] = field(default_factory=list)
    lang: str = "de"
    dialect: str | None = None
    profile: str | None = None
    consent: bool = True
    now: str = "2026-12-04T10:00:00"
    stt: Any = None
    rate_wps: float = 2.5
    faults: list[dict[str, Any]] = field(default_factory=list)
    secrets: list[str] = field(default_factory=list)
    knowledge_exclude: list[str] = field(default_factory=list)
    config: dict[str, Any] = field(default_factory=dict)  # SessionConfig fields
    split: str = "train"
    path: str = ""
    notes: str = ""

    def speak_steps(self) -> list[Step]:
        return [s for s in self.steps if s.kind == "speak"]


def _step(d: dict[str, Any]) -> Step:
    if "speak" in d:
        return Step("speak", text=str(d["speak"]), when=d.get("when") or {"after": "done"},
                    backchannel=bool(d.get("backchannel")), stt=d.get("stt"), rate_wps=d.get("rate_wps"),
                    expect=d.get("expect") or {}, label=d.get("label", ""))
    if "ui" in d:
        return Step("ui", ui=d["ui"], when=d.get("when") or {"after": "done"}, expect=d.get("expect") or {})
    if "wait" in d:
        return Step("wait", wait_ms=int(d["wait"]))
    if "clock" in d:
        return Step("clock", clock=str(d["clock"]))
    raise ValueError(f"unknown step {d}")


def from_dict(d: dict[str, Any], *, split: str = "train", path: str = "") -> Scenario:
    steps = [_step(s) for s in d["steps"]]
    known = {k: d[k] for k in ("family", "source", "tags", "lang", "dialect", "profile", "consent", "now", "stt",
                               "rate_wps", "faults", "secrets", "knowledge_exclude", "config", "notes") if k in d}
    sc = Scenario(id=str(d["id"]), steps=steps, split=d.get("split", split), path=path, **known)
    if not sc.family:
        sc.family = sc.id
    return sc


def load_file(p: Path, split: str | None = None) -> list[Scenario]:
    data = yaml.safe_load(p.read_text(encoding="utf-8"))
    if split is None:
        split = split_of(p)
    items = data["scenarios"] if isinstance(data, dict) and "scenarios" in data else [data]
    defaults = data.get("defaults", {}) if isinstance(data, dict) else {}
    return [from_dict({**defaults, **d}, split=split, path=str(p)) for d in items]


def load(paths: list[str] | None = None, *, splits: list[str] | tuple[str, ...] = ("train",),
         include_heldout: bool = False, ids: list[str] | None = None, tags: list[str] | None = None) -> list[Scenario]:
    """Load scenarios. Without paths: the files of the given splits (default: train only)."""
    files: list[Path] = []
    if include_heldout:
        splits = SPLITS
    if paths:
        for p in map(Path, paths):
            files += sorted(p.rglob("*.yaml")) if p.is_dir() else [p]
    else:
        files = sorted(f for f in SCENARIO_DIR.rglob("*.yaml") if split_of(f) in splits)
    out: list[Scenario] = []
    for f in files:
        out += load_file(f)
    seen: set[str] = set()
    for s in out:
        if s.id in seen:
            raise ValueError(f"duplicate scenario id {s.id}")
        seen.add(s.id)
    if ids:
        out = [s for s in out if s.id in ids or any(s.id.startswith(i.rstrip("*")) for i in ids if i.endswith("*"))]
    if tags:
        out = [s for s in out if set(tags) & set(s.tags)]
    return out
