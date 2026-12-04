# Dialect profile cards (DE -> 8 Swiss German dialects)

Compact cards for synthetic data generation and few-shot prompts. Target spelling = ETH SwissDial style
(the Piper `d41k4n/piper-swissdial` voices were trained on it): Dieth-like, phonetic, no ß, mostly lower-case
function words, numbers kept as **digits** (number guard), currency written `Franke`/`Franka`/`Franku` after the digits.

Calibration sources (2026-12-04):
- ETH SwissDial public samples page, https://gitlab.inf.ethz.ch/ou-mtc-public/swiss-dial-samples (README: 2 corpus
  samples + 5 TTS sentences, all 8 dialects). Quoted as "SD:" in the cards.
- `i4ds/swiss-german-city-sentences_val` (local `~/apertus-data/raw/city.parquet`), spelling only, no sentences copied
  (it is our held-out test set). Quoted as "city:".
- Dialect prompting guidance in `hackathon/partners/css/rules-and-voice-stack.md`.

Warning: SwissDial itself is inconsistent inside one dialect (vowel doubling, -e vs -ä). The cards pick one variant.
`(?)` = uncertain, needs a native check. Polite form: `Si` / `Ihne` everywhere **except Bern** (`Dir` / `Öich`,
traditional Bernese "Ihrzen", matches the Apertus few-shot test); swap to `Si` there if the team prefers one rule.
Lowest confidence: VS, GR, BS (in that order).
