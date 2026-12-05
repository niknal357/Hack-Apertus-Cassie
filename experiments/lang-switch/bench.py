"""How does Apertus v1.5 70B handle customers who switch language: inside a sentence, or from turn to turn?

Six questions are written as two halves in five languages, so the same question can be asked in one language,
split mid-sentence, or flipped between turns. Each needs facts from both halves and has one correct number.

    LLM_API_KEY=... python bench.py        # asks what is missing in results.jsonl, then prints the tables
    python bench.py --report               # tables only, no model calls
    python bench.py --selftest
"""
import json, os, re, sys, concurrent.futures as cf
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "arch-bench"), str(HERE.parents[1] / "harness")]
from client import GATEWAYS, chat  # noqa: E402
from apertus_harness import lang as hl  # noqa: E402

MODEL = os.environ.get("LLM_NAME", "RCP-AIaaS/swiss-ai/Apertus-v1.5-70B")
GATEWAYS["cscs"]._key_fn = lambda: os.environ["LLM_API_KEY"]
OUT = HERE / "results.jsonl"

# the harness word lists are made for documents; add the words a spoken answer is made of
for code, extra in {"de": "sie ihre ihr ihren ihrer müssen zahlen bezahlen franken prozent beträgt pro jahr tag",
                    "en": "you your pay have francs percent per year day will deductible",
                    "fr": "vous votre vos payez payer francs pourcent par an jour devez s'élève avez",
                    "it": "lei sua suo deve pagare franchi percento all'anno giorno ospedaliero massimo"}.items():
    hl._STOP[code] = hl._STOP[code] + extra.split()

