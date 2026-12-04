# Eval: copy-source_test_n120

```
{"model": "copy", "adapter": "None", "test": "/Users/benajaheger/apertus-data/data/real/test.jsonl", "train": "/Users/benajaheger/apertus-data/data/real/train.jsonl", "fewshot": "0", "limit": "120", "api": "False", "base_url": "None", "name": "copy-source_test_n120", "out_root": "/Users/benajaheger/apertus-data/evals", "n": 120}
```

**Overall** n=120: chrF++ 41.95, BLEU 11.74, dialect-ID 0.008, identical-to-source 1.0, numbers preserved 1.0 (n=27), latency mean 0.0 s / p95 0.0 s

## de2gsw: macro chrF++ 41.83, worst ag (37.16)

| dialect | n | chrF++ | BLEU | dialect-ID | identical | numbers |
|---|---|---|---|---|---|---|
| ag | 15 | 37.16 | 2.96 | 0.0 | 1.0 | 1.0 |
| be | 15 | 40.38 | 3.69 | 0.0 | 1.0 | 1.0 |
| bs | 15 | 42.58 | 9.68 | 0.0 | 1.0 | 1.0 |
| gr | 15 | 43.11 | 14.52 | 0.067 | 1.0 | 1.0 |
| lu | 15 | 41.77 | 10.06 | 0.0 | 1.0 | 1.0 |
| sg | 15 | 40.64 | 11.2 | 0.0 | 1.0 | 1.0 |
| vs | 15 | 42.65 | 19.47 | 0.0 | 1.0 | 1.0 |
| zh | 15 | 46.35 | 14.19 | 0.0 | 1.0 | 1.0 |

## By data source

| source | n | chrF++ | BLEU | dialect-ID |
|---|---|---|---|---|
| i4ds-city | 42 | 40.7 | 3.48 | 0.0 |
| wiki | 78 | 42.19 | 12.77 | 0.013 |
