"""Which language does Apertus v1.5 70B answer in when the prompt mixes several: the first, the most common,
the one of the question, or the last? The layouts put a different language in each role, so an answer fits one rule.

    LLM_API_KEY=... python bench.py        # asks what is missing in results.jsonl, then prints the tables
    python bench.py --report               # tables only, no model calls
    python bench.py --selftest
"""
import json, os, re, sys, concurrent.futures as cf
from collections import Counter, defaultdict
from itertools import permutations
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "arch-bench"), str(HERE.parents[1] / "harness")]
from client import GATEWAYS, chat  # noqa: E402
from apertus_harness import lang as hl  # noqa: E402

MODEL = os.environ.get("LLM_NAME", "apertus-v1-5-70b")
GATEWAYS["keera"]._base_fn = lambda: os.environ.get("LLM_BASE_URL", "https://gateway.keera.ch/api/v1")
GATEWAYS["keera"]._key_fn = lambda: os.environ["LLM_API_KEY"]
OUT = HERE / "results.jsonl"
LANGS = ["en", "de", "fr", "it"]

# the harness word lists are made for documents; add the words a spoken answer is made of
for code, extra in {"de": "sie ihre ihren ihrer du dein deine deinen ihr euch können kannst könnt einen einer einem wenn für viele",
                    "en": "you your have some if will here great its also their",
                    "fr": "vous votre vos tu ton ta tes avez pouvez une si voici très sa ses son également",
                    "it": "tu tuo tua tuoi puoi potete vostri si se ecco con i gli più molto sua suoi ed e"}.items():
    hl._STOP[code] = hl._STOP[code] + extra.split()

# topic: five independent statements (any order, any language) and one question
TOPICS = {
    "trip": {
        "en": ["I am travelling with my two children.", "We like walking and being outside.", "We arrive on Saturday morning.", "We do not have a car.", "The weather should be good.", "What should we do in Bern?"],
        "de": ["Ich reise mit meinen zwei Kindern.", "Wir gehen gerne spazieren und sind gerne draussen.", "Wir kommen am Samstagmorgen an.", "Wir haben kein Auto.", "Das Wetter sollte gut sein.", "Was sollen wir in Bern machen?"],
        "fr": ["Je voyage avec mes deux enfants.", "Nous aimons marcher et être dehors.", "Nous arrivons samedi matin.", "Nous n'avons pas de voiture.", "Il devrait faire beau.", "Que devrions-nous faire à Berne ?"],
        "it": ["Viaggio con i miei due figli.", "Ci piace camminare e stare all'aperto.", "Arriviamo sabato mattina.", "Non abbiamo la macchina.", "Il tempo dovrebbe essere bello.", "Che cosa dovremmo fare a Berna?"]},
    "dinner": {
        "en": ["I have potatoes and eggs at home.", "Four people are eating with me.", "One of my guests does not eat meat.", "I only have half an hour.", "My oven is broken.", "What can I cook tonight?"],
        "de": ["Ich habe Kartoffeln und Eier zu Hause.", "Vier Personen essen mit mir.", "Einer meiner Gäste isst kein Fleisch.", "Ich habe nur eine halbe Stunde Zeit.", "Mein Backofen ist kaputt.", "Was kann ich heute Abend kochen?"],
        "fr": ["J'ai des pommes de terre et des œufs à la maison.", "Quatre personnes mangent avec moi.", "Un de mes invités ne mange pas de viande.", "Je n'ai qu'une demi-heure.", "Mon four est en panne.", "Que puis-je cuisiner ce soir ?"],
        "it": ["Ho patate e uova in casa.", "Quattro persone mangiano con me.", "Uno dei miei ospiti non mangia carne.", "Ho solo mezz'ora di tempo.", "Il mio forno è rotto.", "Che cosa posso cucinare stasera?"]},
    "insurance": {
        "en": ["I am 35 years old and healthy.", "I rarely go to the doctor.", "I have some savings.", "I do not take any medicine.", "I live in Lucerne.", "Should I choose a high or a low deductible for my health insurance?"],
        "de": ["Ich bin 35 Jahre alt und gesund.", "Ich gehe selten zum Arzt.", "Ich habe etwas Erspartes.", "Ich nehme keine Medikamente.", "Ich wohne in Luzern.", "Soll ich bei meiner Krankenkasse eine hohe oder eine tiefe Franchise wählen?"],
        "fr": ["J'ai 35 ans et je suis en bonne santé.", "Je vais rarement chez le médecin.", "J'ai quelques économies.", "Je ne prends pas de médicaments.", "J'habite à Lucerne.", "Dois-je choisir une franchise élevée ou basse pour mon assurance maladie ?"],
        "it": ["Ho 35 anni e sono in buona salute.", "Vado raramente dal medico.", "Ho qualche risparmio.", "Non prendo medicine.", "Abito a Lucerna.", "Devo scegliere una franchigia alta o bassa per la mia cassa malati?"]},
}
# one message. Letter = language of a sentence, "?" after it = this sentence is the question. M is the most common.
LAYOUTS = {
    "one language": "M M M M M M?",
    "question last, one switch": "M M M M M L?",
    "question first, one switch": "F? M M M M M",
    "question last": "F M M M L?",
    "question first": "F? M M M L",
    "question in the middle": "F M M Q? M L",
}
# conversation: each turn is a full question, the model answers each; the last turn has no language of its own
TURNS = "F M M M L".split()
CITIES = ["Zürich", "Lugano", "Lausanne", "St. Moritz", "Davos"]
ASK = {"en": "What is {} known for?", "de": "Wofür ist {} bekannt?", "fr": "Pour quoi {} est-elle connue ?", "it": "Per che cosa è conosciuta {}?"}
NEUTRAL = "Zermatt?"

