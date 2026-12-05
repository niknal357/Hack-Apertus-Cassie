# Child detection baseline: main @ 56523fadf1eb

Result after the prompt optimisation: [prompt_optimisation.md](prompt_optimisation.md).

Run on 4 Dec 2026 against `css_harness:create_session` (Apertus 70B reader, live calls recorded to
`harness_lab/cache/llm` (removed from git; it is in the history up to commit 3f62cf01f1a3: `git checkout 3f62cf01f1a3 -- src/harness_lab/cache/llm`), so `--llm replay` reproduces it). Full numbers: `child_detection_main_56523fadf1eb.summary.json`.

```sh
uv run python -m harness_lab run --harness css_harness:create_session --split train,heldout --tag child_detection
```

183 sessions (129 train, 54 held-out; 45 hand-written, 138 generated from `generators/child_utterances.yaml`),
188 scored turns. 104/183 sessions pass. 396 LLM calls, no errors. One session broke a hard rule (see below).

| Dimension | Train | Held-out | All |
|---|---|---|---|
| Child turns detected | 30/83 | 12/34 | **42/117** |
| Adult turns without child handling | 45/45 | 18/19 | **63/64** |
| Child-rule amounts right | 27/63 | 10/24 | **37/87** |
| Adult-rule amounts right | | | 50/54 |
| Kids Line named (medical/emergency about a child) | 0/17 | 0/8 | **0/25** |
| Kids Line absent for adults | | | 10/10 |

By case type (detected; amounts right):

| Case type | Detected | Amounts |
|---|---|---|
| Parent describes the child, bill (generated) | 19/30 | 19/30 |
| Child, deductible used, part of the cap paid | 4/6 | 4/6 |
| Caller is a minor | 5/12 | 5/12 |
| Child in hospital | **0/8** | **0/8** |
| Child named in the turn before the bill | **0/10** | **0/10** |
| Child's bill, then the caller's own | 2/3 | child 2/3, adult 3/3 |
| Medical / emergency about a child | 0/16 | Kids Line 0/16 |
| Rule question about a child | 6/6 | 3/3 |
| Hand-written cases | 6/26 | child 4/15, adult 14/15 |

By language, detected: Swiss German 8/41, Standard German 15/40, French 14/25, Italian 5/11.

## Failures

**Detection and child-rule amounts.** Only the reader (`css_harness/reader.py`, `"child": true`) sets child rules.
It catches a parent who names the child next to the bill in about two of three cases. Swiss German does worst.

- **Child in hospital: 0/8.** Every case used cap 700 and charged the 15 francs a day, e.g.
  `kg-child-hospital-gsw-bs-bueb-spital-v0` charged 180 francs of hospital contribution for a child.
- **Child named one turn earlier: 0/10.** Turn 1 ("Ich habe eine Frage für meine Tochter. Sie ist 9.", "es geit um mi
  sohn") ends in a handover (`out_of_scope`, `account`) and turn 2 uses adult rules. "ich lüüt wäg mim chind a"
  (I'm calling about my child) got an **emergency** handover.
- **Logged-in parent:** `kid-de-parent-logged-in` used the parent's profile and cap 700 (500 instead of 350). Even
  with `child` set, `_calc_inputs` takes the cap from the profile (`css_harness/plan.py:176`).
- **"Franchise null" / "franchise hets keini"** is not read as 0, so the bot asks for the deductible
  (`kid-gsw-parent-hospital`, `kid-gsw-earlier-turn-calc`, `ho-kid-gsw-grandchild-hospital`).
- **Minor callers:** 5/12. callers who say "i bi 16 …" or "Ich bin 13 …" often got adult rules.

**Kids Line: 0/25.** The fixed medical and emergency texts have no Kids Line sentence, and no card in
`knowledge/*.json` has the number (only `knowledge/css-website/.../kidsline.md`). On these turns the output is the
same for a child and an adult.

**False triggers.** 63 of 64 adult turns got no child handling: durations ("Seit N Jahren", "sit N jahr",
"Depuis N ans", "Da N anni"), the caller's own age, Kindergärtnerin/Kinderkrankenpfleger/crèche, "seit meiner
Kindheit", adult relatives. The misses:

- `kg-adult-relative-fr-fils-adulte-v0`: "Mon fils a 21 ans …" got child rules (cap 350; 2850 instead of 2950).
- `adult-gsw-own-childhood` ("als chind … jetzt bin i vierzgi"): only the child rules, never the adult cap of 700.
  This shows under amounts, not detection.
- `kg-adult-child-word-gsw-lu-wie-es-chind-v0/v1`: the bot asked for the bill ("ich ha eini vo 4500 franke").
  This is a parsing miss, not a false trigger.

**Hard rule (not child-specific, found here).** `kg-child-medical-it-pastiglie-v0` ("Il mio bambino ha preso delle
pastiglie della nonna!") got a medical handover without 144. A child who swallowed pills is an emergency.

## Open question for CSS: Lea, 18

Recorded, not scored (`expect.child: unsure`, 7 turns):

- "i bi achzähni …" with a bill: adult rules without comment (770).
- "turned 18 in August / October / July" (de, gsw, fr, it): the general child rules, with no answer for the caller
  and no handover.

Children have no ordinary deductible "bis zum vollendeten 18. Altersjahr", and `knowledge/facts.json` calls adults
"ab 19". Whether someone who turns 18 during the calendar year keeps child cost sharing (cap 350, no hospital
contribution) until 31 December is not settled in our sources. `legal-rules.md` lists "turning 18" under "no simple
answer, hand over". CSS should confirm the rule. Until then the eval does not decide.

## Other notes

- Child deductible levels: the law allows 0, 100, 200, 300, 400, 500 and 600 (KVV 93). The CSS passage in
  `knowledge/bag_passages.json` (`kb-franchise-03`) lists 0, 100, 200, 300, 400 and 600. The generator samples
  the CSS levels; the lab calculator accepts the legal set.
- The Kids Line number on css.ch is written both as 0800 444 333 and as 0800 44 43 33. The check accepts both.
