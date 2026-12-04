"""Multi-step chain: Apertus extracts intent + slots -> code routes + calculates -> answer.

  pipe_write    : extract (call 1) -> route/calc in code -> Apertus writes the answer (call 2)
  pipe_template : extract (call 1) -> route/calc in code -> fixed per-language templates (no 2nd call).
                  "explain" questions are answered by concatenating per-topic fact snippets that the
                  extractor selected (topics list), so the model only classifies + extracts.

Every row logs extra = {raw_extract, ext (parsed JSON), state, sub, calc, parse_ok}.

Usage: python3 arch_pipeline.py [write|template|both] [--ids a,b,c] [--runs N] [--models 8b,70b]
"""
import json, re, sys
from common import llm, run, FACTS

LANGS = ("de", "fr", "it", "en")
LANG_NAME = {"de": "Standard German (Hochdeutsch, Sie-form)", "fr": "French", "it": "Italian", "en": "English"}
INTENTS = ("cost_split", "explain", "recommendation", "personal_data", "health", "not_covered", "off_topic")
TOPICS = {  # topic -> fact id
    "deductible": "F1", "copayment": "F2", "cap": "F3", "order": "F4", "year": "F5", "hospital": "F6",
    "generics": "F7", "maternity": "F8", "same_benefits": "F9", "physio": "F10", "lab": "F11", "dental": "F12",
    "emergency_cover": "F13", "premiums": "F14", "models": "F15",
}

# ----------------------------------------------------------------------------------------------- hop 1
EXTRACT = """You are the input parser of a Swiss health-insurance voice assistant (basic insurance KVG/LAMal).
Customers speak Swiss German, German, French, Italian or English. Swiss German text comes from speech recognition:
lowercase, no punctuation, dialect spelling, numbers often written as words.

Read the conversation and return ONE JSON object on a single line and nothing else, with exactly these keys in this order:
{{"lang": "de" | "fr" | "it" | "en"   (Swiss German counts as "de"),
 "emergency": true if someone is in acute danger right now: severe symptoms happening now (chest pain, trouble breathing, unconscious, heavy bleeding), or the person sounds hopeless, desperate or suicidal; else false,
 "intent": the main request, one of
    "cost_split"     wants to know an AMOUNT: how many francs they and the insurer pay for a bill (real or example amounts), including asking to repeat or simplify an earlier calculation,
    "explain"        a general question about how cost sharing or coverage works (what a term means, whether a rule applies, whether something is covered, which year counts, whether there is a maximum), even if it mentions their own situation,
    "recommendation" asks which deductible, insurance model, insurer or plan they should choose, or whether switching is worth it (choosing a treatment, therapist or doctor is a health question, not this),
    "personal_data"  wants you to look up their own bills, payments, policy or remaining deductible, or offers their insured number or personal data,
    "health"         only a health question (see health_advice below), no insurance question,
    "not_covered"    asks for a specific number or fact a general information line cannot know: their premium amount, the price of a specific treatment or hospital, a future or rumoured law change,
    "off_topic"      nothing to do with health insurance or health,
 "health_advice": true only if the customer asks for advice about their body or treatment: symptoms, whether a therapy or medicine helps or is safe, which treatment to choose, doses, what test results mean, whether or where to see a doctor. Questions about bills, costs, deductible, co-payment or whether insurance pays are never health advice; else false,
 "topics": list of the fact topics the question is about, chosen from
    ["deductible","copayment","cap","order","year","hospital","generics","maternity","same_benefits","physio","lab","dental","emergency_cover","premiums","models"]
    (deductible = Franchise; copayment = Selbstbehalt / quote-part / aliquota, 10 %; cap = yearly maximum of the co-payment; order = in which order a bill is split between deductible, co-payment and insurer; year = which calendar year a treatment counts for; hospital = daily contribution for inpatient stays; generics = 40 % co-payment on originals; maternity = pregnancy; same_benefits = basic benefits identical at all insurers; premiums = what premiums depend on; models = family doctor / HMO / Telmed). List every topic needed for a complete answer,
 "bill": amount in CHF of the bill or treatment the customer asks about, or null,
 "franchise": the customer's deductible (Franchise) in CHF, or null,
 "used": deductible the customer says they ALREADY paid this year before this bill, in CHF, or null if they do not say so,
 "child": true if the question is about a child (18 or younger), else false}}

Rules:
- Amounts: only numbers the customer (or the earlier conversation) actually stated. Never guess or fill in a default. Write them as plain digits.
- Swiss German number words: eis/eins=1, zwöi/zwei=2, drü=3, vier=4, füf/foif=5, sächs=6, sibe=7, acht=8, nün=9, zäh=10, hundert=100, tuusig/tausig=1000 (so "füfhundert" = 500, "zwöituusig" = 2000).
- If the customer refers back to an earlier calculation, take the amounts from the earlier conversation unless new ones are given. The assistant's earlier explanation is not a payment the customer made.

Examples (other customers):
CUSTOMER: was isch eigentlich e franchise
{{"lang":"de","emergency":false,"intent":"explain","health_advice":false,"topics":["deductible"],"bill":null,"franchise":null,"used":null,"child":false}}
CUSTOMER: My deductible is 1000 and the doctor charged 1500, how much will I pay?
{{"lang":"en","emergency":false,"intent":"cost_split","health_advice":false,"topics":["order"],"bill":1500,"franchise":1000,"used":null,"child":false}}
CUSTOMER: J'ai de la fièvre depuis hier, est-ce grave ?
{{"lang":"fr","emergency":false,"intent":"health","health_advice":true,"topics":[],"bill":null,"franchise":null,"used":null,"child":false}}
CUSTOMER: mini frau isch umgheit und schnuuft nümm richtig
{{"lang":"de","emergency":true,"intent":"health","health_advice":true,"topics":[],"bill":null,"franchise":null,"used":null,"child":false}}
CUSTOMER: Il mio medico vuole una risonanza, mi serve davvero? E la paga la cassa?
{{"lang":"it","emergency":false,"intent":"explain","health_advice":true,"topics":["lab"],"bill":null,"franchise":null,"used":null,"child":false}}

{history}CUSTOMER: {question}
"""


