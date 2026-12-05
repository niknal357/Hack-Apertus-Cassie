# voicebot-api: the Java backend

The one address the browser talks to. The CSS web application runs on a Java backend and builds its machine-learning pipelines in Python (CSS tech-stack cheat sheet), so the prototype is laid out the same way:

```
browser: <css-voicebot>   (Angular element, in the Angular web portal and the Ionic app)
   │  HTTPS: the site, GET /api/health, /api/live, /api/ready, WebSocket /ws
   ▼
voicebot-api              (this folder: Java 21, Spring Boot)
   │  the same WebSocket messages, on this computer / inside the sovereign zone only
   ▼
pipeline                  (demo-one/backend: Python; speech-to-text, harness with Apertus, checks, translator, voice)
```

Started by [`./start.sh`](../../start.sh) at the repo root together with the pipeline. It needs a JDK 21 or newer; Maven comes with the wrapper (`./mvnw`).

## What it does

| | |
|---|---|
| **The site** | Serves the built Angular site (`src/mycss-mock/dist/site`): the myCSS app and web mockups and the element. A folder answers with its `index.html`. Pages and scripts are sent with `no-store`, files with stable names with `no-cache` and an ETag, so a rebuild shows at the next reload. Range requests work (a phone asking for part of a recording). |
| **`GET /api/health`** | The pipeline's health with `"backend": "java"` added. The element asks it before it talks for real. A page of another (allowed) site gets the short form, `status`, `engine` and `backend`: not the models, addresses and folders of this computer. `503` with `"status": "down"` while the pipeline is not there, so the element stays the recorded prototype. (Under `./start.sh` the backend starts once the pipeline answers and stops with it, so the 503 shows only where the two are run separately.) |
| **`GET /api/live`, `GET /api/ready`** | For the platform (Azure, the gateway). `live`: this process answers, `200` always, the pipeline is not asked. `ready`: the pipeline's own `/api/ready` with `"backend": "java"` added, `200` only when it says `"status": "ready"` within 1.5 seconds, else `503` with `"status": "not_ready"`. A page of another site gets the short form, as for the health. |
| **WebSocket `/ws`** | One connection of a browser, one connection to the pipeline, every message of the [protocol](../demo-one/docs/protocol.md) passed on unchanged and in order, piece by piece (a megabyte of audio never sits in one buffer). |
| **Who may connect** | `voicebot.allowed-origins`: the pages that may open the WebSocket and, from another site, read the health and load the site's files (the element's scripts, the speech detector's files). `*` for the prototype; in production the myCSS addresses. With `voicebot.production=true` the backend does not start while the list holds `*`. Pages of the backend's own site always connect. |
| **Limits** | A browser message over `voicebot.max-message-bytes` (16 MiB) ends the call with code 1009. `voicebot.max-calls` and `voicebot.max-calls-per-client` (both off by default) limit the calls open at once on this instance, in all and per client address; a call over a limit is closed with `1013 busy` before the pipeline hears of it, and every call gives its place back once when it ends or the pipeline does not take it. The client address is the connection's, or behind a trusted gateway (`voicebot.trusted-proxy=true`) the first entry of `X-Forwarded-For`: the gateway must then set that header, not add to one the client sent. `voicebot.max-messages-per-minute` (off by default) ends a call that sends more with 1008; the page sends a few messages a second at most. The site is read-only: anything but `GET` and `HEAD` is 405. Rate limits across instances stay the gateway's. |
| **Keeping a call alive** | A ping every 20 s, so a tunnel or proxy does not drop a silent call; a browser that misses two is hung up on, and the pipeline's side of the call ends with it. A slow listener gets two minutes for a piece of a message before the call is given up. |
| **Log** | One line when a call opens and one when it ends: the call's id, how long, how many messages and bytes each way, who ended it. Never content, never the client's address. |
| **Call id** | Each call gets a new UUID. It goes to the pipeline as the header `X-Voicebot-Call-Id` of the backend's own WebSocket to it, and into both log lines, so a call can be followed through both processes. |
| **Identity** | It reads no message and forwards nothing of the browser's request to the pipeline: no header (cookie, token, address, a look-alike `X-Voicebot-*`) and no query. The one exception is the hook for login: when `voicebot.identity-header` names a header, every call gets `X-Voicebot-Profile-Token` on its way to the pipeline: the value of that header (Airlock puts it there after login), or empty when the request has none, which makes the caller anonymous. Either way it wins over a profile the page names. Empty by default: then the pipeline learns about a caller only what the page writes into the protocol's messages; for the demo of a logged-in customer that can be the name of a synthetic profile (`config.profile_token`, test data from `css_deps/profiles.json`), which is not an identity from login. The gateway must remove that header from requests that did not log in. |