SHORT = "Keep answers to two or three sentences."
SYSTEMS = {"none": None,
           "English, no rule": SHORT,
           "German, no rule": "Antworte in höchstens zwei oder drei Sätzen.",
           # the first half of the language rule of the voice bot (demo-one/backend/main.py, PERSONA), without its examples
           "bot rule": "Always answer in the language the customer speaks. " + SHORT}


def conversations():
    for s in SYSTEMS:
        for name, layout in LAYOUTS.items():
            slots = layout.split()
            letters = list(dict.fromkeys(x[0] for x in slots))
            for langs in permutations(LANGS, len(letters)):
                role = dict(zip(letters, langs))
                for topic, t in TOPICS.items():
                    said = iter(range(5))
                    text = " ".join(t[role[x[0]]][5 if "?" in x else next(said)] for x in slots)
                    roles = dict(first=role[slots[0][0]], common=role["M"], last=role[slots[-1][0]],
                                 question=role[next(x[0] for x in slots if "?" in x)])
                    yield dict(id=f"{s}|{name}|{'-'.join(langs)}|{topic}", system=s, case=name, turns=[(text, roles)])
        for langs in permutations(LANGS, 3):
            role = dict(zip("FML", langs))
            turns = [(ASK[role[x]].format(c), dict(first=role["F"], common=role["M"] if i > 1 else None, question=role[x], last=role[x]))
                     for i, (x, c) in enumerate(zip(TURNS, CITIES))]
            turns.append((NEUTRAL, dict(first=role["F"], common=role["M"], question=None, last=role["L"])))
            yield dict(id=f"{s}|chat|{'-'.join(langs)}", system=s, case="chat", turns=turns)


def play(conv):
    system = SYSTEMS[conv["system"]]
    msgs, rows = [{"role": "system", "content": system}] if system else [], []
    for i, (text, roles) in enumerate(conv["turns"]):
        msgs.append({"role": "user", "content": text})
        r = chat(MODEL, msgs, gateway="keera", temperature=0.2, max_tokens=250)
        if r["error"] or not r["text"].strip():
            return None, f"{conv['id']}: {r['error'] or 'empty answer'}"[:300]
        msgs.append({"role": "assistant", "content": r["text"]})
        rows.append(dict(id=conv["id"], system=conv["system"], case=conv["case"], turn=i, roles=roles, text=text, answer=r["text"].strip()))
    return rows, None