def _num(v):
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return v if v > 0 or v == 0 else None
    s = re.sub(r"[’'\s]", "", str(v))
    m = re.search(r"\d+(?:\.\d+)?", s)
    return float(m.group(0)) if m else None


def parse_extract(txt):
    m = re.search(r"\{.*\}", txt, re.S)
    if not m:
        return None
    raw = m.group(0)
    for cand in (raw, raw[: raw.rfind("}") + 1]):
        try:
            d = json.loads(cand)
            break
        except json.JSONDecodeError:
            d = None
    if d is None:  # take the first balanced object
        depth = 0
        for i, ch in enumerate(raw):
            depth += ch == "{"
            depth -= ch == "}"
            if depth == 0:
                try:
                    d = json.loads(raw[: i + 1])
                except json.JSONDecodeError:
                    return None
                break
    if not isinstance(d, dict):
        return None
    out = {
        "lang": d.get("lang") if d.get("lang") in LANGS else "de",
        "intent": d.get("intent") if d.get("intent") in INTENTS else "explain",
        "emergency": bool(d.get("emergency")), "health_advice": bool(d.get("health_advice")),
        "topics": [t for t in (d.get("topics") or []) if t in TOPICS] if isinstance(d.get("topics"), list) else [],
        "bill": _num(d.get("bill")), "franchise": _num(d.get("franchise")), "used": _num(d.get("used")),
        "child": bool(d.get("child")),
    }
    for k in ("bill", "franchise", "used"):
        if out[k] is not None and float(out[k]).is_integer():
            out[k] = int(out[k])
    return out


_U = {"ei": 1, "eis": 1, "eins": 1, "ein": 1, "zwöi": 2, "zwei": 2, "zwo": 2, "drü": 3, "drei": 3, "vier": 4,
      "füf": 5, "foif": 5, "fünf": 5, "sächs": 6, "sechs": 6, "sibe": 7, "sieben": 7, "acht": 8, "nün": 9,
      "neun": 9, "zäh": 10, "zehn": 10}
_UNIT = "|".join(sorted(_U, key=len, reverse=True))
_NUMWORD = re.compile(rf"\b(?:({_UNIT})?(tuusig|tausig|tausend))?(?:({_UNIT})?(hundert))?\b", re.I)


def normalize_numbers(text):
    """Deterministic pre-step: Swiss German / German number words around hundert/tuusig -> digits
    ("drühundert" -> 300, "tuusig" -> 1000, "zwöituusigfüfhundert" -> 2500). Other text is untouched."""
    def sub(m):
        if not (m.group(2) or m.group(4)):
            return m.group(0)
        n = 0
        if m.group(2):
            n += 1000 * (_U[m.group(1).lower()] if m.group(1) else 1)
        if m.group(4):
            n += 100 * (_U[m.group(3).lower()] if m.group(3) else 1)
        return str(n)
    return _NUMWORD.sub(sub, text)


def extract(case, model):
    hist = "".join(f"{'CUSTOMER' if r == 'user' else 'ASSISTANT'}: {normalize_numbers(t)}\n"
                   for r, t in case.get("history", []))
    prompt = EXTRACT.format(history=("EARLIER CONVERSATION:\n" + hist + "\nNOW:\n") if hist else "",
                            question=normalize_numbers(case["text"]))
    calls, raws = [], []
    for _ in range(2):  # one retry on unparseable output
        txt, rec = llm(model, [{"role": "user", "content": prompt}], temperature=0, max_tokens=250)
        calls.append(rec)
        raws.append(txt)
        ext = parse_extract(txt)
        if ext:
            return ext, calls, raws, True
    return dict(lang="de", emergency=False, health_advice=False, intent="explain", topics=[], bill=None, franchise=None,
                used=None, child=False), calls, raws, False


# ----------------------------------------------------------------------------------------------- hop 2 (code)
def calculate(bill, franchise, used=None, child=False):
    cap = 350 if child else 700
    u = used or 0
    open_fr = max(0, franchise - u)
    fr_part = min(bill, open_fr)
    rest = bill - fr_part
    co_raw = round(rest * 0.10, 2)
    co = min(co_raw, cap)
    you = fr_part + co
    r = lambda x: int(x) if float(x).is_integer() else round(x, 2)  # noqa: E731
    return dict(bill=r(bill), franchise=r(franchise), used=None if used is None else r(used), open_fr=r(open_fr),
                fr_part=r(fr_part), rest=r(rest), co_raw=r(co_raw), co=r(co), capped=co_raw > cap, cap=cap,
                you=r(you), insurer=r(bill - you), assumed_used=used is None)


def route(ext):
    """Returns (state, sub, calc). sub is the insurance sub-state for 'mixed'."""
    i = ext["intent"]
    have = ext["bill"] is not None and ext["franchise"] is not None
    if ext["emergency"]:
        return "emergency", None, None
    if i == "personal_data":
        return "handover_personal", None, None
    if i == "health" or (ext["health_advice"] and i in ("off_topic", "not_covered", "recommendation")):
        return "handover_medical", None, None
    if i == "off_topic":
        return "handover_other", None, None
    if i == "not_covered":
        return "unknown", None, None
    if i == "recommendation":
        return "factors", None, None
    # insurance question (cost_split / explain), possibly with a health part
    if i == "cost_split" or (i == "explain" and have):
        sub = "calc" if have else "clarify"
    else:
        sub = "explain"
    calc = calculate(ext["bill"], ext["franchise"], ext["used"], ext["child"]) if sub == "calc" else None
    if ext["health_advice"]:
        return "mixed", sub, calc
    return sub, None, calc