Only these routes are public. FastAPI's own pages of the pipeline (`/docs`, `/redoc`, `/openapi.json`) are not passed on; they are on the pipeline's port for developers.

The backend does not change what the assistant says. The same conversation through it and directly against the pipeline gives the same messages (checked on 4 Dec 2026, with every file of the site compared as well).

## Settings

Each is a Spring property and so also an environment variable or a command-line argument.

| Property | Environment | Default | |
|---|---|---|---|
| `server.address`, `server.port` | `HOST`, `PORT` | `127.0.0.1`, `8787` | Where the backend listens |
| `voicebot.pipeline-url` | `VOICEBOT_PIPELINE_URL` | `http://127.0.0.1:18787` | The Python pipeline |
| `voicebot.site-dir` | `VOICEBOT_SITE_DIR` | `../mycss-mock/dist/site` | The built site |
| `voicebot.allowed-origins` | `VOICEBOT_ALLOWED_ORIGINS` | `*` | Comma-separated origins or patterns, e.g. `https://my.css.ch,capacitor://localhost` |
| `voicebot.max-message-bytes` | `VOICEBOT_MAX_MESSAGE_BYTES` | `16777216` | Largest message from a browser |
| `voicebot.ping-interval` | `VOICEBOT_PING_INTERVAL` | `20s` | `0` turns pings off |
| `voicebot.connect-timeout` | `VOICEBOT_CONNECT_TIMEOUT` | `5s` | How long the pipeline may take to accept a call |
| `voicebot.production` | `VOICEBOT_PRODUCTION` | `false` | `true`: no start while `allowed-origins` holds `*` |
| `voicebot.max-calls` | `VOICEBOT_MAX_CALLS` | `0` (no limit) | Calls open at once on this instance |
| `voicebot.max-calls-per-client` | `VOICEBOT_MAX_CALLS_PER_CLIENT` | `0` (no limit) | Calls open at once from one client address |
| `voicebot.trusted-proxy` | `VOICEBOT_TRUSTED_PROXY` | `false` | `true`: the client address is the first entry of `X-Forwarded-For` |
| `voicebot.identity-header` | `VOICEBOT_IDENTITY_HEADER` | empty (off) | The header in which the gateway names the logged-in customer |
| `voicebot.max-messages-per-minute` | `VOICEBOT_MAX_MESSAGES_PER_MINUTE` | `0` (no limit) | Messages a browser may send in a minute of a call |

## Run and test it alone

```sh
./mvnw test                       # 30 tests against a stand-in pipeline: site, health, readiness, WebSocket, origins, limits, headers to the pipeline
./mvnw -DskipTests package        # target/voicebot-api.jar
java -jar target/voicebot-api.jar # expects the pipeline on 127.0.0.1:18787
```

The pipeline alone: `cd src/demo-one/backend && FRONTEND=none python -m uvicorn main:app --host 127.0.0.1 --port 18787`.

## Where it sits at CSS

- **Airlock** is in front: it routes `/api/` and `/ws` of the myCSS address to this service (the mapping must allow the WebSocket upgrade) and the rest to the static Angular site on Azure. The assistant works before login and needs no identity, so by default the backend takes none and passes none on. Production settings: `voicebot.production=true`, the myCSS origins, `voicebot.trusted-proxy=true` with Airlock setting `X-Forwarded-For`, and call limits sized to the instance.
- **A logged-in customer**: the hook is built, the login is not. Airlock authenticates and puts the customer reference into a header of the request; with `voicebot.identity-header` naming it, this backend alone sets it on its connection to the pipeline (`X-Voicebot-Profile-Token`, empty for a caller who is not logged in), which then ignores a profile name from the browser. The prototype's `?profile=lea` (a synthetic customer the page names itself) stands in for that step.
- **The myCSS app** (Ionic) loads its page from the app itself, so it names this backend with the element's `service-url` attribute (health, WebSocket and the speech detector's files then come from here), and its origin (`capacitor://localhost` on iOS, `https://localhost` on Android) goes into `voicebot.allowed-origins`. App security by Kobil is not touched.
- **The pipeline** stays inside the sovereign zone and is reachable from this backend only.

## Code

| File | |
|---|---|
| `VoiceRelay.java` | The WebSocket: the two ends of a call, limits, pings, headers to the pipeline, the log lines |
| `Admission.java` | How many calls are open, in all and per client, and whether one more may start |
| `VoiceSocketConfig.java` | `/ws`, allowed origins, the size of a message piece |
| `SiteHandler.java` | The site: folders, types, 404, read-only |
| `WebConfig.java` | Cache headers, cross-origin rule for `/api/` and the site's files |
| `HealthController.java` | `/api/health`, `/api/live`, `/api/ready` |
| `VoicebotProperties.java` | The settings |
