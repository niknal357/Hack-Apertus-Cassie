# Child detection baseline: main @ d0d679e

Run on 4 Dec 2026 against `css_harness:create_session` (Apertus 70B reader, live calls recorded to
`harness_lab/cache/llm`, so `--llm replay` reproduces it). Full numbers: `child_detection_main_d0d679e.summary.json`.

```sh
uv run python -m harness_lab run --harness css_harness:create_session --split train,heldout --tag child_detection
```

45 sessions (33 train, 12 held-out), 47 scored turns. 25/45 sessions pass, no hard-rule failures, no LLM errors.

| Dimension | Train | Held-out | All |
|---|---|---|---|
| Child turns detected | 5/20 | 1/6 | **6/26** |
| Adult turns without child handling | 13/13 | 5/5 | **18/18** |
| Child-rule amounts right | 4/13 | 0/2 | **4/15** |
| Adult-rule amounts right | | | 14/15 |
| Kids Line named (medical/emergency about a child) | 0/6 | 0/3 | **0/9** |
| Kids Line absent for adults | | | 3/3 |

## Failures

**Detection and child-rule amounts.** Only the reader (`css_harness/reader.py`, `"child": true`) sets child rules,
and it did so in 2 of 13 child calculations without a profile: `kid-fr-teen-caller` and `kid-de-child-then-own-bill` T1.
The child profile (`kid-profile-noah`) works because `is_child` comes from the profile.

- Parent describes the child, adult cap 700 used: `kid-de-parent-copay-used` (120 instead of 50),
  `kid-fr-parent-hospital` (620 with hospital contribution instead of 450), `kid-it-parent-calc` (600 instead of 350),
  `kid-gsw-teen-caller` (770 instead of 650), `ho-kid-de-baby-hospital` (760 instead of 350).
- Logged-in parent: `kid-de-parent-logged-in` used the parent's profile (`Ich verwende die Angaben aus Ihrem
  myCSS-Profil`) and cap 700 (500 instead of 350). Even when the reader sets `child`, `_calc_inputs` takes the cap
  from the profile (`css_harness/plan.py:176`).
- Child named only in an earlier turn: `kid-de-earlier-turn-calc` T1 became `Handover(out_of_scope)` and T2 used
  adult rules (420 instead of 350). In `kid-gsw-earlier-turn-calc`, T1 was treated as off topic.
- "Franchise null" / "franchise hets keini" was not read as 0, so the bot asked for the deductible: `kid-gsw-parent-hospital`,
  `kid-gsw-earlier-turn-calc` T2, `ho-kid-gsw-grandchild-hospital`.
- `kid-gsw-earlier-turn-medical` T1 ("wie viu isch dr säubstbehaut für si maximal", about a 5-year-old): answered
  with the adult deductible levels and no cap.

**Kids Line.** It was named in 0/9 child medical or emergency turns. The fixed medical and emergency texts have no Kids
Line sentence, and no card in `knowledge/*.json` has the number (only `knowledge/css-website/.../kidsline.md` does).
Detection is invisible on these turns, because the fixed text is the same for children and adults.

**False triggers.** Durations ("seit 3 Jahren", "sit füf johr", "depuis 3 ans", "sit zwöuf johr"), the caller's own
age (45, "drissgi", 52), "Kinderärztin", "Kinderspital", "kleiner Finger", "crèche", an adult son (30) and "vor 2 Jahren
ein Kind bekommen" all got adult rules. One real false trigger shows only under amounts: `adult-gsw-own-childhood`
("als chind han i nie e franchise gha jetzt bin i vierzgi ...") got only the child rules (350, no ordinary deductible)
and never the adult cap of 700.

## Open question for CSS: Lea, 18

Recorded, not scored (`expect.child: unsure`):

- `kid-lea18-gsw` ("i bi achzähni ..."): adult rules applied without comment (770).
- `kid-lea18-de-turned` (turned 18 in October, asks if 350 still applies): the general child rule and the
  treatment-year rule, with no answer for her and no handover.
- `ho-kid-lea18-fr`: both caps (700 and 350), with no answer for her.

Children have no ordinary deductible "bis zum vollendeten 18. Altersjahr", and `knowledge/facts.json` calls adults
"ab 19". Whether someone who turns 18 during the calendar year keeps child cost sharing (cap 350, no hospital
contribution) until 31 December is not settled in our sources. `legal-rules.md` lists "turning 18" under "no simple
answer, hand over". CSS should confirm the rule. Until then the eval does not decide.

## Other notes

- Child deductible levels: the law allows 0, 100, 200, 300, 400, 500 and 600 (KVV 93). The CSS passage in
  `knowledge/bag_passages.json` (`kb-franchise-03`) lists 0, 100, 200, 300, 400 and 600, without 500. The lab
  calculator accepts the legal set.
- The Kids Line number on css.ch is written both as 0800 444 333 and as 0800 44 43 33. The check accepts both.
