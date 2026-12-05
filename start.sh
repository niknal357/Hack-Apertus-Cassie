#!/usr/bin/env bash
# Starts the whole prototype with one command, laid out like the CSS stack: the Java backend (src/voicebot-api)
# serves the myCSS site with the voice agent (src/mycss-mock, Angular and Ionic) and is the one address the browser
# talks to; behind it, on this computer only, runs the Python pipeline (src/demo-one/backend): local speech-to-text,
# the harness with Apertus (css_harness), the dialect translator and the dialect voice.
#
#   ./start.sh            build what is missing, then serve http://127.0.0.1:8787
#   ./start.sh --build    rebuild the myCSS site first, even if it looks current
#   ./start.sh --test     run every test suite of the prototype's parts, start nothing
#   ./start.sh --verify   ask a running prototype three questions and check the answers (see check_prototype.py)
#
# Settings come from the environment or from src/demo-one/.env (keys; see src/demo-one/README.md). The ones that matter:
#   PORT=8787  HOST=127.0.0.1   where the prototype is served (the Java backend)
#   PIPELINE_PORT=18787         where the Python pipeline listens, on 127.0.0.1 only (default: PORT + 10000, or
#                               PORT - 10000 where that would be past the last port)
#   DIRECT=1                    no Java backend: the Python service serves the page itself, as it did before.
#                               Outside the CSS stack; for a computer without a JDK (also chosen when none is found)
#   JAVA_HOME=/path/to/jdk      use this JDK (21 or newer) instead of looking for one
#   DIALECT=be                  the dialect Cassie speaks: ag be bs gr lu sg vs zh (also ?dialect=zh in the address)
#   PROFILE=lea                 every caller is this synthetic myCSS customer (src/css_deps/profiles.json); unset: anonymous
#   ENGINE=legacy               the first demo's own engine instead of the harness
#   TTS_URL=http://127.0.0.1:8020   the css-tts service that speaks (Qwen3-TTS, NVIDIA GPU). Start it first, see
#                               src/css-tts/README.md; while it does not answer, the answers are captions only
#   TTS=elevenlabs              ElevenLabs speaks (legacy engine only; the harness engine has no voice then)
#   TRANSLATOR_SERVE=1          also start the team's dialect translator (Apertus 8B + LoRA) on this computer's GPU:
#                               fetches its weights once (src/translation/models/README.md), then runs llama.cpp's
#                               llama-server on 127.0.0.1:8091 (TRANSLATOR_PORT). Needs llama-server (LLAMA_SERVER=path)
#   TRANSLATOR_URL=http://host:8091   use a translator server that already runs (here or on a teammate's computer);
#                               without either, the 70B over the gateway translates
#   DIALECT_ID=1                also hear the caller's dialect from their voice (src/dialect_id/): the voice switches to
#                               the dialect heard most, without asking, and a Standard German speaker gets no translation.
#                               Its 2.8 MB head is in src/dialect_id/models/; the phoneme recogniser
#                               (1.26 GB) downloads on first start. Needs backend/requirements-dialect-id.txt
#   DIALECT_ID_URL=http://host:8093   the same, scored by `python -m dialect_id serve` on another computer's GPU
#                               (src/dialect_id/README.md, "On another computer"); no torch here
#   PYTHON=/path/to/python      use this Python instead of looking for one
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SRC="$ROOT/src"  # all the code, as the HackApertus/basel-css template lays it out
BACKEND="$SRC/demo-one/backend"
SITE="$SRC/mycss-mock"
API="$SRC/voicebot-api"
say() { printf '\n== %s\n' "$*"; }

# ---------------------------------------------------------------- Python with the backend's packages
find_python() {
  local cand
  for cand in "${PYTHON:-}" "$BACKEND/.venv/bin/python" "$BACKEND/.venv/Scripts/python.exe" \
              "$HOME/apertus-data/demo-venv/bin/python"; do
    if [ -n "$cand" ] && [ -x "$cand" ]; then
      echo "$cand"
      return
    fi
  done
}