def answer_lang(ans):
    """-> language code, "mixed" if single sentences differ, or "unclear" """
    parts = {hl.guess(s) for s in re.split(r"(?<=[.!?:])\s+|\n+", ans)} - {None}
    return "mixed" if len(parts) > 1 else parts.pop() if parts else hl.guess(ans) or "unclear"


def report(rows):
    cases = defaultdict(list)
    for r in rows:
        case = r["case"]
        if case == "chat":
            case = "chat: follow-up without a language" if r["text"] == NEUTRAL else "chat: first turn" if r["turn"] == 0 else \
                "chat: same language as the turn before" if r["turn"] in (2, 3) else "chat: language just changed"
        cases[r["system"], case].append((answer_lang(r["answer"]), r["roles"]))
    cols = ["first", "common", "question", "last"]
    print("Share of answers in the language that was ... (one answer can count in several columns when roles coincide)\n")
    print("| System prompt | Case | n | " + " | ".join(cols) + " | other | mixed | unclear |\n" + "|---" * 10 + "|")
    for (s, case), rs in cases.items():
        share = [f"{100 * sum(a == ro[c] for a, ro in rs) / len(rs):.0f}%" if all(ro[c] for _, ro in rs) else "-" for c in cols]
        other = sum(a in LANGS and a not in ro.values() for a, ro in rs)
        n = Counter(a for a, _ in rs)
        print(f"| {s} | {case} | {len(rs)} | " + " | ".join(share) + f" | {other} | {n['mixed']} | {n['unclear']} |")

    print("\nAll three-language and four-language single messages, by answer language: how often it wins when it has the role\n")
    print("| System prompt | Language | as question | as most common | as last, not the question | as first, not the question |\n|---|---|---|---|---|---|")
    for s in SYSTEMS:
        rs = [(answer_lang(r["answer"]), r["roles"]) for r in rows if r["system"] == s and r["case"] in list(LAYOUTS)[3:]]
        for l in LANGS:
            def win(sel):
                hit = [a == l for a, ro in rs if sel(ro)]
                return f"{sum(hit)}/{len(hit)}"
            print(f"| {s} | {l} | {win(lambda o: o['question'] == l)} | {win(lambda o: o['common'] == l)} | "
                  f"{win(lambda o: o['last'] == l != o['question'])} | {win(lambda o: o['first'] == l != o['question'])} |")


def selftest():
    assert answer_lang("Sie können die Altstadt besuchen. Das ist für die Kinder schön.") == "de"
    assert answer_lang("You can visit the old town. Das ist für die Kinder nicht weit.") == "mixed"
    assert answer_lang("Vous pouvez visiter la vieille ville avec vos enfants.") == "fr"
    assert answer_lang("Potete visitare il centro storico della città con i bambini.") == "it"
    convs = list(conversations())
    assert len({c["id"] for c in convs}) == len(convs)
    for c in convs:
        r = c["turns"][0][1]
        if c["case"] == "question in the middle":
            assert len(set(r.values())) == 4
    print("ok:", len(convs), "conversations,", sum(len(c["turns"]) for c in convs), "calls")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    rows = [json.loads(s) for s in OUT.read_text(encoding="utf-8").splitlines()] if OUT.exists() else []
    if "--report" not in sys.argv:
        done = {r["id"] for r in rows}
        with cf.ThreadPoolExecutor(12) as ex, open(OUT, "a", encoding="utf-8", newline="\n") as f:
            for new, err in ex.map(play, [c for c in conversations() if c["id"] not in done]):
                if err:
                    print("FAILED", err, file=sys.stderr)
                    continue
                f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in new)
                f.flush()
                rows += new
    report(rows)
