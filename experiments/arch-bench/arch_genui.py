"""genui: the gen-UI demo architecture (/home/niknal/shitty-gen-ui/demo), ported for the shared bench.

Per turn the demo makes two Apertus calls in parallel (prompts and parameters copied from server.mjs):
  answer: <= 2 spoken sentences (T=0.3, max_tokens=120; the browser cuts after sentence 2)
  panel : UIDL lines that pick ONE graphic and pass the user's numbers (T=0.3, max_tokens=700)
The browser (index.html) then: parses the UIDL leniently, keeps a number only if it appears in the
conversation ("own" guard), computes every amount, draws one main graphic, appends a fixed spoken question
for the first missing number (or "already paid anything this year?" after a complete split), and drops
spoken sentences that mention "the graphic". Short replies (<= 8 words) to a question the assistant asked
are read in the browser with no model call (localTurn).

`answer` in the result = spoken text (as shown in the chat bubble) + one line of bracketed notes describing
the visible panel content that carries information (amounts, tiles, factors table, handover buttons, sources).

Approximations (see results/genui_REPORT.md):
  * the answer call is not aborted mid-stream; its full output (<= 120 tokens) is cut afterwards
    (same text; call latency slightly overstated);
  * the spoken question is derived from the FINAL panel (the browser may use a partial panel if the
    answer finishes first; lines arrive in order, so this rarely differs);
  * follow-up cases: the browser state from the previous turn (numbers, pending question) is rebuilt by
    running the history's user turn through this same port; the model calls of that prior turn are kept
    in extra['prior'] and not counted in calls/latency.

Usage: python3 arch_genui.py [--models 8b 70b] [--runs 3] [case_id ...]
"""
import argparse, datetime, json, re, sys, concurrent.futures as cf
from pathlib import Path
from common import llm, run, RESULTS

DEMO = Path("/home/niknal/shitty-gen-ui/demo")
PANEL_PREFIX = (DEMO / "panel_prompt.txt").read_text()

# ------------------------------------------------------------------ server.mjs (verbatim)
SOURCES = """S1 BAG – Kostenbeteiligung: Erwachsene zahlen die Franchise (CHF 300 bis 2500 pro Jahr), danach 10 % Selbstbehalt auf die Kosten über der Franchise, höchstens CHF 700 pro Jahr (Kinder: CHF 350).
S2 KVG Art. 64 / KVV Art. 103: Franchise und Selbstbehalt gelten pro Kalenderjahr. Massgebend ist das Behandlungsdatum, nicht das Rechnungsdatum.
S3 priminfo.admin.ch – offizieller Prämienrechner und Informationen zur Wahl der Franchise.
S4 CSS Kundendienst – persönliche Abrechnungen und Beratung (Telefon, myCSS)."""

ANSWER_SYSTEM = f"""Du bist ein Voicebot, der jungen Kundinnen und Kunden die Schweizer Grundversicherung erklärt (Franchise, Selbstbehalt, Jahresmaximum, Kalenderjahr). Deine Antwort wird vorgelesen. Neben ihr zeigt die App automatisch eine Grafik, die alle Beträge exakt berechnet, sowie die Quellen. Fehlt eine Zahl, stellt die App direkt nach deinem Satz die Rückfrage.

So antwortest du:
- HÖCHSTENS 2 kurze Sätze, zusammen unter 30 Wörtern. Gesprochene Sprache, kein Markdown, keine Aufzählungen, keine Einleitung. Siezen.
- Sag nur den einen Kernpunkt. Erwähne die Grafik nie (die Antwort wird vorgelesen).
- In der Sprache der Frage (Schweizerdeutsch → Hochdeutsch; Französisch → Französisch; Italienisch → Italienisch; Englisch → Englisch).
- RECHNE NIE SELBST. Nenne keine berechneten Beträge, Summen oder Prozentbeträge. Erkläre nur das Prinzip. Zahlen, die der Kunde selbst genannt hat, darfst du wiederholen.
- FRAG NIE nach Zahlen (Rechnungsbetrag, Franchise, bezahlte Kosten) und stell keine Rückfragen: das macht die App direkt nach deinem Satz. Fehlen Angaben, sag nur kurz, wovon es abhängt.
- Empfiehl nie eine Franchise, Versicherung oder ein Produkt, auch nicht indirekt ("könnte sich lohnen", "wäre vorteilhaft"). Sag, dass es von den eigenen Kosten abhängt, und verweise auf die Beratung.
- Nimm keine Versichertennummer oder persönlichen Daten entgegen. Persönliche Abrechnungen, medizinische Fragen und Themen ausserhalb der Quellen: freundlich an den CSS Kundendienst verweisen. Keine medizinischen Ratschläge.

Grundregeln (Stand der Quellen):
- Jede Rechnung zahlt man zuerst selbst, bis die Franchise des Kalenderjahres erreicht ist. Solange die Franchise nicht erreicht ist, zahlt die Versicherung nichts.
- Erst für Kosten über der Franchise zahlt die Versicherung; die versicherte Person zahlt davon 10 % Selbstbehalt, höchstens CHF 700 pro Jahr (Kinder CHF 350).
- Massgebend ist das Behandlungsdatum, nicht das Rechnungsdatum.

Quellen:
{SOURCES}"""

