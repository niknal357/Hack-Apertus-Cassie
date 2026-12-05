# Eval: 1.1-4B_0shot_test_n120

```
{"model": "swiss-ai/Apertus-v1.1-4B-Instruct-MLX-INT4", "adapter": "None", "test": "/Users/benajaheger/apertus-data/data/real/test.jsonl", "train": "/Users/benajaheger/apertus-data/data/real/train.jsonl", "fewshot": "0", "limit": "120", "api": "False", "base_url": "None", "name": "None", "out_root": "/Users/benajaheger/apertus-data/evals", "n": 120}
```

**Overall** n=120: chrF++ 44.96, BLEU 15.63, dialect-ID 0.183, identical-to-source 0.1, numbers preserved 0.926 (n=27), latency mean 1.114 s / p95 2.139 s

## de2gsw: macro chrF++ 44.83, worst be (39.42)

| dialect | n | chrF++ | BLEU | dialect-ID | identical | numbers |
|---|---|---|---|---|---|---|
| ag | 15 | 42.46 | 9.96 | 0.2 | 0.133 | 1.0 |
| be | 15 | 39.42 | 5.69 | 0.4 | 0.067 | 1.0 |
| bs | 15 | 52.41 | 23.71 | 0.333 | 0.067 | 1.0 |
| gr | 15 | 43.92 | 12.03 | 0.133 | 0.133 | 1.0 |
| lu | 15 | 44.69 | 12.06 | 0.0 | 0.067 | 1.0 |
| sg | 15 | 42.85 | 14.0 | 0.2 | 0.267 | 0.0 |
| vs | 15 | 45.45 | 21.26 | 0.2 | 0.0 | 1.0 |
| zh | 15 | 47.43 | 17.86 | 0.0 | 0.067 | 0.5 |

## By data source

| source | n | chrF++ | BLEU | dialect-ID |
|---|---|---|---|---|
| i4ds-city | 42 | 41.96 | 6.3 | 0.024 |
| wiki | 78 | 45.53 | 16.88 | 0.269 |