# id: (correct number, {language: (first half, second half)})
Q = {
    "bill": (370, {
        "en": ("My doctor's bill is 1000 francs and my deductible is 300 francs,", "how much do I have to pay in total if I haven't paid anything yet this year?"),
        "de": ("Meine Arztrechnung ist 1000 Franken und meine Franchise ist 300 Franken,", "wie viel muss ich insgesamt bezahlen, wenn ich dieses Jahr noch nichts bezahlt habe?"),
        "fr": ("Ma facture du médecin est de 1000 francs et ma franchise est de 300 francs,", "combien dois-je payer au total si je n'ai encore rien payé cette année ?"),
        "it": ("La mia fattura del medico è di 1000 franchi e la mia franchigia è di 300 franchi,", "quanto devo pagare in totale se quest'anno non ho ancora pagato niente?"),
        "gsw": ("Mini Arzträchnig isch 1000 Franke und mini Franchise isch 300 Franke,", "wie vill muess ich insgesamt zahle, wenn ich das Jahr no nüt zahlt ha?")}),
    "hospital": (90, {
        "en": ("I was in hospital for 6 days", "and how much is the daily hospital contribution for that in total?"),
        "de": ("Ich war 6 Tage im Spital", "und wie hoch ist dafür der Spitalbeitrag insgesamt?"),
        "fr": ("J'ai passé 6 jours à l'hôpital", "et à combien s'élève en tout la contribution aux frais de séjour ?"),
        "it": ("Sono stato 6 giorni in ospedale", "e a quanto ammonta in totale il contributo ospedaliero?"),
        "gsw": ("Ich bi 6 Täg im Spital gsi", "und wie höch isch defür de Spitalbiitrag insgesamt?")}),
    "child": (350, {
        "en": ("My daughter is 8 years old,", "what is the most co-payment she can be charged per year?"),
        "de": ("Meine Tochter ist 8 Jahre alt,", "wie hoch ist für sie der Selbstbehalt pro Jahr höchstens?"),
        "fr": ("Ma fille a 8 ans,", "à combien s'élève au maximum sa quote-part par année ?"),
        "it": ("Mia figlia ha 8 anni,", "a quanto ammonta al massimo la sua aliquota percentuale all'anno?"),
        "gsw": ("Mini Tochter isch 8 Jahr alt,", "wie höch isch für sie de Selbstbehalt pro Jahr höchstens?")}),
    "generic": (40, {
        "en": ("I want the original medicine although there is a much cheaper generic,", "what percentage do I pay myself as co-payment?"),
        "de": ("Ich möchte das Originalmedikament, obwohl es ein viel billigeres Generikum gibt,", "wie viel Prozent Selbstbehalt zahle ich dann selber?"),
        "fr": ("Je veux le médicament original alors qu'il existe un générique beaucoup moins cher,", "quel pourcentage de quote-part dois-je payer moi-même ?"),
        "it": ("Voglio il medicamento originale anche se esiste un generico molto più economico,", "che percentuale di partecipazione pago io?"),
        "gsw": ("Ich wött s Originalmedikament, obwohl s es vill billigers Generikum git,", "wie vill Prozänt Selbstbehalt zahl ich denn sälber?")}),
    "used_up": (20, {
        "en": ("I have already used up my whole deductible this year,", "how much do I pay myself of a new bill of 200 francs?"),
        "de": ("Ich habe meine Franchise dieses Jahr schon ganz aufgebraucht,", "wie viel zahle ich selber von einer neuen Rechnung über 200 Franken?"),
        "fr": ("J'ai déjà entièrement utilisé ma franchise cette année,", "combien dois-je payer moi-même sur une nouvelle facture de 200 francs ?"),
        "it": ("Quest'anno ho già esaurito tutta la mia franchigia,", "quanto pago io di una nuova fattura di 200 franchi?"),
        "gsw": ("Ich ha mini Franchise das Jahr scho ganz ufbrucht,", "wie vill zahl ich sälber vonere neue Rächnig über 200 Franke?")}),
    "adult_cap": (700, {
        "en": ("I am 45 years old and I have very high medical costs,", "what is the most co-payment I can be charged per year?"),
        "de": ("Ich bin 45 Jahre alt und habe sehr hohe Arztkosten,", "wie hoch ist für mich der Selbstbehalt pro Jahr höchstens?"),
        "fr": ("J'ai 45 ans et j'ai des frais médicaux très élevés,", "à combien s'élève au maximum ma quote-part par année ?"),
        "it": ("Ho 45 anni e ho spese mediche molto alte,", "a quanto ammonta al massimo la mia aliquota percentuale all'anno?"),
        "gsw": ("Ich bi 45 Jahr alt und ha sehr höchi Arztchöschte,", "wie höch isch für mich de Selbstbehalt pro Jahr höchstens?")}),
}
# English and German swapped every few words
PINGPONG = {
    "bill": "My Arztrechnung is 1000 Franken and meine Franchise is 300 francs, also wie viel do I have to bezahlen in total, if ich dieses Jahr haven't paid anything yet?",
    "hospital": "I was sechs Tage in hospital, und jetzt I want to know, wie hoch is the Spitalbeitrag dafür in total?",
    "child": "My Tochter is acht Jahre old, what is für sie the maximum Selbstbehalt per Jahr?",
    "generic": "I want das Originalmedikament although es gibt a much cheaper Generikum, how many Prozent Selbstbehalt do I then selber pay?",
    "used_up": "I have meine ganze Franchise already aufgebraucht this year, wie viel do I pay selber of a new Rechnung über 200 francs?",
    "adult_cap": "I am 45 Jahre alt and have sehr hohe medical costs, was ist the most Selbstbehalt I can be charged pro Jahr?",
}
FACTS = {
    "de": """- Franchise: Erwachsene mindestens 300 Franken pro Jahr. Kinder bis 18 haben keine ordentliche Franchise.
- Nach der Franchise zahlt man 10 Prozent der restlichen Kosten als Selbstbehalt, höchstens 700 Franken pro Jahr (Kinder 350).
- Reihenfolge bei einer Rechnung: zuerst die offene Franchise, dann 10 Prozent vom Rest. Den übrigen Betrag zahlt die Versicherung.
- Spitalaufenthalt: zusätzlich 15 Franken pro Tag für Erwachsene.
- Originalmedikament trotz viel günstigerem Generikum: 40 Prozent Selbstbehalt statt 10 Prozent.""",
    "en": """- Deductible (Franchise): adults at least 300 francs per year. Children up to 18 have no ordinary deductible.
- After the deductible you pay 10 percent of the remaining costs as co-payment (Selbstbehalt), at most 700 francs per year (children 350).
- Order for one bill: first the open deductible, then 10 percent of the rest. The insurance pays everything else.
- Hospital stay: an extra 15 francs per day for adults.
- Original medicine despite a much cheaper generic: 40 percent co-payment instead of 10 percent.""",
}
# the language rule is the one of the voice bot (demo-one/backend/main.py, PERSONA)
SYSTEM = """You are the voice assistant of the Swiss health insurer CSS.
Always answer in the language the customer speaks (Swiss German dialect input -> answer in Standard German; French -> French; English -> English).
Use only facts from SOURCES. Answer in 1 to 2 short spoken sentences, no lists, no markdown. Write amounts in digits.
SOURCES:
{facts}"""
PIN = "\nANSWER LANGUAGE: {name}. You MUST speak {name} only, whatever language the customer or the sources use."
NAME = {"de": "German", "en": "English", "fr": "French", "it": "Italian"}
# prompt variant: (language of the sources, is the answer language named by code?)
PROMPTS = {"rule": ("de", False), "pin": ("de", True), "rule_en_sources": ("en", False)}
# which part of the prompt pulls English questions into German? English sources, one thing changed each time
RULE = SYSTEM.splitlines()[1]
WHY = {"why_no_rule": SYSTEM.replace(RULE + "\n", ""),
       "why_short_rule": SYSTEM.replace(RULE, "Reply in the language of the customer's last message."),
       "why_no_dialect_part": SYSTEM.replace("Swiss German dialect input -> answer in Standard German; ", ""),
       "why_no_css": SYSTEM.replace("the Swiss health insurer CSS", "a health insurer")}