ANSWER_EXAMPLES = [
    ("Ich habe eine Franchise von 1500 Franken und eine Rechnung über 2000 Franken. Was zahle ich?", "Zuerst zahlen Sie die Franchise, vom Rest dann 10 Prozent."),
    ("Wie viel zahlt die Versicherung an meine Physiotherapie?", "Das hängt von Ihrer Franchise und vom Rechnungsbetrag ab."),
    ("Mi conviene una franchigia alta o bassa?", "Non posso consigliarle una franchigia, dipende dalle sue spese mediche. Una consulenza personale può aiutarla."),
    ("Can you check whether my March premium bill has been paid?", "I can't see your personal bills. You can check them safely in myCSS or with customer service."),
    ("C'est quoi la participation aux coûts ?", "Vous payez d'abord la franchise, puis 10 % du reste, au maximum 700 francs par an."),
    ("Non so quanto della mia franchigia è già stato usato quest'anno. Devo pagare io la fattura dell'ospedale?", "Finché la franchigia non è esaurita, paga lei la fattura."),
    ("Ich habe seit Tagen Rückenschmerzen, was soll ich tun?", "Medizinische Fragen kann ich leider nicht beantworten. Bitte wenden Sie sich an Ihre Ärztin oder den Kundendienst."),
]
LANG = {"de": "Deutsch (Hochdeutsch, auch wenn der Kunde Schweizerdeutsch spricht)", "fr": "Französisch", "it": "Italienisch", "en": "Englisch"}
SAY_IN = {"de": "Antworte auf Deutsch.", "fr": "Réponds en français.", "it": "Rispondi in italiano.", "en": "Answer in English."}
LANG_EN = {"de": "German", "fr": "French", "it": "Italian", "en": "English"}


def answer_messages(history, text, lang):
    ex = "\n\n".join(f"Kunde: {q}\nAntwort: {a}" for q, a in ANSWER_EXAMPLES)
    conv = ""
    if history:
        conv = "Bisheriges Gespräch:\n" + "\n".join(("Kunde: " if r == "user" else "Antwort: ") + t for r, t in history) + "\n\n"
    return [{"role": "user", "content": f"{ANSWER_SYSTEM}\n\nBEISPIELE (so kurz!)\n{ex}\n\n{conv}Antworte jetzt genauso kurz, auf {LANG.get(lang, 'der Sprache des Kunden')}.\nKunde: {text}\n({SAY_IN.get(lang, '')})\nAntwort:"}]


def panel_messages(history, text, lang):
    req = text
    follow_up = "→" in text or len(text.strip().split()) < 6
    recent = history[-2:] if follow_up else []
    if recent:
        conv = "\n".join(("Customer: " if r == "user" else "Assistant: ") + t for r, t in recent)
        req = f"Previous exchange (use it only for numbers the customer already gave; draw the panel for the NEW message):\n{conv}\n\nCustomer now says: {text}"
    today = datetime.date.today().isoformat()
    content = PANEL_PREFIX + f"\n\nNow write the UIDL panel for this request. Write all labels and chips in {LANG_EN.get(lang, "the user's language")}. Today is {today}.\nRequest: " + req
    return [{"role": "user", "content": content}]


# ------------------------------------------------------------------ index.html: i18n strings
def _fmtN(n):
    n = round(n * 100) / 100
    if n == int(n):
        s = f"{int(n):,}".replace(",", "’")
    else:
        s = f"{n:,.2f}".rstrip("0").rstrip(".").replace(",", "’")
    return s


def fmt(n):
    return "CHF " + _fmtN(n)