make_venv() {
  say "No Python environment found: creating src/demo-one/backend/.venv (once, a few minutes)" >&2
  local vpy reqs=(-r "$BACKEND/requirements.txt" -r "$BACKEND/requirements-harness.txt")
  # Off Apple Silicon the speech model is converted once at first start, which needs these extra packages.
  [ "$(uname -s)" = Darwin ] || reqs+=("faster-whisper[conversion]")
  if command -v uv >/dev/null 2>&1; then
    uv venv --python 3.12 "$BACKEND/.venv" >&2
  else
    "$(command -v python3 || command -v python)" -m venv "$BACKEND/.venv" >&2
  fi
  vpy="$BACKEND/.venv/bin/python"
  [ -x "$vpy" ] || vpy="$BACKEND/.venv/Scripts/python.exe"  # Windows (Git Bash)
  if command -v uv >/dev/null 2>&1; then
    uv pip install --python "$vpy" "${reqs[@]}" >&2
  else
    "$vpy" -m pip install -q "${reqs[@]}" >&2
  fi
  echo "$vpy"
}

PY="$(find_python)"
[ -n "$PY" ] || PY="$(make_venv)"

# The Swiss German speech-to-text already converted on this machine, if any: no download at start.
if [ -z "${LOCAL_STT_MODEL:-}" ] && [ -f "$HOME/.cache/demo-one-stt/mlx/flix/config.json" ]; then
  export LOCAL_STT_MODEL="$HOME/.cache/demo-one-stt/mlx/flix"
fi

# ---------------------------------------------------------------- the Java backend (what the browser talks to)
# Prints the java of a JDK 21 or newer: JAVA_HOME, the PATH, then where Homebrew puts one; one with a compiler
# before one without. Nothing if there is none.
find_java() {
  local cand major runtime=""
  for cand in "${JAVA_HOME:+$JAVA_HOME/bin/java}" "$(command -v java 2>/dev/null || true)" \
              /opt/homebrew/opt/openjdk@21/bin/java /opt/homebrew/opt/openjdk/bin/java \
              /usr/local/opt/openjdk@21/bin/java /usr/local/opt/openjdk/bin/java; do
    [ -n "$cand" ] && [ -x "$cand" ] || continue
    # macOS has a /usr/bin/java that only says "no Java installed": ask for the version to know.
    major="$("$cand" -version 2>&1 | sed -n 's/.* version "\([0-9][0-9]*\).*/\1/p' | head -1)"
    if [ -n "$major" ] && [ "$major" -ge 21 ]; then
      if has_compiler "$cand"; then
        echo "$cand"
        return
      fi
      [ -n "$runtime" ] || runtime="$cand"  # a runtime without a compiler: only if no JDK follows
    fi
  done
  [ -z "$runtime" ] || echo "$runtime"
}

# The folder of the JDK a java belongs to, as Maven wants it in JAVA_HOME.
java_home_of() {
  "$1" -XshowSettings:properties -version 2>&1 | tr -d '\r' | sed -n 's/^ *java\.home = //p' | head -1
}

# Whether this java comes with a compiler (a JDK, not only a runtime): building the backend needs one.
has_compiler() {
  local home
  home="$(java_home_of "$1")"
  [ -x "$home/bin/javac" ] || [ -x "$home/bin/javac.exe" ]
}

# Folders count too: a deleted source file changes its folder's time.
api_is_stale() {
  local jar="$API/target/voicebot-api.jar"
  [ -f "$jar" ] || return 0
  [ -n "$(find "$API/src" "$API/pom.xml" -newer "$jar" -print -quit)" ]
}

# A setting as the pipeline reads it (main.py): the environment, then src/demo-one/backend/.env, then src/demo-one/.env.
setting() {  # setting <NAME>
  local name="$1" file line
  if [ -n "${!name+set}" ]; then
    printf '%s' "${!name}"
    return
  fi
  for file in "$BACKEND/.env" "$SRC/demo-one/.env"; do
    [ -f "$file" ] || continue
    line="$(grep -E "^[[:space:]]*$name[[:space:]]*=" "$file" | head -1 || true)"
    if [ -n "$line" ]; then
      printf '%s' "${line#*=}" | tr -d '\r' | sed 's/^[[:space:]]*//; s/[[:space:]]*$//'
      return
    fi
  done
}

