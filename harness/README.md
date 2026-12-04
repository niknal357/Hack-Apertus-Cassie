# apertus-harness

A small agent harness for [Apertus 1.5](https://huggingface.co/swiss-ai/Apertus-v1.5-8B) (Swiss AI Initiative) whose answers you can check. The harness lets the model search and read your documents, then answer in the user's language. It checks every citation against text the model actually saw. If the documents don't contain the answer, it says so instead of guessing.

## Why

On tool use, Apertus 1.5 8B scores 48.2 and 70B scores 56.0 on BFCL v3. It also tends to state short facts with confidence when they are wrong, so a bare model call is risky for insurance, legal or engineering documents. The harness adds:

- **One action per step, validated.** Typed tool arguments, typed errors fed back to the model, and a bounded number of format repairs.
- **Two tool-call modes, pinned per route:**
  - `native` reads OpenAI-style `tool_calls`. It also parses Apertus's raw `<|tools_prefix|>…` text when a server returns that instead.
  - `prompted` asks the model for one JSON action per reply. Use it on servers without a tool parser, such as Infomaniak.
- **Evidence checks:** each quote must appear verbatim in a span the model was shown. Numbers in the answer must appear in the quotes. The answer language must match the user's.
- **Abstaining is allowed:** `insufficient_evidence` is a valid final status.
- **Traces:** every run is saved as JSONL plus a static HTML viewer you can show a jury.
- **Hybrid retrieval:** BM25 with DE/FR/IT/EN term expansion, fused (reciprocal rank) with an open-weights multilingual embedding model when the route has one (`bge_multilingual_gemma2` on Infomaniak). Embeddings are a helper; Apertus does the task. Vectors are cached in `.cache/`.
- **Search before the first turn:** the harness runs `search_docs(question)` itself and shows the result as the first step, so the model starts from evidence.
- **Verified extraction:** `extract` fills a JSON schema from a document. Every value needs a verbatim quote that contains it (numbers, dates in DE/FR/IT/EN formats, strings). Failing fields get one repair; still-unverifiable fields come back `null` with the proposal kept for review.
- **Web demo:** `serve` shows the answer, each citation highlighted in its source passage with a pass/fail mark, and the step timeline.
- **Rate-limit aware:** a shared requests-per-minute limiter per endpoint and 429 back-off; time spent queueing does not count against a run's deadline.
- **Paired eval:** compares A = naive RAG, B = a plain tool loop and C = the full harness on the same model and cases. It reports k/n, verified success, Wilson and paired Newcombe confidence intervals, flipped cases and the failed-evidence rate.

## Use

```sh
cd harness && uv venv -p 3.12 .venv && uv pip install -p .venv/bin/python -e ".[dev]"
# keys in ../.env (gitignored): INFOMANIAK_API_KEY, INFOMANIAK_PRODUCT_ID, KEERA_API_KEY, PUBLICAI_API_KEY
.venv/bin/python -m apertus_harness probe --profile keera            # what does this route do with tools?
.venv/bin/python -m apertus_harness ask "Wie hoch ist die minimale Franchise?" --corpus corpus/dev
.venv/bin/python -m apertus_harness eval --cases evals/dev.jsonl --arms ABC
.venv/bin/python -m apertus_harness eval --cases evals/dev2.jsonl --corpus corpus/dev2 --workers 3
.venv/bin/python -m apertus_harness extract corpus/extract/<doc>.md --schema schema.json
.venv/bin/python -m apertus_harness eval-extract --cases evals/extract.jsonl
.venv/bin/python -m apertus_harness serve --corpus corpus/dev2 --example "Wie hoch ist die Franchise?"   # http://127.0.0.1:8765
.venv/bin/python -m apertus_harness view runs/<run>.jsonl --open
.venv/bin/python -m pytest -q
```

To add a corpus, point `--corpus` at a folder of `.md`, `.txt`, `.pdf` or `.jsonl` files (`{"id","title","url","text"}` per line). `--terms terms.json` adds DE/FR/IT/EN synonyms for cross-language search. `--task framing.txt` adds domain context to the system prompt.

## Evaluation

The commands above run the QA and extraction suites on the selected provider.

### Known limitations

- A quote must appear verbatim in something the model was shown and, in the same language, share a content word or number with the answer. That is a weak relevance test: a quote on the right topic can still be paired with a wrong non-numeric claim. Across languages only numbers and the synonym map connect answer and quote.
- Enum and yes/no extraction fields are judgments: they are "verified" only when an indicator word is in the quote, otherwise "quoted" (evidence shown, mapping not machine-checked).
- Numbers the model derives without the `calculate` tool are withheld as unsupported.
- Arm B counts a reply in plain prose as the answer, so it is marked as answering even when the reply says the documents don't contain it. On "no information" cases this works against B.
- Language detection is a stopword vote. Short answers count as "indeterminate", not as a failure.

## Layout

| File | Role |
|---|---|
| `client.py` | OpenAI-compatible client, provider profiles (keera, infomaniak, publicai, local), shared request/time budget |
| `protocol.py` | native / inline / prompted action parsing |
| `tools.py` | registry and default tools: `search_docs`, `read_doc`, `submit_answer`, optional `calculate` |
| `corpus.py` | chunking with stable IDs, BM25, cross-language term expansion |
| `loop.py` | bounded agent loop, repairs, evidence feedback, terminal statuses |
| `evidence.py` | deterministic citation, number and language checks |
| `evals.py` | A/B/C paired runner and scorecard |
| `probe.py` | route canary: native vs prompted tool behaviour, saves raw fixtures |
| `trace.py` | JSONL traces and the HTML viewer |
| `embed.py` | optional embedding helper with on-disk cache |
| `extract.py`, `normalize.py` | verified schema extraction; DE/FR/IT/EN date and Swiss number parsing |
| `web.py` | local web demo (stdlib only) |

Licence: Apache-2.0. The dev corpus is Wikipedia text (CC BY-SA 4.0); each file names its source.
