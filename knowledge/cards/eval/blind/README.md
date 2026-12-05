# Blind held-out set

`questions_blind.jsonl` has 80 questions with gold answers:
- 18 German as speech-to-text output;
- 14 Swiss German as speech-to-text output;
- 10 each in French, Italian and English;
- 18 not covered;
- 12 of the answerable questions need a small calculation.

A fresh DeepSeek agent wrote them. It had never seen the cards, their `asks`, `build/` or `eval/`, and was told not to open them, the old cards, `experiments/` or the harness. It could read only:
- the saved sources (`knowledge/cards/sources/*.txt`);
- the CSS website digests (`knowledge/css-website/topics/`);
- `hackathon/partners/css/`;
- a short description of the bot's scope.

Each answerable gold answer carries verbatim evidence quotes with their file. All 122 quotes were found verbatim in their files, checked twice: by the writing agent and again independently.

DeepSeek checked every gold answer against the sources and changed nothing, neither questions nor answers. One question (b-059, average premium rise for 2027) rests on a priminfo headline only.

The set was committed with its hash (see `../../README.md`) before its single run on the frozen card snapshot. Results: `../results_blind/`.

The agent left out a few topics because its sources conflict or are silent: glasses, the Multimed caps, and late premium notices. So the blind set does not test those parts of the new cards.