build_api() {  # build_api <java>
  say "Building the Java backend (the first time downloads Maven and Spring Boot, a minute or two)"
  (cd "$API" && JAVA_HOME="$(java_home_of "$1")" ./mvnw -q -DskipTests package) || {
    echo "The Java backend did not build (see above). Without it: DIRECT=1 ./start.sh" >&2
    exit 1
  }
}

# The built page the backend serves, chosen as the Python service chooses it (main.py): the myCSS site, else the
# older demo-one frontend; FRONTEND=demo-one: only that one; FRONTEND=none: no page. A choice that is not built
# gives a folder without a page, so every address is "not found", never another frontend than the one asked for.
site_dir() {
  local cand frontend mycss="$SITE/dist/site"
  frontend="$(setting FRONTEND | tr '[:upper:]' '[:lower:]' | tr -d '[:space:]')"
  if [ "$frontend" = none ]; then
    echo "$SRC/demo-one/frontend/no-page"
    return
  fi
  for cand in "$mycss" "$SRC/demo-one/frontend/dist/frontend/browser" "$SRC/demo-one/frontend/www"; do
    if [ "$cand" = "$mycss" ] && [ "$frontend" = demo-one ]; then
      continue
    fi
    if [ -f "$cand/index.html" ]; then
      echo "$cand"
      return
    fi
  done
  if [ "$frontend" = demo-one ]; then
    echo "$SRC/demo-one/frontend/dist/frontend/browser"
  else
    echo "$mycss"
  fi
}

# ---------------------------------------------------------------- the myCSS site (the frontend)
build_site() {
  command -v npm >/dev/null 2>&1 || { echo "npm is missing: install Node.js 22 or newer to build the myCSS site." >&2; exit 1; }
  if [ ! -d "$SITE/node_modules" ]; then
    say "Installing the myCSS site's packages (once)"
    (cd "$SITE" && npm ci --no-audit --no-fund)
  fi
  say "Building the myCSS site"
  (cd "$SITE" && npm run build)
}

site_is_stale() {
  local built="$SITE/dist/site/index.html"
  [ -f "$built" ] || return 0
  [ -n "$(find "$SITE/projects" "$SITE/site" "$SITE/scripts" "$SITE/package.json" "$SITE/angular.json" -newer "$built" -type f -print -quit)" ]
}

