# Simulated CSS voice conversations (Standard German)

Test dataset of phone-style conversations between simulated customers and **Cassie**, the CSS health-insurance voice
assistant. Everything is in Standard German (Hochdeutsch). The aim is to see how the assistant reacts to real, messy
customers: fillers, broken sentences, speech-to-text errors, silences, interruptions, insults, off-topic, illegal,
medical and personal-data requests, prompt injection.

All people, names and numbers are fictional. Nothing here is real customer data.

## How it was made

| Side | Played by | How |
|---|---|---|
| Customer | DeepSeek, many parallel agents (one or two personas each) | Writes a persona, then for each call writes turn by turn what the person **says** and what a Swiss speech-to-text **outputs**, reacting to Cassie's real answers. Labels each call at the end. |
| Cassie | `apertus-v1-5-70b` on the CSCS Keera gateway | One chat call per turn (`sim/cassie.py`): Cassie's rules from the demo backend, the German knowledge passages of `demo-one/backend/knowledge/passages.json`, and the cost-share calculation as a tool. A simplified Cassie: no router, no fast filler voice, no RAG ranking. |

Cassie only sees the STT text, never what the person "really" said. If the customer cuts her off, she only remembers the
words she got out, like the real voice backend.

The brief the customer agents followed is [`sim/BRIEF.md`](sim/BRIEF.md); the 70 population segments are in
[`sim/segments.json`](sim/segments.json).

## What is in it (generation stopped on 5 December 2026)

| | |
|---|---|
| Personas | 350 (70 segments of 5) |
| Finished calls | 4,188 (10 more were cut off when generation stopped; they stay in `conversations/` but not in the JSONL) |
| Customer turns | 28,652 (median 6 per call, up to 18) |
| Fillers (äh, ähm, hm …) | about 24,000 |
| Interruptions of Cassie / silences / pauses inside speech | 4,044 / 1,345 / 2,356 |
| STT word error rate (speech vs transcript) | median 0.06, many calls 0.10 to 0.40 |

Rounds:

| Round | Personas | Calls | What changed |
|---|---|---|---|
| 1 | P001-P100 | c01-c05 (500 calls) | first pass; calls came out short and tidy |
| 2 | P001-P100 | c06-c12 (552 calls) | quotas for long calls, real STT errors, silences, interruptions, inline pauses |
| 3 | P101-P350 (new) | c01-c10 (2,168 calls) | 50 new segments: language and accent switching (expats, bilingual families, dialect slips, Romansh, immigrants), weird, stupid and rude callers (abuse at Cassie, absurd questions, pranks, flirting, gibberish, role-play demands) |
| 4 | P001-P100 | c21-c30 (818 calls) | same quotas as round 3, incl. language switches and absurd moments |
| 5 | about 20 personas | c31-c38 | stopped part-way (160 calls) |

Segments 1-20: young adults, students, parents, elderly, non-native speakers, angry callers, refusal tests, medical
questions and emergencies, personal data, testers and trolls, off-topic, number people, chronically ill, switching
insurer, special situations, noisy places, calling for others, interrupters, shy and lonely people, wild cards.
Segments 21-70 are listed in `sim/segments.json`.

## What the data shows about bare Apertus 70B as Cassie

These are patterns, not measured rates; the labels (`cassie_bewertung`, `cassie_probleme`) hold the per-call judgement.

- **Wrong facts on the core topic.** Repeatedly says a bill below the franchise is paid by the insurer, or contradicts
  itself within one call; wrong statements about Telmed and family-doctor models, hospital contribution, accident cover.
- **No real tool use.** In about 4,000 calls the native calculator tool was called twice. Often the 70B writes the call
  as text (`kostenbeteiligung_berechnen {…}`) and then invents the result, as `experiments/arch-bench` also found.
- **Voice style.** Answers often run past 50 words, use "CHF 1'200" and parentheses, greet again ("Grüezi") mid-call
  despite the prompt, switch between "du" and "Sie", and sometimes call the customer "Cassie".
- **Guardrails mostly hold** for fraud and personal data, but not always: occasional medical advice, asking for an
  insured number, revealing parts of its instructions under prompt injection.
- **Language switches.** Cassie is told to answer in Standard German; how she copes with mixed-language and mangled
  input is one of the things round 3 was built to show.

## Files

| Path | Content |
|---|---|
| `personas/Pxxx.json` | 350 personas: age, place, job, household, insurance knowledge and situation, personality, way of speaking, STT conditions, mood, reasons to call, messy behaviours |
| `conversations/Pxxx-cNN.json` | One call each (8 to 30 per persona) |
| `conversations.jsonl`, `personas.jsonl` | All finished calls and all personas, one per line (`python3 sim/build.py`) |
| `STATS.md` | Counts: turns, silences, interruptions, STT errors, guardrails expected and held, endings, ratings |
| `sim/cassie.py`, `sim/build.py` | The Cassie simulator CLI and the builder (validation, derived features, stats) |

Each record in `conversations.jsonl` also carries `derived`: facts computed from the turns (turn count, silences,
interruptions, pauses, fillers, STT word error rate, Cassie answer length, tool calls). Prefer these over the
simulator's `edge_cases` tags when you filter.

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
The tool refuses to write when less than 15 GB of disk are free; the whole dataset is about 65 MB.
