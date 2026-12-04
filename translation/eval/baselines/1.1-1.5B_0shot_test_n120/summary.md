# Eval: 1.1-1.5B_0shot_test_n120

```
{"model": "swiss-ai/Apertus-v1.1-1.5B-Instruct-MLX-INT4", "adapter": "None", "test": "/Users/benajaheger/apertus-data/data/real/test.jsonl", "train": "/Users/benajaheger/apertus-data/data/real/train.jsonl", "fewshot": "0", "limit": "120", "api": "False", "base_url": "None", "name": "None", "out_root": "/Users/benajaheger/apertus-data/evals", "n": 120}
```

**Overall** n=120: chrF++ 42.33, BLEU 12.44, dialect-ID 0.075, identical-to-source 0.458, numbers preserved 0.963 (n=27), latency mean 0.385 s / p95 0.742 s

## de2gsw: macro chrF++ 42.19, worst ag (38.43)

| dialect | n | chrF++ | BLEU | dialect-ID | identical | numbers |
|---|---|---|---|---|---|---|
| ag | 15 | 38.43 | 4.06 | 0.0 | 0.467 | 1.0 |
| be | 15 | 39.72 | 3.04 | 0.133 | 0.467 | 1.0 |
| bs | 15 | 44.13 | 13.3 | 0.2 | 0.2 | 1.0 |
| gr | 15 | 43.96 | 14.88 | 0.067 | 0.4 | 1.0 |
| lu | 15 | 43.28 | 11.63 | 0.0 | 0.533 | 1.0 |
| sg | 15 | 39.79 | 10.93 | 0.0 | 0.6 | 1.0 |
| vs | 15 | 43.06 | 19.39 | 0.2 | 0.333 | 0.75 |
| zh | 15 | 45.12 | 13.63 | 0.0 | 0.667 | 1.0 |

## By data source

| source | n | chrF++ | BLEU | dialect-ID |
|---|---|---|---|---|
| i4ds-city | 42 | 41.09 | 4.16 | 0.0 |
| wiki | 78 | 42.56 | 13.46 | 0.115 |