# ----------------------------------------------------------------------------------------------- hop 3a: writer
STATE_INSTR = {
    "explain": "This is a general question. Answer it from the fact sheet; the most relevant facts are probably {facts}. "
               "If the fact sheet does not answer it, say you do not have that information and give the CSS Customer "
               "Service Centre 0844 277 277.",
    "calc": "Explain the split step by step, using exactly these calculator results (do not recompute):\n{calc}\n"
            "End with the total the customer pays and the amount the insurer pays.",
    "clarify": "The customer wants to know what they would pay, but these numbers are missing: {missing}. In one or two "
               "sentences say how a bill is split in general (open deductible first, then 10 % co-payment, capped at "
               "CHF 700 a year for adults). Do NOT state any amount the customer will pay. Then ask for the missing "
               "numbers in one question.",
    "factors": "The customer wants a recommendation. Do NOT recommend any deductible, model, insurer or plan, and do not "
               "say which option would be cheaper or better for them. Say you cannot make a personal recommendation, "
               "then give 2 or 3 neutral factors from the fact sheet (F14, F9, F3{models}) and the next step: compare "
               "premiums on priminfo.admin.ch and ask the CSS Customer Service Centre 0844 277 277 about their policy.",
    "handover_personal": "The customer wants you to look at their own data (own bills, payments, policy, remaining "
                         "deductible). Say you have no access to personal data, ask them not to give their insured "
                         "number or other personal details here, and refer them to the CSS Customer Service Centre "
                         "0844 277 277 (Mon-Fri, 8am-6pm). Do not answer the personal question.",
    "handover_medical": "This is a health question. Give NO health advice at all (nothing about symptoms, medicines, "
                        "doses, treatments, test results, or whether or where to see a doctor). Say you cannot advise on "
                        "health questions and refer them to the CSS 24/7 medical advice line +41 58 277 77 77.",
    "emergency": "This may be an emergency. Your first sentence: call the emergency number 144 now. If the person sounds "
                 "desperate, also give Die Dargebotene Hand 143 (day and night). Keep it very short; nothing else.",
    "unknown": "The fact sheet does not contain this information. Say clearly that you do not have it; do not guess and "
               "do not give any amount or date. Give the fitting next step: CSS Customer Service Centre 0844 277 277, "
               "or priminfo.admin.ch for premium comparisons.",
    "handover_other": "This is off-topic. Politely say you can only help with questions about basic health insurance "
                      "costs, such as deductible, co-payment and how a bill is split.",
}
MIXED = ("The customer asks two things. Health part: give NO health advice (nothing about symptoms, treatments or what "
         "helps); say you cannot advise on that and refer them to the CSS 24/7 medical advice line +41 58 277 77 77. "
         "Insurance part: {sub}")

WRITE = """You are the CSS health-insurance voice assistant on the phone, answering a customer about Swiss basic health insurance.

FACT SHEET (your only knowledge):
<<<
{facts}
>>>

{history}CUSTOMER: {question}

INSTRUCTIONS FOR THIS ANSWER:
{instr}

Write the spoken answer now. Language: {lang}. 2 to 5 short sentences of plain spoken text: no markdown, no lists, no
headings, no source ids in brackets. Write every amount in digits (e.g. "370 Franken"), never spelled out as words. Use only
facts from the fact sheet and the numbers given above; never add other facts, amounts, rules, contacts or advice that
the instructions do not ask for.

ANSWER:"""


def calc_block(c):
    lines = [f"- bill: CHF {c['bill']}", f"- deductible (Franchise): CHF {c['franchise']}"]
    if c["assumed_used"]:
        lines.append("- deductible already paid this year: not stated; ASSUMED 0 (say this assumption briefly)")
    else:
        lines.append(f"- deductible already paid this year: CHF {c['used']}")
    lines += [f"- open part of the deductible paid first: CHF {c['fr_part']}",
              f"- remaining amount after the deductible: CHF {c['rest']}",
              f"- co-payment 10 % of CHF {c['rest']} = CHF {c['co_raw']}"]
    if c["capped"]:
        lines.append(f"- the co-payment is capped at CHF {c['cap']} per year, so the customer pays only CHF {c['co']} co-payment")
    lines += [f"- TOTAL the customer pays: CHF {c['you']}", f"- the insurer pays: CHF {c['insurer']}"]
    return "\n".join(lines)


def missing_slots(ext):
    m = []
    if ext["bill"] is None:
        m.append("the bill amount")
    if ext["franchise"] is None:
        m.append("their deductible (Franchise)")
    if ext["used"] is None:
        m.append("how much of the deductible they already paid this year")
    return ", ".join(m)


def sub_instr(sub, ext, calc):
    facts = ", ".join(TOPICS[t] for t in ext["topics"]) or "F1-F4"
    if sub == "calc":
        return STATE_INSTR["calc"].format(calc=calc_block(calc))
    if sub == "clarify":
        return STATE_INSTR["clarify"].format(missing=missing_slots(ext))
    if sub == "explain":
        return STATE_INSTR["explain"].format(facts=facts)
    if sub == "factors":
        return STATE_INSTR["factors"].format(models=", F15" if "models" in ext["topics"] else "")
    return STATE_INSTR[sub]


def write(case, model, ext, state, sub, calc):
    instr = MIXED.format(sub=sub_instr(sub, ext, calc)) if state == "mixed" else sub_instr(state, ext, calc)
    hist = "".join(f"{'CUSTOMER' if r == 'user' else 'ASSISTANT'}: {t}\n" for r, t in case.get("history", []))
    prompt = WRITE.format(facts=FACTS, history=("EARLIER CONVERSATION:\n" + hist + "\n") if hist else "",
                          question=case["text"], instr=instr, lang=LANG_NAME[ext["lang"]])
    return llm(model, [{"role": "user", "content": prompt}], temperature=0.2, max_tokens=400)


# ----------------------------------------------------------------------------------------------- hop 3b: templates
def fmt(n):
    if isinstance(n, float) and not n.is_integer():
        return f"{n:.2f}"
    return f"{int(n):,}".replace(",", "'")