case "${1:-}" in
  --test)
    failed=0
    suite() {  # suite <folder> <command...>: the last line when it passes, the end of the output when it fails
      local dir="$1" out
      shift
      if out="$(cd "$dir" && "$@" 2>&1)"; then
        printf '%s\n' "$out" | tail -1
      else
        printf '%s\n' "$out" | tail -40
        echo "FAILED: $* (in $dir)"
        failed=1
      fi
    }
    skipped=""
    say "Backend: bridge, user customization, caller language, WebSocket protocol, voice path, fixed replies, speech-to-text"
    for t in test_bridge test_personal test_lang_id test_ws_v2 test_tts test_dialect test_privacy test_replies test_calc_speech test_stt_incremental test_stt_cache test_stt; do
      suite "$BACKEND" "$PY" "$t.py"
    done
    say "css-tts: the text it speaks (the voice itself needs an NVIDIA GPU)"
    for t in test_dialect_text test_english_text test_french_text test_italian_text; do suite "$SRC/css-tts" "$PY" "$t.py"; done
    if "$PY" -c 'import fastapi; from importlib.metadata import version; version("python-multipart")' >/dev/null 2>&1; then
      suite "$SRC/css-tts" "$PY" test_server.py
    else
      echo "SKIPPED: css-tts server tests need fastapi and python-multipart in $PY"
      skipped="the css-tts server tests (missing Python dependencies)"
    fi
    say "Medical-advice guard (css_guard), offline"
    suite "$SRC" "$PY" -m unittest discover -q -s css_guard/tests -t .
    say "Dialect from the voice (dialect_id), no model weights needed"
    suite "$SRC" "$PY" -m pytest -q dialect_id/tests
    say "Dialect voice runtime (src/translation/runtime)"
    suite "$SRC/translation/runtime" "$PY" -m pytest -q tests
    say "Harness, its dependencies and the test lab"
    if command -v uv >/dev/null 2>&1; then
      suite "$SRC" uv run --group dev pytest -q
    else
      echo "SKIPPED: needs uv (https://docs.astral.sh/uv/)"
      skipped="${skipped:+$skipped, }the harness suites (uv is missing)"
    fi
    say "Java backend (src/voicebot-api): the site, health, the WebSocket to the pipeline"
    JAVA="$(find_java)"
    if [ -n "$JAVA" ] && has_compiler "$JAVA"; then
      suite "$API" env JAVA_HOME="$(java_home_of "$JAVA")" sh -c './mvnw -q test && echo "Java backend: tests pass"'
    else
      echo "SKIPPED: needs a JDK 21 or newer"
      skipped="${skipped:+$skipped, }the Java backend's suite (no JDK)"
    fi
    say "myCSS site: orb figures, generative UI logic, live cards"
    [ -d "$SITE/node_modules" ] || (cd "$SITE" && npm ci --no-audit --no-fund)
    suite "$SITE" npm test
    suite "$SITE" "$PY" scripts/test_css_voice.py
    if [ "$failed" != 0 ]; then
      say "Some suites failed (see above)"
    elif [ -n "$skipped" ]; then
      say "The suites that ran pass. Not run: $skipped"
    else
      say "All suites pass"
    fi
    exit "$failed"
    ;;
  --verify)
    shift
    exec "$PY" "$BACKEND/check_prototype.py" "$@"
    ;;
  --build)
    build_site
    ;;
  "")
    if site_is_stale; then build_site; fi
    ;;
  *)
    sed -n '2,33p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'
    exit 2
    ;;
esac

# ---------------------------------------------------------------- settings
export PYTHONUNBUFFERED=1
HOST="${HOST:-127.0.0.1}"
PORT="${PORT:-8787}"

if [ ! -f "$SRC/demo-one/.env" ] && [ -z "${LLM_API_KEY:-}" ]; then
  echo "Note: no src/demo-one/.env and no LLM_API_KEY. Without a key for Apertus only the prepared answers work." >&2
fi

# An environment from before the harness engine was the default lacks its packages: say how to add them.
if [ "${ENGINE:-harness}" != legacy ] && ! "$PY" -c "import httpx, yaml" 2>/dev/null; then
  echo "Note: this Python lacks packages of the harness engine. Add them with:" >&2
  echo "  \"$PY\" -m pip install -r \"$BACKEND/requirements-harness.txt\"" >&2
fi

# The voice is a service of its own (css-tts): say so when it does not answer, because Cassie is then read, not heard
# (only the legacy engine with TTS=elevenlabs speaks without it).
TTS_AT="$(setting TTS_URL)"
TTS_AT="${TTS_AT:-http://127.0.0.1:8020}"
if ! { [ "$(setting ENGINE)" = legacy ] && [ "$(setting TTS)" = elevenlabs ]; } && ! "$PY" -c "
import sys, urllib.request
urllib.request.urlopen(urllib.request.Request(sys.argv[1].rstrip('/') + '/health', headers={'user-agent': 'start.sh'}), timeout=4)" "$TTS_AT" 2>/dev/null; then
  echo "Note: the voice (css-tts) does not answer at $TTS_AT. Cassie's answers are shown but not spoken until it" >&2
  echo "  does. Start it (src/css-tts/README.md) or name the computer it runs on: TTS_URL=http://host:8020 ./start.sh" >&2
fi

# The dialect from the voice (optional): a missing package is said here. Its weights are fetched by the pipeline in
# the background after speech-to-text has loaded (with the settings of src/demo-one/.env), never before the start.
if [ "$(setting DIALECT_ID)" = 1 ] && [ -z "$(setting DIALECT_ID_URL)" ]; then  # a service elsewhere needs no torch here
  if ! "$PY" -c "import torch, transformers" 2>/dev/null; then
    echo "DIALECT_ID=1, but this Python lacks torch and transformers. Add them with:" >&2
    echo "  \"$PY\" -m pip install -r \"$BACKEND/requirements-dialect-id.txt\"" >&2
    echo "Until then the dialect stays a setting." >&2
  fi
