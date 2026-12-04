# voicebot-api: the Java backend

The one address the browser talks to. The CSS web application runs on a Java backend and builds its machine-learning pipelines in Python (CSS tech-stack cheat sheet), so the prototype is laid out the same way:

```
browser: <css-voicebot>   (Angular element, in the Angular web portal and the Ionic app)
   │  HTTPS: the site, GET /api/health, WebSocket /ws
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
| **WebSocket `/ws`** | One connection of a browser, one connection to the pipeline, every message of the [protocol](../../demo-one/docs/protocol.md) passed on unchanged and in order, piece by piece (a megabyte of audio never sits in one buffer). |
| **Who may connect** | `voicebot.allowed-origins`: the pages that may open the WebSocket and, from another site, read the health and load the site's files (the element's scripts, the speech detector's files). `*` for the prototype; in production the myCSS addresses. |
| **Limits** | A browser message over `voicebot.max-message-bytes` (16 MiB) ends the call with code 1009. The site is read-only: anything but `GET` and `HEAD` is 405. The number of open calls is not limited here; in production that is the gateway's connection and rate limit per client, with the allowed origins set. |
| **Keeping a call alive** | A ping every 20 s, so a tunnel or proxy does not drop a silent call; a browser that misses two is hung up on, and the pipeline's side of the call ends with it. A slow listener gets two minutes for a piece of a message before the call is given up. |
| **Log** | One line per call: how long, how many messages and bytes each way, who ended it. Never content. |
| **Identity** | It reads no message and forwards nothing of the browser's request to the pipeline: no header (cookie, token, address) and no query. What a gateway in front adds about the caller stops here. What the pipeline learns about a call is only what the page writes into the protocol's messages; for the demo of a logged-in customer that can be the name of a synthetic profile (`config.profile_token`, test data from `css_deps/profiles.json`), which is not an identity from login. |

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

## Run and test it alone

```sh
./mvnw test                       # 19 tests against a stand-in pipeline: site, health, WebSocket, origins, limits
./mvnw -DskipTests package        # target/voicebot-api.jar
java -jar target/voicebot-api.jar # expects the pipeline on 127.0.0.1:18787
```

The pipeline alone: `cd demo-one/backend && FRONTEND=none python -m uvicorn main:app --host 127.0.0.1 --port 18787`.

## Where it sits at CSS

- **Airlock** is in front: it routes `/api/` and `/ws` of the myCSS address to this service (the mapping must allow the WebSocket upgrade) and the rest to the static Angular site on Azure. The assistant works before login and needs no identity, so the backend takes none and passes none on.
- **A logged-in customer** is planned, not built: Airlock authenticates and hands the identity to this backend, which alone sets the customer reference on its connection to the pipeline and drops any profile name from the browser. The prototype's `?profile=lea` (a synthetic customer the page names itself) stands in for that step.
- **The myCSS app** (Ionic) loads its page from the app itself, so it names this backend with the element's `service-url` attribute (health, WebSocket and the speech detector's files then come from here), and its origin (`capacitor://localhost` on iOS, `https://localhost` on Android) goes into `voicebot.allowed-origins`. App security by Kobil is not touched.
- **The pipeline** stays inside the sovereign zone and is reachable from this backend only.

## Code

| File | |
|---|---|
| `VoiceRelay.java` | The WebSocket: the two ends of a call, limits, pings, the log line |
| `VoiceSocketConfig.java` | `/ws`, allowed origins, the size of a message piece |
| `SiteHandler.java` | The site: folders, types, 404, read-only |
| `WebConfig.java` | Cache headers, cross-origin rule for `/api/` and the site's files |
| `HealthController.java` | `/api/health` |
| `VoicebotProperties.java` | The settings |
