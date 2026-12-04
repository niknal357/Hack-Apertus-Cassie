# Dialect-ID classifier: held-out report

Train n=13313: {'lu': 1246, 'bs': 2640, 'be': 1989, 'zh': 2653, 'ag': 645, 'gr': 123, 'vs': 393, 'sg': 696, 'de': 2928}

### real test.jsonl (dialect targets + German sources) (n=928)
accuracy 0.876, balanced accuracy 0.765

| gold \ pred | ag | be | bs | gr | lu | sg | vs | zh | de |
|---|---|---|---|---|---|---|---|---|---|
| ag | 73 | 4 | 0 | 0 | 1 | 1 | 0 | 5 | 0 |
| be | 5 | 57 | 3 | 0 | 0 | 1 | 1 | 5 | 0 |
| bs | 8 | 2 | 49 | 0 | 0 | 1 | 0 | 5 | 1 |
| gr | 0 | 1 | 1 | 11 | 0 | 3 | 1 | 1 | 0 |
| lu | 6 | 3 | 0 | 1 | 16 | 1 | 0 | 5 | 1 |
| sg | 4 | 2 | 1 | 1 | 0 | 53 | 0 | 3 | 0 |
| vs | 0 | 1 | 0 | 1 | 1 | 0 | 38 | 0 | 0 |
| zh | 11 | 1 | 9 | 0 | 0 | 9 | 0 | 55 | 1 |
| de | 0 | 1 | 1 | 1 | 0 | 0 | 0 | 0 | 461 |

### real test.jsonl, dialect side only (n=464)
accuracy 0.759, balanced accuracy 0.737

| gold \ pred | ag | be | bs | gr | lu | sg | vs | zh | de |
|---|---|---|---|---|---|---|---|---|---|
| ag | 73 | 4 | 0 | 0 | 1 | 1 | 0 | 5 | 0 |
| be | 5 | 57 | 3 | 0 | 0 | 1 | 1 | 5 | 0 |
| bs | 8 | 2 | 49 | 0 | 0 | 1 | 0 | 5 | 1 |
| gr | 0 | 1 | 1 | 11 | 0 | 3 | 1 | 1 | 0 |
| lu | 6 | 3 | 0 | 1 | 16 | 1 | 0 | 5 | 1 |
| sg | 4 | 2 | 1 | 1 | 0 | 53 | 0 | 3 | 0 |
| vs | 0 | 1 | 0 | 1 | 1 | 0 | 38 | 0 | 0 |
| zh | 11 | 1 | 9 | 0 | 0 | 9 | 0 | 55 | 1 |
| de | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

### statworx/ArchiMob 15 % held out (n=712)
accuracy 0.817, balanced accuracy 0.819

| gold \ pred | be | bs | lu | sg | zh | de |
|---|---|---|---|---|---|---|
| be | 158 | 8 | 19 | 0 | 10 | 0 |
| bs | 5 | 129 | 10 | 0 | 6 | 1 |
| lu | 14 | 9 | 147 | 0 | 11 | 0 |
| sg | 0 | 0 | 0 | 0 | 0 | 0 |
| zh | 16 | 12 | 7 | 1 | 148 | 1 |
| de | 0 | 0 | 0 | 0 | 0 | 0 |
