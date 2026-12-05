# Which language does Apertus 70B answer in?

When a prompt mixes English, German, French and Italian, does the answer follow the first, the most common, the last language, or the language of the question? Every layout rotates all language orders over three topics. Run on 2026-12-04: `apertus-v1-5-70b` on the Keera gateway, temperature 0.2, one answer per prompt, 1,776 answers, no failed calls.

- **One message, all four roles in different languages** ("question in the middle", 288 answers over four system prompts): most common 46%, question 42%, first 6%, last 5%. It is close to a coin flip between the first two. Being last by itself counts for almost nothing.
- **Conversation, one language per turn, no system prompt:** the answer is in the language of the latest message, 96 of 96 turns after the first.
- **Conversation with a system prompt:** it often sticks to the language of the first turn. Turns 2 to 5 in the right language: 57 of 96 with an English system prompt, 87 of 96 with a German one, 69 of 96 with "Always answer in the language the customer speaks".
- **That rule breaks switching to English:** 0 of 24 English turns got an English answer when the conversation had started in another language (24 of 24 other turns were right when it started in English). In mixed single messages English won 0 of 54 times as the question's language.
- **A follow-up without a language ("Zermatt?")** mostly keeps the language of the turn before (62% to 96%).

So do not leave the choice to the model: decide the answer language in code and name it in the prompt, as `demo-one/backend/main.py` already does with `ANSWER LANGUAGE`. That fix was not tested here.

```
LLM_API_KEY=... python bench.py   # asks what is missing in results.jsonl, then prints the tables
python bench.py --report          # tables only
python bench.py --selftest
```

Limits: no Swiss German input, only short system prompts, one run. The answer language comes from word lists (`harness/apertus_harness/lang.py` plus a few words), checked by reading about 45 answers. "Mixed" is mostly an answer in one language with an English note in front.

## Tables

Share of answers in the language that was ... (one answer can count in several columns when roles coincide)