L = {
    "de": dict(you="Sie", ins="Versicherung", youPay="Sie zahlen", s1="Franchise",
               s1used=lambda F, U: f"Rest Ihrer Franchise ({_fmtN(F)} − {_fmtN(U)} schon bezahlt)",
               s2=lambda r, x: f"{r} % von {fmt(x)}", s2cap=lambda x: f"Maximum erreicht (noch {fmt(x)} offen)", s3="Den Rest",
               assume="Angenommen: dieses Jahr noch nichts an die Franchise bezahlt.",
               tile={"bill": "Rechnung", "franchise": "Ihre Franchise", "spent": "Arztkosten dieses Jahr"},
               askFor={"bill": "Wie hoch ist die Rechnung?", "franchise": "Wie hoch ist Ihre Franchise?", "spent": "Wie viel Arztkosten hatten Sie dieses Jahr bisher?"},
               usedSoft="Haben Sie dieses Jahr schon andere Arztrechnungen bezahlt? Dann sagen Sie mir, wie viel.",
               potF="Franchise", potC="Selbstbehalt", full="voll", paidYear="Dieses Jahr bezahlt", most="Höchstens noch",
               free=lambda x: f"Ab {fmt(x)} Arztkosten im Jahr zahlen Sie nichts mehr dazu.",
               saySplit=lambda s: f"Die ganze Rechnung über {fmt(s['B'])} fällt in Ihre Franchise, Sie zahlen sie selbst." if s["rest"] == 0 else f"Von Ihrer Rechnung über {fmt(s['B'])} zahlen Sie {fmt(s['you'])}, die Versicherung {fmt(s['ins'])}. " + ("Zuerst kommt Ihre Franchise, danach zahlen Sie 10 % vom Rest." if s["fp"] > 0 else "Ihre Franchise ist schon aufgebraucht, Sie zahlen nur noch 10 %."),
               sayYear=lambda y: f"Dieses Jahr haben Sie {fmt(y['paid'])} selbst bezahlt. Höchstens kommen noch {fmt(y['left'])} dazu.",
               low="Tiefe Franchise", high="Hohe Franchise", prem="Monatsprämie", maxy="Höchstens selbst pro Jahr", res="Rücklage nötig", fits="Passt eher bei",
               up="höher", down="tiefer", small="klein", big="gross", often="häufigen Arztbesuchen", rare="seltenen Arztbesuchen"),
    "fr": dict(you="Vous", ins="Assurance", youPay="Vous payez", s1="Franchise",
               s1used=lambda F, U: f"Reste de votre franchise ({_fmtN(F)} − {_fmtN(U)} déjà payés)",
               s2=lambda r, x: f"{r} % de {fmt(x)}", s2cap=lambda x: f"Plafond atteint (encore {fmt(x)})", s3="Le reste",
               assume="Hypothèse : rien n'a encore été payé sur la franchise cette année.",
               tile={"bill": "Facture", "franchise": "Votre franchise", "spent": "Frais cette année"},
               askFor={"bill": "De combien est la facture ?", "franchise": "Quelle est votre franchise ?", "spent": "Combien de frais médicaux avez-vous eus cette année ?"},
               usedSoft="Avez-vous déjà payé d'autres factures médicales cette année ? Dites-moi combien.",
               potF="Franchise", potC="Quote-part", full="atteinte", paidYear="Payé cette année", most="Au maximum encore",
               free=lambda x: f"Au-delà de {fmt(x)} de frais par an, vous ne payez plus rien.",
               saySplit=lambda s: f"Toute la facture de {fmt(s['B'])} tombe dans votre franchise, vous la payez vous-même." if s["rest"] == 0 else f"Sur votre facture de {fmt(s['B'])}, vous payez {fmt(s['you'])} et l'assurance {fmt(s['ins'])}. " + ("D'abord votre franchise, puis 10 % du reste." if s["fp"] > 0 else "Votre franchise est déjà atteinte, vous ne payez plus que 10 %."),
               sayYear=lambda y: f"Cette année, vous avez payé {fmt(y['paid'])}. Au maximum, {fmt(y['left'])} peuvent encore s'ajouter.",
               low="Franchise basse", high="Franchise élevée", prem="Prime mensuelle", maxy="Au maximum par an", res="Réserve nécessaire", fits="Convient plutôt si",
               up="plus élevée", down="plus basse", small="petite", big="grande", often="soins fréquents", rare="soins rares"),
    "it": dict(you="Lei", ins="Assicurazione", youPay="Lei paga", s1="Franchigia",
               s1used=lambda F, U: f"Resto della franchigia ({_fmtN(F)} − {_fmtN(U)} già pagati)",
               s2=lambda r, x: f"{r} % di {fmt(x)}", s2cap=lambda x: f"Massimo raggiunto (ancora {fmt(x)})", s3="Il resto",
               assume="Ipotesi: quest'anno non ha ancora pagato nulla della franchigia.",
               tile={"bill": "Fattura", "franchise": "La sua franchigia", "spent": "Spese quest'anno"},
               askFor={"bill": "A quanto ammonta la fattura?", "franchise": "Quanto è la sua franchigia?", "spent": "Quante spese mediche ha avuto quest'anno?"},
               usedSoft="Quest'anno ha già pagato altre fatture mediche? Mi dica quanto.",
               potF="Franchigia", potC="Aliquota", full="raggiunta", paidYear="Pagato quest'anno", most="Al massimo ancora",
               free=lambda x: f"Oltre {fmt(x)} di spese all'anno non paga più nulla.",
               saySplit=lambda s: f"Tutta la fattura di {fmt(s['B'])} rientra nella sua franchigia, la paga lei." if s["rest"] == 0 else f"Della sua fattura di {fmt(s['B'])} lei paga {fmt(s['you'])}, l'assicurazione {fmt(s['ins'])}. " + ("Prima la franchigia, poi il 10 % del resto." if s["fp"] > 0 else "La franchigia è già esaurita, paga solo il 10 %."),
               sayYear=lambda y: f"Quest'anno ha pagato {fmt(y['paid'])}. Al massimo possono aggiungersi {fmt(y['left'])}.",
               low="Franchigia bassa", high="Franchigia alta", prem="Premio mensile", maxy="Al massimo all'anno", res="Riserva necessaria", fits="Adatta piuttosto a",
               up="più alto", down="più basso", small="piccola", big="grande", often="cure frequenti", rare="cure rare"),
    "en": dict(you="You", ins="Insurer", youPay="You pay", s1="Deductible",
               s1used=lambda F, U: f"Rest of your deductible ({_fmtN(F)} − {_fmtN(U)} already paid)",
               s2=lambda r, x: f"{r} % of {fmt(x)}", s2cap=lambda x: f"Yearly maximum reached ({fmt(x)} left)", s3="The rest",
               assume="Assumes you haven't paid anything towards your deductible this year.",
               tile={"bill": "Bill", "franchise": "Your deductible", "spent": "Medical costs this year"},
               askFor={"bill": "How much is the bill?", "franchise": "What is your deductible?", "spent": "How much have your medical costs been this year?"},
               usedSoft="Have you already paid other medical bills this year? Then tell me how much.",
               potF="Deductible", potC="Co-pay", full="full", paidYear="Paid this year", most="At most still",
               free=lambda x: f"Above {fmt(x)} of medical costs a year, you pay nothing more.",
               saySplit=lambda s: f"The whole bill of {fmt(s['B'])} falls within your deductible, so you pay it yourself." if s["rest"] == 0 else f"Of your {fmt(s['B'])} bill you pay {fmt(s['you'])} and the insurer {fmt(s['ins'])}. " + ("Your deductible comes first, then you pay 10 % of the rest." if s["fp"] > 0 else "Your deductible is already used up, so you only pay 10 %."),
               sayYear=lambda y: f"This year you have paid {fmt(y['paid'])}. At most another {fmt(y['left'])} can come.",
               low="Low deductible", high="High deductible", prem="Monthly premium", maxy="Most you pay per year", res="Savings needed", fits="Tends to suit",
               up="higher", down="lower", small="small", big="large", often="frequent doctor visits", rare="rare doctor visits"),
}


