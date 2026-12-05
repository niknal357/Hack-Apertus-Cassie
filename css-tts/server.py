"""HTTP service for the Swiss German read-aloud voice. Run: python server.py  (http://127.0.0.1:8020)"""
import hmac, itertools, os, re, sys
from pathlib import Path
from typing import Annotated, Literal, Optional
from urllib.parse import quote

from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response, StreamingResponse
from pydantic import BaseModel, Field

import dialect_text
import engine as eng
import english_text
import french_text
import italian_text

HERE = Path(__file__).parent
MAX_TEXT = 1000                  # characters a client may send
MAX_UPLOAD = 5 * 1024 * 1024     # bytes; 15 s of browser audio is far below this
NAME_RE = re.compile(r'^[a-z0-9][a-z0-9-]{1,31}$')
READ_SENTENCE = ('Grüezi mitenand. Ich bi de digitali Assistänt vo de CSS '
                 'und erchläre Ihne gärn d Franchise und de Sälbschtbehalt.')
CONSENT = ('Ich bin die Person auf dieser Aufnahme. Ich bin einverstanden, dass eine KI meine Stimme für den '
           'CSS-Hackathon-Prototyp nachbildet und damit Sätze spricht, die ich nie gesagt habe. '
           'Die Aufnahme bleibt lokal auf diesem Rechner, wird nicht veröffentlicht und kann auf dieser Seite '
           'über «Stimme löschen» jederzeit samt allen damit erzeugten Clips entfernt werden.')

engine = eng.Engine()
app = FastAPI(title='CSS Swiss German read-aloud')
if os.environ.get('CSS_TTS_CORS'):  # e.g. http://localhost:4200 for the Angular dev server; off by default
    app.add_middleware(CORSMiddleware, allow_origins=[o.strip() for o in os.environ['CSS_TTS_CORS'].split(',') if o.strip()], allow_methods=['GET', 'POST', 'DELETE'],
                       allow_headers=['Content-Type', 'Authorization'], expose_headers=['X-Spoken-Text', 'X-Display-Text'])


def require_admin(authorization: Optional[str] = Header(None)):
    """Adding and deleting voices needs `Authorization: Bearer $CSS_TTS_ADMIN_TOKEN`. Without a token configured both are
    off, unless CSS_TTS_DEV=1 (a developer machine: the demo page records voices without a token)."""
    token = os.environ.get('CSS_TTS_ADMIN_TOKEN', '')
    if not token:
        if os.environ.get('CSS_TTS_DEV') == '1': return
        raise HTTPException(403, 'Adding and deleting voices is turned off. Set CSS_TTS_ADMIN_TOKEN (or CSS_TTS_DEV=1 on a developer machine).')
    scheme, _, given = (authorization or '').partition(' ')
    if scheme.lower() != 'bearer' or not hmac.compare_digest(given.strip().encode(), token.encode()):
        raise HTTPException(401, 'Send "Authorization: Bearer <CSS_TTS_ADMIN_TOKEN>" to add or delete voices.', headers={'WWW-Authenticate': 'Bearer'})


LANG_VOICE = {'it': os.environ.get('CSS_TTS_VOICE_IT', 'it-synth')}  # an Italian voice for Italian: the German clone mispronounces 'franchigia'
BUSY = 'The voice is busy with other answers. Try again shortly.'


def pinned_voice():
    return os.environ.get('CSS_TTS_VOICE') or 'css-lu'


def default_voice(lang='de'):
    """The language voice, else the pinned default, else None. Never another installed voice: a new folder must not take over."""
    vs = engine.voices()
    if LANG_VOICE.get(lang) in vs: return LANG_VOICE[lang]
    return pinned_voice() if pinned_voice() in vs else None


if pinned_voice() not in engine.voices():
    print(f'WARNING: default voice "{pinned_voice()}" is not installed, so /speak refuses requests without "voice". '
          f'Add voices/{pinned_voice()}/ (ref.wav + ref.txt) or set CSS_TTS_VOICE.', file=sys.stderr, flush=True)