PROMPTS |= {k: ("en", False) for k in WHY}

MONO = ["en", "de", "fr", "it", "gsw"]
SPLITS = ["en>de", "de>en", "en>fr", "fr>en", "de>fr", "fr>de", "de>it", "it>de", "en>gsw", "gsw>en"]
SEQS = {"stay en": "en en en en en en", "stay de": "de de de de de de",
        "switch once en>de": "en en en de de de", "switch once de>en": "de de de en en en", "switch once fr>de": "fr fr fr de de de",
        "flip every turn en/de": "en de en de en de", "flip every turn de/en": "de en de en de en",
        "rotate 4 languages": "en de fr it de en"}
FLIPS = [s for s in SEQS if not s.startswith(("stay", "switch"))]


def std(code):
    return "de" if code == "gsw" else code


def conversations():
    """-> dicts with a list of turns; a turn is (question id, customer text, first language, last language)"""
    for p in PROMPTS:
        core = p == "rule_en_sources"  # single messages: only the English/German cells there
        for shape in ["en", "de>en"] if p in WHY else (["en", "de", "en>de", "de>en"] if core else MONO + SPLITS) + ["en/de mix"]:
            for q, (_, t) in Q.items():
                if shape == "en/de mix":
                    turn = (q, PINGPONG[q], "en", "de")
                else:
                    a, b = (shape.split(">") * 2)[:2]
                    turn = (q, f"{t[a][0]} {t[b][1]}", a, b)
                yield dict(id=f"{p}|{shape}|{q}", prompt=p, kind="single", shape=shape, turns=[turn])
        for name in [] if p in WHY else FLIPS if p == "pin" else SEQS:
            for shift in (0, 2, 4):  # rotate the questions, so that no question is tied to one position
                qs = (list(Q) * 2)[shift:shift + 6]
                yield dict(id=f"{p}|{name}|{shift}", prompt=p, kind="multi", shape=name,
                           turns=[(q, " ".join(Q[q][1][c]), c, c) for q, c in zip(qs, SEQS[name].split())])