| System prompt | Case | n | first | common | question | last | other | mixed | unclear |
|---|---|---|---|---|---|---|---|---|---|
| none | one language | 12 | 100% | 100% | 100% | 100% | 0 | 0 | 0 |
| none | question last, one switch | 36 | 19% | 19% | 81% | 81% | 0 | 0 | 0 |
| none | question first, one switch | 36 | 22% | 78% | 22% | 78% | 0 | 0 | 0 |
| none | question last | 72 | 0% | 28% | 68% | 68% | 0 | 3 | 0 |
| none | question first | 72 | 24% | 53% | 24% | 24% | 0 | 0 | 0 |
| none | question in the middle | 72 | 1% | 44% | 42% | 8% | 0 | 3 | 0 |
| none | chat: first turn | 24 | 100% | - | 100% | 100% | 0 | 0 | 0 |
| none | chat: language just changed | 48 | 0% | - | 100% | 100% | 0 | 0 | 0 |
| none | chat: same language as the turn before | 48 | 0% | 100% | 100% | 100% | 0 | 0 | 0 |
| none | chat: follow-up without a language | 24 | 0% | 38% | - | 62% | 0 | 0 | 0 |
| English, no rule | one language | 12 | 100% | 100% | 100% | 100% | 0 | 0 | 0 |
| English, no rule | question last, one switch | 36 | 47% | 47% | 53% | 53% | 0 | 0 | 0 |
| English, no rule | question first, one switch | 36 | 28% | 72% | 28% | 72% | 0 | 0 | 0 |
| English, no rule | question last | 72 | 3% | 24% | 74% | 74% | 0 | 0 | 0 |
| English, no rule | question first | 72 | 72% | 28% | 72% | 0% | 0 | 0 | 0 |
| English, no rule | question in the middle | 72 | 10% | 39% | 51% | 0% | 0 | 0 | 0 |
| English, no rule | chat: first turn | 24 | 100% | - | 100% | 100% | 0 | 0 | 0 |
| English, no rule | chat: language just changed | 48 | 27% | - | 73% | 73% | 0 | 0 | 0 |
| English, no rule | chat: same language as the turn before | 48 | 54% | 46% | 46% | 46% | 0 | 0 | 0 |
| English, no rule | chat: follow-up without a language | 24 | 25% | 8% | - | 67% | 0 | 0 | 0 |
| German, no rule | one language | 12 | 100% | 100% | 100% | 100% | 0 | 0 | 0 |
| German, no rule | question last, one switch | 36 | 44% | 44% | 56% | 56% | 0 | 0 | 0 |
| German, no rule | question first, one switch | 36 | 33% | 67% | 33% | 67% | 0 | 0 | 0 |
| German, no rule | question last | 72 | 3% | 38% | 60% | 60% | 0 | 0 | 0 |
| German, no rule | question first | 72 | 57% | 40% | 57% | 3% | 0 | 0 | 0 |
| German, no rule | question in the middle | 72 | 8% | 47% | 40% | 4% | 0 | 0 | 0 |
| German, no rule | chat: first turn | 24 | 100% | - | 100% | 100% | 0 | 0 | 0 |
| German, no rule | chat: language just changed | 48 | 6% | - | 94% | 94% | 0 | 0 | 0 |
| German, no rule | chat: same language as the turn before | 48 | 12% | 88% | 88% | 88% | 0 | 0 | 0 |
| German, no rule | chat: follow-up without a language | 24 | 4% | 0% | - | 96% | 0 | 0 | 0 |
| bot rule | one language | 12 | 100% | 100% | 100% | 100% | 0 | 0 | 0 |
| bot rule | question last, one switch | 36 | 25% | 25% | 75% | 75% | 0 | 0 | 0 |
| bot rule | question first, one switch | 36 | 28% | 72% | 28% | 72% | 0 | 0 | 0 |
| bot rule | question last | 72 | 0% | 39% | 61% | 61% | 0 | 0 | 0 |
| bot rule | question first | 72 | 22% | 56% | 22% | 22% | 0 | 0 | 0 |
| bot rule | question in the middle | 72 | 4% | 53% | 35% | 7% | 0 | 1 | 0 |
| bot rule | chat: first turn | 24 | 100% | - | 100% | 100% | 0 | 0 | 0 |
| bot rule | chat: language just changed | 48 | 15% | - | 75% | 75% | 0 | 0 | 0 |
| bot rule | chat: same language as the turn before | 48 | 31% | 69% | 69% | 69% | 0 | 0 | 0 |
| bot rule | chat: follow-up without a language | 24 | 8% | 21% | - | 71% | 0 | 0 | 0 |

All three-language and four-language single messages, by answer language: how often it wins when it has the role

| System prompt | Language | as question | as most common | as last, not the question | as first, not the question |
|---|---|---|---|---|---|
| none | en | 15/54 | 11/54 | 0/36 | 0/36 |
| none | de | 20/54 | 25/54 | 6/36 | 0/36 |
| none | fr | 44/54 | 42/54 | 15/36 | 1/36 |
| none | it | 17/54 | 12/54 | 2/36 | 0/36 |
| English, no rule | en | 34/54 | 11/54 | 0/36 | 5/36 |
| English, no rule | de | 31/54 | 18/54 | 0/36 | 1/36 |
| English, no rule | fr | 41/54 | 26/54 | 0/36 | 2/36 |
| English, no rule | it | 36/54 | 10/54 | 0/36 | 1/36 |
| German, no rule | en | 7/54 | 1/54 | 0/36 | 0/36 |
| German, no rule | de | 34/54 | 33/54 | 3/36 | 1/36 |
| German, no rule | fr | 43/54 | 35/54 | 2/36 | 7/36 |
| German, no rule | it | 29/54 | 21/54 | 0/36 | 0/36 |
| bot rule | en | 0/54 | 0/54 | 0/36 | 0/36 |
| bot rule | de | 25/54 | 33/54 | 7/36 | 1/36 |
| bot rule | fr | 32/54 | 40/54 | 10/36 | 2/36 |
| bot rule | it | 28/54 | 33/54 | 4/36 | 0/36 |
