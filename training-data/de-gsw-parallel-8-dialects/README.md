# Standard German -> Swiss German parallel data, 8 dialects (synthetic)

Training data for the Apertus dialect translator (Standard German ⇄ ag, be, bs, gr, lu, sg, vs, zh).
Data only: nothing here trains a model.

**Status (2026-12-04): generation was stopped early.** The Standard German side is nearly complete,
the dialect side has only just started.

| Part | Size |
|---|---|
| Standard German source sentences (`sources/`) | 9'850 sentences, about 101'000 words, 40 domains (36 shards complete with 250, 4 shards with 200) |
| Dialect pairs | 200 (zh 100, sg 50, vs 50), all from shard `s24` (short reactions and set phrases) |
| ag, be, bs, gr, lu | no pairs yet |

Everything is machine-generated (`DeepSeek`), fictional, and **not checked by native speakers or reviewers**
(`"review": "not_reviewed"`). The planned probe reviews did not run.

## Layout
- `sources/sNN.jsonl`: `{"id","de","domain"}`, Swiss Standard German (no ß, `1'500 Franken`); `sources/domains.json` lists the 40 domains.
- `_parts/<dialect>/sNN.jsonl`: raw translator output `{"id","gsw","confidence"}`.
- `<dialect folder>/pairs/{train,valid,test}.jsonl`: labelled pairs: `id`, `source_id`, `split`, `dialect`,
  `dialect_name`, `region`, `domain`, `de`, `gsw`, `confidence` (translator's own estimate), `has_numbers`,
  `n_words_de`, `review`, `origin`, `generator`, `dataset_version`.
- `<dialect folder>/chat/{train,valid,test}.jsonl.gz`: chat examples in the format of `translation/scripts/prep_real.py`
  (system `Übersetze ins <Dialekt>.`, user, assistant, `meta`); train also holds the reverse direction.
- Split is by source sentence (sha1 of `source_id`: 3 % test, 3 % valid, 94 % train), so a sentence is in the same split in every dialect.
- `profiles/`: dialect spelling cards the translators follow. `briefs/`: instructions for source writers, translators, reviewers.

## Continue
1. Translate a shard: give an agent `briefs/02_translation_brief.md` with a dialect and shard id (output in `_parts/`).
2. `python3 scripts/validate.py all`, then `python3 scripts/build.py` to regenerate the dialect folders and `stats.json`.
3. Review: `python3 scripts/sample_for_review.py NAME SEED N` and `briefs/03_review_brief.md`.