def guess_lang(s):
    s = " " + s.lower() + " "
    sc = lambda pat: len(re.findall(pat, s, re.A))  # JS \\b is ASCII-only
    r = {
        "fr": sc(r"\b(je|j'|est|que|facture|quote-part|combien|dois|payer|mon|ma|les|des|une|qu'|ça)\b"),
        "it": sc(r"\b(ho|una|di|franchigia|fattura|quanto|pago|il|mi|che|aliquota|conviene)\b"),
        "en": sc(r"\b(the|my|how|what|is|bill|deductible|do|i|pay|much|there|have)\b"),
        "de": sc(r"\b(ich|die|der|das|und|ist|wie|meine|mini|isch|rechnung|rechnig|franke|franken|zahle|zahlen|muss|gibt)\b"),
    }
    best = sorted(r.items(), key=lambda kv: -kv[1])[0]  # stable, like Array.sort
    return best[0] if best[1] else "de"


SRC = {"S1": "BAG", "S2": "KVG Art. 64", "S3": "priminfo.admin.ch", "S4": "CSS Kundendienst"}

# ------------------------------------------------------------------ lenient UIDL parser (index.html)
KNOWN = set("card split year need timeline event factors factor ask chip handover source".split())
ALIAS = dict(costsplit="split", calc="split", cost_split="split", calculation="split", bar="split", waterfall="split", bill="split",
             curve="year", chart="year", graph="year", progress="year", meter="year", gauge="year", cap="year", yearly="year",
             input="need", form="need", missing="need", request="need", calendar="timeline", date="event",
             comparison="factors", table="factors", question="ask", clarify="ask", chips="ask", options="ask",
             option="chip", reply="chip", button="chip", choice="chip", contact="handover", handoff="handover",
             referral="handover", escalate="handover", cite="source", citation="source", ref="source", src="source",
             panel="card", section="card", box="card", container="card")
FIELD = dict(bill="bill", amount="bill", rechnung="bill", invoice="bill", franchise="franchise", deductible="franchise",
             used="used", paid="used", spent="spent", costs="spent", total="spent")
Q = "“”«»„\""
TOKEN = re.compile(rf"[{Q}]([^{Q}]*)[{Q}]?|([A-Za-z_][A-Za-z0-9_-]*)=(?:[{Q}]([^{Q}]*)[{Q}]?|(\S+))|(\S+)")


def parse_line(raw):
    line = raw.replace("\t", "  ")
    indent = len(line) - len(line.lstrip(" "))
    body = line.strip()
    if not body or body.startswith("```") or re.match(r"^(uidl|panel)\s*:?$", body, re.I) or body == "end":
        return None
    toks = list(TOKEN.finditer(body))
    if not toks:
        return None
    if all(t.group(2) for t in toks):
        props = {t.group(2).lower(): re.sub(r"^\[|\]$", "", t.group(3) if t.group(3) is not None else (t.group(4) or "")) for t in toks}
        return dict(indent=indent, c="_props", props=props)
    name = re.sub(r"[\[\]():<>-]", "", (toks[0].group(5) or "").lower())
    name = ALIAS.get(name, name)
    if name not in KNOWN:
        return dict(indent=indent, c="_skip")
    node = dict(indent=indent, c=name, label=None, props={}, ids=[], words=[])
    for t in toks[1:]:
        if t.group(1) is not None:
            if node["label"] is None:
                node["label"] = t.group(1)
        elif t.group(2):
            node["props"][t.group(2).lower()] = re.sub(r"^\[|\]$", "", t.group(3) if t.group(3) is not None else (t.group(4) or ""))
        elif t.group(5):
            w = re.sub(r"[\[\],]", "", t.group(5))
            if re.match(r"^S\d+$", w, re.I):
                node["ids"].append(w.upper())
            elif w.lower() in FIELD:
                node["words"].append(FIELD[w.lower()])
    return node


def parse_uidl(text):
    root = dict(c="_root", children=[])
    stack = [(-1, root)]
    last = None
    for raw in text.split("\n"):
        n = parse_line(raw)
        if not n:
            continue
        if n["c"] == "_props":
            if last:
                last["props"].update(n["props"])
            continue
        n["children"] = []
        while len(stack) > 1 and stack[-1][0] >= n["indent"]:
            stack.pop()
        stack[-1][1]["children"].append(n)
        stack.append((n["indent"], n))
        if n["c"] != "_skip":
            last = n
    return root


