# CSS challenge presentation notes

Source: the CSS challenge presentation and slides. Uncertain readings are marked `?`.

## Slide 1: persona "Lea, 18"
- Lea just moved out and handles her health insurance alone for the first time. She chose her franchise without really understanding it.
- She gets sick, knows a bill will come. "Franchise? Selbstbehalt?! Wer erklärt mir das?"
- She is anxious at 9 pm and speaks Swiss German (and a bit of French). Who answers her questions?
- Slide shows the synthetic Leistungsabrechnung (the one in the repo).

## Slide 2: "Build a voice that answers, cites and knows when to stop"
**What you build**
- A voicebot that understands **Swiss German first**, with other languages as a bonus (e.g. French).
- Answers with sources and asks a clarifying question when a request is unclear.
- **Guardrails that help rather than refuse**: no recommendations on policies, no medical advice, no invented answers.
- You get voice data examples and a small test data set from real questions.

**How you win**
- Be creative in the (solution/pitch?).
- Otherwise scored by the jury: alongside AI use, technical depth and sovereign deployability.
- Built in 27 hours, **demoed live in 5 to 6 voice calls**.
- Bonus: winners are invited to the CSS ICT campus in Luzern to meet the internal CSS AI champions.

## Spoken points not on the slides
- The bill already shows the numbers; the problem is that Lea doesn't *understand* them or know how to handle the next bill. Teaching > reading out.
- "It's a health insurance company, so the bot can't give medical advice": focus on **smart, creative, good guardrails** and **answer quality**.
- The 10 voice messages (Basel, Bern, Wallis, Innerschweiz, French) may be **duplicated and reused to build a bigger dataset**: augmentation is explicitly invited.

## Implications
- Live demo with 5–6 voice calls → robustness on unseen live speech and low latency matter more than a polished offline run. Expect the jury to speak dialect themselves.
- "Help rather than refuse" → a blanket refusal scores badly; every refusal needs factors + next step.
- Model rules (official Basel rules, see `rules-and-voice-stack.md`): Apertus v1.5 must do the core task (understanding, routing, answering); open-weights ASR/TTS/embeddings are allowed as helpers; no proprietary AI APIs at runtime.
