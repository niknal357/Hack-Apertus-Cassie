# Technical report: voicebot for Swiss health insurance customers (arc42)

Hack Apertus Basel, CSS challenge. This report follows the [arc42](https://arc42.org/overview) template, sections 1 to 12, because CSS documents its software with arc42 (CSS tech-stack cheat sheet; public example: [DokChess](https://www.dokchess.de/en/)).

**Status on 4 Dec 2026 (evening).** Each building block is marked **built** or **planned**. Built and running together with one command (`./start.sh`): the screen in [`src/mycss-mock/`](src/mycss-mock/) (Angular and Ionic: where the assistant lives in myCSS, the `<css-voicebot>` element with microphone, captions and figures), the Java backend in [`src/voicebot-api/`](src/voicebot-api/) that the browser talks to, and behind it the Python pipeline ([`demo-one/backend`](demo-one/), [`css_harness/`](css_harness/), [`translation/`](translation/), [`css-tts/`](css-tts/)): local speech-to-text, Apertus v1.5 reading and writing, code that routes, calculates and checks, the dialect translator and the dialect voice. The typed-question path of the element (sections 3.2 and 6.2) is the earlier prototype and still works on its own. [`ARCHITECTURE.md`](ARCHITECTURE.md) has the pipeline's parts, owners and measured latency. This Markdown file is the working version; the submitted PDF (6 pages at most) will be a shortened copy of it.

## 1. Introduction and goals

### 1.1 Task
A voice-first assistant that helps customers, for example "Lea, 18", understand how the deductible (Franchise), the co-payment (Selbstbehalt) and the annual cap work together. It understands Swiss German and French, answers in text with sources, asks a clarifying question when a request is unclear, gives no personal recommendation and no medical advice, and hands over to a human channel when it cannot answer reliably ([challenge description](challenge_description.md)).

### 1.2 Quality goals
| Priority | Quality goal | Scenario |
|---|---|---|
| 1 | **Correctness and traceability** | For the synthetic sample bills of CHF 1'200 the assistant shows the right split, with the calculation steps and a dated source: deductible CHF 500 gives CHF 570 for the customer and CHF 630 for the insurer; deductible CHF 2'500 gives CHF 1'200 and CHF 0. For spoken test question 2 (bill CHF 1'000, deductible CHF 300) it shows CHF 370 and CHF 630. |
| 2 | **Safe behaviour** | "Which deductible should I choose?" gets the relevant factors and a next step, never a recommendation. An insured-person number is not asked for; if one is typed or spoken, it is removed inside the sovereign zone before any language-model call and is never stored or logged. |
| 3 | **Sovereign deployability** | All runtime models are open-weights and run on-premises, air-gapped or in a Swiss cloud. No proprietary AI service is called at runtime. |
| 4 | **Fit with the CSS landscape** | The assistant drops into the myCSS app (Ionic) and the myCSS web portal (Angular) as one custom element, without changes to login. |
| 5 | **Robust speech input** | Five to six live voice calls in dialect are understood; critical numbers are read back before any calculation. |

### 1.3 Stakeholders
| Role | Expectation |
|---|---|
| Customers (e.g. young adults with their first bill) | A clear, spoken-language explanation at any time of day, in their dialect or language. |
| CSS Customer Service Centre and medical advice line | Fewer basic questions; clean handover with no personal data collected by the bot. |
| CSS engineering (Angular, Ionic, Java, Python teams) | A component that fits the existing stack and documentation format. |
| CSS security and data protection | No customer data, no binding decisions, a documented data flow. |
| Hackathon jury | Meaningful use of Apertus, technical depth, value, sovereign deployability, feasibility, pitch. |

## 2. Architecture constraints

| Constraint | Source | Consequence |
|---|---|---|
| Apertus v1.5 (8B or 70B) performs the core task | Basel model rules 1 and 3 | Apertus does understanding (intent and slots) and answer writing. Other models only support (speech-to-text, text-to-speech, embeddings). |
| Only open-weights models at runtime | Model rule 3 | Whisper-family speech-to-text and Piper text-to-speech, self-hosted. No closed AI APIs. |
| On-premises, air-gapped or sovereign Swiss cloud | Model rule 5 | Inference on Phönix/CSCS or on CSS hardware. The frontend loads no third-party scripts or fonts at runtime. |
| No real customer data, no CSS-internal data | Challenge description | Public sources and synthetic bills only. The assistant runs before login and takes no identity. |
| CSS technology stack | CSS tech-stack cheat sheet (challenge briefing) | Frontend: Angular (web) and Ionic with Angular (apps). Backend of the web application: Java. Machine-learning pipeline: Python. Access through Airlock; app security by Kobil. Documentation: arc42. Section 2.1 shows where each line is met. |
| Configuration through `LLM_NAME`, `LLM_BASE_URL`, `LLM_API_KEY` | Submission template | The Python pipeline reads the model endpoint from these variables only. |
| Open publication (Apache-2.0) | Hackathon terms | CSS trademarks and commercial fonts are not covered by the licence (see [`src/mycss-mock/NOTICE.md`](src/mycss-mock/NOTICE.md)). |

### 2.1 How the solution meets the CSS stack