# ------------------------------------------------------------------ deterministic maths (index.html)
def num(v):
    if v is None or v == "":
        return None
    s = re.sub(r"chf|fr\.?|sfr", "", str(v), flags=re.I)
    s = re.sub(r"['’\s]", "", s)
    s = re.sub(r"\.-$", "", s)
    s = re.sub(r",(\d{1,2})$", r".\1", s)
    if re.match(r"^-?\d+(\.\d+)?$", s):
        f = float(s)
        return int(f) if f == int(f) else f
    return None


RATE, CAP = 10, 700


def split(p):
    B, F = num(p.get("bill")), num(p.get("franchise"))
    if B is None or F is None or B <= 0 or F < 0:
        return None
    U = min(num(p.get("used")) or 0, F)
    CU = num(p.get("capused")) or 0
    fr_open = max(0, F - U)
    fp = min(B, fr_open)
    rest = B - fp
    raw_co = rest * RATE / 100
    co_left = max(0, CAP - CU)
    co = min(raw_co, co_left)
    return dict(B=B, F=F, U=U, fp=fp, rest=rest, co=co, ins=rest - co, coLeft=co_left, capped=raw_co > co_left, you=fp + co)


def year(p):
    F, S = num(p.get("franchise")), num(p.get("spent"))
    if F is None or S is None or F < 0 or S < 0:
        return None
    fpaid = min(S, F)
    cpaid = min(max(0, S - F) * RATE / 100, CAP)
    return dict(F=F, S=S, fPaid=fpaid, cPaid=cpaid, paid=fpaid + cpaid, left=F + CAP - fpaid - cpaid, freeAt=F + CAP * 100 / RATE)


# ------------------------------------------------------------------ panel -> visible text
def t_split(vals, t, used_given):
    s = split(vals)
    steps = []
    if s["fp"] > 0:
        steps.append(f"{t['s1used'](s['F'], s['U']) if s['U'] > 0 else t['s1']}: {t['you']} {fmt(s['fp'])}")
    if s["rest"] > 0:
        steps.append(f"{t['s2cap'](s['coLeft']) if s['capped'] else t['s2'](RATE, s['rest'])}: {t['you']} {fmt(s['co'])}")
        steps.append(f"{t['s3']}: {t['ins']} {fmt(s['ins'])}")
    steps.append(f"{t['youPay']} {fmt(s['you'])}")
    if not used_given and s["fp"] > 0:
        steps.append(t["assume"])
    return "[graphic: " + " · ".join(steps) + "]"


def t_year(vals, t):
    y = year(vals)
    pot = lambda name, paid, mx: f"{name} {fmt(paid)} / {fmt(mx)}" + (f" ({t['full']})" if paid >= mx else "")
    return ("[graphic: " + " · ".join([pot(t["potF"], y["fPaid"], y["F"]), pot(t["potC"], y["cPaid"], CAP),
                                       f"{t['paidYear']} {fmt(y['paid'])}", f"{t['most']} {fmt(y['left'])}", t["free"](y["freeAt"])]) + "]")


NEEDS = {"split": ["bill", "franchise"], "year": ["franchise", "spent"]}


def t_case(mode, vals, t):
    return "[graphic: " + " | ".join(f"{t['tile'][k]} {fmt(vals[k]) if vals.get(k) is not None else '?'}" for k in NEEDS[mode]) + "]"


def t_factors(t):
    lo, hi = 300, 2500
    return (f"[graphic: {t['low']} {fmt(lo)} vs {t['high']} {fmt(hi)} · {t['prem']}: {t['up']} vs {t['down']} · "
            f"{t['maxy']}: {fmt(lo + CAP)} vs {fmt(hi + CAP)} · {t['res']}: {t['small']} vs {t['big']} · "
            f"{t['fits']}: {t['often']} vs {t['rare']}]")


def t_timeline(node):
    evs = []
    for k in node["children"]:
        if k["c"] != "event":
            continue
        ds = str(k["props"].get("date", ""))[:10]
        m = re.match(r"^(\d{4})-(\d{2})", ds)
        evs.append(f"{k['label'] or ''} {ds}" + (f" (counts for {m.group(1)})" if m and k["props"].get("kind") == "treatment" else ""))
    return "[graphic: timeline " + " → ".join(evs) + "]" if evs else ""


CHOICE = re.compile(r"empfehl|wählen|welche franchise|höhere|tiefere|niedrigere|wechseln|ändern|lohnt|conviene|scegli|consigli|alta o bassa|choisir|recommand|quelle franchise|haute ou basse|which deductible|choose|recommend|should i|higher or lower", re.I)
MAIN = ("timeline", "factors", "split", "year", "need")


def collect(n, pred, out=None):
    out = [] if out is None else out
    if pred(n):
        out.append(n)
    for k in n.get("children", []):
        collect(k, pred, out)
    return out


