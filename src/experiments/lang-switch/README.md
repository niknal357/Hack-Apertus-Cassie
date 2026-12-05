# Language switching: what does Apertus v1.5 70B do when the customer mixes languages?

4 December 2026. `RCP-AIaaS/swiss-ai/Apertus-v1.5-70B` on the CSCS gateway, temperature 0.2, 612 calls, one run per case.

**Answer.** Mixed languages hardly hurt understanding. The problem is the *answer language*: with the voice bot's language rule alone, Apertus answered every English question in German. When code names the answer language, it is right in almost every case, also when the language flips every turn.

## Results

Six insurance questions with one correct number each, in English, German, French, Italian and Swiss German (answer expected in Standard German). "Right language" means the language of the customer's message; for a message that changes language halfway, the language it ends in.

| Case | Rule only: right language | Language named by code: right language | Right number (rule / named) |
|---|---|---|---|
| One language, one message | 18/30 (English 0/6) | 30/30 | 28/30 / 29/30 |
| Split mid-sentence, 10 language pairs | 28/60 | 57/60 | 57/60 / 58/60 |
| English and German swapped every few words | 6/6 (German) | 6/6 (German) | 5/6 / 5/6 |
| Conversation, English/German flipping every turn | 18/36 (all answers German) | 36/36 | 35/36 / 35/36 |
| Conversation, four languages in rotation | 11/18 | 18/18 | 17/18 / 18/18 |

- The 3 misses with a named language are German → English or Swiss German → English messages answered in German.
- An answer almost never mixes two languages itself.
- Most wrong numbers are the bill question, where the model adds a hospital day nobody mentioned (385 instead of 370). This also happens without mixing.

## Why English questions get German answers

The sources are not the cause: with English sources, English still got 0/6 (and 0/60 turns in conversations). The wording of the rule is. Same prompt with English sources, one thing changed:

| Language rule in the prompt | English question | German → English split |
|---|---|---|
| The bot's: "Always answer in the language the customer speaks (Swiss German dialect input -> answer in Standard German; French -> French; English -> English)." | 0/6, German | 0/6, German |
| The same without the Swiss German part | 0/6, **French** | 0/6, mostly **French** |
| The bot's rule, "CSS" and "Swiss" removed from the first line | 0/6, German | 0/6, German |
| "Reply in the language of the customer's last message." | **6/6** | 0/6, German |
| No language rule | **6/6** | 5/6 |

The model seems to follow the first language in the list of examples instead of the customer.

## What to do

1. Name the answer language in code for every call that speaks (`ANSWER LANGUAGE: English. You MUST speak English only, ...`).
2. Don't list example languages in the rule. Use "Reply in the language of the customer's last message."

## Limits

- 6 questions per cell, one run, written by us. Differences of one or two answers mean nothing.
- "Right number" only checks that the number occurs in the answer.
- The answer language is guessed from common words (`harness/apertus_harness/lang.py` plus some words for spoken answers). Unclear and mixed answers were read by hand.
- The prompt is a short version of the voice bot's, with five facts. Text only: no speech-to-text, which has to find the language first.
- The short rule was tested with English sources only.

## Files

`bench.py` (test, tables, self-check), `results.jsonl` (every question and answer). `LLM_API_KEY=... python bench.py` asks only what is missing in `results.jsonl`; `python bench.py --report` prints the full tables without calls. `SWISSAI_RPM` sets the requests per minute (the key allows 15).
