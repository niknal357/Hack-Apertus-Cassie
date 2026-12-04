# CSS voicebot: event info, jury criteria and myCSS integration plan (2026-12-04)

Sources: photos of the CSS challenge slides (marked "öffentlich") and the opening agenda, a screenshot of the public myCSS login screen, and the existing notes in this folder ([challenge_description.md](challenge_description.md), [kickoff-notes.md](kickoff-notes.md), [rules-and-voice-stack.md](rules-and-voice-stack.md), [../../ideation/css/synthesis.md](../../ideation/css/synthesis.md)).

## 1. Agenda

| Day 1 · Fri 4.12.2026 | | Day 2 · Sat 5.12.2026 | |
|---|---|---|---|
| 08:00 | Doors open, check-in | 08:00 | Breakfast |
| 09:00 | Opening & challenge pitches | 09:00–15:00 | ICT Scouts Youth Track |
| 09:40 | Challenge selection & team formation | 12:15 | Lunch |
| 10:15 | Team allocation announced | **14:30** | **Submission deadline** |
| 10:30 | Partner workshops | 15:00–17:00 | Team pitches to partners |
| 11:30 | Hacking starts | 17:00 | Doors open, Basel Finals |
| 12:15 | Lunch | 17:30 | Finals: top 8 teams pitch |
| 18:15 | Dinner | 18:00 | Apéro |
| | | 18:45 | ICT Scouts results |
| | | 19:00–19:30 | Awards ceremony |
| | | 19:30–21:00 | Networking |

The deadline is **14:30**, not 14:00 as the synthesis assumed. Keep feature freeze at Sat 12:00. That leaves 2.5 h for the video (max 2 min), the deck (max 10 slides, PDF), the report (max 6 pages, PDF) and a clean-clone run test.

## 2. Jury criteria (CSS slide 17): 0–5 points each, 30 max

| Criterion | What earns the 5 for us |
|---|---|
| **Meaningful use of AI** | Apertus does the real work (dialect understanding → intent + slots, grounded explanation). Code does the arithmetic. Show *why* each step needs AI or must not use it. |
| **Technical depth** | Two-stage ASR (Swiss German fine-tune + language ID), number normalizer, policy router, `kvg_calc`, claim/number check, an eval scoreboard on 10 official + own clips. |
| **Value, cost, scalability** | Cost per call (GPU-seconds on Apertus 8B/70B), latency, how it plugs into myCSS without new backend coupling (section 4), less load on the 0844 hotline as a downstream effect only. |
| **Sovereign deployability** | Everything open weights and self-hostable. Runs on Phönix/CSCS, and an air-gapped 8B toggle. `LLM_NAME/LLM_BASE_URL/LLM_API_KEY` env vars as the template asks. Licence table. |
| **Feasibility** | Integration that fits *their* stack (Ionic, Angular, Java, Airlock, arc42), not a separate app. A working widget inside a myCSS-shaped host page. |
| **Pitch and presentation** | The Lea story, a live call, one visible repair moment ("3,5 Franken?"), the Q10 data shield, an honest limitations slide. |

The kickoff also says the live demo is **5–6 voice calls**, so robustness and latency on live speech weigh on several criteria at once.

## 3. CSS tech stack (CSS slide 16, "Tech-Stack Cheat Sheet")

