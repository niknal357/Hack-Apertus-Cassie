"""Run: python test_server.py  (plain asserts, prints OK). No GPU: CSS_TTS_FAKE=1 plays a tone instead of the model.
Checks the voice admin token, the busy answer (short wait, bounded queue) and the cache cap. Needs fastapi and numpy."""
import os
import sys
import tempfile
import threading
import time
from pathlib import Path
from urllib.parse import unquote

os.environ['CSS_TTS_FAKE'] = '1'  # before the imports: engine reads it once
for k in ('CSS_TTS_VOICE', 'CSS_TTS_WAIT', 'CSS_TTS_MAX_QUEUE', 'CSS_TTS_MAX_CACHE_FILES', 'CSS_TTS_ADMIN_TOKEN', 'CSS_TTS_DEV'):
    os.environ.pop(k, None)
sys.path.insert(0, str(Path(__file__).parent))
sys.stdout.reconfigure(encoding='utf-8')

from fastapi import HTTPException  # noqa: E402
from pydantic import ValidationError  # noqa: E402

import engine as eng  # noqa: E402
import server  # noqa: E402

tmp = Path(tempfile.mkdtemp(prefix='css-tts-test-'))
server.engine = e = eng.Engine(voices_dir=tmp / 'voices', cache_dir=tmp / 'cache')  # never the real voices/ or cache/
(tmp / 'voices' / 'dev-x').mkdir()
(tmp / 'voices' / 'dev-x' / 'ref.wav').write_bytes(b'not audio, only hashed')
(tmp / 'voices' / 'dev-x' / 'ref.txt').write_text('Grüezi mitenand.', encoding='utf-8')
t0 = time.time()
while e.status != 'ready':
    assert time.time() - t0 < 10, e.status
    time.sleep(0.05)


def status_of(fn, *a, **k):
    try:
        fn(*a, **k)
    except HTTPException as x:
        return x.status_code, x.headers or {}
    return 200, {}


# ---- defaults: a caller is on the line, so a busy GPU answers soon
assert eng.WAIT == 8 and eng.MAX_QUEUE == 4 and eng.MAX_CACHE_FILES == 500, (eng.WAIT, eng.MAX_QUEUE, eng.MAX_CACHE_FILES)
assert "os.environ.get('CSS_TTS_HOST', '127.0.0.1')" in Path(server.__file__).read_text(encoding='utf-8')  # local only by default

def add_voice_dir(name):
    (tmp / 'voices' / name).mkdir()
    (tmp / 'voices' / name / 'ref.wav').write_bytes(b'not audio')
    (tmp / 'voices' / name / 'ref.txt').write_text('Grüezi.', encoding='utf-8')
    return tmp / 'voices' / name


# ---- default voice: pinned css-lu (or CSS_TTS_VOICE), never whichever installed folder sorts first
add_voice_dir('css-be')
assert server.default_voice() is None and server.default_voice('it') is None  # css-lu missing: no guessing
try:
    server.speak(server.SpeakRequest(text='Grüezi.', stream=False))
    raise AssertionError('spoke without the pinned default voice')
except HTTPException as x:
    assert x.status_code == 404 and '"css-lu"' in x.detail and 'CSS_TTS_VOICE' in x.detail, x.detail
assert server.speak(server.SpeakRequest(text='Grüezi.', voice='css-be', stream=False)).status_code == 200
add_voice_dir('anna-zh')
add_voice_dir('css-lu')
assert server.default_voice() == 'css-lu'  # anna-zh sorts first and still does not take over
os.environ['CSS_TTS_VOICE'] = 'css-be'
assert server.default_voice() == 'css-be'
os.environ['CSS_TTS_VOICE'] = 'nope'  # a default that is not installed: none, not css-lu after all
assert server.default_voice() is None
os.environ['CSS_TTS_VOICE'] = ''  # empty counts as unset
assert server.default_voice() == 'css-lu'
os.environ.pop('CSS_TTS_VOICE')

# ---- language switch: Italian text gets Italian number words and the Italian voice, German never gets that voice
assert server.default_voice('it') == 'css-lu'  # no Italian voice installed: the default one
it = add_voice_dir('it-synth')
assert server.default_voice('it') == 'it-synth' and server.default_voice('de') == server.default_voice() == 'css-lu'
r = server.speak(server.SpeakRequest(text='Paga CHF 45.80.', lang='it', stream=False))
assert r.headers['content-language'] == 'it' and r.headers['x-spoken-text'] == 'Paga%20quarantacinque%20franchi%20e%20ottanta%20centesimi.', r.headers
import shutil  # noqa: E402
shutil.rmtree(it)

# ---- a normaliser bug reads the raw text instead of a 500 (two 500s switch the voice off for every caller)
real_prepare, server.dialect_text.prepare = server.dialect_text.prepare, lambda *a: int(' ')
try:
    r = server.speak(server.SpeakRequest(text=' Tel. 058 277 11 11 ', stream=False))
    assert r.status_code == 200 and r.headers['x-spoken-text'] == 'Tel.%20058%20277%2011%2011', r.headers
finally:
    server.dialect_text.prepare = real_prepare
