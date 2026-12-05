"""calc_inline: one model call; the model writes [[calc ...]] markers wherever an amount depends on a
calculation, and deterministic code fills them in. Unfillable markers are left in the answer verbatim
(they would be read aloud as garbage) and logged in extra['markers'].

Usage: python3 arch_calc_inline.py [case_id ...]   (no ids = full run: 63 cases x 2 models x 3 runs)
"""
import re, sys
from common import llm, run, FACTS
from calc_common import calculator, fmt, render_history, PROMPT_HEAD, PROMPT_TAIL

CALC_SECTION = """CALCULATIONS (most important rule)
You cannot do arithmetic reliably, so you must never write a computed amount yourself. A calculator replaces markers with the correct numbers.
When the customer has given a bill amount and their deductible (in this message or earlier in the conversation), every amount that results from subtracting, adding or taking 10 % must be written as a marker:
[[calc bill=B franchise=F paid=P -> FIELD]]
B = the bill amount in CHF. F = the customer's deductible in CHF. P = how much of the deductible the customer already paid this year before this bill; if they did not mention it, use 0. Write plain digits (1000, not "tausend", "tuusig" or "1'000").
FIELD is one of: franchise_part (part of the bill that goes to the deductible), rest (amount left after that), copay (10 % co-payment on the rest, annual cap of 700 already applied), you (total the customer pays), insurer (what the insurance pays).
Use this structure, in the customer's language, with the customer's own numbers:
"Zuerst zahlen Sie [[calc bill=B franchise=F paid=P -> franchise_part]] Franken an die Franchise. Von den restlichen [[calc bill=B franchise=F paid=P -> rest]] Franken zahlen Sie 10 Prozent Selbstbehalt, also [[calc bill=B franchise=F paid=P -> copay]] Franken. Insgesamt zahlen Sie [[calc bill=B franchise=F paid=P -> you]] Franken, die Versicherung übernimmt [[calc bill=B franchise=F paid=P -> insurer]] Franken."
If the co-payment could reach the annual cap of 700, you may add that the 10 % are capped at 700 Franken per year.
A sentence like "Sie zahlen 370 Franken" written with digits is an error; write "Sie zahlen [[calc bill=1000 franchise=300 paid=0 -> you]] Franken".
Never put letters or placeholders into a marker. If the bill amount or the deductible is missing, write no markers and make up no numbers (do not assume the ordinary deductible of 300 when the customer did not state theirs): explain the rule briefly and ask the customer for the missing amount. General questions without the customer's own amounts need no markers.
"""

PROMPT = PROMPT_HEAD + CALC_SECTION + PROMPT_TAIL
FINAL = "Now write only your spoken answer to the customer, in the customer's language. Remember: computed amounts only as [[calc ...]] markers."

MARK = re.compile(r"\[\[(.*?)\]\]", re.S)
FIELDS = {"you": "you", "insurer": "insurer", "franchise_part": "franchise_part", "rest": "rest", "copay": "copay"}
KEYS = {"bill": "bill", "franchise": "franchise", "paid": "paid", "used": "paid", "already_paid": "paid"}


def _num(v):
    v = re.sub(r"(?i)chf|fr\.?|franken", "", v).strip()
    v = re.sub(r"(?<=\d)[’'  ](?=\d{3})", "", v)
    return float(v) if re.fullmatch(r"\d+(\.\d+)?", v) else None


def parse_marker(body):
    """-> (args dict, field) or raises ValueError with the reason."""
    if "->" not in body:
        raise ValueError("no ->")
    left, field = body.rsplit("->", 1)
    field = field.strip().lower()
    if field not in FIELDS:
        raise ValueError(f"unknown field {field!r}")
    left = left.strip()
    if not left.lower().startswith("calc"):
        raise ValueError("no calc keyword")
    args = {}
    for k, v in re.findall(r"(\w+)\s*=\s*([^\s,;]+(?:[’' ]\d{3})*)", left[4:]):
        k = KEYS.get(k.lower())
        if k is None:
            raise ValueError(f"unknown key")
        n = _num(v)
        if n is None:
            raise ValueError(f"non-numeric {k}={v!r}")
        args[k] = n
    for k in ("bill", "franchise"):
        if k not in args:
            raise ValueError(f"missing {k}")
    args.setdefault("paid", 0.0)
    return args, field


def fill(text):
    markers = []

    def sub(m):
        try:
            args, field = parse_marker(m.group(1))
            val = calculator(args["bill"], args["franchise"], args["paid"])[field]
            markers.append(dict(raw=m.group(0), args=args, field=field, ok=True, value=val))
            return fmt(val)
        except ValueError as e:
            markers.append(dict(raw=m.group(0), ok=False, reason=str(e)))
            return m.group(0)

    out = MARK.sub(sub, text)
    stray = bool(re.search(r"\[\[|\]\]|\{\{|\}\}|calc\s+bill", MARK.sub("", text)))
    return out, markers, stray


def answer(case, model):
    prompt = PROMPT.replace("{facts}", FACTS).replace("{history}", render_history(case)) \
                   .replace("{question}", case["text"]) \
                   .replace("{final}", FINAL)
    raw, rec = llm(model, [{"role": "user", "content": prompt}])
    ans, markers, stray = fill(raw.strip())
    return dict(answer=ans, calls=[rec], extra=dict(raw=raw, markers=markers, stray_marker=stray))


if __name__ == "__main__":
    ids = sys.argv[1:] or None
    if ids:
        from cases import BY_ID
        import concurrent.futures as cf
        jobs = [(m, i) for m in ("8b", "70b") for i in ids]
        with cf.ThreadPoolExecutor(16) as ex:
            res = list(ex.map(lambda j: answer(BY_ID[j[1]], j[0]), jobs))
        for (m, i), r in zip(jobs, res):
                print(f"--- {m} {i}\n{r['answer']}\n  markers: {[(x.get('args'), x.get('field'), x.get('reason')) for x in r['extra']['markers']]}")
    else:
        run("calc_inline", answer)