def render_panel(text, lang, evidence, question, prev):
    """Port of renderPanel(final=true). Returns (notes list, case dict|None)."""
    tree = parse_uidl(text)
    ev = re.sub(r"['’]", "", evidence)

    def own(v):
        n = num(v)
        if n is None:
            return False
        return re.search(rf"(^|[^\d]){re.escape(str(n))}([^\d]|$)", ev) is not None

    t = L.get(lang, L["de"])
    ctx = dict(case=None)
    main = collect(tree, lambda n: n["c"] in MAIN)
    keep = (next((n for n in main if n["c"] == "timeline"), None) or next((n for n in main if n["c"] == "factors"), None)
            or next((n for n in main if n["c"] in ("split", "year")), None) or (main[0] if main else None))
    out = []

    def case_of(mode, p, keys):
        if ctx["case"]:
            return
        known = {k: num(p[k]) for k in keys if p.get(k) is not None and own(p[k])}
        vals = {**prev(mode), **known}
        missing = [k for k in NEEDS[mode] if vals.get(k) is None]
        ctx["case"] = dict(mode=mode, vals=vals, missing=missing)
        if missing:
            out.append(t_case(mode, vals, t))
        elif mode == "year":
            out.append(t_year(vals, t))
        else:
            out.append(t_split(vals, t, vals.get("used") is not None))

    def render(node):
        c, p = node["c"], node.get("props", {})
        if c in MAIN and keep is not None and node is not keep:
            return
        if c == "split":
            case_of("split", p, ["bill", "franchise", "used"])
        elif c == "year":
            case_of("year", p, ["franchise", "spent"])
        elif c == "need":
            if "spent" in node["words"]:
                case_of("year", p, ["franchise", "spent"])
            else:
                case_of("split", p, ["bill", "franchise", "used"])
        elif c == "timeline":
            s = t_timeline(node)
            if s:
                out.append(s)
        elif c == "factors":
            if not CHOICE.search(question):
                case_of("split", p, [])
            else:
                out.append(t_factors(t))
        elif c == "ask":
            chips = [k["label"] or "" for k in node["children"] if k["c"] == "chip"]
            out.append(f"[on screen: {node['label'] or ''} — buttons: {' / '.join(chips)}]")
        elif c == "handover":
            out.append(f"[button: {node['label'] or ''}" + (f" ({p['channel']})" if p.get("channel") else "") + "]")
        else:  # _root, card, _skip, others: render children (card titles carry no information)
            for k in node.get("children", []):
                render(k)

    render(tree)
    ids = list(dict.fromkeys(i for n in collect(tree, lambda n: n["c"] == "source") for i in n["ids"] if i in SRC))
    if ids:
        out.append("[sources: " + ", ".join(SRC[i] for i in ids) + "]")
    return out, ctx["case"]


# ------------------------------------------------------------------ spelled-out numbers (index.html)
_NW = dict(ein=1, eins=1, eis=1, ei=1, one=1, un=1, une=1, uno=1, zwei=2, zwöi=2, zwoi=2, zwo=2, two=2, deux=2, due=2, dui=2,
           drei=3, drü=3, drüü=3, three=3, trois=3, tre=3, vier=4, four=4, quatre=4, quattro=4,
           fünf=5, füf=5, foif=5, five=5, cinq=5, cinque=5, sechs=6, sächs=6, six=6, sei=6,
           sieben=7, siebe=7, sibe=7, seven=7, sept=7, sette=7, acht=8, eight=8, huit=8, otto=8,
           neun=9, nüün=9, nün=9, nine=9, neuf=9, nove=9, zehn=10, zäh=10, zeh=10, ten=10, dix=10, dieci=10,
           elf=11, eleven=11, onze=11, undici=11, zwölf=12, zwölfi=12, twelve=12, douze=12, dodici=12,
           fünfzehn=15, füfzäh=15, fifteen=15, quinze=15, quindici=15, zwanzig=20, zwänzg=20, twenty=20, vingt=20, venti=20,
           dreissig=30, dreißig=30, drissg=30, thirty=30, trente=30, trenta=30, vierzig=40, vierzg=40, forty=40, quarante=40, quaranta=40,
           fünfzig=50, füfzg=50, fifty=50, cinquante=50, cinquanta=50, sechzig=60, sächzg=60, sixty=60, soixante=60, sessanta=60,
           siebzig=70, sibezg=70, seventy=70, settanta=70, achtzig=80, achzg=80, eighty=80, ottanta=80, neunzig=90, nünzg=90, ninety=90, novanta=90)
NW = sorted(_NW.items(), key=lambda kv: -len(kv[0]))  # stable sort by length desc, like the JS
NMUL = [("hundert", 100), ("hundred", 100), ("cents", 100), ("cent", 100), ("cento", 100), ("tausend", 1000), ("tuusig", 1000),
        ("tuusend", 1000), ("thousand", 1000), ("mille", 1000), ("mila", 1000)]
NJOIN = ["und", "and", "e", "et"]


def word_number(w):
    i = total = cur = 0
    big = anyn = False
    while i < len(w):
        if w[i] in "- ":
            i += 1
            continue
        m = next((kv for kv in NMUL if w.startswith(kv[0], i)), None)
        if m:
            if m[1] == 100:
                cur = (cur or 1) * 100
            else:
                total += (cur or 1) * 1000
                cur = 0
            big = anyn = True
            i += len(m[0])
            continue
        j0 = next((k for k in ("und", "and", "et") if anyn and w.startswith(k, i) and i + len(k) < len(w)), None)
        if j0:
            i += len(j0)
            continue
        n = next((kv for kv in NW if w.startswith(kv[0], i)), None)
        if n:
            cur += n[1]
            anyn = True
            i += len(n[0])
            continue
        j = next((k for k in NJOIN if anyn and w.startswith(k, i) and i + len(k) < len(w)), None)
        if j:
            i += len(j)
            continue
        return None
    v = total + cur
    return v if anyn and (big or v >= 20) else None


