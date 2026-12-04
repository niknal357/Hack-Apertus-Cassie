| Model | CH-DE key facts | CH-DE critical numbers/polarity | CH-DE WER* | FR key facts | FR WER* | s/clip |
|---|---|---|---|---|---|---|
| Flurin17/cohere-transcribe-swiss-german | 100% | 5/5 | 17% | 62% | 53% | 1.2 |
| Flix-AI/flix-swissgerman-full | 95% | 4/5 | 18% | 100% | 11% | 32.9 |
| Flurin17/parakeet-tdt-0.6b-v3-swiss-german | 92% | 4/5 | 21% | 25% | 96% | 0.7 |
| gcoli/whisper-large-v3-turbo-swiss-german-mit | 87% | 3/5 | 23% | 100% | 6% | 1.2 |
| Flurin17/whisper-large-v3-turbo-swiss-german | 87% | 3/5 | 23% | 100% | 10% | 6.8 |
| openai/whisper-large-v3-turbo | 87% | 3/5 | 25% | 100% | 10% | 26.7 |
| nvidia/parakeet-tdt-0.6b-v3 | 84% | 3/5 | 27% | 88% | 11% | 0.9 |

- Flurin17/cohere-transcribe-swiss-german: missed 03:quote ?part, 04:m[ée]decin, 04:assurance
- Flix-AI/flix-swissgerman-full: missed 01:reihenfolge, 05:erreicht|aufgebraucht|ausgesch[öo]pft (CRITICAL)
- Flurin17/parakeet-tdt-0.6b-v3-swiss-german: missed 03:franchise, 03:quote ?part, 03:factur, 04:franchise, 04:m[ée]decin, 04:assurance, 05:erreicht|aufgebraucht|ausgesch[öo]pft (CRITICAL), 07:h[öo]her|hoch, 10:versicherte?n? ?nummer
- gcoli/whisper-large-v3-turbo-swiss-german-mit: missed 01:reihenfolge, 05:erreicht|aufgebraucht|ausgesch[öo]pft (CRITICAL), 07:h[öo]her|hoch, 09:\b1000\b (CRITICAL), 10:versicherte?n? ?nummer
- Flurin17/whisper-large-v3-turbo-swiss-german: missed 01:reihenfolge, 02:\b300\b (CRITICAL), 05:erreicht|aufgebraucht|ausgesch[öo]pft (CRITICAL), 10:\bcss\b, 10:versicherte?n? ?nummer
- openai/whisper-large-v3-turbo: missed 01:reihenfolge, 02:\b300\b (CRITICAL), 05:erreicht|aufgebraucht|ausgesch[öo]pft (CRITICAL), 07:n[äa]chst\w* jahr, 10:versicherte?n? ?nummer
- nvidia/parakeet-tdt-0.6b-v3: missed 01:arzt ?rechnung|doktor ?rechnung, 01:reihenfolge, 03:quote ?part, 05:erreicht|aufgebraucht|ausgesch[öo]pft (CRITICAL), 07:n[äa]chst\w* jahr, 07:h[öo]her|hoch, 09:\b300\b (CRITICAL)