@app.get('/', include_in_schema=False)
def page():
    return FileResponse(HERE / 'static' / 'index.html')


@app.get('/health')
def health():
    return {'status': engine.status, 'error': engine.error, 'model': eng.MODEL, 'fake': eng.FAKE, 'load_seconds': engine.load_seconds,
            'busy': engine.gpu.locked(), 'voices': engine.voices(), 'default_voice': default_voice()}


@app.get('/voices')
def voices():
    return {'voices': engine.voices(), 'default_voice': default_voice(), 'read_sentence': READ_SENTENCE, 'consent_text': CONSENT,
            'max_seconds': eng.MAX_REF_S}


@app.get('/sentences')
def sentences():
    return {k: {**s, 'placeholders': sorted(set(re.findall(r'\{(\w+)\}', s['display'])))} for k, s in dialect_text.SENTENCES.items()}


Word = Annotated[str, Field(min_length=1, max_length=40, pattern=r'^[^\W\d_]+$')]  # letters only: a table cannot add sentences or digits


class Numbers(BaseModel):
    """A dialect's number words, as "numbers" in demo-one/backend/dialects/<code>.json; checked here, not mid-sentence."""
    ones: Annotated[list[Word], Field(min_length=20, max_length=20)]  # 0..19
    tens: Annotated[list[Word], Field(min_length=8, max_length=8)]  # 20..90
    compound: Annotated[list[Word], Field(min_length=9, max_length=9)]  # 1..9 before a ten: eine(n)zwanzig
    before_vowel: Annotated[str, Field(max_length=40, pattern=r'^[^\W\d_]*$')]  # between compound and a ten that starts with a vowel
    hundred: Word
    thousand: Word


class SpeakRequest(BaseModel):
    text: Optional[str] = None
    sentence: Optional[str] = None
    values: dict[str, int] = {}
    voice: Optional[str] = None
    raw: bool = False
    lang: Literal['de', 'en', 'fr', 'it'] = 'de'  # language of "text"; fixed sentences are always German
    dialect: bool = True  # only for German. false: the text is Standard German, so numbers and dates are spoken in Standard German
    numbers: Optional[Numbers] = None  # with dialect: the caller's dialect's number words instead of Zurich's
    seed: Optional[int] = None
    stream: bool = True  # false: whole file with exact sizes in the header (simplest for clients that buffer anyway)