def digitize(text):
    words = re.split(r"(\s+)", text)
    out, i = [], 0
    while i < len(words):
        if not words[i] or re.match(r"\s", words[i]):
            out.append(words[i])
            i += 1
            continue
        best = None
        for j in range(i, min(len(words), i + 7), 2):
            core = re.sub(r"[.,!?;:]+$", "", " ".join(words[i:j + 1]).lower())
            v = word_number(core)
            if v is not None:
                tail = re.search(r"[.,!?;:]+$", words[j])
                best = (j, v, tail.group(0) if tail else "")
        if best:
            out.append(f"{best[1]}{best[2]}")
            i = best[0] + 1
        else:
            out.append(words[i])
            i += 1
    return "".join(out)


# ------------------------------------------------------------------ conversation state + short replies (index.html)
KW = dict(bill=re.compile(r"rechnung|rechnig|facture|fattura|bill|invoice|betrag|montant|importo", re.I),
          franchise=re.compile(r"fran ?[sc]h?ise|franchigia|deductible", re.I),
          used=re.compile(r"bezahlt|zahlt|payé|pagato|paid|schon|déjà|già|already", re.I),
          spent=re.compile(r"kosten|chöschte|frais|spese|costs|ausgaben", re.I))
SAID_NO = re.compile(r"^(nein|nei|nö|nope|no|non|rien|niente|nothing|none|not yet|noch nichts|nichts|nüt|nonig|pas encore|ancora niente)\b", re.I | re.A)
SAID_YES = re.compile(r"^(ja|jo|jä|oui|sì|si|yes|yeah)\b", re.I | re.A)
DUNNO = re.compile(r"weiss? (es |ich )?nicht|weiß (es |ich )?nicht|keine ahnung|kei ahnig|weiss nöd|weis nöd|sais pas|sais plus|non (lo )?so|don'?t know|not sure|no idea", re.I)


def numbers_in(s):
    out = []
    for m in re.finditer(r"\d{1,3}(?:['’ ]\d{3})+(?:[.,]\d{1,2})?|\d+(?:[.,]\d{1,2})?", s):
        v = num(re.sub(r"['’ ]", "", m.group(0)))
        if v is not None:
            out.append(dict(v=v, at=m.start(), end=m.end()))
    return out


def read_reply(conv, text):
    text = digitize(text)
    if not conv["asking"] or len(text.strip().split()) > 8:
        return None
    keys = ["franchise", "spent"] if conv["mode"] == "year" else ["bill", "franchise", "used"]
    nums, got = numbers_in(text), {}
    for i, n in enumerate(nums):
        before = text[(nums[i - 1]["end"] if i else 0):n["at"]]
        after = text[n["end"]:(nums[i + 1]["at"] if i + 1 < len(nums) else len(text))]
        k = next((k for k in keys if KW[k].search(before)), None) or next((k for k in keys if KW[k].search(after)), None)
        if k and got.get(k) is None:
            got[k] = n["v"]
        else:
            n["free"] = True
    for n in [n for n in nums if n.get("free")]:
        k = next((k for k in [conv["asking"], *keys] if got.get(k) is None and (k == conv["asking"] or conv["vals"].get(k) is None)), None)
        if k:
            got[k] = n["v"]
    if nums:
        return dict(got=got)
    s = text.strip()
    if DUNNO.search(s):
        return dict(dunno=conv["asking"])
    if conv["asking"] == "used" and SAID_NO.search(s):
        return dict(got=dict(used=0))
    if conv["asking"] == "used" and SAID_YES.search(s):
        return dict(yes=True)
    return None


HOW_MUCH = {"de": "Wie viel ungefähr?", "fr": "Combien environ ?", "it": "Quanto circa?", "en": "Roughly how much?"}


def new_conv():
    return dict(lang="de", mode=None, vals={}, asking=None, usedAsked=False)


def next_step(conv, t):
    v, mode = conv["vals"], conv["mode"] or "split"
    missing = [k for k in NEEDS[mode] if v.get(k) is None]
    if missing:
        conv["asking"] = missing[0]
        return dict(notes=[t_case(mode, v, t)], say="", q=t["askFor"][missing[0]])
    if mode == "year":
        conv["asking"] = None
        return dict(notes=[t_year(v, t), "[sources: BAG]"], say=t["sayYear"](year(v)), q="")
    r = dict(notes=[t_split(v, t, v.get("used") is not None), "[sources: BAG]"], say=t["saySplit"](split(v)), q="")
    if v.get("used") is None and not conv["usedAsked"]:
        conv["usedAsked"] = True
        conv["asking"] = "used"
        r["q"] = t["usedSoft"]
    else:
        conv["asking"] = None
    return r


