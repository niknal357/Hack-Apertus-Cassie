# Submission requirements (copies of the official texts)

Everything the organisers and CSS say a Hack Apertus Basel CSS submission must contain, copied word for word so that nobody has to go looking. The files are copies: do not edit them. If upstream changes, copy it again and update the table below.

| File | What it says | Source | Version |
|---|---|---|---|
| [`upstream-README.md`](upstream-README.md) | The template's README: submission requirements and deliverables (Git repo, technical report PDF, demo video, pitch deck), repo layout, environment variables, licence. | [HackApertus/basel-css `README.md`](https://github.com/HackApertus/basel-css/blob/e1cdcaea533198d7b47ff3116fff620ac8f510e7/README.md) | commit `e1cdcaea533198d7b47ff3116fff620ac8f510e7` (2026-12-04 11:55 +0100) |
| [`upstream-technical_report-template.md`](upstream-technical_report-template.md) | The template for `technical_report.md`: header fields and sections 1–6, including the mandatory target-architecture statement. | [HackApertus/basel-css `technical_report.md`](https://github.com/HackApertus/basel-css/blob/e1cdcaea533198d7b47ff3116fff620ac8f510e7/technical_report.md) | same commit |
| [`/challenge_description.md`](../../../../../challenge_description.md) (repo root) | The CSS challenge: scope, expected outputs (incl. what the technical report documents), success and evaluation criteria, ethics and compliance. | [HackApertus/basel-css `challenge_description.md`](https://github.com/HackApertus/basel-css/blob/e1cdcaea533198d7b47ff3116fff620ac8f510e7/challenge_description.md) | same commit; our root copy is byte-identical, so it is not copied again here |
| [`model-and-infrastructure-rules.md`](model-and-infrastructure-rules.md) | The Basel model and infrastructure rules 1–6 (Apertus at the core, open weights at runtime, target architecture, disclosure of every model) and the submission deadline. | [hackapertus.notion.site/basel-challenges-model-requirements](https://hackapertus.notion.site/basel-challenges-model-requirements), linked from the template README | Notion page version 106, read 2026-12-04 |
| [`how-to-submit.md`](how-to-submit.md) | What to submit and how: GitHub repo URL (public, and it must stay open source after the hackathon), demo video URL (max. 2 min), one project ZIP with the pitch deck PDF (max. 10 slides) and the technical report PDF (max. 6 pages); deadline 5 Dec 14:30 CET on sprintd. | [hackapertus.notion.site/How-What-to-Submit-b44b4fec112a83399ebb8197dc3859ff](https://hackapertus.notion.site/How-What-to-Submit-b44b4fec112a83399ebb8197dc3859ff) | Notion page version 18, read 2026-12-04 |
| [`terms-and-conditions-excerpt.md`](terms-and-conditions-excerpt.md) | T&C sections 6 (open-source licences of the submission, responsibly sourced datasets, warranties), 7 (partners) and 10 (judging). | [hackapertus.ch/terms-and-conditions](https://hackapertus.ch/terms-and-conditions), linked from the template README | "Last updated: 28 August 2026", read 2026-12-04 |
| [`challenge-slides-excerpt.md`](challenge-slides-excerpt.md) | Text of the CSS slides that state what to build, the test-set validation (V1–V6), the jury criteria and the live demo. | [`data/CSS_HackApertus_Voice-first_Insurance_Challenge_EN.pptx`](https://github.com/HackApertus/basel-css/blob/e1cdcaea533198d7b47ff3116fff620ac8f510e7/data/CSS_HackApertus_Voice-first_Insurance_Challenge_EN.pptx) | same commit |

Other upstream files at that commit, not copied because they state no requirement: `LICENSE` (Apache-2.0, identical to ours), `.gitignore`, `src/.gitkeep`, and `data/` (the test set: 10 audio clips with transcripts, [`data_description.md`](../../../../../data/data_description.md) — already in our repo, byte-identical — two synthetic bills, and `explanation_video.mp4`, transcribed with key points in [`explanation-video.md`](../explanation-video.md)).

## External, not copied

- [Resources & Tools](https://hackapertus.notion.site/basel-resources-tools) (linked from the template README): credits, model links and reading material; it states no submission requirement.
- [FAQ](https://hackapertus.ch/faq) (linked from the template README): not copied.
- T&C sections 1–5, 8–9, 11–14: about taking part (eligibility, personal data, venues, photography, code of conduct, liability), not about the submission.
- The sprintd submission form itself (app.sprintd.org, behind a login); [`how-to-submit.md`](how-to-submit.md) describes it.

## What `technical_report.md` must contain

Our reading of the files above, as a checklist. When a copied file and this list disagree, the copied file wins.

- **Header fields** (template): challenge partner, challenge, event, team name and members, **Demo** link to the video of at most 2 minutes (template, README).
- **1. Summary** (template): problem, approach and headline result in one paragraph.
- **2. Architecture** (template): components, data flow, where each runs; diagrams in `docs/`. arc42 is recommended (challenge description).
  - **Target architecture (mandatory)**: which of on-premise, air-gapped or sovereign Swiss cloud, how the project meets it, and external dependencies with **build time and runtime separated** (template; model rule 5).
  - Whether any information is sent to external services (challenge description, sections 2 and 3).
- **3. Use of Apertus** (template): model, how it is used, where it runs, and prompts, adapters, quantisation, serving stack; Apertus v1.5 8B or 70B performs the core task (model rule 1).
- **Every model**, in development and at runtime, with version and role (model rule 6), plus licence and relevant limitations (challenge description, "Model Sources"). Only Apertus and open-weights models at runtime (model rule 3).
- **4. Data** (template): what, where from, licence; flag personal or non-redistributable data; consent if from human subjects. Submitted datasets: T&C section 6, "Responsibly sourced datasets".
- **Safety measures, known limitations and uncertainty handling** (challenge description, "Expected Outputs"); **5. Limitations** (template).
- **6. Reproducibility** (template): hardware, runtime, seeds, exact commit; instructions for running the project and the `LLM_NAME`, `LLM_BASE_URL`, `LLM_API_KEY` variables (README, "Environment").
- **License** (CC-BY-4.0) and **References** (template).
- The submitted PDF: at most 6 pages without references (README), named `TeamName_Report.pdf` at the repo root (README), and also in the project ZIP with the pitch deck (`how-to-submit.md`).
