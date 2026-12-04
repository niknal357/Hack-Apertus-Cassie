# Eval: 1.5-70B_3shot_test_n120

```
{"model": "swiss-ai/Apertus-v1.5-70B", "adapter": "None", "test": "/Users/benajaheger/apertus-data/data/real/test.jsonl", "train": "/Users/benajaheger/apertus-data/data/real/train.jsonl", "fewshot": "3", "limit": "120", "api": "True", "base_url": "None", "name": "None", "out_root": "/Users/benajaheger/apertus-data/evals", "n": 120}
```

**Overall** n=120: chrF++ 56.79, BLEU 27.04, dialect-ID 0.542, identical-to-source 0.0, numbers preserved 1.0 (n=27), latency mean 1.174 s / p95 2.73 s

## de2gsw: macro chrF++ 56.76, worst gr (49.7)

| dialect | n | chrF++ | BLEU | dialect-ID | identical | numbers |
|---|---|---|---|---|---|---|
| ag | 15 | 57.02 | 25.28 | 0.867 | 0.0 | 1.0 |
| be | 15 | 52.99 | 19.72 | 0.6 | 0.0 | 1.0 |
| bs | 15 | 62.83 | 33.55 | 0.8 | 0.0 | 1.0 |
| gr | 15 | 49.7 | 16.02 | 0.267 | 0.0 | 1.0 |
| lu | 15 | 55.6 | 21.76 | 0.133 | 0.0 | 1.0 |
| sg | 15 | 54.23 | 24.87 | 0.667 | 0.0 | 1.0 |
| vs | 15 | 58.14 | 37.75 | 0.533 | 0.0 | 1.0 |
| zh | 15 | 63.56 | 32.52 | 0.467 | 0.0 | 1.0 |

## By data source

| source | n | chrF++ | BLEU | dialect-ID |
|---|---|---|---|---|
| i4ds-city | 42 | 64.59 | 30.11 | 0.5 |
| wiki | 78 | 55.29 | 26.32 | 0.564 |