fi

# The neural website search (optional): what it lacks is said here; the pipeline then answers with BM25.
if [ "$(setting CASSIE_RAG)" = 1 ]; then
  if ! "$PY" -c "import torch, sentence_transformers, Stemmer; assert torch.cuda.is_available()" 2>/dev/null; then
    echo "CASSIE_RAG=1, but this Python lacks sentence-transformers, PyStemmer or a CUDA build of torch. Add them with:" >&2
    echo "  \"$PY\" -m pip install -r \"$BACKEND/requirements-rag.txt\"   (CUDA torch first: see that file)" >&2
    echo "Until then the search is BM25." >&2
  fi
  if [ -z "$(find "$SRC/knowledge/css-website/pages" -name '*.md' -print -quit 2>/dev/null)" ]; then
    echo "CASSIE_RAG=1, but there is no local css.ch crawl in src/knowledge/css-website/pages. Build it first" >&2
    echo "  (src/knowledge/css-website/README.md, \"Rebuilding the crawl\"). Until then the search is BM25." >&2
  fi
fi

# ---------------------------------------------------------------- the fine-tuned translator (optional)
# llama-server loads for a while; the pipeline does not wait for it: the gateway translates until it answers.
TRANSLATOR_PID=""
stop_translator() {
  [ -z "$TRANSLATOR_PID" ] || kill "$TRANSLATOR_PID" 2>/dev/null || true
}
if [ "$(setting TRANSLATOR_SERVE)" = 1 ] && [ -z "$(setting TRANSLATOR_URL)" ]; then
  TRANSLATOR_PORT="$(setting TRANSLATOR_PORT)"
  TRANSLATOR_PORT="${TRANSLATOR_PORT:-8091}"
  if ! "$PY" -c "import socket, sys; s = socket.socket(); s.bind(('127.0.0.1', int(sys.argv[1])))" "$TRANSLATOR_PORT" 2>/dev/null; then
    echo "Port $TRANSLATOR_PORT (the translator server's) is in use. If a translator server already runs there:" >&2
    echo "  TRANSLATOR_URL=http://127.0.0.1:$TRANSLATOR_PORT ./start.sh   (else choose another TRANSLATOR_PORT)" >&2
    exit 1
  fi
  # the weights tool reads these from the environment: a src/demo-one/.env entry counts too
  for name in LLAMA_SERVER HF_TOKEN CSS_MODELS_DIR CSS_MODELS_MIRROR CSS_MODELS_SOURCES; do
    value="$(setting "$name")"
    if [ -n "$value" ]; then export "$name=$value"; fi
  done
  # the manifest entry the pipeline will use (its prompt format) is the one fetched and served; empty: the default
  TRANSLATOR_MODEL="$(setting TRANSLATOR_MODEL)"
  export TRANSLATOR_MODEL
  say "Dialect translator: weights (src/translation/models/manifest.json), then llama-server on 127.0.0.1:$TRANSLATOR_PORT"
  (cd "$SRC/translation/runtime" && "$PY" -m dialect_voice.models fetch ${TRANSLATOR_MODEL:+"$TRANSLATOR_MODEL"} >/dev/null) || {
    echo "The translator's weights are not here (see above). Without TRANSLATOR_SERVE=1 the gateway translates." >&2
    exit 1
  }
  TRANSLATOR_CMD=()
  while IFS= read -r arg; do
    TRANSLATOR_CMD+=("$arg")
  done < <(cd "$SRC/translation/runtime" && TRANSLATOR_HOST=127.0.0.1 TRANSLATOR_PORT="$TRANSLATOR_PORT" \
           "$PY" -m dialect_voice.models serve ${TRANSLATOR_MODEL:+"$TRANSLATOR_MODEL"} --no-fetch --argv | tr -d '\r')
  [ "${#TRANSLATOR_CMD[@]}" -gt 0 ] || { echo "No llama-server command (see above)." >&2; exit 1; }
  # Windows (Git Bash): Python names the program C:\...\llama-server.exe; bash runs it by its /c/... name
  if command -v cygpath >/dev/null 2>&1; then TRANSLATOR_CMD[0]="$(cygpath -u "${TRANSLATOR_CMD[0]}")"; fi
  "${TRANSLATOR_CMD[@]}" >"${TMPDIR:-/tmp}/css-translator-server.log" 2>&1 &
  TRANSLATOR_PID=$!
  trap stop_translator EXIT
  trap 'exit 130' INT
  trap 'exit 143' TERM
  export TRANSLATOR_URL="http://127.0.0.1:$TRANSLATOR_PORT"
  echo "   llama-server log: ${TMPDIR:-/tmp}/css-translator-server.log"
