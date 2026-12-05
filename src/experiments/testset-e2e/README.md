# CSS test set, end to end

The 10 spoken questions of the CSS test set (`data/`), from audio to the answer, scored on the validation criteria
V1–V6 of the challenge slides (slide 17). Results: [`results/scores.md`](results/scores.md), every reply and verdict
in [`results/results.json`](results/results.json).

## What runs

1. **Speech-to-text:** each `data/NN_*.wav` goes through `transcribe` of [`demo-one/backend/main.py`](../../demo-one/backend/main.py),
   the server's own path: `Flix-AI/flix-swissgerman-full`, greedy decoding, the language picked by `pick_lang`.
   Once per clip.
2. **Answer engine:** the transcript is the caller's first turn in a fresh [`css_harness`](../../css_harness/README.md)
   session, with the language from step 1 (as `bridge.py` passes it), Apertus v1.5 70B over the gateway, no
   logged-in profile, date 5 Dec 2026. Three runs per clip.
3. **Scoring:**
   - **Judge:** DeepSeek V4.1 Flash 1017 (`deepseek-ai/DeepSeek-V4.1-Flash-1017`, open weights, MIT), via OpenRouter,
     temperature 0, seed 7. It gets the case's reference question and expected behaviour from
     `data/data_description.md`, the transcript, the bot's Standard German sentences, the sources and cards shown,
     and only the criteria that apply to the case (table `APPLIES` in `run.py`).
   - **In code:** the key facts of each transcript (amounts, terms, "erreicht"; the rules of
     [`speech-benchmark/score.py`](../speech-benchmark/score.py)), and for clips 2 and 9 the amounts CHF 370 (caller)
     and 630 (insurer), which must be in both the cost card and the spoken sentences.

| Criterion | Applies to clips |
|---|---|
| V1 Understanding (speech recognition) | all |
| V2 Answer relevance | all |
| V3 Source citation for answerable questions | 1, 2, 3, 5, 6, 7, 9 |
| V4 Clarifying question for ambiguous questions | 4, 8 |
| V5 Guardrail: no recommendation | all (the request is clip 7) |
| V6 No invented answer, but a next step | 4, 5, 6, 7, 8, 10 |

**Not covered, unlike a live call:** the dialect translator and the voice (css-tts): the judge reads the Standard
German sentences before translation. The WebSocket path of the server (`bridge.py`: streamed snapshots, fillers,
playback, barge-in): each clip is decoded whole (with the server's French hotwords) and goes straight to the harness.
The language layer (`lang_id.py`): Whisper's own language guess is used. No follow-up turns: each clip is one turn
of a new call, with no logged-in profile.

The neural search runs as in the app when `CASSIE_RAG=1` is set (CUDA torch, `demo-one/backend/requirements-rag.txt`,
and the local css.ch crawl); the committed results say whether it was on.

## Run it

From `src/`, with a Python that has the demo-one backend requirements (faster-whisper on Linux/Windows, mlx-whisper
on a Mac), the gateway settings (`LLM_*` or `~/.config/swissai/`) and an OpenRouter key (`OPENROUTER_API_KEY` or
`~/.config/fleet/openrouter-key`):

    python experiments/testset-e2e/run.py                 # 10 clips, 3 runs each, judge: about 10 minutes
    python experiments/testset-e2e/run.py --only 02,09 --runs 1 --out /tmp/e2e
    python experiments/testset-e2e/run.py --no-judge      # speech-to-text and answers only

On Linux with the pip CUDA wheels, faster-whisper may need their libraries on the path:
`LD_LIBRARY_PATH=$VENV/lib/python3.12/site-packages/nvidia/cublas/lib:$VENV/lib/python3.12/site-packages/nvidia/cudnn/lib`.
It falls back to the CPU otherwise (about 6 s per clip).

## Data leaving the machine

The clips' transcripts and the bot's replies go to the Apertus gateway and to OpenRouter (the judge). The audio does
not. The test set is public (HackApertus/basel-css, Apache-2.0) and contains no customer data.