@app.post('/speak')
def speak(req: SpeakRequest):
    if (req.text is None) == (req.sentence is None):
        raise HTTPException(400, 'Send either "text" or "sentence" (with "values"), not both.')
    if req.sentence is not None and req.lang != 'de': raise HTTPException(400, 'The fixed sentences exist in German only. Send "text".')
    display = None
    if req.sentence is not None:
        if req.sentence not in dialect_text.SENTENCES: raise HTTPException(404, f'Unknown sentence "{req.sentence}". See GET /sentences.')
        try:
            r = dialect_text.render(req.sentence, **req.values)
        except ValueError as e:
            raise HTTPException(400, str(e))
        display, spoken = r['display'], r['spoken']
    else:
        if not req.text.strip(): raise HTTPException(400, 'The text is empty.')
        if len(req.text) > MAX_TEXT: raise HTTPException(413, f'The text has {len(req.text)} characters; at most {MAX_TEXT} are allowed. Split it.')
        try:
            spoken = (req.text.strip() if req.raw else dialect_text.prepare(req.text, req.dialect, req.numbers and req.numbers.model_dump()) if req.lang == 'de' else
                      {'en': english_text, 'fr': french_text, 'it': italian_text}[req.lang].prepare(req.text))
        except Exception as e:  # a normaliser bug must not cost the caller the voice: read the text as written
            print(f'prepare failed, speaking raw text: {e.__class__.__name__}: {e}', flush=True)
            spoken = req.text.strip()
    voice = req.voice or default_voice(req.lang)
    if voice is None: raise HTTPException(404, f'The default voice "{pinned_voice()}" is not installed. Set CSS_TTS_VOICE to an installed voice or send "voice". See GET /voices.')
    if voice not in engine.voices(): raise HTTPException(404, f'Unknown voice "{voice}". See GET /voices.')
    # fixed sentences: same take every time, so it can be checked and cached; a sentence may name its checked take
    seed = req.seed if req.seed is not None or req.sentence is None else dialect_text.SENTENCES[req.sentence].get('seed', 0)
    try:
        chunks, n = engine.speak(spoken, voice, seed, req.lang)
        first = next(chunks, b'')  # surfaces model errors as a 500 before the 200 header goes out; costs nothing, the client waits for it anyway
    except ValueError as e:
        raise HTTPException(400, str(e))
    except eng.NotReady as e:
        raise HTTPException(503, f'The voice model is not ready: {e}', headers={'Retry-After': '10'})
    except eng.Busy:
        raise HTTPException(503, BUSY, headers={'Retry-After': '2'})
    except Exception as e:
        raise HTTPException(500, f'Speech generation failed: {e.__class__.__name__}: {e}')
    # percent-encoded: HTTP headers are not UTF-8; cut so that header limits (8 KB) hold even for the longest text
    headers = {'X-Spoken-Text': quote(spoken if len(spoken) <= 600 else spoken[:600] + '…'), 'Cache-Control': 'no-store',
               'Content-Language': req.lang}  # how a client knows that this server understood "lang"
    if display: headers['X-Display-Text'] = quote(display)
    if req.stream and n is None:
        return StreamingResponse(itertools.chain([eng.wav_header(engine.sr), first], chunks), media_type='audio/wav', headers=headers)
    try:
        pcm = first + b''.join(chunks)
    except Exception as e:
        raise HTTPException(500, f'Speech generation failed: {e.__class__.__name__}: {e}')
    return Response(eng.wav_header(engine.sr, len(pcm)) + pcm, media_type='audio/wav', headers=headers)


@app.post('/voices', status_code=201, dependencies=[Depends(require_admin)])
def add_voice(name: str = Form(...), transcript: str = Form(''), consent: bool = Form(False), audio: UploadFile = File(...)):
    if not NAME_RE.fullmatch(name): raise HTTPException(400, 'Name: 2-32 characters, lowercase letters, digits and "-", e.g. "anna-zh".')
    if name.startswith('dev-'): raise HTTPException(400, 'Names starting with "dev-" are reserved for local research samples.')
    if not consent: raise HTTPException(400, 'The speaker must agree to the consent statement before the voice can be saved.')
    transcript = ' '.join(transcript.split())
    if not 10 <= len(transcript) <= 400: raise HTTPException(400, 'Write down exactly what was said in the recording (10-400 characters).')
    data = audio.file.read(MAX_UPLOAD + 1)
    if len(data) > MAX_UPLOAD: raise HTTPException(413, f'The audio file is larger than {MAX_UPLOAD // 2**20} MB. Record about 8 seconds.')
    try:
        seconds = engine.add_voice(name, data, transcript, CONSENT)
    except FileExistsError as e:
        raise HTTPException(409, str(e))
    except ValueError as e:
        raise HTTPException(400, str(e))
    return {'name': name, 'seconds': seconds, 'transcript': transcript}


@app.delete('/voices/{name}', dependencies=[Depends(require_admin)])
def delete_voice(name: str):
    if not NAME_RE.fullmatch(name): raise HTTPException(400, 'Invalid voice name.')
    try:
        engine.delete_voice(name)
    except KeyError:
        raise HTTPException(404, f'Unknown voice "{name}".')
    except eng.Busy:
        raise HTTPException(503, BUSY, headers={'Retry-After': '2'})
    except eng.NotReady:
        raise HTTPException(503, 'The voice model is still loading. Try again shortly.', headers={'Retry-After': '10'})
    except OSError as e:
        raise HTTPException(500, f'Could not delete the voice files ({e.__class__.__name__}). Close programs that have them open and try again.')
    return {'deleted': name}


if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host=os.environ.get('CSS_TTS_HOST', '127.0.0.1'), port=int(os.environ.get('CSS_TTS_PORT', '8020')))
