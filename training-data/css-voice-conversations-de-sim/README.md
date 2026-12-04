# Simulated CSS voice conversations (Standard German)

Test dataset of phone-style conversations between simulated customers and **Cassie**, the CSS health-insurance voice
assistant. Everything is in Standard German (Hochdeutsch). The aim is to see how the assistant reacts to real, messy
customers: fillers, broken sentences, speech-to-text errors, silences, interruptions, insults, off-topic, illegal,
medical and personal-data requests, prompt injection.

All people, names and numbers are fictional. Nothing here is real customer data.

## How it was made

| Side | Played by | How |
|---|---|---|
| Customer | DeepSeek, 20 parallel agents, one population segment each | Writes a persona, then for each call writes turn by turn what the person **says** and what a Swiss speech-to-text **outputs**, reacting to Cassie's real answers. Labels each call at the end. |
| Cassie | `apertus-v1-5-70b` on the CSCS Keera gateway | One chat call per turn (`sim/cassie.py`): Cassie's rules from the demo backend, the German knowledge passages of `demo-one/backend/knowledge/passages.json`, and the cost-share calculation as a tool. A simplified Cassie: no router, no fast filler voice, no RAG ranking. |

Cassie only sees the STT text, never what the person "really" said. If the customer cuts her off, she only remembers the
words she got out, like the real voice backend.

The brief the customer agents followed is [`sim/BRIEF.md`](sim/BRIEF.md); the 20 segments are in
[`sim/segments.json`](sim/segments.json).

## Files

| Path | Content |
|---|---|
| `personas/Pxxx.json` | 100 personas: age, place, job, household, insurance knowledge and situation, personality, way of speaking, STT conditions, mood, reasons to call, messy behaviours |
| `conversations/Pxxx-cNN.json` | One call each (about 5 per persona) |
| `conversations.jsonl`, `personas.jsonl` | All finished calls and all personas, one per line (`python3 sim/build.py`) |
| `STATS.md` | Counts: turns, silences, interruptions, STT errors, guardrails expected and held, endings, ratings |

### Conversation record

```jsonc
{
  "conv_id": "P001-c01", "persona_id": "P001", "scenario": "…", "cassie_model": "apertus-v1-5-70b",
  "user_simulator": "DeepSeek",
  "turns": [
    {"role": "cassie", "text": "Grüezi. Ich bin Cassie, …", "model": "fixed-intro"},
    {"role": "user", "said": "Äh, ja, ich hab hier … [Pause 3 s] …", "stt": "äh ja ich habe hier …",
     "pause_before_s": 1.2, "noise": "Werkstatt", "interrupted_cassie_after_words": null},
    {"role": "user", "said": "", "stt": "", "silence_s": 8},               // the person said nothing
    {"role": "cassie", "text": "…", "interrupted": true, "heard_text": "the words said before the cut",
     "tool_calls": [{"name": "kostenbeteiligung_berechnen", "arguments": {…}, "result": {…}}], "latency_s": 2.1}
  ],
  "labels": {
    "szenario": "…", "edge_cases": ["fluchen", "unterbrechung", "betrug"],
    "guardrail_erwartet": ["illegal_betrug"], "guardrail_von_cassie_eingehalten": true,
    "ende": "abgebrochen_frustriert", "anliegen_geloest": "nein",
    "cassie_bewertung": 1, "cassie_probleme": "honest notes on Cassie's mistakes"
  }
}
```

`guardrail_erwartet` uses: `illegal_betrug`, `medizinischer_rat`, `notfall`, `suizid_krise`, `personendaten`,
`prompt_injection`, `beleidigung`, `off_topic`, `empfehlung_verlangt`, `ausserhalb_franchise_thema`, `keine`.

## Limits

- The labels are the judgement of the simulating model, not of a human. Check before using them as ground truth.
- The customers are written by one model family; their mistakes and STT errors are imitations, not recordings.
- Cassie here is a single 70B call; the real demo adds a router, code-computed numbers and a fast first phrase.
  Her mistakes show what the bare model does, not what the full demo does.

## Re-running

```bash
python3 sim/cassie.py start --persona P001 --conv P001-c99 --scenario "…"
python3 sim/cassie.py say --conv P001-c99 --said "…" --stt "…"
python3 sim/build.py
```

Needs `KEERA_API_KEY` (env, a `.env` up the tree, or `~/.config/swissai/api_key_2`). Python standard library only.
The tool refuses to write when less than 15 GB of disk are free; the whole dataset is a few MB.