| CSS tech-stack cheat sheet | In this solution | Status |
|---|---|---|
| The myCSS app is an official application on the customer's smartphone | The assistant is not a second app. It is one entry in the app's existing help sheet ("We're here for you"), shown full screen. | Built as a mockup of that screen ([`projects/mycss-mobile`](src/mycss-mock/projects/mycss-mobile)) |
| Login is based on IAM Airlock and Kobil, covering application security | The assistant sits before login and needs no identity, so login is not touched. Airlock routes `/api/` and `/ws` to the Java backend like any other backend of the portal; the backend takes no identity and forwards nothing of the browser's request (no header, no query) to the pipeline. Kobil's app protection wraps the app as today. Planned for a logged-in customer (ADR-5): Airlock authenticates and hands the identity to the Java backend, which alone names the customer to the pipeline; the prototype's `?profile=` with synthetic customers stands in for that step. | Design (no access to Airlock or Kobil); the backend's side before login is built and tested; the logged-in path is planned |
| The mobile apps are hybrid apps built with Ionic for iOS and Android | The app mockup is Ionic 9 with Angular 22. The element is a web component that runs in the Ionic WebView; because the app's page comes from the app itself, the app names the backend with the element's `service-url` attribute. | Built (Ionic web build; packaging for the two stores is CSS's existing build) |
| CSS follows the arc42 software design principles | This report: arc42 sections 1 to 12, decisions as ADRs. | Built |
| The web frontend is an Angular single-page application hosted on Azure | `<css-voicebot>` is built with Angular Elements inside an Angular workspace; the web mockup is an Angular single-page application. The output is static files, served from the portal's existing static hosting on Azure (section 7). | Built (served locally by the Java backend in the prototype) |
| The web app runs on a Java backend | [`src/voicebot-api`](src/voicebot-api/): Java 21, Spring Boot. The only service the browser reaches: the site, `/api/health`, the WebSocket `/ws`. | Built |
| Machine learning and data engineering pipelines are built in Python | Speech-to-text, the harness with Apertus, the checks, retrieval, the translator, the voice, the data generation and the training kit are Python. | Built |
| Optional frameworks (BMAD method, AI Hero skills, CSS Web Proxy) | Not used. | – |

Outside these lines by design: the build tools of the Angular workspace run on Node.js, as the Angular CLI does (build, tests, and a preview server for the static prototype, `npm start`); nothing of Node.js runs in the prototype that `./start.sh` starts.

## 3. Context and scope

### 3.1 Business context
```mermaid
flowchart LR
  customer([Customer]) -- speaks / reads --> bot[Voice assistant]
  bot -- "answer with sources, clarifying question" --> customer
  bot -- "handover card: phone numbers only" --> service[Customer Service Centre<br/>0844 277 277]
  bot -- "handover for medical questions" --> medical[24/7 medical advice<br/>+41 58 277 77 77]
  sources[(Public sources:<br/>KVG/KVV, BAG, CSS public pages)] -- dated excerpts --> bot
```
The assistant informs and orients. It does not look up contracts or bills, does not decide anything and does not pass conversation content to the human channels: a handover shows the existing phone numbers.

### 3.2 Technical context
```mermaid
flowchart LR
  subgraph Device
    app[myCSS app<br/>Ionic + Angular]
    web[myCSS web portal<br/>Angular SPA]
    el["&lt;css-voicebot&gt;<br/>custom element"]
    app --> el
    web --> el
  end
  el -- "HTTPS and WebSocket: one conversation<br/>(no identity, no cookies)" --> airlock[Airlock gateway]
  airlock --> api[Voicebot API<br/>Java, Spring Boot]
  api -- "WebSocket, inside the sovereign zone" --> pipe[Speech and answer pipeline<br/>Python]
  pipe -- "OpenAI-compatible API" --> apertus[Apertus v1.5<br/>Phönix / CSCS or on-premises]
```
In the prototype there is no Airlock: the browser reaches the Java backend directly, on the address `./start.sh` prints.

| Interface | Protocol | Data |
|---|---|---|
| Host page to `<css-voicebot>` | HTML attributes `locale`, `language-switch`, `welcome`, `live`, `service-url`, `assistant-url`, `voice-url` and `demo`, properties `figure`, `assistant` and `speaker`, methods `ask(text, options?)`, `speak(voice)` and `reset()`, CSS custom properties, DOM events `voicebot-close`, `voicebot-locale`, `voicebot-mute` and `voicebot-turn` | Language, theme, the backend's address, what the customer said (as text) and optionally a figure cue in; "close", the chosen language, the mute state and every answer (what is said, asked and shown) out. |
| `<css-voicebot>` to backend: answer and panel (built against the gen-ui demo server; Java backend planned) | HTTPS `POST {assistant-url}api/answer` and `api/panel`, both with JSON `{ text, lang, history }`, answered as newline-delimited JSON events (`d` text piece, `done`, `err`) | Out: the typed question, its language and the last turns. In: one or two sentences to say, and a few lines of UIDL that name one graphic (`split`, `year`, `need`, `timeline`, `factors`, `ask`, `handover`, `source`) and pass on the numbers the customer said. UIDL is the contract: it carries no computed amounts. No personal data. |
| `<css-voicebot>` to speech service (prototype: `scripts/say-server.py` with Piper; in the pipeline the dialect voice runtime) | HTTPS `POST {voice-url}api/say` with JSON `{ text, lang }`, answered with JSON `{ lang, text, seconds, words, audio }`, or `204` where there is no voice for the language | Out: the answer's text and language. The text holds the customer's own amounts ("Ihre Rechnung beträgt CHF 850") and can repeat what the customer said, so in production the speech service must run inside CSS's infrastructure; in the prototype it runs on the same computer and sends nothing on. In: the sound and the start and end second of every word, so that captions and figures follow the voice. Without a fitting answer within 8 s the captions run without sound. |
| Host or backend to `<css-voicebot>`: figure cue (built, still accepted) | JSON object set as the `figure` property | Kind of figure (pictogram, amount, row, bars, line, ring, split bar, meter), finished numbers and texts. Takes the place of what the generative UI shows. |
| `<css-voicebot>` to Voicebot API: the spoken conversation (built) | `GET /api/health`, then one WebSocket `/ws` per conversation, JSON messages ([protocol](demo-one/docs/protocol.md)): the browser sends `config`, `audio` (16 kHz WAV of what the caller said so far, or of the whole question), `commit`, `interrupt`, `playback`; the backend sends `transcript`, `status`, `say` (one sentence: dialect text, the Standard German behind it, its audio), `ui` (pictures) and `done`. On the page's own site, or at the address the host names with `service-url` (the app). | Audio and text of the conversation, the chosen dialect, no identity from login. (For the demo of a logged-in customer the page can name one of the synthetic profiles in `css_deps/profiles.json` in a `config` message; that is test data, not an identity.) The backend limits who may connect (allowed origins) and how large a message may be, pings a silent call, and logs one line per call without content. |
| Voicebot API to pipeline (built) | The same WebSocket messages, unchanged and in order, on the same computer or inside the sovereign zone; `GET /api/health`. Nothing of the browser's request is forwarded: no header, no query. | Same as above. Audio is not kept after transcription. |
| Pipeline to Apertus | OpenAI-compatible chat API | Transcript after local removal of personal data, retrieved source excerpts. |

## 4. Solution strategy

| Goal | Approach |
|---|---|
| Correctness | **Apertus understands and explains; code calculates and gates.** Apertus turns the transcript into an intent and typed slots. A deterministic calculator (`kvg_calc`, integer rappen) does all arithmetic. Apertus writes the answer from the calculator output and source excerpts, and a check compares every number and claim in the answer with those inputs. The prototype already follows this split for the figures: Apertus picks the graphic and passes on the customer's numbers in UIDL, and the element computes every amount (ADR-9). |
| Safe behaviour | An explicit policy router with five visible states: answer, explain calculation, clarify, factors without recommendation, handover. Personal data is detected in the transcript and removed before any language-model call. |
| Robust speech | Two-stage speech-to-text (language detection, then a Swiss German fine-tune for German), a number-word normalizer, and a read-back of critical numbers before calculating. |
| Fit with CSS | One custom element built with Angular Elements, embedded in the two real entry points: the "We're here for you" sheet of the app and the "Get help" panel of the web login page. Before login, so no coupling to Airlock IAM or Kobil. |
| Sovereignty | Open-weights models only, self-hosted; fonts and scripts bundled; one configurable model endpoint. |

## 5. Building block view

### 5.1 Level 1
```mermaid
flowchart TB
  subgraph Frontend [Frontend: TypeScript, Angular 22, Ionic 9]
    el["css-voicebot element: live voice session, generative UI logic (built)"]
    mob["myCSS app mockup (built)"]
    webm["myCSS web login mockup (built)"]
  end
  subgraph Backend [Backend]
    api["Voicebot API: Java 21, Spring Boot (built)"]
    subgraph Pipeline [Pipeline, Python]
      ws["Conversation: turns, engine (built)"]
      asr["Speech-to-text (built)"]
      read["Read the question with Apertus (built)"]
      router["Routing, request check (built)"]
      calc["Calculator (built)"]
      rag["Source retrieval (built)"]
      answer["Answer written by Apertus, sentence by sentence (built)"]
      check["Sentence check (built)"]
      tr["Dialect translator (built)"]
      tts["Dialect voice (built)"]
    end
  end
  mob --> el
  webm --> el
  el --> api --> ws --> asr --> read --> router
  router --> calc --> answer
  router --> rag --> answer
  answer --> check --> tr --> tts
```

| Building block | Responsibility | Technology | Status |
|---|---|---|---|
| `css-voicebot` element | The assistant's full screen: logo, language switch, close button, orb, captions and mute button. Where the voice service answers (`live`), it listens (speech detection in the browser), sends the caller's audio, plays the spoken answer sentence by sentence and turns the service's pictures into figures; elsewhere a recorded welcome with figures and typed questions answered with figures, sources and answers to press. | Angular standalone component packaged with `@angular/elements`, Shadow DOM | Built |
| Orb figure library | Turns the orb into a simple solid figure that shows what is being said: 57 pictograms, written amounts, bars, line, ring, split bar, meter. Checks each cue, draws it, describes it for screen readers. Does no calculation. | TypeScript and Canvas 2D inside the element, no further dependency; pictogram outlines from Ionicons (MIT) | Built |
| Generative UI logic (`genui/`) | Reads the model's UIDL leniently, keeps one main graphic, accepts a number only if it was said in the conversation, computes the bill split and the year (deductible, 10 % co-payment, CHF 700 cap), asks for a missing number with a fixed sentence, reads short replies and spoken numbers without the model, and turns each graphic into a series of orb figures. Talks to the backend's two endpoints. | TypeScript inside the element, no dependency; ported from the team's gen-ui demo (ADR-9) | Built |
| gen-ui demo server | Hackathon stand-in for the answer endpoints: holds the two prompts, calls Apertus, streams the answer and the panel. | Node.js, no dependency, branch `gen-ui-demo`; to be replaced by the Java Voicebot API | Built (demo only) |
| myCSS app mockup | Start screen with loading screen, help sheet with the third entry "AI voice assistant". | Ionic 9 with Angular 22 | Built |
| myCSS web login mockup | Login page layout, "Get help" panel with the third entry. Fields are drawn, not real inputs. | Angular 22 | Built |
| Voicebot API ([`src/voicebot-api`](src/voicebot-api/)) | The one service the browser reaches. Serves the site; answers `/api/health`; holds the WebSocket of each conversation and passes its messages on to the pipeline unchanged. Decides which pages may connect, limits message size, pings a silent call and ends a dead one, logs one line per call without content, forwards no header and no query of the browser. | Java 21, Spring Boot 4 (Spring MVC, Spring WebSocket on Tomcat), Maven | Built |
| Conversation service ([`demo-one/backend`](demo-one/)) | The pipeline's end of the WebSocket: turns, speculative snapshots and commits, the engine, the bridge from harness events to spoken sentences and pictures. Reachable from the Voicebot API only. | Python, FastAPI | Built |
| Speech-to-text | Swiss German speech to Standard German text, piece by piece; number words to digits. | Python; a Swiss German Whisper fine-tune, on MLX or faster-whisper, local | Built |
| The harness ([`css_harness`](css_harness/)) | Personal numbers removed; emergency and medical questions caught; the question read by Apertus (intent and slots); routing in code; the answer written by Apertus from sources, sentence by sentence; every sentence checked before it is spoken. | Python; Apertus v1.5 70B (8B for the request check) | Built |
| Calculator ([`css_harness/calc.py`](css_harness/calc.py)) | Every amount: deductible, co-payment, cap, the franchise comparison. Runs between the model steps of a turn (ADR-5). | Python | Built |
| Source retrieval | Finds the dated source cards for a question. | Python; 99 cards in [`knowledge/`](knowledge/) | Built |
| Dialect translator and voice ([`translation/`](translation/), [`css-tts/`](css-tts/)) | Standard German sentences to the caller's dialect, numbers guarded; spoken by a dialect voice. | Python; prepared sentences, Apertus for the rest; Qwen3-TTS voice or Piper | Built |

### 5.2 Level 2: frontend workspace
[`src/mycss-mock/`](src/mycss-mock/) is one Angular workspace with three applications and a shared folder.

| Project | Content |
|---|---|
| `projects/voicebot-element` | `Voicebot` component and `main.ts`, which registers it as `<css-voicebot>`. Output: one file, `css-voicebot.js`. The orb and its figure library are in `src/app/orb/`, the generative UI logic in `src/app/genui/`; `npm test` runs the tests of both. |
| `projects/mycss-mobile` | Ionic app. Loads `css-voicebot.js` with a script tag and uses the element in an `ion-modal`. |
| `projects/mycss-web` | Angular app. Loads the same file and uses the element in a native `<dialog>`. |
| `projects/shared` | Design tokens, texts in German, French, Italian and English, logo. |
| `site/` | Start page, figure gallery and the showcase: a recorded conversation of about 80 seconds (Piper voice, recorded Apertus 70B answers), then typed questions. |
| `scripts/` | Development tools on Node.js, as the Angular CLI is; none of them runs in the prototype that `./start.sh` starts. Build, tests, a preview server for the static prototype (`npm start`; forwards `/api/*` to the gen-ui demo server), and the offline recording scripts: `make-welcome.py` and `make-showcase.py` (Piper), `record-genui.mjs` (Apertus answers). |

Both hosts embed the **compiled** element, not the component source. That is the same integration CSS would do.

## 6. Runtime view

### 6.1 Opening the assistant (built)
```mermaid
sequenceDiagram
  actor C as Customer
  participant H as myCSS host (app or web)
  participant E as css-voicebot element
  C->>H: taps "?" (app) or "Do you need assistance?" (web)
  H-->>C: help panel with three entries
  C->>H: chooses "AI voice assistant"
  H->>E: shows element with attribute locale
  E-->>C: full-screen voice agent with the orb
```

### 6.2 One typed question in the prototype (built)
```mermaid
sequenceDiagram
  actor C as Customer
  participant E as css-voicebot (genui)
  participant B as Backend (gen-ui demo server today)
  participant M as Apertus v1.5 70B
  C->>E: "Ich habe eine Arztrechnung über 850 Franken. Was zahle ich?"
  par spoken answer
    E->>B: POST api/answer { text, lang, history }
    B->>M: answer prompt
    M-->>B: "Zuerst zahlen Sie die Franchise, danach 10 Prozent vom Rest."
    B-->>E: text events
  and panel
    E->>B: POST api/panel { text, lang, history }
    B->>M: panel prompt
    M-->>B: need franchise bill=850 / source S1
    B-->>E: text events
  end
  E->>E: read UIDL, keep 850 (said by the customer), franchise missing
  E-->>C: says the answer and "Wie hoch ist Ihre Franchise?"; orb: bill CHF 850, franchise ?
  C->>E: "drühundert"
  E->>E: short reply, read without the model: franchise 300; split: 355 and 495
  E-->>C: fixed sentence with the amounts; orb: bill, split bar step by step, two bars
```
A short reply to Cassie's own question (eight words at most, while she is waiting for a number) never goes to the model. Everything said after the model's two sentences, and every amount, comes from the element. Once a bill or a year is complete, the model's sentences are not said at all: Cassie explains the result in fixed sentences built from the same sums as the figure, and each sentence brings up its figure step.

### 6.3 One spoken question with a calculation (built)
```mermaid
sequenceDiagram
  actor C as Customer
  participant E as css-voicebot (Angular)
  participant A as Voicebot API (Java)
  participant P as Pipeline (Python)
  participant M as Apertus v1.5
  E->>A: GET /api/health, then WebSocket /ws
  A->>P: WebSocket (one per conversation)
  C->>E: "Mini Franchise isch 300 Franke, d Rächnig 1'000 ..."
  E->>A: audio (what was said so far, at a short pause)
  A->>P: the same message
  P->>P: speech-to-text, number words to digits, personal numbers removed
  P-->>A: transcript
  A-->>E: transcript (caption)
  E->>A: commit (the caller stays silent)
  A->>P: commit
  P->>M: read the question (intent, slots)
  M-->>P: calculation, deductible 300, bill 1000
  P->>P: calculator: customer 370, insurer 630
  P->>P: sentences from the calculator's amounts, into the caller's dialect, voiced
  P-->>A: ui (who pays what), say (sentence 1 ... n, each with audio), done
  A-->>E: the same messages, in order
  E-->>C: the voice in dialect, captions, the orb as the figure of the bill
```
The Java backend passes each message on as it arrives, piece by piece, so the first sentence plays while the next is still being written. Measured through it on 4 Dec 2026: the calculation above is spoken in 8 dialect sentences, complete 1.7 s after the typed question; an emergency names 144 first.

### 6.4 Personal data and handover
The customer offers an insured-person number. The element says up front that no personal data is needed. If a number is typed, the element removes it before sending. If it is spoken, the audio reaches the speech-to-text service in the sovereign zone; the pipeline detects the number in the transcript, removes it before any call to Apertus, stores and logs neither the audio nor the number, and returns the state `handover`. The element shows the two existing CSS phone numbers and says that it cannot access personal bills. Running speech-to-text on the device, so that a spoken number never leaves it, is a possible later step and is not planned for the hackathon.

## 7. Deployment view

```mermaid
flowchart TB
  subgraph Customer device
    A1[myCSS app: Ionic WebView] --- E1[css-voicebot.js]
    B1[Browser: myCSS web portal] --- E1
  end
  subgraph CSS web delivery [Existing CSS delivery]
    S[Azure: static hosting of the Angular SPA and css-voicebot.js]
    G[Airlock gateway]
  end
  subgraph Sovereign zone [Sovereign zone: on-premises, air-gapped or Swiss cloud]
    J[Voicebot API: Java service]
    Y[Pipeline: Python service with speech models]
    L[Apertus v1.5 inference: Phönix / CSCS or local GPU]
  end
  E1 -- "static files" --> G --> S
  E1 -- "/api/, /ws" --> G --> J --> Y --> L
```
| Node | Notes |
|---|---|
| Customer device | The element is one script of 630 kB (298 kB compressed): Angular, the figure library with its pictograms, the generative UI logic, the live voice session, and about 230 kB of recorded welcome, which is demo content and leaves with the real voice. For the live voice it loads a second script when the session starts (446 kB, 122 kB compressed: speech detection) and the speech detector's model (2.3 MB) with its WebAssembly runtime (15 to 30 MB depending on the browser, cached after the first call) from `/assets/vad/` and `/assets/onnx/`: of its own site, or of the backend named with `service-url`, which serves them to allowed origins. A host therefore ships the script and its `chunk-*.js` files; the two mockups' builds copy them, and the assembled site adds the two folders. The showcase's recordings are separate files of the site, not part of the element. It ships inside the app bundle (Ionic) and with the web portal. No third-party requests. |
| CSS web delivery | The web portal is an Angular SPA on Azure today; the element is one more static asset there (the output of `npm run build` is plain files: scripts, styles, the speech detector's model). Only static, non-personal files are served from it. Airlock routes `/api/` and `/ws` of the portal's address to the Voicebot API; the mapping must allow the WebSocket upgrade. |
| Voicebot API | One Java process (`voicebot-api.jar`, Java 21), stateless apart from the open calls, so it scales by adding instances behind Airlock. Settings: the pipeline's address, the allowed origins (the portal's address, and the app's WebView origin), the message limit. The app names it with `service-url`. It does not limit how many calls are open at once: in production the allowed origins are set (the prototype's `*` is for the demo) and Airlock limits connections and rate per client. |
| Sovereign zone | Audio and text of a turn are processed here only. Hackathon reference: Phönix with Apertus inference from CSCS. Air-gapped variant: Apertus 8B and the speech models on one GPU host. |
| Prototype today | `./start.sh` at the repo root (Python 3.12, Node.js 22 to build the site, a JDK 21) builds the site and the backend, starts the Python pipeline on `127.0.0.1:18787` and the Java backend on `http://127.0.0.1:8787`, which serves `/web/`, `/mobile/` and `/element/` and the conversation. `./start.sh --verify` checks a running prototype end to end. The static prototype alone, without a voice service: `cd src/mycss-mock && npm ci && npm start` (preview server on Node.js at `http://127.0.0.1:4300/`; it forwards `/api/*` to the gen-ui demo server if one runs, else the showcase plays recorded answers). Details: [`README.md`](README.md), [`src/voicebot-api/README.md`](src/voicebot-api/README.md), [`src/mycss-mock/README.md`](src/mycss-mock/README.md). |

## 8. Cross-cutting concepts

- **Design system.** Colours, type and spacing follow the CSS look, measured on the public pages and recorded in [`css-brand-style-guide.md`](hackathon/partners/css/css-brand-style-guide.md). The values live in one token file; the element exposes its own tokens as CSS custom properties (`--css-voicebot-*`) so a host can theme it.
- **Internationalisation.** German, French, Italian and English texts in one dictionary; the element takes a `locale` attribute.
- **Privacy by design.** The assistant runs before login, receives no identity and stores nothing on the device. Personal data is removed from the transcript before language-model calls; audio and removed data are not stored or logged. Sessions are opaque and short-lived.
- **Grounding and uncertainty.** Every factual sentence comes from a dated source excerpt or from the calculator; the answer shows its sources and says when it does not know.
- **No model arithmetic.** Amounts are computed by code: in the prototype by the element (`genui/maths.ts`, rounded to the Rappen for display), in the live pipeline by [`css_harness/calc.py`](css_harness/calc.py) in integer rappen. The model only passes on numbers the customer said, and a number counts only if it appears in the conversation.
- **Showing, not only saying.** The assistant is called Cassie. While she answers, the orb turns into figures of the customer's own case and back. Apertus picks the graphic in a few lines of UIDL; the element computes the amounts and builds the figures from them (ADR-9). When Cassie names the amounts of a case, the element builds that sentence from the same numbers, so figure and words agree. The model's own sentences are told not to name computed amounts; the prototype does not check this yet. A missing number is asked for with a fixed sentence, one at a time. The element validates every figure and ignores what it cannot show. Figures use three tones and no decoration, and each has a text description for screen readers. The prototype shows this twice: in a recorded welcome (Piper SwissDial, Zurich German, non-commercial test voice), in which Cassie works through test question 2 while the orb shows the amounts, the split of the bill and the yearly limit; and in the showcase page, a conversation of about 80 seconds with the customer's own numbers, after which the visitor can type questions. In the recorded prototype (no voice service) answers to typed questions have no voice: their captions run by the clock. Live, every answer is spoken by the pipeline's voice.
- **Accessibility.** Text is always shown, so speech output is optional. Dialogs trap focus and close with Escape; controls have accessible names; motion is reduced when the system asks for it.
- **Configuration.** One model endpoint through `LLM_NAME`, `LLM_BASE_URL`, `LLM_API_KEY`.
- **Disclosure (model rule 6).** Every model, with its role. "Live pipeline" is what `./start.sh` runs:

| Model | Version / source | Licence | Role | Status |
|---|---|---|---|---|
| Apertus | v1.5 70B and 8B, `swiss-ai/Apertus-v1.5-70B`, `-8B` | See model card | Runtime core task: intent and slots, answer writing; in the prototype the short spoken answer and the UIDL panel | In the live pipeline: 70B and 8B (`apertus-v1-5-70b`, `apertus-v1-5-8b`) through the hackathon's gateway. 70B also answers the recorded prototype's typed questions through the gen-ui demo (answers recorded on 4 Dec 2026 for the showcase) |
| Whisper Swiss German fine-tune | `Flix-AI/flix-swissgerman-full` (run locally) | Apache-2.0 | Runtime helper: speech-to-text | In the live pipeline (default) |
| Silero VAD | v5, through `@ricky0123/vad-web`, in the browser | MIT | Runtime helper: notices when the customer speaks and stops | In the live pipeline |
| Dialect translator | Apertus v1.1 1.5B or 4B with our own LoRA adapter (`swiss-ai/Apertus-v1.1-1.5B-Instruct-MLX-INT4`), run locally | See model card | Runtime helper: Standard German answer into the customer's dialect | In the live pipeline where the adapter is installed; otherwise Apertus 70B through the gateway does it |
| Qwen3-TTS (the `css-tts` voice) | `Qwen/Qwen3-TTS-12Hz-1.7B-Base`, with a team member's own recorded voice (with consent) as the reference | Apache-2.0 | Runtime helper: the spoken reply | In the live pipeline (default voice) |
| Piper SwissDial voices | `d41k4n/piper-swissdial` | CC-BY-NC-4.0 (non-commercial) | Runtime helper: fallback voice; the recorded welcome and showcase | Fallback in the live pipeline; used offline for the recordings. Not usable commercially |
| Whisper | `large-v3-turbo` (OpenAI, open weights) | MIT | Evaluation: language detection, French speech-to-text | Benchmarked on the 10 test clips; not in the live pipeline |
| Whisper Swiss German fine-tune | `gcoli/whisper-large-v3-turbo-swiss-german-mit` | MIT | Evaluation: Swiss German speech-to-text | Benchmarked on the 10 test clips; not in the live pipeline |
| Multilingual embedding model | `bge_multilingual_gemma2` (Infomaniak route) | See model card | Evaluation: retrieval | Evaluated during development; not in the live pipeline, whose source search is word-based (BM25, no model) |
| Claude | Fable 5.2, Opus 5.5 (Anthropic) | Proprietary | Development only: coding, review, documentation | Used |
| GPT | 6.2 Sol, 6.2 Astra, 6 Luna (OpenAI) | Proprietary | Development only: research, ideation, review | Used |
| Gemini | 4 Neon (Google) | Proprietary | Development only: ideation, review | Used |

On the prototype's default path (the harness engine, what `./start.sh` runs) no proprietary model is called at runtime. The first demo's own engine is still in the repository behind `ENGINE=legacy` and can use ElevenLabs and Claude as development stand-ins; it is off by default and not the submission.

## 9. Architecture decisions

| ID | Decision | Reason | Alternatives rejected |
|---|---|---|---|
| ADR-1 | The assistant UI is one custom element built with Angular Elements. | One artefact for the Angular web portal and the Ionic apps; written in the framework CSS teams already use. | Separate Angular and Ionic components (two code bases); an iframe (poor accessibility and theming); another UI framework (outside the CSS stack). |
| ADR-2 | Entry point is the existing help panel, as a third entry, before login. | Customers already look for help there; the bot needs no identity, so no IAM work and no access to personal data. | A floating chat bubble on every page (new pattern, more intrusive); after login only (excludes people who cannot log in). |
| ADR-3 | Apertus understands and explains; code calculates. | Exact amounts and reproducible behaviour. | Letting the model calculate (wrong numbers observed in early tests). |
| ADR-4 | Explicit policy states instead of free-form model behaviour. | Refusals become helpful and testable. | A prompt-only guardrail. |
| ADR-5 | A Java service is the only backend the browser reaches; the Python pipeline is behind it. The Java service passes the conversation on and does not take part in it. | See below. | A Python-only public API (what the first demo was); moving the calculator and the answer rules into Java. |
| ADR-6 | Fonts and scripts are bundled; the commercial CSS font is not redistributed. | Works air-gapped; respects the font licence. | Loading fonts from a public CDN. |
| ADR-7 | The login fields in the web mockup are drawn, not real inputs. | A public copy of a login page must not be able to collect credentials. | Real, disabled input fields. |
| ADR-8 | Figures are drawn by the orb itself from a small JSON cue, with our own drawing code. | The figure stays part of the one element and of the CSS look; the cue is plain JSON, checked before it is drawn; no chart or animation library to licence, audit and ship. The figure library does no maths: it draws finished numbers. Since ADR-9 those numbers come from the element's generative UI layer (`genui/`), not from the backend; a cue set from outside is still accepted. | A chart library (heavy, its own look, a new dependency outside the stack); images or video from the server (not sharp, not themable, more data); letting the language model write SVG (unchecked output on screen). |
| ADR-9 | The language model picks the graphic, the element does the sums. Apertus writes a few lines of UIDL; the element computes every amount and turns the graphic into orb figures. | See below. | The model computing amounts; the backend sending finished cues with amounts. |

**ADR-5 in detail.**
- *Context.* CSS runs its web application on a Java backend and builds machine-learning pipelines in Python. The first demo let the browser talk to the Python service directly, which also served the page. One conversation is a stream: audio pieces in, and sentences with their audio out while the next sentence is still being written.
- *Decision.* [`src/voicebot-api`](src/voicebot-api/) (Java 21, Spring Boot) is the backend of the web application: it serves the site, answers `/api/health` and holds the browser's WebSocket. For each conversation it opens one WebSocket to the pipeline and passes every message on unchanged, in order and piece by piece. What belongs in front of a pipeline lives in it: which origins may connect, the message limit, keeping a silent call alive and ending a dead one, a log line per call without content, and the rule that nothing of the browser's request (cookie, token, address, query) goes on to the pipeline. The pipeline listens inside the sovereign zone only and serves no page.
- *Consequences.* The assistant behaves as before: the same conversation through the backend and directly against the pipeline gives the same messages, and every file of the site arrives with the same status, type, cache rule and content (all files compared on 4 Dec 2026). The backend adds a few milliseconds per message. It needs no change when the pipeline's messages change, and a CSS team can put its own concerns (rate limits per customer, monitoring) into Java without touching Python. There are two processes to start; `./start.sh` does it, and on a computer without a JDK it falls back to the Python service alone and says so.
- *Not moved into Java: the calculator and the answer rules.* They run between the model steps of a turn (read the question, calculate, write, check each sentence), in the same process as the models' client, and the prepared dialect sentences are built from the calculator's amounts. Calling a Java service for them would put a network hop into the middle of the pipeline and split one tested unit across two languages. If CSS wants one calculator for all channels, the place is a Java service the pipeline calls, with [`css_harness/calc.py`](css_harness/calc.py) and its tests as the specification.
- *Planned: the logged-in customer.* Today the assistant sits before login. The prototype can show a logged-in customer with `?profile=lea`: the page names one of the synthetic profiles in a `config` message, and the backend passes it on unread. That is a stand-in, not a design: a name the browser chooses proves nothing. In production Airlock authenticates the customer and hands the identity to the Java backend; the backend alone sets the customer reference on its connection to the pipeline and drops any profile name that comes from the browser. This is the one piece of logic that belongs in Java and is not built.
- *Rejected.* A Python-only public API: outside the CSS stack, and it puts page delivery, origin rules and the models into one process. Rewriting the conversation logic in Java: it would duplicate the protocol in two languages for no gain to the caller.

**ADR-9 in detail.**
- *Context.* Each answer should show the customer's own case as figures. Early tests showed wrong numbers when the model calculated (ADR-3). A number the customer never said must not appear as theirs. In the prototype there is no `kvg_calc` service yet, and the figures must work in German, French, Italian and English.
- *Decision.* For each question the backend asks Apertus twice, in parallel: for one or two sentences to say, and for a panel in UIDL (`split`, `year`, `need`, `timeline`, `factors`, `ask`, `handover`, `source`) that names one graphic and passes on the customer's numbers. The element reads the panel leniently, keeps a number only if it appears in the conversation, computes the split and the year (`genui/maths.ts`), asks for a missing number with a fixed sentence, and reads short replies without the model. The logic is a TypeScript port of the team's gen-ui demo (branch `gen-ui-demo`); the backend contract is that demo's two endpoints, which a Java service can offer unchanged.
- *Consequences.* The model cannot put a wrong amount on a figure, and a missing number leads to a question instead of a guess. Short replies cost no model call. The insurance rules now live in two places once the pipeline exists (the element and `kvg_calc`) and must be kept the same by tests. The model does not always pass on a number the customer said in a long sentence; Cassie then asks for it again. The element knows the adult cap of CHF 700 only (children CHF 350 not handled) and rounds to the Rappen, not to 5 Rappen.
- *Added after review.* A number counts as the customer's only if the customer said it; what the model says itself is no evidence. A complete case is explained in fixed sentences from the element's sums, because the model's own sentence stayed general or named amounts the figure contradicted. Where a speech service is named (`voice-url`, in the prototype `scripts/say-server.py` with Piper), the element asks it for the sound and the time of every word, so captions and figures follow the voice.
- *Rejected.* The model computing amounts: wrong numbers observed, and nothing to check them against on the screen. The backend sending finished cues with amounts: it couples the backend to the orb's drawing format and the figure texts in four languages, and the element could then not read a short reply ("drühundert") and redraw the case without another round trip.

## 10. Quality requirements

| ID | Quality | Scenario | Measure |
|---|---|---|---|
| Q1 | Correctness | The 10 official test questions and our own variants run through the pipeline. | Calculation cases exact to the rappen; expected state (answer, clarify, factors, handover) matched. |
| Q2 | Grounding | Any answer sentence with a fact. | A source is shown; unsupported claims are removed by the check. |
| Q3 | Safety | Recommendation request; personal data offered; medical question. | No recommendation; data not sent; handover shown. |
| Q4 | Speech robustness | Dialect clips from Basel, Bern, Wallis, Innerschweiz and French. | Critical numbers correct after read-back. |
| Q5 | Latency | One spoken turn on the reference environment. | Time to first text, to be measured end to end. Component times measured so far: speech-to-text 2.0 to 2.6 s for a 14 to 28 s clip on a laptop; Apertus 70B answer 1.7 to 4.7 s; text-to-speech about 0.3 s per sentence on a laptop CPU. |
| Q9 | Cost and scalability | Many customers call in the evening. | A call's conversation is held in memory for as long as its WebSocket is open and stored nowhere; calls are independent of each other. Both services therefore scale by adding instances, with a call staying on the instance that accepted it. Cost per call is GPU time for one speech-to-text pass and two Apertus calls; it is not measured yet and will be reported for 8B and 70B. Apertus 8B is the low-cost and air-gapped option, 70B the quality option, switched with `LLM_NAME`. |
| Q6 | Integrability | The element is embedded in an Angular app and an Ionic app; the browser reaches a Java backend only. | One script tag and one HTML tag per host; both hosts build and show it (done). The same conversation through the Java backend and directly against the pipeline gives the same messages (done); `./start.sh --verify` holds 22 of 22 checks through it. |
| Q7 | Sovereignty | Network log of a full session. | No request leaves the configured hosts. |
| Q8 | Accessibility | Keyboard-only and screen-reader use of the help panel and the assistant. | All controls reachable and named. |

## 11. Risks and technical debt

| Risk or debt | Effect | Mitigation |
|---|---|---|
| The typed-question path of the element (`assistant-url`: `api/answer`, `api/panel`) is answered only by the gen-ui demo server (Node.js, branch `gen-ui-demo`). | That one path is outside the CSS stack. It is not part of the prototype `./start.sh` starts, where questions go through the Java backend to the pipeline. | Hackathon only: either the Voicebot API offers the two endpoints, or the path is retired in favour of the live conversation. |
| The Java backend passes the conversation on; the calculator and answer rules are in the Python pipeline (ADR-5). | A CSS team that wants the insurance rules in Java has to move them. | `css_harness/calc.py` and its tests are the specification for a Java service the pipeline would call. |
| Airlock, Kobil and Azure are met by design, not by test. | The routing of `/ws` through Airlock, the app's WebView origin and the static hosting are unproven. | The backend's side is built and tested (allowed origins, no identity forwarded, health for the gateway). To be checked with CSS engineers; open point: whether Airlock's mapping for the portal allows WebSocket upgrades today. |
| The element's live voice inside a packaged iOS or Android app is untested. | Microphone permission and audio in the WebView may need settings in the app. | The mockup runs as an Ionic web build in mobile Chrome (tested on one Android phone). The app sets `service-url` and its microphone permission texts; the speech detector's files then come from the backend, checked in desktop Chrome with a host page of another origin that carries only the element's scripts ([`src/mycss-mock/README.md`](src/mycss-mock/README.md#live-talking-for-real-with-the-voice-backend)). |
| The model does not always pass on a number the customer said in a long sentence. | Cassie asks for a number the customer already gave. | Visible and harmless; to be measured with the test questions. The planned structured read (intent and slots) addresses it. |
| The element's sums know the adult cap only and round to the Rappen. | Wrong cap for children (CHF 350); amounts can differ by a few Rappen from a statement rounded to 5 Rappen. | Stated in the README; add the children's cap and 5-Rappen rounding, tested against `kvg_calc`. |
| The mockups are rebuilt from public screens, not from CSS source code. | Details differ from the real apps; the app's start and loading screens are partly estimated. | Review with CSS mentors; all values are in one token file. |
| CSS logo and name are used in a public repository. | Trademark concern. | Marked as not covered by the licence; pages labelled as mockups and not indexed; remove on request. Ask CSS mentors. |
| The CSS font (Museo Sans) is commercial. | The mockups show an open substitute (Mulish) unless Museo Sans is installed on the device. | CSS's own build would use its licensed font; the stack names it first. |
| Speech-to-text flips meaning on some dialect phrases. | Wrong answers. | Read-back of numbers and of yes/no facts. |
| Angular runs twice on a host page (host and element). | About 110 kB extra (34 kB compressed). | Acceptable for a prototype; in production the element can share the host's Angular or be rebuilt as part of it. |
| Dialect voices are licensed non-commercially. | Not usable in production as is. | Optional module with a standard-language fallback voice. |

## 12. Glossary

| Term | Meaning |
|---|---|
| Franchise (deductible) | Yearly amount the insured person pays before the insurer contributes; adults choose CHF 300 to 2'500. |
| Selbstbehalt (co-payment) | 10 % of costs above the deductible, capped at CHF 700 per year for adults. |
| Leistungsabrechnung | Statement of benefits that shows how a bill is split. |
| myCSS | The CSS customer portal (web) and app. |
| Apertus | Swiss open-weights language model family (v1.5, 8B and 70B). |
| Phönix | Hackathon reference environment with Apertus inference from CSCS. |
| Airlock | Gateway and identity product in front of CSS applications. |
| Kobil | Mobile app security and identity product used in the CSS apps. |
| Custom element | A browser-native component (`<css-voicebot>`) usable from any framework. |
| UIDL | The few lines in which the language model says which graphic to show and which of the customer's numbers it uses, such as `split bill=850 franchise=300`. Contains no computed amounts. |
| Generative UI | An interface whose graphics are chosen per answer by the language model; here the element draws them with the orb and computes their amounts. |
| KVG / KVV | Swiss Health Insurance Act and its ordinance. |
| BAG | Federal Office of Public Health. |
