# Eval: 1.5-70B_3shot_ntrex_test_n100

```
{"model": "swiss-ai/Apertus-v1.5-70B", "adapter": "None", "test": "/Users/benajaheger/apertus-data/data/ntrex_test.jsonl", "train": "/Users/benajaheger/apertus-data/data/real/train.jsonl", "fewshot": "3", "limit": "100", "api": "True", "base_url": "None", "name": "None", "out_root": "/Users/benajaheger/apertus-data/evals", "n": 100}
```

**Overall** n=100: chrF++ 40.81, BLEU 8.94, dialect-ID 0.36, identical-to-source 0.0, numbers preserved 0.957 (n=23), latency mean 1.932 s / p95 4.387 s

## de2gsw: macro chrF++ 40.78, worst be (40.24)

| dialect | n | chrF++ | BLEU | dialect-ID | identical | numbers |
|---|---|---|---|---|---|---|
| be | 50 | 40.24 | 8.24 | 0.44 | 0.0 | 1.0 |
| zh | 50 | 41.32 | 9.54 | 0.28 | 0.0 | 0.929 |

## By data source

| source | n | chrF++ | BLEU | dialect-ID |
|---|---|---|---|---|
| ntrex | 100 | 40.81 | 8.94 | 0.36 |