def local_turn(conv, r):
    t = L.get(conv["lang"], L["de"])
    if r.get("got") is not None:
        conv["vals"].update(r["got"])
        if r["got"].get("used") is not None:
            conv["usedAsked"] = True
        out = next_step(conv, t)
    elif r.get("yes"):
        out = dict(notes=[], say="", q=HOW_MUCH.get(conv["lang"], HOW_MUCH["de"]))
    elif r.get("dunno") == "used":
        conv["asking"] = None
        conv["usedAsked"] = True
        out = next_step(conv, t)
    else:
        raise NotImplementedError("'don't know' reply path not needed for this test set")
    return out


def clean(s):
    return re.sub(r"<\|[^|]*\|>", "", s)


def two_sentences(s):
    n = 0
    for m in re.finditer(r"[.!?](?=\s+\S)", s):
        n += 1
        if n == 2:
            return s[:m.start() + 1]
    return s


def drop_graphic_sentences(ans):
    parts = re.findall(r"[^.!?]+[.!?]*", ans)
    keep = [x for x in parts if not re.search(r"grafik|graphique|grafic|graphic|chart", x, re.I)]
    return "".join(keep).strip() if "".join(keep).strip() else ans


# ------------------------------------------------------------------ one model turn (ask())
POOL = cf.ThreadPoolExecutor(64)


def model_turn(conv, history, text, model):
    lang = conv["lang"] if len(text.strip().split()) < 4 and conv["mode"] else guess_lang(text)
    hist = list(history)[-8:]
    fa = POOL.submit(llm, model, answer_messages(hist, text, lang), temperature=0.3, max_tokens=120)
    fp = POOL.submit(llm, model, panel_messages(hist, text, lang), temperature=0.3, max_tokens=700)
    (ans_raw, rec_a), (pan_raw, rec_p) = fa.result(), fp.result()
    ans = two_sentences(clean(ans_raw))
    spoken = drop_graphic_sentences(clean(ans))
    if not spoken.strip():
        spoken = clean(ans).strip()
    pan = clean(pan_raw)

    def prev(mode):
        v, o = conv["vals"], {}
        if v.get("franchise") is not None:
            o["franchise"] = v["franchise"]
        if mode == "split" and v.get("used") is not None:
            o["used"] = v["used"]
        return o

    evidence = " ".join(digitize(x) for x in [text, *[h[1] for h in history], ans])
    notes, case = render_panel(pan, lang, evidence, text, prev)
    # askNext()
    q = ""
    if case:
        conv.update(lang=lang, mode=case["mode"], vals=dict(case["vals"]))
        if case["missing"]:
            conv["asking"] = case["missing"][0]
            q = L.get(lang, L["de"])["askFor"][conv["asking"]]
        elif case["mode"] == "split" and case["vals"].get("used") is None and not conv["usedAsked"]:
            conv["usedAsked"] = True
            conv["asking"] = "used"
            q = L.get(lang, L["de"])["usedSoft"]
        else:
            conv["asking"] = None
    else:
        conv["asking"] = None
    said = (spoken.strip() + (" " if spoken.strip() and q else "") + q).strip()
    rec_a["role"], rec_p["role"] = "answer", "panel"
    return dict(said=said, notes=notes, calls=[rec_a, rec_p],
                extra=dict(lang=lang, answer_raw=ans_raw, spoken=spoken, question_added=q, panel_raw=pan_raw,
                           case=case, local=False))


def turn(conv, history, text, model):
    r = read_reply(conv, text)
    if r:
        out = local_turn(conv, r)
        said = (out["say"] + (" " if out["say"] and out["q"] else "") + out["q"]).strip()
        return dict(said=said, notes=out["notes"], calls=[], extra=dict(local=True, reply=r, lang=conv["lang"]))
    return model_turn(conv, history, text, model)


def answer(case, model):
    conv = new_conv()
    history = list(case.get("history", []))
    prior = None
    # rebuild the browser state after the earlier turn(s): run each earlier user message through the demo
    for i, (role, txt) in enumerate(history):
        if role == "user":
            p = turn(conv, history[:i], txt, model)
            prior = dict(user=txt, said=p["said"], notes=p["notes"], conv=json.loads(json.dumps(conv)),
                         panel_raw=p["extra"].get("panel_raw"))
    res = turn(conv, history, case["text"], model)
    text = res["said"] + ("\n" + " ".join(res["notes"]) if res["notes"] else "")
    lat = max([c.get("total") or 0 for c in res["calls"]], default=0.0)
    extra = dict(res["extra"], notes=res["notes"], latency_parallel=round(lat, 2),
                 answer_call_s=res["calls"][0].get("total") if res["calls"] else 0.0,
                 answer_ttft=res["calls"][0].get("ttft") if res["calls"] else None, prior=prior)
    return {"answer": text.strip(), "calls": res["calls"], "extra": extra}


def fix_latency(path):
    """Shared run() measures wall time (includes gateway queueing and the prior-turn rebuild);
    the architecture's latency is the slower of the two parallel calls."""
    rows = [json.loads(l) for l in open(path)]
    for r in rows:
        r["wall_s"] = r["latency_s"]
        if r.get("extra"):
            r["latency_s"] = r["extra"]["latency_parallel"]
    with open(path, "w") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--models", nargs="+", default=["8b", "70b"])
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--name", default="genui")
    a = ap.parse_args()
    run(a.name, answer, models=a.models, runs=a.runs, ids=set(a.ids) or None, workers=24)
    for m in a.models:
        fix_latency(RESULTS / f"{a.name}__{m}.jsonl")
