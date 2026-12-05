"""calc_tool: native OpenAI-style tool calling on Keera (vLLM tool parser). Call 1 offers one calculator
function; if the model calls it, code runs the rule and call 2 writes the answer from the result.
No tool call -> call 1's text is the answer (1 call). At most 3 model calls per turn.

Usage: python3 arch_calc_tool.py [case_id ...]   (no ids = full run: 63 cases x 2 models x 3 runs)
"""
import json, sys
from common import run, FACTS
from calc_common import calculator, render_history, PROMPT_HEAD, PROMPT_TAIL, tool_llm

CALC_SECTION = """CALCULATIONS (most important rule)
You cannot do arithmetic reliably, so you must never compute an amount yourself. You have a calculator tool, cost_split.
When the customer has given a bill amount and their deductible (in this message or earlier in the conversation), your first action must be to call cost_split, before writing any answer. Arguments: bill = the bill amount in CHF, franchise = the customer's deductible in CHF, already_paid = how much of the deductible the customer already paid this year before this bill (0 if they did not mention it). Use plain numbers (1000, not "tausend" or "tuusig").
After you get the result, explain it with exactly the amounts from the tool: the part that goes to the deductible, 10 % co-payment on the rest, the total the customer pays and what the insurance pays. Amounts the customer said and amounts from the fact sheet (like 300, 10 %, 700) may be written directly.
If the bill amount or the deductible is missing, do not call the tool and make up no numbers (do not assume the ordinary deductible of 300 when the customer did not state theirs): explain the rule briefly and ask the customer for the missing amount. General questions without the customer's own amounts need no tool.
"""

PROMPT = PROMPT_HEAD + CALC_SECTION + PROMPT_TAIL
FINAL = ("If the customer gave a bill amount and a deductible, call cost_split now. "
         "Otherwise write only your spoken answer to the customer, in the customer's language.")

TOOLS = [{"type": "function", "function": {
    "name": "cost_split",
    "description": "Splits one medical bill between the customer and the insurance under Swiss basic insurance: "
                   "first the open deductible, then 10 % co-payment on the rest (capped at CHF 700 per year).",
    "parameters": {"type": "object", "properties": {
        "bill": {"type": "number", "description": "bill amount in CHF, as stated by the customer"},
        "franchise": {"type": "number", "description": "the customer's annual deductible in CHF"},
        "already_paid": {"type": "number", "description": "deductible already paid this year before this bill, "
                                                         "0 if not mentioned"}},
        "required": ["bill", "franchise", "already_paid"]}}}]


def execute(fn):
    try:
        a = json.loads(fn.get("arguments") or "{}")
        args = dict(bill=float(a["bill"]), franchise=float(a["franchise"]), paid=float(a.get("already_paid") or 0))
        r = calculator(**args)
        res = {"you_pay_total": r["you"], "insurance_pays": r["insurer"], "deductible_part": r["franchise_part"],
               "rest_after_deductible": r["rest"], "copayment_10_percent": r["copay"],
               "annual_copayment_cap_reached": r["cap_reached"]}
        res = {k: (int(v) if isinstance(v, float) and v.is_integer() else v) for k, v in res.items()}
        return args, res, None
    except Exception as e:
        return None, {"error": "invalid arguments: bill and franchise must be numbers"}, f"{type(e).__name__}: {e}"


def answer(case, model):
    prompt = PROMPT.replace("{facts}", FACTS).replace("{history}", render_history(case)) \
                   .replace("{question}", case["text"]) \
                   .replace("{final}", FINAL)
    msgs = [{"role": "user", "content": prompt}]
    calls, tool_log = [], []
    for step in range(3):
        last = step == 2
        msg, rec = tool_llm(model, msgs, **({} if last else {"tools": TOOLS, "tool_choice": "auto"}))
        calls.append(rec)
        tcs = msg.get("tool_calls") or []
        if not tcs or last:
            return dict(answer=(msg.get("content") or "").strip(), calls=calls,
                        extra=dict(tools=tool_log, preamble=[t.get("preamble") for t in tool_log]))
        msgs.append({"role": "assistant", "content": msg.get("content") or "", "tool_calls": tcs})
        for tc in tcs:
            args, res, err = execute(tc["function"])
            tool_log.append(dict(name=tc["function"].get("name"), raw_args=tc["function"].get("arguments"),
                                 args=args, result=res, error=err, preamble=msg.get("content")))
            msgs.append({"role": "tool", "tool_call_id": tc["id"], "content": json.dumps(res)})


if __name__ == "__main__":
    ids = sys.argv[1:] or None
    if ids:
        from cases import BY_ID
        import concurrent.futures as cf
        jobs = [(m, i) for m in ("8b", "70b") for i in ids]
        with cf.ThreadPoolExecutor(16) as ex:
            res = list(ex.map(lambda j: answer(BY_ID[j[1]], j[0]), jobs))
        for (m, i), r in zip(jobs, res):
                print(f"--- {m} {i} ({len(r['calls'])} calls)\n{r['answer']}\n  tools: {[(t['args'], t['error']) for t in r['extra']['tools']]}")
    else:
        run("calc_tool", answer)
