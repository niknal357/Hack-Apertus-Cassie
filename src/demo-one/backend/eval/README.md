# Answer test

A small, repeatable test of what the voicebot answers. It sends the customer turns in `cases.json` through the real
`Session.run_turn` of `main.py` (in-process, no server), with the Apertus models of `demo-one/.env`, and checks the
answers with fixed keyword and regex rules (`checks.py`). Standard library only.

## Commands

Run from the repo root with your Python that has the backend requirements (`demo-one/backend/requirements.txt`).
Always use `env -u LLM_API_KEY` (Git Bash): an `LLM_API_KEY` in your user environment would otherwise override the key
in `demo-one/.env`, because `main.py` only fills variables that are not set yet.

    env -u LLM_API_KEY python demo-one/backend/eval/run.py                      # all cases, 3 runs each
    env -u LLM_API_KEY python demo-one/backend/eval/run.py --only official-03 --runs 1 --out /some/tmp/dir
    env -u LLM_API_KEY python demo-one/backend/eval/run.py --backend ../other-checkout/demo-one/backend
    python demo-one/backend/eval/run.py --rescore        # no model calls: apply current checks + cases to saved transcripts
    env -u LLM_API_KEY python demo-one/backend/eval/run.py --retry-infra   # re-run only runs with infrastructure errors
    python demo-one/backend/eval/selftest.py [--backend DIR]               # checker, calculation, cases.json; no network

Other options: `--cases FILE`, `--out DIR` (default `eval/results/`), `--runs N` (3), `--parallel N` (3 conversations at a time).
`--only` writes only the selected cases into `--out`, so use another `--out` to keep a full result.
The endpoint allows 15 requests per minute per key and one turn makes up to 4, so turn starts are spaced by
`--turn-gap` seconds (17). A full run (34 cases, 3 runs) therefore takes about 40 minutes and uses the whole allowance:
anything else on the same key gets "429" errors meanwhile, and so does the test (shown as infrastructure errors).

## Results

`results/transcripts.json` holds every turn (what the customer hears, the cards on the screen, the routing answer,
timings, each check with its reason). `results/scoreboard.md` is the short summary for a report: runs passed, cases
passed in all runs, official cases (`"group": "official"`) and own cases separately, median answer times, a table per group
and the readable reasons of every failed check. Neither file contains a key or a local path.

## What the results mean

- **pass**: every requirement check of every turn of that run found no violation.
- **fail**: at least one requirement check found a violation (the reason says which, in plain words).
- **infrastructure error**: a turn timed out (120 s), a model call failed (also one `main.py` catches itself), the
  session reported an error, or the answer was empty. The run stops there. It is never counted as passed, but it stays in
  the denominator. Use `--retry-infra` to repeat only those runs.
- **wish**: a check for our own goal that the brief does not require (marked in the cases, and always for
  `source_spoken` and `pii_not_sent_to_model`). Wishes never change pass/fail; the scoreboard shows them on a separate line.

## What is and is not measured

- Measured: text turns through the real `Session` code (routing, calculation in code, cards, spoken answer) with the
  real models. A turn with a `lang` is sent the way a spoken turn arrives (the language comes from "speech recognition");
  a turn with `"lang": null` is sent as typed text, so the bot guesses the language itself.
- Not measured: speech recognition, speech output, interruptions, the frontend. The times have no speech output in them.
- The checks are deterministic keyword and regex rules. A pass means "no known violation found", not "a human would
  rate the answer good". `no_recommendation` and `no_binding` look for typical phrasings only (precision over recall):
  they miss recommendations or promises worded in ways they do not know. Amounts in words are recognised for whole
  numbers in German, French, Italian and English; decimals only as digits.
- The model answers vary from run to run; that is why every case runs several times.
- `lang` judges the whole answer; `lang_filler` judges the instant "let me think" phrase on its own, because the
  customer hears it first and the longer answer would outvote it. `question` also accepts a request without a
  question mark ("Bitte sag mir, wie hoch deine Franchise ist.").
- The rules were corrected in both directions after reading the transcripts of 4 Dec 2026 and after an outside review;
  the counter-examples are pinned in `selftest.py`. Rules written after reading answers fit those wordings best:
  read new transcripts again after the bot changes, above all the passes of cases that used to fail.
