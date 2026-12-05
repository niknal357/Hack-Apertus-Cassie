# Cassie in the CSS stack (arc42)

CSS documents its software with [arc42](https://arc42.org/); this is the architecture of the voice assistant in that order, with the weight on how it fits the CSS tech stack. The submitted report is [`technical_report.md`](../technical_report.md), in the organisers' template; what a turn does inside the pipeline is in [`docs/ARCHITECTURE.md`](ARCHITECTURE.md). Where a number or a rule is stated there, it is not repeated here.

## 1. Introduction and goals

A voice assistant that explains the deductible and the co-payment in the customer's dialect, inside the myCSS app and web portal ([report, section 1](../technical_report.md#1-summary)). Goals of this architecture, in order: the insurance facts are right and sourced (code calculates and checks, the model reads); nothing personal leaves the sovereign zone; the assistant is a part CSS can put into its existing app, portal and backend landscape without a second stack.

## 2. Architecture constraints

The CSS tech-stack cheat sheet from the challenge briefing, line by line:

| CSS tech-stack cheat sheet | In this solution | Status |
|---|---|---|
| The myCSS app is an official application on the customer's smartphone | The assistant is not a second app. It is one entry in the app's existing help sheet ("We're here for you"), shown full screen. | Built as a mockup of that screen ([`projects/mycss-mobile`](../src/mycss-mock/projects/mycss-mobile)) |
| Login is based on IAM Airlock and Kobil, covering application security | The assistant sits before login and needs no identity, so login is not touched. Airlock routes `/api/` and `/ws` to the Java backend like any other backend of the portal; the backend forwards nothing of the browser's request (no cookie, no token, no query) to the pipeline; it adds its own call id. Kobil's app protection wraps the app as today. For a logged-in customer (section 9): Airlock authenticates and sets an identity header; with `voicebot.identity-header` set, the Java backend passes that value on as the profile token on every call (empty for a caller Airlock did not name, who is then anonymous), and the pipeline ignores any profile the browser names. The prototype's `?profile=` with synthetic customers stands in for that step. | Design (no access to Airlock or Kobil); the backend's side is built and tested, including the identity hook; not tested with Airlock |
| The mobile apps are hybrid apps built with Ionic for iOS and Android | The app mockup is Ionic 9 with Angular 22. The element is a web component that runs in the Ionic WebView; because the app's page comes from the app itself, the app names the backend with the element's `service-url` attribute. | Built (Ionic web build; packaging for the two stores is CSS's existing build) |
| CSS follows the arc42 software design principles | This document: the arc42 sections, the decision as an ADR. The submitted report follows the organisers' template. | Built |
| The web frontend is an Angular single-page application hosted on Azure | `<css-voicebot>` is built with Angular Elements inside an Angular workspace; the web mockup is an Angular single-page application. The output is static files, served from the portal's existing static hosting on Azure (section 7 below). | Built (served locally by the Java backend in the prototype) |
| The web app runs on a Java backend | [`src/voicebot-api`](../src/voicebot-api/): Java 21, Spring Boot. The only service the browser reaches: the site, `/api/health`, the WebSocket `/ws`. | Built |
| Machine learning and data engineering pipelines are built in Python | Speech-to-text, the harness with Apertus, the checks, retrieval, the translator, the voice, the data generation and the training kit are Python. | Built |
| Optional frameworks (BMAD method, AI Hero skills, CSS Web Proxy) | Not used. | – |

Outside these lines by design: the build tools of the Angular workspace run on Node.js, as the Angular CLI does (build, tests, and a preview server for the static prototype, `npm start`); nothing of Node.js runs in the prototype that `./start.sh` starts.

The optional frameworks on the cheat sheet (BMAD, AI Hero skills) are not used. The hackathon's own rules (Apertus at the core, open weights at runtime, target architecture) are answered in the [report, sections 2 and 3](../technical_report.md#2-architecture).

## 3. Context and scope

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
| Host page to `<css-voicebot>` | HTML attributes (`locale`, `live`, `service-url`, ...), DOM events; see [`src/mycss-mock/README.md`](../src/mycss-mock/README.md) | Language, theme, the backend's address |
| `<css-voicebot>` to the Java backend | `GET /api/health`; WebSocket `/ws` with the messages of [`src/demo-one/docs/protocol.md`](../src/demo-one/docs/protocol.md) | Audio and text of the conversation, the chosen dialect, no identity from login |
| Java backend to the Python pipeline | The same WebSocket messages, one connection per conversation, on the same computer or inside the sovereign zone; `GET /api/health`, `/api/ready` | The same; nothing of the browser's request (no cookie, token or query). Two headers set by the backend on the connection: `X-Voicebot-Call-Id` (always) and `X-Voicebot-Profile-Token` (on every call when a gateway identity header is configured: its value, empty for an anonymous caller) |
| Pipeline to Apertus | OpenAI-compatible chat API | See [report, target architecture](../technical_report.md#target-architecture-mandatory) |

## 4. Solution strategy

- One web component, `<css-voicebot>`, built with Angular Elements, for both the Ionic app and the Angular portal: one screen to maintain, embedded in the two existing help entry points.
- A Java service is the only backend a browser reaches; the machine-learning pipeline is Python behind it (section 9).
- The model reads and writes, code decides: routing, every amount and every check of a sentence are code ([`docs/ARCHITECTURE.md`](ARCHITECTURE.md)).
- Before login: no identity is needed for the questions in scope, so login (Airlock, Kobil) is not touched.

## 5. Building block view

| Block | Stack | Responsibility | Code |
|---|---|---|---|
| `<css-voicebot>` and the two mockups | Angular 22, Ionic 9 | The screen: orb, captions, cost figures; the microphone and speech detection | [`src/mycss-mock/`](../src/mycss-mock/) |
| Voicebot API | Java 21, Spring Boot 4 | The site, `/api/health`, `/api/live`, `/api/ready`, the WebSocket; who may connect, message limit, limits on open calls (in total and per client), the call id and the identity hook, keeping a call alive, one log line per call without content | [`src/voicebot-api/`](../src/voicebot-api/README.md) |
| Pipeline | Python 3.12, FastAPI | Speech-to-text, the harness with Apertus, calculator, checks, retrieval, translator, voice | [`src/demo-one/backend/`](../src/demo-one/README.md), [`src/css_harness/`](../src/css_harness/), [`src/translation/`](../src/translation/), [`src/css-tts/`](../src/css-tts/) |

## 6. Runtime view

One spoken question with a calculation:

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
  A-->>E: transcript (not shown: captions are Cassie's words only)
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
| Voicebot API | One Java process (`voicebot-api.jar`, Java 21), stateless apart from the open calls, so it scales by adding instances behind Airlock. Settings: the pipeline's address, the allowed origins (the portal's address, and the app's WebView origin), the message limit, `max-calls` and `max-calls-per-client` (open calls; a call above them is closed as busy before it reaches the pipeline), `max-messages-per-minute`, `identity-header`, and `production=true`, which refuses to start with the prototype's `*` origins. The app names it with `service-url`. `/api/live` is the liveness probe, `/api/ready` asks the pipeline whether speech-to-text, the harness, the gateway and the voice are ready. |
| Sovereign zone | Audio and text of a turn are processed here only. Hackathon reference: Phönix with Apertus inference from CSCS. Air-gapped variant: Apertus 8B and the speech models on one GPU host. |
| Prototype today | `./start.sh` at the repo root (Python 3.12, Node.js 22 to build the site, a JDK 21) builds the site and the backend, starts the Python pipeline on `127.0.0.1:18787` and the Java backend on `http://127.0.0.1:8787`, which serves `/web/`, `/mobile/` and `/element/` and the conversation. `./start.sh --verify` checks a running prototype end to end. The static prototype alone, without a voice service: `cd src/mycss-mock && npm ci && npm start` (preview server on Node.js at `http://127.0.0.1:4300/`; it forwards `/api/*` to the gen-ui demo server if one runs, else the showcase plays recorded answers). Details: [`README.md`](../README.md), [`src/voicebot-api/README.md`](../src/voicebot-api/README.md), [`src/mycss-mock/README.md`](../src/mycss-mock/README.md). |

## 8. Cross-cutting concepts

- **Identity.** The Java backend reads no message and forwards nothing of the browser's request. Of what a gateway in front adds, only the configured identity header goes on, as the profile token. Once that header is configured, every call carries the token, empty when the gateway named nobody, so an anonymous caller cannot name a profile in the browser instead. With the token, or with `ALLOW_CLIENT_CONTROLS=0` in the pipeline, a profile the browser names is ignored; `ALLOW_CLIENT_CONTROLS=0` also ignores the engine and model it names.
- **Who may connect.** `voicebot.allowed-origins` decides which pages may open the WebSocket and, from another site, read the health and load the site's files. `*` in the prototype; the myCSS addresses and the app's WebView origin in production, where `voicebot.production=true` refuses `*`.
- **Logging.** The backend logs one line per call (duration, counts, who ended it), never content. The pipeline's trace holds labels, amounts and timings, not the caller's words; it is written off the request path, rotated by size, or sent to stdout for the platform's log collection (`BRIDGE_TRACE=stdout`).
- **Freshness.** Pages and scripts are sent `no-store`, other files `no-cache` with an ETag, as the Python service did.
- **Safety, uncertainty and personal data** inside a turn: [report, section 2](../technical_report.md#safety-measures-and-uncertainty-handling).

## 9. Architecture decisions

**ADR-5: a Java service is the only backend the browser reaches; the Python pipeline is behind it.**

- *Context.* CSS runs its web application on a Java backend and builds machine-learning pipelines in Python. The first demo let the browser talk to the Python service directly, which also served the page. One conversation is a stream: audio pieces in, and sentences with their audio out while the next sentence is still being written.
- *Decision.* [`src/voicebot-api`](../src/voicebot-api/) (Java 21, Spring Boot) is the backend of the web application: it serves the site, answers `/api/health` and holds the browser's WebSocket. For each conversation it opens one WebSocket to the pipeline and passes every message on unchanged, in order and piece by piece. What belongs in front of a pipeline lives in it: which origins may connect, the message limit, keeping a silent call alive and ending a dead one, a log line per call without content, and the rule that nothing of the browser's request (cookie, token, address, query) goes on to the pipeline. The pipeline listens inside the sovereign zone only and serves no page.
- *Consequences.* The assistant behaves as before: the same conversation through the backend and directly against the pipeline gives the same messages, and every file of the site arrives with the same status, type, cache rule and content (all files compared on 4 Dec 2026). The backend adds a few milliseconds per message. It needs no change when the pipeline's messages change, and a CSS team can put its own concerns (rate limits per customer, monitoring) into Java without touching Python. There are two processes to start; `./start.sh` does it, and on a computer without a JDK it falls back to the Python service alone and says so.
- *Not moved into Java: the calculator and the answer rules.* They run between the model steps of a turn (read the question, calculate, write, check each sentence), in the same process as the models' client, and the prepared dialect sentences are built from the calculator's amounts. Calling a Java service for them would put a network hop into the middle of the pipeline and split one tested unit across two languages. If CSS wants one calculator for all channels, the place is a Java service the pipeline calls, with [`src/css_harness/calc.py`](../src/css_harness/calc.py) and its tests as the specification.
- *Planned: the logged-in customer.* Today the assistant sits before login. The prototype can show a logged-in customer with `?profile=lea`: the page names one of the synthetic profiles in a `config` message, and the backend passes it on unread. That is a stand-in, not a design: a name the browser chooses proves nothing. In production Airlock authenticates the customer and hands the identity to the Java backend; the backend alone sets the customer reference on its connection to the pipeline, empty for a caller who is not logged in, and so any profile name that comes from the browser is dropped. The backend's half is built (`voicebot.identity-header`); the Airlock side is not tested.
- *Rejected.* A Python-only public API: outside the CSS stack, and it puts page delivery, origin rules and the models into one process. Rewriting the conversation logic in Java: it would duplicate the protocol in two languages for no gain to the caller.

## 10. Quality requirements

What was checked for this split on 4 Dec 2026 ([`src/voicebot-api/README.md`](../src/voicebot-api/README.md)):

- Same behaviour: every file of the built site answered by the Java backend and by the Python service alone with the same status, type, cache rule and content; the same conversation gives the same sequence of messages (only the synthesized audio differs from run to run).
- `./start.sh --verify` holds all its checks through the Java backend (calculation, emergency, sourced answer).
- 30 tests of the backend against a stand-in pipeline: site, health, liveness and readiness, WebSocket order and size, close codes both ways, origins, limits on open calls and messages, the headers sent to the pipeline (and that cookies and tokens are not), pings.
- The element talks through the backend in headless Chrome, from the backend's own site and from a host page of another origin that carries only the element's scripts (`service-url`).

## 11. Risks and technical debt

| Risk or debt | Consequence | What we do about it |
|---|---|---|
| The Java backend passes the conversation on; the calculator and answer rules are in the Python pipeline (section 9). | A CSS team that wants the insurance rules in Java has to move them. | `src/css_harness/calc.py` and its tests are the specification for a Java service the pipeline would call. |
| Airlock, Kobil and Azure are met by design, not by test. | The routing of `/ws` through Airlock, the app's WebView origin and the static hosting are unproven. | The backend's side is built and tested (allowed origins, no identity forwarded, health for the gateway). To be checked with CSS engineers; open point: whether Airlock's mapping for the portal allows WebSocket upgrades today. |
| The element's live voice inside a packaged iOS or Android app is untested. | Microphone permission and audio in the WebView may need settings in the app. | The mockup runs as an Ionic web build in mobile Chrome (tested on one Android phone). The app sets `service-url` and its microphone permission texts; the speech detector's files then come from the backend, checked in desktop Chrome with a host page of another origin that carries only the element's scripts ([`src/mycss-mock/README.md`](../src/mycss-mock/README.md#live-talking-for-real-with-the-voice-backend)). |
| The state of a conversation lives in one pipeline process. | A dropped WebSocket, or a second pipeline instance behind a load balancer, starts a new conversation; a deploy ends the open calls. | Sticky routing per WebSocket for now; the element clears the open turn, says a new conversation started and reconnects with backoff. Hooks for a shared store (Azure Cache for Redis): `State.to_dict()` / `from_dict()` in `src/css_harness/state.py`, `SessionStore` in `src/css_deps/sessions.py`, and the backend's `X-Voicebot-Call-Id`. |
| Speech-to-text and the GPU voice are per process: one STT worker on Apple Silicon, one GPU slot in css-tts. | Calls on one pipeline instance share them; a busy instance answers late or "busy". | The STT queue serves final audio first, drops outdated snapshots and reports its depth in `/api/ready` (a scaling signal); css-tts answers 503 at once when its queue is full, and that one sentence goes out as a caption only; the bridge sends each call's sentences one at a time, so one call cannot fill the queue alone. Scale with more pipeline and css-tts instances on GPU nodes. |
| Gateway limits are counted per process. | Many pipeline instances together can exceed the Apertus endpoint's quota. | Rate waits and back-offs no longer hold a connection slot, hedged requests are capped; `RateLimiter` in `src/css_deps/llm.py` is where a shared limiter (Redis or the API gateway) plugs in. |

## 12. Glossary

| Term | Meaning |
|---|---|
| Airlock | Gateway and identity product in front of CSS applications. |
| Kobil | App security product protecting the myCSS mobile app. |
| Element | `<css-voicebot>`, the custom element (web component) that is the assistant's screen. |
| Voicebot API | The Java backend in `src/voicebot-api`. |
| Pipeline | The Python service behind it: speech, harness, translator, voice. |
| Sovereign zone | Where audio and text of a turn are processed: on-premises, air-gapped or Swiss cloud ([report](../technical_report.md#target-architecture-mandatory)). |
