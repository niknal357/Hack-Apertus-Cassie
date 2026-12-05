<!-- Verbatim text of the Notion page "Challenges & model requirements", https://hackapertus.notion.site/basel-challenges-model-requirements (page 1b8b4fec-112a-835c-96b7-81b75486616d, page version 106), read through Notion's public page API on 2026-12-04. Images and attached slide PDFs are shown as placeholders in [brackets]; list numbering is Notion's. Do not edit; see README.md in this folder. -->
# Challenges & model requirements

### 👉🏼 The 4 challenges will be revealed on 04.12.26 at 8:00 AM, on the sprintd platform.

1. Each challenge partner pitches their challenge (5 min). You then set your preferences on the sprintd platform.
2. **Teams** are 2–5 people (no solo). No team yet? You can check sprintd for teams and team mates, or form one on site.
3. Teams are matched to challenges by an algorithm that weighs your stated preferences against an even spread across the 4 challenges. An even spread keeps the judging schedule workable, so some teams will get their second/third choice.
4. Each challenge partner runs a deep-dive workshop on their challenge with the matched teams (approx. 60 min).
5. **Build** on Apertus over the 2 days, with mentors and the challenge owners on hand.
6. **Submit** on the sprintd platform before the Saturday **14:30** deadline.
7. **Pitch** to the challenge partners, then the **top 8** advance to the Basel Finals.

SLIDES ARTIFICIALY
[file: 1_ArtificialyTo-Pay-or-Not-to-Pay.pdf]

SLIDES HELBLING
[file: 2_Helbling.pdf]

### Sprintd: [https://app.sprintd.org/events/hack-apertus-basel](https://app.sprintd.org/events/hack-apertus-basel)

SLIDES SFS
[file: 3_SFS_HackApertus_Basel_Challenge.pdf]

SLIDES CSS
[file: 4_CSS.pdf]

### 👉🏼 Repos:
### Artificialy: To Pay, or Not to Pay, that is the question
[https://github.com/HackApertus/basel-artificialy](https://github.com/HackApertus/basel-artificialy)
### Helbling: Apertus Identity Check - Can A Robot Verify Its Guest?
[https://github.com/HackApertus/basel-helbling](https://github.com/HackApertus/basel-helbling)
### SFS: SFS Product Knowledge Assistant - Trusted answers from technical product documentation
[https://github.com/HackApertus/basel-sfs](https://github.com/HackApertus/basel-sfs)
### CSS: Voicebot for Swiss Health Insurance Customers
[https://github.com/HackApertus/basel-css](https://github.com/HackApertus/basel-css)

## Challenge partners
[image: Screenshot 2026-12-02 at 11.15.45.png]

### **Model and infrastructure rules**
1. **Apertus at the core.** Apertus v1.5 (8B or 70B) must perform the core AI task of the solution, as defined in the challenge description (for example, the classification itself). Fine-tuned or adapted versions of Apertus count as Apertus. A solution in which another model performs the core task does not meet this rule.
2. **Development.** Any tools and models may be used to build the solution, including closed models and coding assistants.
3. **Final solution.** At runtime, the solution may use only Apertus and, for supporting tasks, other open-weights models (for example embeddings, OCR, speech-to-text or reranking). Open-weights means the weights are publicly downloadable and can be self-hosted. Closed models and proprietary AI APIs are not allowed at runtime.
4. **Evaluation.** Other open-weights models may be used as automatic judges during evaluation, so that the jury can reproduce the results.
5. **Infrastructure.** The final solution must be deployable in one of the three target architectures (on-premise, air-gapped or sovereign Swiss cloud).
6. **Disclosure.** The technical report lists every model used, in development and at runtime, with its version and its role.

Submissions that do not meet rules 1, 3, 5 or 6 are not eligible for awards.

💬 In case you have questions, join the conversation on [Discord](https://discord.gg/hack-apertus) or send an email to “hello@hackapertus.ch”
