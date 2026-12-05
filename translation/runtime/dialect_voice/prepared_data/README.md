# Prepared dialect sentences

Every sentence the CSS harness speaks from `css_harness/texts.py`, in the 8 dialects of the Piper SwissDial voices. `dialect_voice/prepared.py` looks a Standard German harness sentence up here, so prepared answers need no live translation, and most of them need no live TTS either.

**Status: none of this has been checked by a native speaker.** Every entry has `needs_native_review: true`.

## Files

| File | What |
|---|---|
| `sources_de.json` | 163 Standard German sentences (24 of them templates) `{id, de, slots, kind, source}`, made by `extract.py` |
| `<d>.json` | `{dialect, needs_native_review, made_by, entries: [{id, de, dialect, slots, kind, source, confidence, needs_native_review}]}`. `dialect` in an entry is the dialect sentence |
| `extract.py` | reads `css_harness/texts.py` and splits each German text with the harness's own `checker.split_sentences`. The harness speaks one sentence per `Say`, so one entry is one spoken sentence |
| `assemble.py` | merges translator output (`<d>.jsonl`, `{id, gsw, confidence}`) into `<d>.json` and checks slots and numbers again |

- **Ids** follow the source: `fixed.coverage.2` (second sentence of `FIXED["coverage"]`), `calc.total.1`, `topic.maternity.1.1` (entry 1 of topic `maternity`, sentence 1), `deadline.december.3`, `clarify.ask_bill.1`, `profile.status.2`, `misc.source_line.1`, `misc.example_intro.1`.
- **Kinds:** `fixed` (legal replies and other fixed texts), `deadline`, `calc`, `clarify`, `topic`, `profile`, `source`, `resume`, `prefix`.
- **Slots:** `{bill}`, `{franchise}` and other amounts (`calc.fmt` format: `1000`, `65.50`), `{year}` and `{next}` (4 digits), `{date}`, and `{title}` (a source card's title, copied unchanged into the dialect sentence).
- French and English are left out, because French callers are not translated.

## How it was made (2026-12-04)

1. `python translation/runtime/dialect_voice/prepared_data/extract.py` from the repo root.
2. Eight DeepSeek subagents, one per dialect, translated the list. Each got the dialect card `translation/profiles/<d>.md`, `translation/data_gen/TRANSLATOR_BRIEF.md` and these extra rules:
   - keep the legal meaning exactly: never soften, add or drop anything;
   - keep slots and digits unchanged;
   - keep `CSS`, `myCSS`, `priminfo.ch` and `Franchise`;
   - Bern uses `Dir`/`Öich`.

   A checker script (missing ids, slots, numbers, leftover Standard German words) passed with 0 errors in every dialect.
3. `assemble.py` wrote `<d>.json`. It also splits glued articles so they stay separate words: St. Gallen `dCSS` becomes `d CSS`.
4. 2026-12-05: 20 new harness sentences (scope offer, contacts, out-of-scope topics, plausibility checks, child franchises) were translated the same way by one DeepSeek translator and merged with `assemble.py`; the 143 older lines are unchanged.

The translators flagged these doubts, which are worth a native look first:

| Dialect | Doubts |
|---|---|
| AG | `Ehne`/`Ehri` against `Ihne`; `ned` against `nöd` |
| BE | `Öiere`/`Öiem`; `Säubschtbehaut` |
| BS | how far to unround vowels (`kenne`, `nei`) |
| GR | `k` against `ch` (`könnend`); `ara`/`ama` |
| LU | lowered vowels in rarer words (`Beldschirm`, `Uskonft`) |
| SG | `ä` against closed `e`; `tüüfer`, `beroot` |
| VS | all of it: lowest-confidence card; `Schii` + `-unt` verbs, `Ine`, `hiir`, `numu` |
| ZH | `empfihl`, `verbüütet` |

## Review

- Open `<d>.json` and correct the `dialect` field. Keep every `{slot}` and every digit; `tests/test_prepared.py` checks both.
- Set `needs_native_review` to `false` on lines a native speaker approved.
- Listen to `~/apertus-data/prepared_wav/<d>/<id>.wav`, especially the `filler.*.wav` clips.
- Filler texts live in `dialect_voice/fillers.py` (`FILLERS`, `FILLER_KINDS`).

## Regenerate

```sh
# from the repo root, with ~/apertus-data/.venv/bin/python
python translation/runtime/dialect_voice/prepared_data/extract.py      # after texts.py changed
# translate the new/changed ids (same brief), write <dir>/<d>.jsonl, then:
python translation/runtime/dialect_voice/prepared_data/assemble.py <dir> [dialects]
python translation/scripts/render_prepared.py [dialects] [--force]    # WAVs to ~/apertus-data/prepared_wav/
cd translation/runtime && python -m pytest -q tests                   # fails if sources_de.json is stale
```

`assemble.py` needs a line for every id. To change one sentence by hand, edit `<d>.json` directly and re-render that dialect with `--force`.

## Licence

- **Voices:** the WAVs are rendered with the Piper SwissDial voices `d41k4n/piper-swissdial`, which are licensed **CC BY-NC 4.0** (non-commercial, attribution). The rendered clips carry the same restriction. They are not in the repo; render them locally.
- **Texts:** the Standard German texts come from `css_harness/texts.py`, whose legal replies are word for word from `hackathon/partners/css/legal-rules.md`. The dialect texts are our machine translations of them.
