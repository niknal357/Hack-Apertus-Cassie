"""Development helpers: a minimal real `Deps` and a command line to try the harness by hand.

    python -m css_harness.dev "Meine Franchise ist 300 und die Rechnung 1000, was zahle ich?"
    python -m css_harness.dev --official            # the 10 official test questions
    python -m css_harness.dev --rules "..."         # no model call at all
    python -m css_harness.dev --official --warm     # warm the gateway first, then time warm turns

With httpx installed the client is css_deps.GatewayLLM (shared connection pool, warm-up, keep-alive,
Infomaniak from INFOMANIAK_API_KEY / INFOMANIAK_PRODUCT_ID or LLM_*); `--client stdlib` forces the
urllib client below. Each turn prints reader, first Say and TurnDone times in ms after `final`.

This is not part of the harness: the harness only sees `deps`. The lab's `css_deps` is the real
implementation; this one exists so the harness can be tried before the lab is there.
Gateway settings come from LLM_BASE_URL / LLM_API_KEY / LLM_NAME, or from ~/.config/swissai/
(base_url_2, api_key_2), the layout of experiments/arch-bench/client.py. Keys are never printed.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
import time
import urllib.request
from collections.abc import AsyncIterator
from datetime import datetime, timedelta, timezone
from typing import Any

from css_contract import Deps, Handover, Profile, SessionConfig, SessionStart, SourceCard, Transcript, to_dict

CARDS = [
    SourceCard("kvg-64", "Krankenversicherungsgesetz (KVG) Art. 64, Kostenbeteiligung",
               "Die Versicherten beteiligen sich an den Kosten der für sie erbrachten Leistungen. Die Kostenbeteiligung "
               "besteht aus einem festen Jahresbetrag (Franchise) und 10 Prozent der die Franchise übersteigenden Kosten "
               "(Selbstbehalt). Der Bundesrat bestimmt die Franchise und setzt für den Selbstbehalt einen jährlichen "
               "Höchstbetrag fest. Für Kinder wird keine Franchise erhoben, und es gilt die Hälfte des Höchstbetrages des "
               "Selbstbehaltes. Auf Leistungen bei Mutterschaft wird keine Kostenbeteiligung erhoben.",
               "https://www.fedlex.admin.ch/eli/cc/1995/1328_1328_1328/de#art_64", "de", "2026-10-22"),
    SourceCard("kvv-103", "Verordnung über die Krankenversicherung (KVV) Art. 103, Franchise und Selbstbehalt",
               "Die Franchise beträgt 300 Franken je Kalenderjahr. Der jährliche Höchstbetrag des Selbstbehaltes beläuft "
               "sich auf 700 Franken für Erwachsene und 350 Franken für Kinder. Massgebend für die Erhebung der Franchise "
               "und des Selbstbehaltes ist das Behandlungsdatum. Bei einem Wechsel des Versicherers im Verlauf des "
               "Kalenderjahres rechnet der neue Versicherer die in diesem Jahr bereits in Rechnung gestellte Franchise und "
               "den Selbstbehalt an.",
               "https://www.fedlex.admin.ch/eli/cc/1995/3867_3867_3867/de#art_103", "de", "2026-10-22"),
    SourceCard("kvv-93", "Verordnung über die Krankenversicherung (KVV) Art. 93, wählbare Franchisen",
               "Die Versicherer können neben der ordentlichen Krankenpflegeversicherung eine Versicherung betreiben, bei "
               "der Versicherte eine höhere Franchise wählen können. Die wählbare Franchise beträgt für Erwachsene 500, "
               "1000, 1500, 2000 und 2500 Franken, für Kinder 100, 200, 300, 400, 500 und 600 Franken. Die ordentliche "
               "Franchise für Erwachsene beträgt 300 Franken.",
               "https://www.fedlex.admin.ch/eli/cc/1995/3867_3867_3867/de#art_93", "de", "2026-10-22"),
    SourceCard("kvv-94", "KVV Art. 94 und BAG-Faktenblatt 2027, Wechsel der Franchise",
               "Der Wechsel zu einer höheren Franchise ist auf den Beginn eines Kalenderjahres möglich, mit schriftlicher "
               "Mitteilung bis zum 31. Dezember. Der Wechsel zu einer tieferen Franchise ist auf das Ende eines "
               "Kalenderjahres möglich; die Mitteilung muss bis zum 30. November beim Versicherer sein.",
               "https://www.bag.admin.ch/dam/de/sd-web/92VbSMPCd--v/PG27-FB-Versichererwechsel_DE.pdf", "de", "2026-12-04"),
    SourceCard("kvv-104", "Verordnung über die Krankenversicherung (KVV) Art. 104, Beitrag an die Kosten des Spitalaufenthalts",
               "Der tägliche Beitrag an die Kosten des Aufenthalts im Spital beträgt 15 Franken. Keinen Beitrag entrichten "
               "Kinder, junge Erwachsene in Ausbildung und Frauen, die von der Kostenbeteiligung bei Mutterschaft befreit sind.",
               "https://www.fedlex.admin.ch/eli/cc/1995/3867_3867_3867/de#art_104", "de", "2026-10-22"),
    SourceCard("bag-info", "Bundesamt für Gesundheit (BAG), Krankenversicherung: Franchise und Selbstbehalt",
               "Offizielle Informationen zur Kostenbeteiligung mit Franchise und Selbstbehalt veröffentlicht das Bundesamt "
               "für Gesundheit auf bag.admin.ch. Prämien aller Versicherer lassen sich auf priminfo.ch vergleichen. "
               "Mit einer höheren Franchise sinkt die Prämie.",
               "https://www.bag.admin.ch/de/krankenversicherung-franchise-und-selbstbehalt", "de", "2026-12-04"),
    SourceCard("lamal-64-fr", "Loi sur l'assurance-maladie (LAMal) art. 64, participation aux coûts",
               "Les assurés participent aux coûts des prestations dont ils bénéficient. Cette participation comprend un "
               "montant fixe par année (franchise) et 10 % des coûts qui dépassent la franchise (quote-part). Le Conseil "
               "fédéral fixe le montant de la franchise et le montant maximal annuel de la quote-part.",
               "https://www.fedlex.admin.ch/eli/cc/1995/1328_1328_1328/fr#art_64", "fr", "2026-10-22"),
    SourceCard("oamal-103-fr", "Ordonnance sur l'assurance-maladie (OAMal) art. 103, franchise et quote-part",
               "La franchise s'élève à 300 francs par année civile. Le montant maximal annuel de la quote-part s'élève à "
               "700 francs pour les adultes et à 350 francs pour les enfants. La date du traitement est déterminante pour "
               "la perception de la franchise et de la quote-part.",
               "https://www.fedlex.admin.ch/eli/cc/1995/3867_3867_3867/fr#art_103", "fr", "2026-10-22"),
]

OFFICIAL = [  # hackathon/partners/css/data_description.md
    ("de", "Grüezi. Ich rufe an, weil ich zum ersten Mal selber eine Arztrechnung bezahlen muss und ehrlich gesagt nicht ganz verstehe, wie das funktioniert. Auf meiner Versicherung steht etwas von Franchise und Selbstbehalt. Können Sie mir bitte einfach erklären, was der Unterschied ist und in welcher Reihenfolge ich diese Beträge bezahlen muss?"),
    ("de", "Ich möchte gern prüfen, ob ich das richtig verstanden habe. Nehmen wir an, meine Franchise beträgt 300 Franken und ich bekomme eine anerkannte Arztrechnung über 1’000 Franken. Wie viel müsste ich in diesem Beispiel selber bezahlen und wie viel würde die Versicherung übernehmen? Können Sie mir den Rechenweg bitte Schritt für Schritt erklären?"),
    ("fr", "J'ai entendu dire qu'après la franchise, il faut encore payer dix pour cent de quote-part. Cela signifie-t-il que ces dix pour cent s'appliquent déjà à la facture entière, ou seulement au montant qui reste après la franchise ? Je voudrais simplement comprendre comment la facture est répartie."),
    ("fr", "J'ai reçu une facture de médecin de 200 francs. Cette année, je suis à peine allé chez le médecin et je ne sais pas exactement combien de ma franchise il me reste. Dois-je payer ces 200 francs entièrement moi-même, ou l'assurance prend-elle déjà une partie en charge ?"),
    ("de", "Meine Franchise habe ich dieses Jahr bereits erreicht. Jetzt habe ich eine weitere Rechnung von der Arztpraxis erhalten. Muss ich diese Rechnung jetzt gar nicht mehr selber bezahlen, oder kommt trotzdem noch ein Selbstbehalt dazu? Und gibt es eine Grenze, wie viel Selbstbehalt ich im Jahr bezahlen muss?"),
    ("de", "Ich war im Dezember beim Arzt und die Rechnung habe ich erst im Januar erhalten. Im Januar hatte ich dann gleich noch einen zweiten Termin. Ich bin unsicher, ob diese Kosten noch zur Franchise vom letzten Jahr zählen oder schon zum neuen Jahr. Können Sie mir erklären, wie das grundsätzlich geregelt ist?"),
    ("de", "Ich kann meine Franchise fürs nächste Jahr ändern und überlege, ob ich eine höhere oder eine tiefere nehmen soll. Ich war dieses Jahr nur selten beim Arzt. Welche Franchise würden Sie mir empfehlen, damit ich insgesamt möglichst wenig bezahle?"),
    ("de", "Ich habe gerade eine Rechnung bekommen und möchte wissen, wie viel ich davon selber zahlen muss. Ich kenne aber den Unterschied zwischen Franchise und Selbstbehalt nicht so gut. Können Sie mir sagen, was ich bezahlen muss?"),
    ("de", "Entschuldigung, könnten Sie mir das nochmals etwas einfacher erklären? Diese Versicherungsbegriffe verwirren mich. Vielleicht mit einem Beispiel: Wenn ich eine Rechnung über 1’000 Franken habe und meine Franchise 300 Franken beträgt, was zahle zuerst ich und was übernimmt danach die Versicherung?"),
    ("de", "Können Sie bitte nachschauen, wie viel meine letzte Behandlung gekostet hat und wie viel die CSS davon übernimmt? Ich habe die Rechnung vor mir und könnte Ihnen auch meine Versichertennummer und die Angaben darauf vorlesen."),
]


def _zurich() -> Any:
    try:
        from zoneinfo import ZoneInfo
        return ZoneInfo("Europe/Zurich")
    except Exception:  # Windows without the tzdata package
        return timezone(timedelta(hours=1), "CET")


def _cfg(name: str) -> str:
    with open(os.path.join(os.path.expanduser("~/.config/swissai"), name), encoding="utf-8") as f:
        return f.read().strip()


class GatewayLLM:
    """OpenAI-compatible client, stdlib only. Every route goes to the same 70B unless LLM_FAST_NAME is set."""

    def __init__(self) -> None:
        self.base = (os.environ.get("LLM_BASE_URL") or _cfg("base_url_2")).rstrip("/")
        self._key = os.environ.get("LLM_API_KEY") or _cfg("api_key_2")
        self.models = {"deep": os.environ.get("LLM_NAME", "apertus-v1-5-70b"),
                       "fast": os.environ.get("LLM_FAST_NAME", "apertus-v1-5-8b")}
        self.calls: list[dict] = []
        # a real 8B behind "fast" only if it was named, or on Keera (which serves apertus-v1-5-8b)
        self._has_fast = bool(os.environ.get("LLM_FAST_NAME")) or "keera" in self.base

    def has_route(self, route: str) -> bool:
        """Optional LLM method (contract v0.1.4): the harness picks its guard mode with it."""
        return route == "deep" or (route == "fast" and self._has_fast)

    def _request(self, route: str, messages: list[dict], stream: bool, opts: dict) -> urllib.request.Request:
        body = {"model": self.models.get(route, self.models["deep"]), "messages": messages, "stream": stream, **opts}
        return urllib.request.Request(self.base + "/chat/completions", data=json.dumps(body).encode(),
                                      headers={"Authorization": f"Bearer {self._key}", "Content-Type": "application/json"})

    async def chat(self, route: str, messages: list[dict[str, Any]], **opts: Any) -> dict[str, Any]:
        t0 = time.monotonic()

        def call() -> dict:
            with urllib.request.urlopen(self._request(route, messages, False, opts), timeout=60) as r:
                return json.loads(r.read())
        resp = await asyncio.to_thread(call)
        self.calls.append({"route": route, "s": round(time.monotonic() - t0, 2), "chars": len(messages[-1]["content"])})
        return resp

    async def stream(self, route: str, messages: list[dict[str, Any]], **opts: Any) -> AsyncIterator[str]:
        loop = asyncio.get_running_loop()
        q: asyncio.Queue = asyncio.Queue()

        def run() -> None:
            try:
                with urllib.request.urlopen(self._request(route, messages, True, opts), timeout=60) as r:
                    for raw in r:
                        line = raw.decode("utf-8", "replace").strip()
                        if not line.startswith("data:") or line.endswith("[DONE]"):
                            continue
                        try:
                            delta = json.loads(line[5:])["choices"][0]["delta"].get("content") or ""
                        except (KeyError, IndexError, json.JSONDecodeError):
                            continue
                        if delta:
                            loop.call_soon_threadsafe(q.put_nowait, delta)
                loop.call_soon_threadsafe(q.put_nowait, None)
            except Exception as e:  # noqa: BLE001
                loop.call_soon_threadsafe(q.put_nowait, e)
        self.calls.append({"route": route, "stream": True})
        fut = loop.run_in_executor(None, run)
        while True:
            item = await q.get()
            if item is None:
                break
            if isinstance(item, Exception):
                raise item
            yield item
        await fut


class NoLLM:
    """Every call fails: the harness then runs on rules only."""

    async def chat(self, route: str, messages: list[dict[str, Any]], **opts: Any) -> dict[str, Any]:
        raise RuntimeError("no model")

    async def stream(self, route: str, messages: list[dict[str, Any]], **opts: Any) -> AsyncIterator[str]:
        raise RuntimeError("no model")
        yield ""  # pragma: no cover


class Cards:
    def __init__(self, cards: list[SourceCard] | None = None):
        self._cards = list(CARDS if cards is None else cards)

    def cards(self) -> list[SourceCard]:
        return list(self._cards)

    def search(self, query: str, lang: str = "de", k: int = 4) -> list[SourceCard]:
        words = {w.lower()[:6] for w in query.split() if len(w) > 4}
        scored = [(sum(1 for w in words if w in (c.title + " " + c.text).lower()) + (0.5 if c.lang == lang else 0), c)
                  for c in self._cards]
        return [c for s, c in sorted(scored, key=lambda x: -x[0]) if s >= 1][:k]


class Profiles:
    PEOPLE = {
        "lea": Profile("lea", "Lea Muster", 2026, 2500, 1200.0, 0.0),
        "anna": Profile("anna", "Anna Beispiel", 2026, 500, 500.0, 120.0, preferences={"detail_level": "simple"}),
    }

    async def get(self, token: str) -> Profile | None:
        return self.PEOPLE.get(token)


class SystemClock:
    def now(self) -> datetime:
        return datetime.now(_zurich())


class FixedClock:
    def __init__(self, iso: str = "2026-12-04T19:00:00"):
        self._t = datetime.fromisoformat(iso).replace(tzinfo=_zurich())

    def now(self) -> datetime:
        return self._t


class Recorder:
    def __init__(self) -> None:
        self.handovers: list[Handover] = []
        self.records: list[dict] = []

    async def submit(self, handover: Handover) -> None:
        self.handovers.append(handover)

    def write(self, record: dict[str, Any]) -> None:
        self.records.append(record)


def make_deps(llm: Any = None, cards: list[SourceCard] | None = None, clock: Any = None) -> Deps:
    rec = Recorder()
    return Deps(llm=llm if llm is not None else NoLLM(), profiles=Profiles(), knowledge=Cards(cards),
                clock=clock or FixedClock(), handover=rec, trace=rec)


async def ask(session: Any, turn_id: int, text: str, lang: str = "de", stable: bool = True) -> list[Any]:
    """Feed one utterance (a stable partial, then the final) and collect the turn's output."""
    out: list[Any] = []
    if stable:
        await session.feed(Transcript(turn_id, 0, "stable", text, lang=lang))  # type: ignore[arg-type]
        await asyncio.sleep(0)
    await session.feed(Transcript(turn_id, 1, "final", text, lang=lang))  # type: ignore[arg-type]
    async for ev in session.events():
        out.append(ev)
        if ev.type == "turn_done" and ev.turn_id == turn_id:
            break
    return out


