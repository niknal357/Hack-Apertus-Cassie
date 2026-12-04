# Eval: copy-source_ntrex_n200

```
{"model": "copy", "adapter": "None", "test": "/Users/benajaheger/apertus-data/data/ntrex_test.jsonl", "train": "/Users/benajaheger/apertus-data/data/real/train.jsonl", "fewshot": "0", "limit": "0", "api": "False", "base_url": "None", "name": "copy-source_ntrex_n200", "out_root": "/Users/benajaheger/apertus-data/evals", "n": 200}
```

**Overall** n=200: chrF++ 33.68, BLEU 3.85, dialect-ID 0.015, identical-to-source 1.0, numbers preserved 1.0 (n=45), latency mean 0.0 s / p95 0.0 s

## de2gsw: macro chrF++ 33.63, worst be (32.1)

| dialect | n | chrF++ | BLEU | dialect-ID | identical | numbers |
|---|---|---|---|---|---|---|
| be | 100 | 32.1 | 3.44 | 0.01 | 1.0 | 1.0 |
| zh | 100 | 35.16 | 4.22 | 0.02 | 1.0 | 1.0 |

## By data source

| source | n | chrF++ | BLEU | dialect-ID |
|---|---|---|---|---|
| ntrex | 200 | 33.68 | 3.85 | 0.015 |