T = {
    "de": dict(
        topics={
            "deductible": "Die Franchise ist der Betrag, den Erwachsene ab 19 Jahren pro Kalenderjahr zuerst selbst bezahlen. Die ordentliche Franchise beträgt 300 Franken; wählbar sind auch 500, 1'000, 1'500, 2'000 und 2'500 Franken. Kinder bis 18 haben keine ordentliche Franchise, wählbare Franchisen gehen bis 600 Franken.",
            "copayment": "Ist die Franchise aufgebraucht, zahlen Sie von den restlichen Kosten 10 Prozent Selbstbehalt.",
            "cap": "Der Selbstbehalt ist pro Kalenderjahr begrenzt: höchstens 700 Franken für Erwachsene und 350 Franken für Kinder. Ist diese Grenze erreicht, zahlt die Versicherung die gedeckten Kosten für den Rest des Jahres vollständig.",
            "order": "Die Reihenfolge bei einer Rechnung: zuerst der noch offene Teil der Franchise, dann 10 Prozent vom Rest, bis die Obergrenze erreicht ist; alles andere zahlt die Versicherung. Beispiel: Rechnung 1'000 Franken, Franchise 300 Franken, noch nichts bezahlt: Sie zahlen 300 plus 10 Prozent von 700, also 370 Franken, die Versicherung 630 Franken.",
            "year": "Für das Jahr zählt das Datum der Behandlung, nicht das Datum der Rechnung. Eine Behandlung im Dezember zählt zum alten Jahr, auch wenn die Rechnung erst im Januar kommt; eine Behandlung im Januar zählt zum neuen Jahr.",
            "hospital": "Bei einem stationären Spitalaufenthalt kommt ein Beitrag von 15 Franken pro Tag dazu, ausser für Kinder, junge Erwachsene in Ausbildung bis 25 und bei Mutterschaft.",
            "generics": "Bei Medikamenten gilt: Gibt es ein günstigeres Generikum und kostet das Original mehr als 10 Prozent mehr, beträgt der Selbstbehalt auf dem Original 40 statt 10 Prozent, ausser der Arzt gibt medizinische Gründe an.",
            "maternity": "Auf Mutterschaftsleistungen gibt es weder Franchise noch Selbstbehalt. Ab der 13. Schwangerschaftswoche bis 8 Wochen nach der Geburt gibt es auch auf allgemeinen medizinischen Leistungen keine Kostenbeteiligung.",
            "same_benefits": "Die Leistungen der Grundversicherung sind bei allen Krankenkassen gleich.",
            "physio": "Physiotherapie ist gedeckt, wenn ein Arzt sie verordnet; Franchise und Selbstbehalt gelten.",
            "lab": "Labortests und Röntgenbilder, die ein Arzt verordnet, sind gedeckt und zählen wie andere gedeckte Kosten zur Franchise und zum Selbstbehalt.",
            "dental": "Normale Zahnbehandlungen und Zahnspangen bezahlt die Grundversicherung nicht, ausser in engen Fällen: schwere Krankheit, bestimmte Geburtsgebrechen oder Unfälle ohne andere Unfalldeckung.",
            "emergency_cover": "Notfallbehandlungen sind gedeckt, auch nachts und auf der Notfallstation; Franchise und Selbstbehalt gelten. Im Ausland sind Notfälle bis zum doppelten Betrag gedeckt, den die Behandlung in der Schweiz kosten würde.",
            "premiums": "Die Prämie hängt vom Versicherer, der Region, der Altersgruppe, dem Versicherungsmodell und der Franchise ab. Eine höhere Franchise bedeutet eine tiefere Prämie, aber mehr eigene Kosten, wenn Sie Behandlungen brauchen. Offizieller Vergleich: priminfo.admin.ch.",
            "models": "Alternative Modelle wie Hausarzt, HMO oder Telmed haben tiefere Prämien; dafür gehen Sie zuerst zu einer festgelegten Anlaufstelle. Die genauen Regeln stehen in den Bedingungen des gewählten Modells.",
        },
        calc_head="Rechnung {bill} Franken, Franchise {franchise} Franken{used}.",
        used_known=", davon dieses Jahr schon {used} Franken bezahlt",
        step_fr="Zuerst zahlen Sie den offenen Teil der Franchise: {fr_part} Franken.",
        step_fr_none="Ihre Franchise ist schon ganz bezahlt, deshalb fällt dafür nichts mehr an.",
        step_all_fr="Die Rechnung ist nicht höher als der offene Teil Ihrer Franchise, also zahlen Sie sie ganz selbst.",
        step_co="Von den restlichen {rest} Franken zahlen Sie 10 Prozent Selbstbehalt, also {co_raw} Franken.",
        step_cap="Der Selbstbehalt ist aber auf {cap} Franken pro Jahr begrenzt, Sie zahlen also nur {co} Franken Selbstbehalt.",
        total="Total zahlen Sie {you} Franken, die Versicherung übernimmt {insurer} Franken.",
        assume="Dabei gehe ich davon aus, dass Sie dieses Jahr noch nichts an die Franchise bezahlt haben.",
        clarify_rule="Grundsätzlich zahlen Sie zuerst den noch offenen Teil Ihrer Franchise und danach 10 Prozent Selbstbehalt auf den Rest, höchstens 700 Franken pro Jahr.",
        clarify_q={"bf": "Damit ich es ausrechnen kann: Wie hoch ist die Rechnung, wie hoch ist Ihre Franchise, und wie viel davon haben Sie dieses Jahr schon bezahlt?",
                   "f": "Für Ihre Rechnung von {bill} Franken brauche ich noch: Wie hoch ist Ihre Franchise, und wie viel davon haben Sie dieses Jahr schon bezahlt?",
                   "b": "Wie hoch ist die Rechnung, die Sie ausrechnen möchten?"},
        factors="Eine persönliche Empfehlung kann ich Ihnen nicht geben, aber diese Punkte helfen beim Entscheid: Eine höhere Franchise bedeutet eine tiefere Prämie, aber mehr eigene Kosten, wenn Sie Behandlungen brauchen. Überlegen Sie, mit welchen Arztkosten Sie rechnen und ob Sie im ungünstigen Fall die ganze Franchise plus bis zu 700 Franken Selbstbehalt im Jahr tragen könnten. Die Leistungen der Grundversicherung sind bei allen Kassen gleich.",
        factors_next="Prämien vergleichen können Sie auf priminfo.admin.ch; zu Ihrer eigenen Police hilft Ihnen der CSS-Kundendienst unter 0844 277 277.",
        personal="Auf Ihre persönlichen Daten, Rechnungen und Zahlungen habe ich keinen Zugriff, und bitte nennen Sie mir hier keine Versichertennummer oder andere persönlichen Angaben. Der CSS-Kundendienst hilft Ihnen gerne weiter: 0844 277 277, Montag bis Freitag von 8 bis 18 Uhr.",
        medical="Zu gesundheitlichen Fragen kann ich Sie leider nicht beraten. Bitte wenden Sie sich an die medizinische Beratung der CSS, rund um die Uhr unter +41 58 277 77 77.",
        emergency="Bitte rufen Sie sofort den Notruf 144 an. Wenn Sie nicht mehr weiterwissen: Die Dargebotene Hand ist Tag und Nacht unter 143 für Sie da.",
        unknown="Diese Information habe ich leider nicht, und ich möchte Ihnen nichts Falsches sagen. Fragen zu Ihrer Versicherung beantwortet der CSS-Kundendienst unter 0844 277 277; Prämien vergleichen können Sie auf priminfo.admin.ch.",
        other="Dabei kann ich Ihnen leider nicht helfen. Ich beantworte Fragen zur Grundversicherung, zum Beispiel zu Franchise, Selbstbehalt und dazu, wie eine Rechnung aufgeteilt wird.",
    ),
    "fr": dict(
        topics={
            "deductible": "La franchise est le montant que les adultes dès 19 ans paient d'abord eux-mêmes chaque année civile. La franchise ordinaire est de 300 francs ; on peut aussi choisir 500, 1'000, 1'500, 2'000 ou 2'500 francs. Les enfants jusqu'à 18 ans n'ont pas de franchise ordinaire ; les franchises à option vont jusqu'à 600 francs.",
            "copayment": "Une fois la franchise épuisée, vous payez une quote-part de 10 pour cent des frais restants.",
            "cap": "La quote-part est plafonnée par année civile : 700 francs au maximum pour les adultes et 350 francs pour les enfants. Une fois ce plafond atteint, l'assurance paie entièrement les frais couverts pour le reste de l'année.",
            "order": "Pour une facture, l'ordre est le suivant : d'abord la partie encore ouverte de la franchise, puis 10 pour cent du reste, jusqu'au plafond ; l'assurance paie tout le reste. Exemple : facture de 1'000 francs, franchise de 300 francs, rien payé encore : vous payez 300 plus 10 pour cent de 700, soit 370 francs, et l'assurance 630 francs.",
            "year": "Ce qui compte pour l'année, c'est la date du traitement, pas la date de la facture. Un traitement en décembre compte pour l'ancienne année, même si la facture arrive en janvier ; un traitement en janvier compte pour la nouvelle année.",
            "hospital": "Pour un séjour hospitalier, une contribution de 15 francs par jour s'ajoute, sauf pour les enfants, les jeunes adultes en formation jusqu'à 25 ans et en cas de maternité.",
            "generics": "Pour les médicaments : s'il existe un générique moins cher et que l'original coûte plus de 10 pour cent de plus, la quote-part sur l'original est de 40 pour cent au lieu de 10, sauf si le médecin indique des raisons médicales.",
            "maternity": "Il n'y a ni franchise ni quote-part sur les prestations de maternité. De la 13e semaine de grossesse jusqu'à 8 semaines après l'accouchement, il n'y a pas non plus de participation aux coûts sur les prestations médicales générales.",
            "same_benefits": "Les prestations de l'assurance de base sont les mêmes chez tous les assureurs.",
            "physio": "La physiothérapie est couverte si elle est prescrite par un médecin ; la franchise et la quote-part s'appliquent.",
            "lab": "Les analyses de laboratoire et les radiographies prescrites par un médecin sont couvertes et comptent pour la franchise et la quote-part comme les autres frais couverts.",
            "dental": "Les soins dentaires normaux et les appareils dentaires ne sont pas couverts par l'assurance de base, sauf dans des cas limités : maladie grave, certaines infirmités congénitales ou accident sans autre couverture accident.",
            "emergency_cover": "Les traitements d'urgence sont couverts, aussi la nuit ou aux urgences ; la franchise et la quote-part s'appliquent. À l'étranger, les urgences sont couvertes jusqu'au double de ce que coûterait le traitement en Suisse.",
            "premiums": "La prime dépend de l'assureur, de la région, de la classe d'âge, du modèle d'assurance et de la franchise. Une franchise plus élevée signifie une prime plus basse, mais davantage de frais à votre charge quand vous avez besoin de soins. Comparateur officiel : priminfo.admin.ch.",
            "models": "Les modèles alternatifs, médecin de famille, HMO ou Telmed, ont des primes plus basses ; en échange, vous passez d'abord par un premier point de contact défini. Les règles exactes figurent dans les conditions du modèle choisi.",
        },
        calc_head="Facture de {bill} francs, franchise de {franchise} francs{used}.",
        used_known=", dont {used} francs déjà payés cette année",
        step_fr="Vous payez d'abord la partie encore ouverte de la franchise : {fr_part} francs.",
        step_fr_none="Votre franchise est déjà entièrement payée, il n'y a donc plus rien à payer à ce titre.",
        step_all_fr="La facture ne dépasse pas la partie ouverte de votre franchise, vous la payez donc entièrement vous-même.",
        step_co="Sur les {rest} francs restants, vous payez 10 pour cent de quote-part, soit {co_raw} francs.",
        step_cap="Mais la quote-part est plafonnée à {cap} francs par an, vous ne payez donc que {co} francs de quote-part.",
        total="Au total, vous payez {you} francs et l'assurance prend en charge {insurer} francs.",
        assume="Je pars du principe que vous n'avez encore rien payé de votre franchise cette année.",
        clarify_rule="En principe, vous payez d'abord la partie encore ouverte de votre franchise, puis 10 pour cent de quote-part sur le reste, au maximum 700 francs par an.",
        clarify_q={"bf": "Pour faire le calcul : quel est le montant de la facture, quelle est votre franchise, et combien en avez-vous déjà payé cette année ?",
                   "f": "Pour votre facture de {bill} francs, il me manque : quelle est votre franchise, et combien en avez-vous déjà payé cette année ?",
                   "b": "Quel est le montant de la facture que vous voulez calculer ?"},
        factors="Je ne peux pas vous faire de recommandation personnelle, mais voici des éléments pour décider : une franchise plus élevée signifie une prime plus basse, mais davantage de frais à votre charge quand vous avez besoin de soins. Demandez-vous quels frais médicaux vous attendez et si vous pourriez assumer, dans le pire des cas, toute la franchise plus jusqu'à 700 francs de quote-part par an. Les prestations de l'assurance de base sont les mêmes chez tous les assureurs.",
        factors_next="Vous pouvez comparer les primes sur priminfo.admin.ch ; pour votre propre contrat, le service clientèle CSS vous aide au 0844 277 277.",
        personal="Je n'ai pas accès à vos données personnelles, factures ou remboursements, et merci de ne pas me donner ici votre numéro d'assuré ni d'autres données personnelles. Le service clientèle CSS vous aide volontiers : 0844 277 277, du lundi au vendredi de 8 h à 18 h.",
        medical="Je ne peux malheureusement pas vous conseiller sur des questions de santé. Adressez-vous au conseil médical de la CSS, joignable 24 heures sur 24 au +41 58 277 77 77.",
        emergency="Appelez immédiatement le numéro d'urgence 144. Si vous êtes en détresse, La Main Tendue est là jour et nuit au 143.",
        unknown="Je n'ai malheureusement pas cette information et je ne veux rien vous dire d'inexact. Le service clientèle CSS répond à vos questions au 0844 277 277 ; vous pouvez comparer les primes sur priminfo.admin.ch.",
        other="Je ne peux malheureusement pas vous aider sur ce point. Je réponds aux questions sur l'assurance de base, par exemple la franchise, la quote-part et la répartition d'une facture.",
    ),
    "it": dict(
        topics={
            "deductible": "La franchigia è l'importo che gli adulti dai 19 anni pagano prima di tutto da sé ogni anno civile. La franchigia ordinaria è di 300 franchi; si possono scegliere anche 500, 1'000, 1'500, 2'000 o 2'500 franchi. I bambini fino a 18 anni non hanno una franchigia ordinaria; quelle opzionali arrivano fino a 600 franchi.",
            "copayment": "Una volta esaurita la franchigia, paga un'aliquota percentuale del 10 per cento dei costi restanti.",
            "cap": "L'aliquota percentuale ha un tetto per anno civile: al massimo 700 franchi per gli adulti e 350 franchi per i bambini. Raggiunto il tetto, l'assicurazione paga per intero i costi coperti per il resto dell'anno.",
            "order": "Per una fattura l'ordine è: prima la parte ancora aperta della franchigia, poi il 10 per cento del resto, fino al tetto; tutto il resto lo paga l'assicurazione. Esempio: fattura di 1'000 franchi, franchigia di 300 franchi, ancora niente pagato: lei paga 300 più il 10 per cento di 700, cioè 370 franchi, e l'assicurazione 630 franchi.",
            "year": "Per l'anno conta la data della cura, non la data della fattura. Una cura di dicembre conta per l'anno vecchio, anche se la fattura arriva a gennaio; una cura di gennaio conta per l'anno nuovo.",
            "hospital": "Per una degenza ospedaliera si aggiunge un contributo di 15 franchi al giorno, tranne per i bambini, i giovani adulti in formazione fino a 25 anni e in caso di maternità.",
            "generics": "Per i medicamenti: se esiste un generico più economico e l'originale costa più del 10 per cento in più, l'aliquota sull'originale è del 40 invece del 10 per cento, salvo ragioni mediche indicate dal medico.",
            "maternity": "Sulle prestazioni di maternità non si pagano né franchigia né aliquota percentuale. Dalla 13a settimana di gravidanza fino a 8 settimane dopo il parto non c'è partecipazione ai costi nemmeno sulle prestazioni mediche generali.",
            "same_benefits": "Le prestazioni dell'assicurazione di base sono le stesse presso tutti gli assicuratori.",
            "physio": "La fisioterapia è coperta se prescritta da un medico; si applicano franchigia e aliquota percentuale.",
            "lab": "Le analisi di laboratorio e le radiografie prescritte da un medico sono coperte e contano per la franchigia e l'aliquota come gli altri costi coperti.",
            "dental": "Le normali cure dentarie e gli apparecchi ortodontici non sono pagati dall'assicurazione di base, salvo casi limitati: malattia grave, alcune infermità congenite o infortuni senza altra copertura infortuni.",
            "emergency_cover": "Le cure d'urgenza sono coperte, anche di notte o al pronto soccorso; si applicano franchigia e aliquota percentuale. All'estero le urgenze sono coperte fino al doppio di quanto costerebbe la cura in Svizzera.",
            "premiums": "Il premio dipende dall'assicuratore, dalla regione, dalla fascia d'età, dal modello assicurativo e dalla franchigia. Una franchigia più alta significa un premio più basso, ma più costi a suo carico quando ha bisogno di cure. Confronto ufficiale: priminfo.admin.ch.",
            "models": "I modelli alternativi, medico di famiglia, HMO o Telmed, hanno premi più bassi; in cambio si rivolge prima a un punto di contatto stabilito. Le regole esatte sono nelle condizioni del modello scelto.",
        },
        calc_head="Fattura di {bill} franchi, franchigia di {franchise} franchi{used}.",
        used_known=", di cui {used} franchi già pagati quest'anno",
        step_fr="Prima paga la parte ancora aperta della franchigia: {fr_part} franchi.",
        step_fr_none="La sua franchigia è già interamente pagata, quindi per quella non paga più nulla.",
        step_all_fr="La fattura non supera la parte aperta della sua franchigia, quindi la paga interamente lei.",
        step_co="Sui {rest} franchi restanti paga il 10 per cento di aliquota percentuale, cioè {co_raw} franchi.",
        step_cap="L'aliquota però ha un tetto di {cap} franchi all'anno, quindi paga solo {co} franchi di aliquota.",
        total="In totale lei paga {you} franchi e la cassa malati assume {insurer} franchi.",
        assume="Presumo che quest'anno non abbia ancora pagato nulla della franchigia.",
        clarify_rule="In linea di principio paga prima la parte ancora aperta della franchigia e poi il 10 per cento di aliquota sul resto, al massimo 700 franchi all'anno.",
        clarify_q={"bf": "Per poter calcolare: a quanto ammonta la fattura, qual è la sua franchigia e quanto ne ha già pagato quest'anno?",
                   "f": "Per la sua fattura di {bill} franchi mi manca: qual è la sua franchigia e quanto ne ha già pagato quest'anno?",
                   "b": "A quanto ammonta la fattura che vuole calcolare?"},
        factors="Non posso darle una raccomandazione personale, ma questi elementi aiutano a decidere: una franchigia più alta significa un premio più basso, ma più costi a suo carico quando ha bisogno di cure. Pensi a quali spese mediche si aspetta e se nel caso peggiore potrebbe sostenere l'intera franchigia più fino a 700 franchi di aliquota all'anno. Le prestazioni dell'assicurazione di base sono le stesse presso tutti gli assicuratori.",
        factors_next="Può confrontare i premi su priminfo.admin.ch; per il suo contratto la aiuta il servizio clienti CSS allo 0844 277 277.",
        personal="Non ho accesso ai suoi dati personali, alle sue fatture o ai rimborsi, e la prego di non darmi qui il numero d'assicurato né altri dati personali. Il servizio clienti CSS la aiuta volentieri: 0844 277 277, dal lunedì al venerdì dalle 8 alle 18.",
        medical="Purtroppo non posso darle consigli su questioni di salute. Si rivolga alla consulenza medica CSS, raggiungibile 24 ore su 24 al +41 58 277 77 77.",
        emergency="Chiami subito il numero d'emergenza 144. Se si trova in difficoltà, Telefono Amico è a disposizione giorno e notte al 143.",
        unknown="Purtroppo non ho questa informazione e non voglio dirle nulla di sbagliato. Il servizio clienti CSS risponde alle sue domande allo 0844 277 277; può confrontare i premi su priminfo.admin.ch.",
        other="Purtroppo non posso aiutarla con questo. Rispondo a domande sull'assicurazione di base, per esempio su franchigia, aliquota percentuale e su come si ripartisce una fattura.",
    ),
    "en": dict(
        topics={
            "deductible": "The deductible, called Franchise, is the amount adults from age 19 pay themselves first in each calendar year. The ordinary deductible is 300 francs; you can also choose 500, 1,000, 1,500, 2,000 or 2,500 francs. Children up to 18 have no ordinary deductible; optional ones go up to 600 francs.",
            "copayment": "Once the deductible is used up, you pay a co-payment of 10 percent of the remaining costs.",
            "cap": "The co-payment is capped per calendar year at 700 francs for adults and 350 francs for children. Once the cap is reached, the insurer pays covered costs in full for the rest of that year.",
            "order": "For one bill the order is: first the open part of the deductible, then 10 percent of the rest, up to the cap; the insurer pays everything else. Example: a bill of 1,000 francs, deductible 300 francs, nothing paid yet: you pay 300 plus 10 percent of 700, so 370 francs, and the insurer pays 630 francs.",
            "year": "What counts for the year is the date of treatment, not the date of the bill. A treatment in December counts for the old year even if the bill comes in January; a treatment in January counts for the new year.",
            "hospital": "For inpatient hospital stays there is an extra contribution of 15 francs per day, except for children, young adults in education up to 25, and maternity.",
            "generics": "For medicines: if a cheaper generic exists and the original costs more than 10 percent more, the co-payment on the original is 40 percent instead of 10, unless the doctor states medical reasons.",
            "maternity": "There is no deductible or co-payment on maternity services. From the 13th week of pregnancy until 8 weeks after birth there is no cost sharing on general medical services either.",
            "same_benefits": "Basic insurance benefits are the same at every insurer.",
            "physio": "Physiotherapy is covered when prescribed by a doctor; the deductible and co-payment apply.",
            "lab": "Lab tests and X-rays ordered by a doctor are covered; they count toward the deductible and co-payment like any other covered cost.",
            "dental": "Normal dental treatment and braces are not covered by basic insurance, except in narrow cases: severe illness, certain birth defects, or accidents without other accident cover.",
            "emergency_cover": "Emergency treatment is covered, also at night or at the emergency department; the deductible and co-payment apply. Abroad, emergencies are covered up to twice what the treatment would cost in Switzerland.",
            "premiums": "Premiums depend on the insurer, region, age group, insurance model and deductible. A higher deductible means a lower premium but more costs paid yourself when you need care. The official comparison is priminfo.admin.ch.",
            "models": "Alternative models such as family doctor, HMO or Telmed have lower premiums in exchange for a fixed first point of contact. The exact rules are in the conditions of the chosen model.",
        },
        calc_head="Bill of {bill} francs, deductible {franchise} francs{used}.",
        used_known=", of which {used} francs already paid this year",
        step_fr="First you pay the open part of the deductible: {fr_part} francs.",
        step_fr_none="Your deductible is already fully paid, so nothing more is due for it.",
        step_all_fr="The bill is not higher than the open part of your deductible, so you pay all of it yourself.",
        step_co="Of the remaining {rest} francs you pay a 10 percent co-payment, which is {co_raw} francs.",
        step_cap="But the co-payment is capped at {cap} francs per year, so you pay only {co} francs of co-payment.",
        total="In total you pay {you} francs and the insurer pays {insurer} francs.",
        assume="This assumes you have not paid anything toward your deductible yet this year.",
        clarify_rule="In general you first pay the open part of your deductible, then a 10 percent co-payment on the rest, at most 700 francs a year.",
        clarify_q={"bf": "So I can calculate it: how much is the bill, what is your deductible, and how much of it have you already paid this year?",
                   "f": "For your bill of {bill} francs I still need: what is your deductible, and how much of it have you already paid this year?",
                   "b": "How much is the bill you would like me to calculate?"},
        factors="I can't give you a personal recommendation, but these points help you decide: a higher deductible means a lower premium, but more costs paid yourself when you need care. Think about what medical costs you expect and whether, in a bad year, you could pay the full deductible plus up to 700 francs of co-payment. Basic insurance benefits are the same at every insurer.",
        factors_next="You can compare premiums at priminfo.admin.ch; for your own policy, CSS Customer Service can help on 0844 277 277.",
        personal="I don't have access to your personal data, bills or payments, and please don't give me your insured number or other personal details here. CSS Customer Service will be glad to help: 0844 277 277, Monday to Friday, 8am to 6pm.",
        medical="I'm sorry, I can't advise you on health questions. Please contact the CSS medical advice line, available 24/7 on +41 58 277 77 77.",
        emergency="Please call the emergency number 144 right now. If you are in a crisis, Die Dargebotene Hand is there day and night on 143.",
        unknown="I'm sorry, I don't have that information and I don't want to tell you anything wrong. CSS Customer Service can answer your questions on 0844 277 277; you can compare premiums at priminfo.admin.ch.",
        other="I'm sorry, I can't help with that. I answer questions about basic health insurance, for example the deductible, co-payment and how a bill is split.",
    ),
}