fi

# The Java backend is what the browser talks to. Without a JDK the Python service serves the page itself.
JAVA=""
if [ "${DIRECT:-}" != 1 ]; then
  JAVA="$(find_java)"
  if [ -z "$JAVA" ]; then
    echo "Note: no JDK 21 or newer found, so the Python service serves the page itself (as DIRECT=1 does)." >&2
    echo "      That works the same but is not the CSS stack. For the Java backend install a JDK, for example:" >&2
    echo "      brew install openjdk@21   |   sudo apt install openjdk-21-jdk   |   winget install EclipseAdoptium.Temurin.21.JDK" >&2
  elif api_is_stale; then
    if has_compiler "$JAVA"; then
      build_api "$JAVA"
    else
      echo "Note: the Java found is a runtime without a compiler, and the Java backend is not built yet, so the" >&2
      echo "      Python service serves the page itself (as DIRECT=1 does). Install a JDK 21 for the Java backend." >&2
      JAVA=""
    fi
  fi
fi

# A busy port would only show after the speech model has loaded: say so now.
# (SO_REUSEADDR as uvicorn sets it, except on Windows, where it would let the bind pass on a port in use.)
port_is_free() {  # port_is_free <host> <port>
  "$PY" -c "
import os, socket, sys
family, kind, proto, _, addr = socket.getaddrinfo(sys.argv[1], int(sys.argv[2]), type=socket.SOCK_STREAM)[0]
s = socket.socket(family, kind, proto)
if os.name != 'nt':
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
s.bind(addr)" "$1" "$2" 2>/dev/null
}
if ! port_is_free "$HOST" "$PORT"; then
  echo "Port $PORT on $HOST is in use. Stop what runs there, or choose another: PORT=8788 ./start.sh" >&2
  exit 1
fi
if [ -n "$JAVA" ]; then
  if [ -z "${PIPELINE_PORT:-}" ]; then
    PIPELINE_PORT=$((PORT + 10000))
    [ "$PIPELINE_PORT" -le 65535 ] || PIPELINE_PORT=$((PORT - 10000))  # a high PORT: below it instead
  fi
  case "$PIPELINE_PORT" in
    ''|*[!0-9]*) echo "PIPELINE_PORT must be a number, not \"$PIPELINE_PORT\"." >&2; exit 1 ;;
  esac
  if [ "$PIPELINE_PORT" = "$PORT" ] || [ "$PIPELINE_PORT" -lt 1 ] || [ "$PIPELINE_PORT" -gt 65535 ]; then
    echo "PIPELINE_PORT must be a port other than PORT ($PORT), not $PIPELINE_PORT." >&2
    exit 1
  fi
  if ! port_is_free 127.0.0.1 "$PIPELINE_PORT"; then
    echo "Port $PIPELINE_PORT (the pipeline's) is in use. Stop what runs there, or choose another: PIPELINE_PORT=18788 ./start.sh" >&2
    exit 1
  fi
fi

say "Cassie prototype on http://$HOST:$PORT"
cat <<EOF
   /                 start page: links to everything below
   /mobile/          myCSS app mockup ("?" opens the voice agent)
   /web/             myCSS web login mockup (help panel, third entry)
   /element/         the voice agent on its own
   Tap the screen once, allow the microphone, and speak Swiss German.
   A phone needs HTTPS: tailscale serve --bg --https=$PORT http://127.0.0.1:$PORT
   Check it end to end from a second terminal: ./start.sh --verify