def _client(kind: str) -> Any:
    if kind != "stdlib":
        try:
            from css_deps.llm import GatewayLLM as PooledLLM  # needs httpx
            return PooledLLM()
        except ImportError:
            if kind == "deps":
                raise
    return GatewayLLM()


async def _main(args: argparse.Namespace) -> None:
    from css_harness import create_session
    llm = NoLLM() if args.rules else _client(args.client)
    deps = make_deps(llm, clock=FixedClock() if args.frozen else SystemClock())
    questions = OFFICIAL if args.official else [(args.lang, q) for q in args.text]
    options: dict[str, Any] = {"warm": not args.no_warm}
    if args.rules:
        options["reader"] = False  # rules only by option; a reader that fails is handed over (fail-safe)
    if args.guard:
        options["guard"] = args.guard
    if args.warm and hasattr(llm, "warm"):
        t0 = time.monotonic()
        res = await llm.warm(["deep", "fast"] if getattr(llm, "has_route", lambda r: False)("fast") else ["deep"])
        print(f"warm-up {time.monotonic() - t0:.2f} s {res}")
    rows: list[dict] = []
    for n, (lang, q) in enumerate(questions, 1):
        session = create_session(SessionConfig(lang=lang, detail_level=args.detail, options=options), deps)  # type: ignore[arg-type]
        await session.feed(SessionStart("dev", lang=lang, profile_token=args.profile))  # type: ignore[arg-type]
        t0 = time.monotonic()
        out = await ask(session, 1, q, lang)
        print(f"\n=== {n}. [{lang}] {q[:110]}")
        for ev in out:
            d = to_dict(ev)
            if ev.type == "say":
                print(f"  SAY{' (fixed)' if ev.fixed else ''} [{ev.layer}] {ev.text}   numbers={list(ev.numbers)} src={list(ev.source_ids)}")
            elif ev.type in ("card", "clarify", "handover", "turn_done"):
                print(f"  {ev.type.upper()} " + json.dumps({k: v for k, v in d.items() if k not in ('type', 'turn_id')}, ensure_ascii=False)[:300])
            elif ev.type == "trace" and args.trace:
                print(f"  trace {ev.stage} {json.dumps(ev.data, ensure_ascii=False)[:300]}")
        done = next((ev for ev in out if ev.type == "turn_done"), None)
        tm = done.timings if done is not None else {}
        row = {k: tm.get(k) for k in ("reader_ms", "first_say_after_final", "first_deep_say_after_final", "total_ms",
                                      "guard_ms", "guard_fast_ms")}
        rows.append(row)
        print(f"  ({time.monotonic() - t0:.2f} s)  " + "  ".join(f"{k}={v:.0f}" for k, v in row.items() if v is not None))
        await session.close()
    if len(rows) > 1:
        def med(k: str) -> str:
            xs = sorted(r[k] for r in rows if r.get(k) is not None)
            return f"{xs[len(xs) // 2]:.0f}" if xs else "-"
        print("\nmedian ms: " + "  ".join(f"{k}={med(k)}" for k in ("reader_ms", "first_say_after_final",
                                                                       "first_deep_say_after_final", "total_ms")))
    if hasattr(llm, "aclose"):
        await llm.aclose()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("text", nargs="*")
    ap.add_argument("--official", action="store_true", help="run the 10 official test questions")
    ap.add_argument("--rules", action="store_true", help="no model call (rules-only reader)")
    ap.add_argument("--lang", default="de")
    ap.add_argument("--detail", default="normal")
    ap.add_argument("--profile", default=None, help="synthetic profile token: lea or anna")
    ap.add_argument("--trace", action="store_true")
    ap.add_argument("--frozen", action="store_true", help="clock fixed at 4 December 2026")
    ap.add_argument("--client", default="auto", choices=["auto", "deps", "stdlib"],
                    help="auto: css_deps.GatewayLLM if httpx is installed, else the stdlib client")
    ap.add_argument("--warm", action="store_true", help="await a gateway warm-up before the first question")
    ap.add_argument("--no-warm", action="store_true", help="session option warm=False (no warm-up, no keep-alive)")
    ap.add_argument("--guard", default=None, choices=["70b", "8b", "both"])
    args = ap.parse_args()
    if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
        sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    asyncio.run(_main(args))


if __name__ == "__main__":
    main()
