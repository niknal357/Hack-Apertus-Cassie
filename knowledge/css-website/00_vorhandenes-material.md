# What we already had before this crawl

Checked on 4 Dec 2026, before fetching anything from css.ch. Paths are relative to the workspace
root `apertus_hackathon_prototype1/`.

## Summary

At the start of this crawl, the product knew CSS through **27 hand-written passages**, of which six cite a css.ch
page or PDF. Everything else we had was about the challenge, the rules, speech models and the law,
not about what CSS tells its customers. There was nothing on supplementary insurance, services,
contact channels, processes, myCSS, or French and Italian wording.

## Inventory

| What | Where | What it gives us | CSS website content? |
|---|---|---|---|
| Knowledge base of the CSS-stack voicebot | `Hack-Apertus-CSS-Voice-Bot--css-stack/src/ml-service/knowledge/passages.json` | 27 passages (22 German, 5 French) on Franchise, Selbstbehalt, order of calculation, Spitalbeitrag, maternity, year attribution, franchise change, premium vs cost share, tiers garant/payant, planned reform, contact. Sources: BAG, CSS, ch.ch, fedlex, FMH | 6 passages from 4 css.ch URLs and one CSS PDF |
| Domain brief | `research/track-css-tech.md` §5 and §6 | Core numbers with sources, premium discount per franchise, deadlines, worked sample bills, a list of about 25 CSS/BAG/ch.ch URLs for a retrieval corpus (§5.7) | URLs listed, content not stored |
| Challenge description | team repo `hackathon/partners/css/challenge_description.md` | Task, minimum scope, success and evaluation criteria, ethics rules | no |
| Test set | `hackathon/partners/css/data_description.md` | The 10 spoken test questions with expected behaviour | no |
| Synthetic bills | `hackathon/partners/css/synthetic_leistungsabrechnung*.pdf` | Two sample Leistungsabrechnungen (Anna, Lea) | synthetic, from CSS |
| Kickoff notes | `hackathon/partners/css/kickoff-notes.md` | Persona Lea, what CSS wants to see, live demo in 5 to 6 calls | no |
| Legal rules | team repo branch `main`: `hackathon/partners/css/legal-rules.md` | How the bot may answer under Swiss law (ATSG 27, KVG, KVAV), per question type | no (statutes) |
| Event info and myCSS integration | team repo `main`: `hackathon/partners/css/event-info-and-mycss-integration.md` | CSS jury criteria, CSS tech stack slide, what the public myCSS login screen shows, widget and API idea | one screenshot of the myCSS login |
| myCSS mock | team repo `main`: `src/mycss-mock/` | Angular mock of myCSS web and mobile with a voicebot element | look only |
| Brand style guide | team repo `main`: `hackathon/partners/css/css-brand-style-guide.md` | Colours, type, tone | visual only |
| Discord | `context/discord-digest_2026-12-04.md`, `context/discord/14-basel-css.md` | CSS clarifications: text answer is enough, answer in the customer's dialect, ElevenLabs only for test data | no |
| Opening and pitches | `context/opening-and-challenge-pitches_transcript.md`, `research/opening-and-pitches-notes.md` | What CSS said on stage | no |
| Speech benchmarks | team repo `hackathon/partners/css/speech-benchmark/`, `research/local-probes.md`, `research/piper-eval/` | STT and TTS results on the 10 clips | no |
| Apertus profile | `research/apertus-8b-profile.md` | What Apertus 8B can and cannot do | no |

## What this crawl changes in the facts we already used

These come from the digests in `topics/`; each is sourced there.

- `research/track-css-tech.md` says the Italian CSS page gives 20% for the higher medicine
  co-payment. Today all four language versions say 40%. That note is outdated.
- The CSS page lists CHF 70.80 per month as the maximum saving for franchise CHF 1'500, but
  CHF 840.00 per year; the CSS PDF says CHF 70.00. Our passage `kb-franchise-03` should use the
  yearly figure.
- Multimed: the web pages say the Selbstbehalt cap for children is "immer CHF 350", the Multimed
  PDF says CHF 200. `kb-sondermodelle-01` needs a caveat.
- Vaccinations under the KLV have been exempt from the franchise since 1.1.2026 (Selbstbehalt
  still applies). Not in our passages yet.
- Franchise change deadline is worded two ways on css.ch: "30. November / 31. Dezember" and
  "letzter Arbeitstag im November / Dezember".
- CSS itself recommends franchises in several places ("Unter CHF 2'000? Wählen Sie Franchise
  CHF 2'500"). The challenge forbids our bot to do that; the quotes are collected in
  `topics/02_kostenbeteiligung-franchise-selbstbehalt.md` under "Hinweise für den Bot".

## For the second task (accounts and chat history)

Not part of this folder's job, but the crawl turned up material for it:

- `topics/07_selber-erledigen-mycss-kontakt.md`: every myCSS function named on css.ch,
  registration and login steps, what myCSS cannot do (no power of attorney, adults only).
- `topics/14_digitale-kanaele-ausserhalb-css-ch.md`: the myCSS app in the stores, the AI chatbot
  that already exists inside myCSS ("Rechnung einfach erklärt"), how long it keeps chats, and what
  that means for our own account and history feature.