EOF
cd "$BACKEND"
if [ -z "$JAVA" ]; then
  if [ -z "$TRANSLATOR_PID" ]; then
    exec "$PY" -m uvicorn main:app --host "$HOST" --port "$PORT"
  fi
  # not exec, and in the background: a TERM to this script stops both (bash runs no trap while a foreground child runs)
  "$PY" -m uvicorn main:app --host "$HOST" --port "$PORT" &
  DIRECT_PID=$!
  trap '[ -z "${DIRECT_PID:-}" ] || kill "$DIRECT_PID" 2>/dev/null || true; stop_translator; wait 2>/dev/null || true' EXIT
  set +e
  wait "$DIRECT_PID"
  status=$?
  set -e
  exit "$status"
fi

# ---------------------------------------------------------------- pipeline (Python) behind the backend (Java)
SERVED="$(site_dir)"

# Wait for STT warm-up on the pipeline and for the normal health response on Java.
answers() {  # answers <host> <port> [pipeline]
  "$PY" -c "
import json, sys, urllib.error, urllib.request
host = '[' + sys.argv[1] + ']' if ':' in sys.argv[1] else sys.argv[1]
pipeline = sys.argv[3] == 'pipeline'
route = '/api/ready' if pipeline else '/api/health'
try:
    response = urllib.request.urlopen('http://' + host + ':' + sys.argv[2] + route, timeout=3)
except urllib.error.HTTPError as e:
    if not (pipeline and e.code == 503):
        raise
    response = e
with response:
    state = json.load(response)
if pipeline and state.get('stt_load_failed'):
    sys.exit(2)
available = not state['stt_loading'] if pipeline else state.get('status') == 'ok'
sys.exit(0 if available else 1)" "$1" "$2" "${3:-}" 2>/dev/null
}

PIPELINE_PID=""
API_PID=""
stop_all() {
  trap - EXIT INT TERM
  [ -z "$API_PID" ] || kill "$API_PID" 2>/dev/null || true
  [ -z "$PIPELINE_PID" ] || kill "$PIPELINE_PID" 2>/dev/null || true
  stop_translator
  wait 2>/dev/null || true
}
trap stop_all EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

echo "   Java backend on $HOST:$PORT, Python pipeline on 127.0.0.1:$PIPELINE_PORT. Loading speech-to-text ..."
# The pipeline serves no page (FRONTEND=none) and listens on this computer only: the browser never reaches it.
FRONTEND=none "$PY" -m uvicorn main:app --host 127.0.0.1 --port "$PIPELINE_PORT" &
PIPELINE_PID=$!
# The page is served once the pipeline answers, as before: nobody opens a voice agent that cannot talk yet.
until answers 127.0.0.1 "$PIPELINE_PORT" pipeline; do
  if [ "$?" -eq 2 ]; then
    echo "The speech-to-text model failed to load (see above)." >&2
    exit 1
  fi
  if ! kill -0 "$PIPELINE_PID" 2>/dev/null; then
    echo "The pipeline stopped while starting (see above)." >&2
    exit 1
  fi
  sleep 1
done

"$JAVA" -jar "$API/target/voicebot-api.jar" --server.address="$HOST" --server.port="$PORT" \
  --voicebot.pipeline-url="http://127.0.0.1:$PIPELINE_PORT" --voicebot.site-dir="$SERVED" &
API_PID=$!

# The last address printed above is the pipeline's own, which shows no page: say where the prototype is.
case "$HOST" in
  0.0.0.0|::|'') LOCAL=127.0.0.1 ;;
  *) LOCAL="$HOST" ;;
esac
ready=""
while kill -0 "$PIPELINE_PID" 2>/dev/null && kill -0 "$API_PID" 2>/dev/null; do
  if [ -z "$ready" ] && answers "$LOCAL" "$PORT"; then
    ready=1
    say "Ready: http://$LOCAL:$PORT  (the Java backend; the pipeline's port $PIPELINE_PORT shows no page)"
  fi
  sleep 1
done
echo "The backend or the pipeline stopped: stopping the other one too." >&2
exit 1