- **myCSS app**: the official app, downloadable on your smartphone.
- **Login**: IAM **Airlock** (reverse proxy / WAF / IAM) and **Kobil** (mobile identity and app security).
- **Mobile apps**: **hybrid apps built with Ionic** for iOS and Android.
- **Architecture docs**: CSS follows **arc42**. Public example: <https://www.dokchess.de/en/>.
- **Web frontend**: an **Angular single-page application hosted on Azure**.
- **Web app backend**: **Java**.
- **ML and data pipelines**: **Python**.
- **Optional frameworks**: BMAD method (<https://docs.bmad-method.org/>), AI Hero skills (<https://www.aihero.dev/skills>), and "CSS Web Proxy – Mitteilung" (a link on the slide whose target we don't know; ask at the CSS table).

### What the public myCSS login screen shows (screenshot)
- CSS logo, "Welcome back", a (?) help icon top right.
- A card **"We're here for you"** with two rows:
  - **Customer Service Centre** (Mon–Fri, 8am to 6pm), 0844 277 277.
  - **24/7 medical advice**, +41 58 277 77 77.
- Look: light grey background, white rounded card, navy text, CSS teal/blue logo, iOS-style list rows with chevrons.

## 4. How to make our prototype "work with myCSS" without access to it

We have no access to the myCSS code, APIs, Airlock or Kobil, and the brief says that is fine: *"Teams without access to the myCSS interfaces can design the integration on paper, e.g. as an interface description / mockup."* So the aim is not to clone their app. It's to **prove our widget would drop into their real stack with almost no work on their side**, and to show it inside a credible host.

### Recommendation: a portable widget + a thin myCSS-shaped host + a clear API contract

**1. Build the voicebot UI as one Web Component: `<css-voicebot>`.**
- It's a framework-free custom element (plain TS, or Lit). Angular supports custom elements natively (`CUSTOM_ELEMENTS_SCHEMA`), and Ionic apps are Angular/web in a WebView, so the *same file* works in the Angular web portal and in the Ionic app.
- It's configured only by attributes, e.g. `<css-voicebot api-base="https://…" lang="de-CH" handover-phone="0844 277 277">`, and it emits DOM events (`handover`, `session-end`) that the host app can act on.
- That's our strongest feasibility argument: "one `<script>` tag and one element; no change to your backend login."

**2. Put the entry point on the screen we already know: the "We're here for you" card, before login.**
- Add a third row, **"Fragen zu Franchise & Selbstbehalt? Sprechen Sie mit uns"** (or similar), that opens the widget as a bottom sheet (Ionic `ion-modal` style).
- **Before login is a feature, not a shortcut.** The bot is not allowed to handle personal data anyway (Q10), so it needs no identity. That means no Airlock/Kobil integration and no access to customer data, and it can't leak what it never gets. Lea can use it at 9 pm without logging in.
- The handover card reuses the two contacts already on that screen (Customer Service Centre, and 24/7 medical advice for anything medical). The bot points to existing CSS channels instead of inventing new ones.
- Later step, post-login (design only): the same widget in the logged-in app, still *without* passing identity. Airlock only forwards an opaque session ID for rate limiting. Draw it in the arc42 context view.

**3. The host: a myCSS-*shaped* demo page, not a pixel clone.**
- Rebuild only that one login/support screen with **Ionic core from a CDN** (`@ionic/core`, no build step). The same component library as their real app gives native iOS/Android styling for free and makes the demo look like it belongs there.
- Match the layout and colours (grey background, white card, navy text, teal accent) so the jury sees the context instantly. **Do not commit the CSS logo or trademarks into our public Apache-licensed repo.** Use a text label like "myCSS (Demo-Mockup, nicht offiziell)". Ask the CSS mentors whether the real logo may appear in the *demo video/slides*; if yes, add it only there.
- Add a toggle **"Standalone / Im myCSS-Kontext"** so the same widget is shown both full-screen and embedded.

**4. A small, documented API between the widget and our Python backend (OpenAPI 3).**
- `POST /v1/sessions` returns `{session_id}` (no user data).
- `POST /v1/sessions/{id}/turns` takes audio (webm/opus or wav) or text, and returns `{transcript, language, readback?, state: answer|explain_calc|clarify|factors|handover, answer_text, spoken_text?, sources[], calc?}`.
- `GET /v1/sessions/{id}/turns/{n}/audio` returns TTS audio (optional).
- With this spec, CSS's **Java** team can generate a client or a BFF proxy (`openapi-generator`) in minutes. Ship the `openapi.yaml` in the repo and show it in the report. A Spring Boot proxy is *not* needed for the demo; name it as the production path.

**5. Write the report in arc42 sections**, mirroring dokchess: 1 Goals and quality goals, 3 Context & scope (diagram: myCSS app/web → Airlock → voicebot API → Apertus on Phönix/CSCS), 5 Building blocks, 6 Runtime (one call: audio → ASR → read → router → calc → answer → check), 7 Deployment (on-prem / air-gapped / Swiss cloud), 9 Decisions (ADRs: no LLM arithmetic, pre-login, Web Component), 10 Quality scenarios, 11 Risks. The jury will recognise the format.

### How to actually test it (UI and integration), all without CSS access

| Test | How | Proves |
|---|---|---|
| **Automated end-to-end with real dialect audio** | Playwright + Chromium with `--use-fake-device-for-media-stream --use-file-for-fake-audio-capture=clip.wav`: each of the 10 official clips (and our variants) is "spoken" into the microphone of the real widget in the host page. Assert the visible state (clarify / handover / numbers 370 / 630 shown, sources present). | The full UI path works on all test cases, repeatably. This is the eval scoreboard and the UI test in one. |
| **Embedding test** | Load the same `<css-voicebot>` in three hosts: the plain page, the Ionic myCSS-shaped page, and a minimal Angular app (`ng new`, CUSTOM_ELEMENTS_SCHEMA). | "It drops into Angular and Ionic", the feasibility claim, actually shown. |
| **Real phone test** | Serve over HTTPS (mic access needs HTTPS) via the CSCS/Phönix host or a temporary tunnel, then open it on an iPhone (Safari) and an Android phone (Chrome). Optional: wrap the host page in Capacitor to test the mic inside a WKWebView, which is what the Ionic app uses. | The mic works on mobile, latency is acceptable, layout works at phone width. |
| **Live-call rehearsal** | 5–6 people from other teams/mentors speak unscripted questions in their own dialect into the phone. Log transcript, state and latency. | Matches the "5–6 voice calls" format before the jury does it. |
| **Data-shield test** | Speak/type an AHV number, an insured-person number, or "ich lese Ihnen die Rechnung vor". Check that the widget redacts locally and that the network log (DevTools) shows nothing sent. | Q10 behaviour plus a privacy claim we can show, not just state. |
| **Teach-back test** | Volunteers hear the explanation, then predict a fresh bill split. | CSS's own hypothesis ("does spoken dialogue help understanding?"). |

### Update, 4 Dec 2026 (afternoon): what was built
The mockups now exist in [`src/mycss-mock/`](../../../src/mycss-mock/): the app start screen (Ionic) and the web login page (Angular), each with the third help entry and the shared `<css-voicebot>` element. Two points differ from the advice in this section, by team decision:
- **The CSS logo is in the repository**, so the mockups match the real screens. It is marked as a CSS trademark outside the Apache licence in [`NOTICE.md`](../../../src/mycss-mock/NOTICE.md), the login page and the app start screen carry a visible "Design mockup · not a CSS service" badge (the full-screen voice agent does not, its legal and cookie panels are marked as sample text), every page is `noindex`, and the login fields are drawn shapes that cannot take input. **Still to do: get the CSS mentors' OK**, or swap the logo for a text label.
- **The web login layout was rebuilt** (one screen only, nothing behind it).

The measured design values are in [`css-brand-style-guide.md`](css-brand-style-guide.md).

### What not to do
- Don't rebuild the whole myCSS app, its login, or anything behind Airlock/Kobil. It costs hours, adds no points, and looks like impersonation in a public repo.
- Don't fake an integration with customer data ("your remaining franchise is…"): it contradicts the challenge rules and the Q10 behaviour.
- Don't make the widget depend on Angular; a plain Web Component is what makes it portable.

## 5. Open questions for the CSS mentors
1. May we show the real CSS logo / myCSS look in the demo video and slides (not in the repo)?
2. Where would CSS put a voicebot: before login (support card), after login, or both?
3. What is the "CSS Web Proxy – Mitteilung" link on the cheat-sheet slide?
4. Do the 5–6 live voice calls use our phone/laptop mic, or their own recordings?
5. (From the synthesis) Where are the promised public CSS/BAG source excerpts?

## 6. Note on the pitch video
Notes on the ~3-minute CSS presentation are in [kickoff-notes.md](kickoff-notes.md). The longer (~20 min) video could not be transferred on 2026-12-04, so nothing from it is in this file yet.