# ---- a dialect's number table: its words in the spoken text; a malformed one is refused before any speech (FastAPI: 422)
TABLE = {'ones': 'null eis zwei drei vier fünf säggs sibe acht nüün zäh elf zwölf dreizäh vierzäh fufzäh sächzäh sibzäh achtzäh nünzäh'.split(),
         'tens': 'zwanzig drissig vierzig fufzig sächzig sibzig achzig nünzig'.split(),
         'compound': 'eine zweie dreie viere fünfe säggse sibene achte nüne'.split(), 'before_vowel': 'n', 'hundred': 'hundert', 'thousand': 'tuusig'}
r = server.speak(server.SpeakRequest(text='CHF 12.50 bis 31.12.2026', numbers=TABLE, stream=False))
assert unquote(r.headers['x-spoken-text']) == 'zwölf Franke fufzig bis einedrissigschte Dezämber zweituusigsäggsezwanzig', r.headers
for bad in ({**TABLE, 'ones': TABLE['ones'][:19]}, {**TABLE, 'tens': [*TABLE['tens'][:7], 5]}, {**TABLE, 'compound': [''] * 9},
            {k: v for k, v in TABLE.items() if k != 'hundred'}, {**TABLE, 'thousand': 'x' * 41}, {**TABLE, 'ones': ['5. Achtung', *TABLE['ones'][1:]]}):
    try:
        server.SpeakRequest(text='370 Franke', numbers=bad)
        raise AssertionError(bad)
    except ValidationError:
        pass

# ---- admin token on POST /voices and DELETE /voices/{name}
for route in server.app.routes:
    if getattr(route, 'path', '') in ('/voices', '/voices/{name}') and route.methods & {'POST', 'DELETE'}:
        assert any(d.dependency is server.require_admin for d in route.dependencies), route.path

assert status_of(server.require_admin, None)[0] == 403                       # no token configured: off
assert status_of(server.require_admin, 'Bearer anything')[0] == 403
os.environ['CSS_TTS_DEV'] = '1'
assert status_of(server.require_admin, None)[0] == 200                       # developer machine: open
os.environ['CSS_TTS_ADMIN_TOKEN'] = 's3cret-token'
assert status_of(server.require_admin, None)[0] == 401                       # a token always wins over dev mode
assert status_of(server.require_admin, 'Bearer wrong')[0] == 401
assert status_of(server.require_admin, 'Basic s3cret-token')[0] == 401
assert status_of(server.require_admin, 'Bearer s3cret-token')[0] == 200
assert status_of(server.require_admin, 'bearer  s3cret-token ')[0] == 200
os.environ.pop('CSS_TTS_DEV')
assert status_of(server.require_admin, 'Bearer s3cret-token')[0] == 200
os.environ.pop('CSS_TTS_ADMIN_TOKEN')

# ---- busy: 503 with Retry-After 2, after a short wait, and at once when the queue is full
eng.WAIT, eng.MAX_QUEUE = 0.3, 1
assert e.gpu.acquire(timeout=1)  # an answer is being generated
try:
    t = time.time()
    code, headers = status_of(server.speak, server.SpeakRequest(text='Grüezi.', voice='dev-x'))
    assert code == 503 and headers.get('Retry-After') == '2', (code, headers)
    assert 0.25 < time.time() - t < 2, time.time() - t
    eng.WAIT = 3
    waiter = threading.Thread(target=lambda: e._acquire_gpu() and e.gpu.release())  # takes the only queue place
    waiter.start()
    t0 = time.time()
    while e.waiting < 1:
        assert time.time() - t0 < 2
        time.sleep(0.01)
    t = time.time()
    code, headers = status_of(server.speak, server.SpeakRequest(text='Grüezi.', voice='dev-x'))
    assert code == 503 and headers.get('Retry-After') == '2' and time.time() - t < 0.5, (code, time.time() - t)
    os.environ['CSS_TTS_DEV'] = '1'
    code, headers = status_of(server.delete_voice, 'dev-x')
    assert code == 503 and headers.get('Retry-After') == '2', code
    os.environ.pop('CSS_TTS_DEV')
finally:
    e.gpu.release()
waiter.join(5)
assert e.waiting == 0 and (tmp / 'voices' / 'dev-x').is_dir()
eng.WAIT, eng.MAX_QUEUE = 8, 4

# ---- cache cap: oldest clips go first, a hit counts as recent
eng.MAX_CACHE_FILES = 3


def say(seed):
    chunks, _ = e.speak('Hallo.', 'dev-x', seed)
    return b''.join(chunks)


def cached():
    return sorted((tmp / 'cache' / 'dev-x').glob('*.pcm'), key=lambda f: f.stat().st_mtime)


for s in range(3):
    say(s)
    time.sleep(0.02)
assert len(cached()) == 3
oldest = cached()[0]
os.utime(oldest, (time.time() - 100, time.time() - 100))
second = cached()[1]
say(0)                                    # seed 0 is the oldest file: a hit touches it, so it is kept
assert oldest.exists() and cached()[-1] == oldest
say(3)                                    # a fourth clip: the least recently used one goes
files = cached()
assert len(files) == 3 and not second.exists() and oldest.exists(), files
assert not list((tmp / 'cache').rglob('*.part'))

print('OK')
