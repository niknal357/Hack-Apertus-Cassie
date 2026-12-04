# Writing an orb FAQ story

In `projects/voicebot-element/src/app/orb/figures/faq/<topic>.ts`, replace the ten
`steps: placeholder` assignments for your topic (or the remaining nine beside a reference).
Remove the corresponding `// TODO(faq)` comments. Keep the IDs and questions.
The gallery and tests discover your changes through the existing registry.
The [question bank](orb-faq-questions.md) gives the scope of each answer.

A story is a function from `de`, `fr`, `it` or `en` to an array of steps. The gallery
sets each cue on the element, waits its duration, then plays the next one.
Read [the bill example](../projects/voicebot-element/src/app/orb/figures/faq/costshare.ts)
for a calculation and [the switching example](../projects/voicebot-element/src/app/orb/figures/faq/switching.ts)
for a deadline. A step inside `steps: (l) => [...]` can look like this:

```ts
{
  seconds: 4,
  cue: {
    kind: 'amount',
    icon: 'bill',
    text: 'CHF 1’000',
    caption: localized('Beispiel einer Rechnung', 'Exemple de facture',
      'Esempio di fattura', 'Example bill')[l],
  },
}
```

## What to put on screen

- Use 2–6 steps of 3–6 seconds each. Give each figure one thought and a caption of
  at most 90 characters in **each** language. Use plain words. Localize labels and optional
  screen-reader `alt` too (400 characters). The orb itself is `cue: null`.
- Check rules and exceptions for Swiss compulsory health insurance in 2026. The notes
  after each question are prompts for research. Use amounts set by law or clearly identify
  a worked example with *Beispiel / Exemple / Esempio / Example*. For example arithmetic,
  state the starting assumptions. Write francs as `CHF 1’000`.
  The federal sources for the references cover [cost sharing](https://www.bag.admin.ch/en/health-insurance-co-payment-for-persons-resident-in-switzerland)
  and [changing insurer](https://www.bag.admin.ch/en/premiums-and-costs-answers-to-frequently-asked-questions).
- Keep examples anonymous. For individual coverage, eligibility or advice, hand over to
  customer service. Supplementary benefits depend on the contract.
- Keep the existing solid fluid silhouettes, Ionicons, stroke alphabet and label font.
  Use the three existing tones through `highlight` (zero-based) or `emphasis`
  (`normal`, `accent`, `faint`). Keep column labels short. For a change of emphasis,
  keep the underlying values and order so the shapes can stay in place.

## Cue examples

Each line is a cue. Add the localized caption in the step.

```js
{ kind: 'icon', name: 'glasses', mark: 'partly' }
{ kind: 'amount', icon: 'bill', text: 'CHF 1’000' }
{ kind: 'row', items: [{ icon: 'person', label: 'Patient', amount: '370' }, { icon: 'doctor', label: 'Doctor' }], arrows: true, arrowLabels: ['Pays'] }
{ kind: 'bars', bars: [{ value: 370, label: 'You' }, { value: 630, label: 'Insurer' }], highlight: 0 }
{ kind: 'line', values: [1, 2, 3], labels: ['Start', 'End'], endLabel: '3' }
{ kind: 'donut', parts: [{ value: 1 }, { value: 3 }], centre: '25%', highlight: 0 }
{ kind: 'split', parts: [{ value: 370, label: 'You' }, { value: 630, label: 'Insurer' }], highlight: 1 }
{ kind: 'meter', value: 70, max: 700, centre: 'CHF 70' }
{ kind: 'timeline', points: ['30 Nov', '1 Jan'], span: [0, 1] }
{ kind: 'checklist', items: [{ mark: 'yes', label: 'Bill received' }, { mark: 'question', label: 'Check receipt' }] }
{ kind: 'layers', layers: ['Basic', 'Supplementary'], highlight: 1 }
{ kind: 'units', icon: 'person', total: 10, active: 3 }
```

| Kind | Limits and options |
| --- | --- |
| `icon`, `amount` | Written amounts use up to 12 supported signs. An icon can carry both `amount` and `mark`. |
| `row` | 1–4 items with optional `label`, `mark`, `amount`, `emphasis`. Amount limits are 12, 8, 5, 4 signs for 1, 2, 3, 4 columns. With `arrows: true`, optional `arrowLabels` follow the gaps in order (10 characters each). |
| `bars`, `line` | Up to 8 bars with optional `valueLabel`. A line needs 2–48 values. |
| `donut`, `split`, `meter` | Up to 6 ring or 4 bar segments with positive values. A meter needs a positive maximum. |
| `timeline` | 2–6 point labels of up to 12 characters. Use `highlight` for one point or inclusive `span: [first, last]` for an interval. |
| `checklist` | 1–4 items with a label and a mark. All marks use `yes`, `no`, `partly` or `question`. |
| `layers` | 1–4 labels, listed from the base upwards. Optional `highlight`. |
| `units` | 1–10 copies of an icon. The first `active` copies are dark (0 through `total`). A simple silhouette reads best. |

Ordinary labels allow 28 characters. Use fewer for narrow columns. Put units in the caption
when a currency prefix crowds the amounts. The parser cleans incoming cues, but the FAQ
test requires every cue to survive unchanged. See the [schema](../projects/voicebot-element/src/app/orb/figures/spec.ts).

## Pictograms

For each name below the standalone cue is `{ kind: 'icon', name: 'camera' }` with
that name in place of `camera`. The **All pictograms** gallery buttons show each cue and
its rendering. The same names work in rows, units and amounts.

```text
insurance protection health checkup pulse doctor medical treatment fever lab hospital
clinic pharmacy home phone video app chat letter document bill calculator calendar time
waiting money wallet card person family body accessibility sport fitness nutrition
nature accident travel abroad glasses eye hearing education work place privacy yes
question warning info extra up down change happy star bonus adult-man adult-woman
id-card fingerprint key unlocked documents clipboard folder news mail-open send camera
print download upload delete price discounts statistics shares cancel partial stop timer
alarm stopwatch notice announcement bus boat footsteps flag map directions compass world
language repair settings laptop desktop tablet cart bag basket ticket shield eyedrop
water sun night flower ribbon approval enrol unenrol profile group
```

## Test, view and record

From the repository root:

```sh
cd src/mycss-mock
npm test
npm run build
npm run serve
```

Open `http://127.0.0.1:4300/figures/?lang=de#faq=switching-01`, or choose a topic and
question under **100 questions**. The current caption appears on the stage. Expand **The cue
being shown** for the JSON. Rebuild after editing a topic.

With Google Chrome, uv and (for films) ffmpeg installed, run these from the same project
directory in another terminal. The PNG captures one settled step. The silent MP4 captures
one complete loop. Choose a fresh output path for each capture.

```sh
uv run scripts/capture-orb-faq.py costshare-03 /tmp/bill.png --locale en --step 4
uv run scripts/capture-orb-faq.py switching-01 /tmp/switch.mp4 --locale de --phone
```

The script takes real-time Chrome DevTools Protocol screenshots of the gallery stage.
Chrome's `--virtual-time-budget` can freeze CSS animations. Headless Chrome ignores window
widths below 500 px, so `--phone` applies device emulation at 390 × 844.