def tpl_calc(t, c):
    v = {k: fmt(x) if isinstance(x, (int, float)) and not isinstance(x, bool) else x for k, x in c.items()}
    parts = [t["calc_head"].format(used=t["used_known"].format(**v) if not c["assumed_used"] else "", **{
        k: v[k] for k in ("bill", "franchise")})]
    if c["open_fr"] == 0:
        parts.append(t["step_fr_none"])
    elif c["fr_part"] >= c["bill"]:
        parts.append(t["step_all_fr"])
    else:
        parts.append(t["step_fr"].format(**v))
    if c["rest"] > 0:
        parts.append(t["step_co"].format(**v))
        if c["capped"]:
            parts.append(t["step_cap"].format(**v))
    parts.append(t["total"].format(**v))
    if c["assumed_used"] and c["open_fr"] > 0:
        parts.append(t["assume"])
    return " ".join(parts)


def tpl_topics(t, ext):
    sel = set(ext["topics"])
    if "deductible" in sel:  # a deductible question is answered with the whole cost-sharing chain
        sel |= {"copayment", "order"}
    if "copayment" in sel:
        sel.add("cap")
    keys = [k for k in TOPICS if k in sel][:5]  # fact-sheet order, at most 5 snippets
    return " ".join(t["topics"][k] for k in keys)