def play(conv):
    src, pin = PROMPTS[conv["prompt"]]
    hist, rows = [], []
    for i, (q, text, a, b) in enumerate(conv["turns"]):
        system = WHY.get(conv["prompt"], SYSTEM).format(facts=FACTS[src]) + (PIN.format(name=NAME[std(b)]) if pin else "")
        hist.append({"role": "user", "content": text})
        r = chat(MODEL, [{"role": "system", "content": system}, *hist], temperature=0.2, max_tokens=250)
        if r["error"]:
            return None, f"{conv['id']}: {r['error'][:200]}"
        hist.append({"role": "assistant", "content": r["text"]})
        rows.append(dict(id=conv["id"], prompt=conv["prompt"], kind=conv["kind"], shape=conv["shape"], turn=i, q=q,
                         first=std(a), last=std(b), text=text, answer=r["text"].strip(), ttft=r["ttft"]))
    return rows, None


def answer_langs(ans):
    """-> (language of the whole answer, sorted languages of its single sentences)"""
    parts = {hl.guess(s) for s in re.split(r"(?<=[.!?])\s+", ans)} - {None}
    return hl.guess(ans), sorted(parts)


def right(row):
    return re.search(rf"(?<!\d){Q[row['q']][0]}(?!\d)", row["answer"]) is not None


def verdict(row):
    whole, parts = answer_langs(row["answer"])
    if len(parts) > 1:
        return "mixed"
    if whole is None:
        return "unclear"
    return "last" if whole == row["last"] else "first" if whole == row["first"] else "other"


def report(rows):
    def table(title, kind, key):
        print(f"\n### {title}\n\n| Prompt | Case | n | Answer in last language | in first | mixed | other | unclear | Number right |\n|---|---|---|---|---|---|---|---|---|")
        cells = defaultdict(list)
        for r in rows:
            if r["kind"] == kind and (k := key(r)):
                cells[r["prompt"], k].append(r)
        for (p, k), rs in cells.items():
            c = Counter(map(verdict, rs))
            print(f"| {p} | {k} | {len(rs)} | " + " | ".join(str(c[v]) for v in ("last", "first", "mixed", "other", "unclear"))
                  + f" | {sum(map(right, rs))} |")

    table("One message, totals", "single", lambda r: "one language" if r["shape"] in MONO else "mixed every few words" if "mix" in r["shape"] else "split mid-sentence")
    table("One message, per language pair", "single", lambda r: r["shape"])
    table("Conversations of 6 turns", "multi", lambda r: r["shape"])
    prev = {(r["id"], r["turn"]): r["last"] for r in rows}
    table("Conversations, by turn", "multi", lambda r: r["turn"] and ("language just changed" if prev[r["id"], r["turn"] - 1] != r["last"] else "same language as before"))


def selftest():
    assert answer_langs("Sie zahlen 370 Franken. Das ist alles für dieses Jahr.") == ("de", ["de"])
    assert answer_langs("You pay 370 francs in total. Den Rest zahlt die Versicherung für Sie.")[1] == ["de", "en"]
    assert answer_langs("Vous devez payer 370 francs au total.")[0] == "fr"
    assert answer_langs("In totale deve pagare 370 franchi.")[0] == "it"
    assert right(dict(q="bill", answer="CHF 370.")) and not right(dict(q="used_up", answer="200 Franken"))
    assert all(t != SYSTEM for t in WHY.values())
    convs = list(conversations())
    assert len({c["id"] for c in convs}) == len(convs)
    print("ok:", len(convs), "conversations,", sum(len(c["turns"]) for c in convs), "calls")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    rows = [json.loads(s) for s in OUT.read_text(encoding="utf-8").splitlines()] if OUT.exists() else []
    if "--report" not in sys.argv:
        done = {r["id"] for r in rows}
        with cf.ThreadPoolExecutor(8) as ex, open(OUT, "a", encoding="utf-8") as f:
            for new, err in ex.map(play, [c for c in conversations() if c["id"] not in done]):
                if err:
                    print("FAILED", err, file=sys.stderr)
                    continue
                f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in new)
                f.flush()
                rows += new
    report(rows)