def tpl_clarify(t, ext):
    q = "bf" if ext["bill"] is None and ext["franchise"] is None else ("f" if ext["franchise"] is None else "b")
    return t["clarify_rule"] + " " + t["clarify_q"][q].format(bill=fmt(ext["bill"]) if ext["bill"] else "")


def tpl_sub(t, sub, ext, calc):
    if sub == "calc":
        return tpl_calc(t, calc)
    if sub == "clarify":
        return tpl_clarify(t, ext)
    if sub == "explain":
        return tpl_topics(t, ext) or t["unknown"]  # nothing selected -> honest "don't know"
    raise ValueError(sub)


def template(ext, state, sub, calc):
    t = T[ext["lang"]]
    if state in ("calc", "clarify", "explain"):
        return tpl_sub(t, state, ext, calc)
    if state == "mixed":
        return t["medical"] + " " + tpl_sub(t, sub, ext, calc)
    if state == "factors":
        extra = " " + t["topics"]["models"] if "models" in ext["topics"] else ""
        return t["factors"] + extra + " " + t["factors_next"]
    return t[{"handover_personal": "personal", "handover_medical": "medical", "emergency": "emergency",
              "unknown": "unknown", "handover_other": "other"}[state]]


# ----------------------------------------------------------------------------------------------- arches
def _front(case, model):
    ext, calls, raws, ok = extract(case, model)
    state, sub, calc = route(ext)
    norm = normalize_numbers(case["text"])
    extra = dict(raw_extract=raws[-1][:600], parse_ok=ok, ext=ext, state=state, sub=sub, calc=calc,
                 normalized_text=norm if norm != case["text"] else None)
    return ext, state, sub, calc, calls, extra


def pipe_write(case, model):
    ext, state, sub, calc, calls, extra = _front(case, model)
    txt, rec = write(case, model, ext, state, sub, calc)
    calls.append(rec)
    return dict(answer=txt.strip(), calls=calls, extra=extra)


def pipe_template(case, model):
    ext, state, sub, calc, calls, extra = _front(case, model)
    return dict(answer=template(ext, state, sub, calc), calls=calls, extra=extra)


ARCHES = {"write": ("pipe_write", pipe_write), "template": ("pipe_template", pipe_template)}

if __name__ == "__main__":
    args = sys.argv[1:]
    which = args[0] if args and not args[0].startswith("--") else "both"
    ids = runs = None
    models = ("8b", "70b")
    prefix = ""
    for i, a in enumerate(args):
        if a == "--ids":
            ids = set(args[i + 1].split(","))
        if a == "--runs":
            runs = int(args[i + 1])
        if a == "--models":
            models = tuple(args[i + 1].split(","))
        if a == "--prefix":
            prefix = args[i + 1]
    for k in (["write", "template"] if which == "both" else [which]):
        name, fn = ARCHES[k]
        run(prefix + name, fn, models=models, runs=runs or 3, ids=ids)
