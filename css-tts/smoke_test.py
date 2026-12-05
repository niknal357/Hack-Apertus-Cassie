"""Smoke test against a running server. Usage: python smoke_test.py [http://127.0.0.1:8020]
Starts nothing. Adds and deletes a voice called "smoke-test". Exit code 0 = all passed."""
import io, json, math, os, re, struct, sys, time, urllib.error, urllib.request, uuid
from urllib.parse import unquote

sys.stdout.reconfigure(encoding='utf-8')
URL = (sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:8020').rstrip('/')
failed = []


def call(method, path, body=None, ctype='application/json'):
    data = json.dumps(body).encode() if ctype == 'application/json' and body is not None else body
    headers = {'Content-Type': ctype} if data else {}
    if os.environ.get('CSS_TTS_ADMIN_TOKEN'):  # adding/deleting voices needs it (or CSS_TTS_DEV=1 on the server)
        headers['Authorization'] = 'Bearer ' + os.environ['CSS_TTS_ADMIN_TOKEN']
    req = urllib.request.Request(URL + path, data=data, method=method, headers=headers)
    t = time.time()
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            return r.status, r.headers, r.read(), time.time() - t
    except urllib.error.HTTPError as e:
        return e.code, e.headers, e.read(), time.time() - t


def check(name, ok, info=''):
    print(('PASS ' if ok else 'FAIL ') + name + (f'  ({info})' if info else ''), flush=True)
    if not ok: failed.append(name)


def wav_seconds(b):
    """Valid 16-bit mono PCM wav? -> seconds of audio (counted from the bytes, the header may say 'unknown length')."""
    assert b[:4] == b'RIFF' and b[8:16] == b'WAVEfmt ', 'not a RIFF/WAVE file'
    _, fmt, ch, sr, _, _, bits = struct.unpack('<IHHIIHH', b[16:36])
    assert (fmt, ch, bits) == (1, 1, 16) and b[36:40] == b'data', f'unexpected format {fmt} {ch} {bits}'
    return (len(b) - 44) / 2 / sr, struct.unpack('<I', b[40:44])[0]


def speak_ok(name, body):
    st, h, b, t = call('POST', '/speak', body)
    if st != 200: return check(name, False, f'HTTP {st} {b[:200]!r}')
    spoken = unquote(h.get('X-Spoken-Text', ''))
    try:
        sec, declared = wav_seconds(b)
    except AssertionError as e:
        return check(name, False, str(e))
    # Swiss German at 8-30 characters per second of audio, plus 0.3 s pause per sentence
    check(name, 0.6 < sec and len(spoken) / 30 < sec < len(spoken) / 8 + 3, f'{sec:.1f} s audio for {len(spoken)} chars in {t:.2f} s; spoken: {spoken[:80]}')
    return sec, declared, spoken, b


def error_is(name, status, method, path, body=None, ctype='application/json'):
    st, _, b, _ = call(method, path, body, ctype)
    check(name, st == status, f'HTTP {st}: {b[:160].decode(errors="replace")}')


def multipart(fields, audio):
    k = uuid.uuid4().hex; out = io.BytesIO()
    for n, v in fields.items():
        out.write(f'--{k}\r\nContent-Disposition: form-data; name="{n}"\r\n\r\n{v}\r\n'.encode())
    out.write(f'--{k}\r\nContent-Disposition: form-data; name="audio"; filename="rec.wav"\r\nContent-Type: audio/wav\r\n\r\n'.encode() + audio + f'\r\n--{k}--\r\n'.encode())
    return out.getvalue(), f'multipart/form-data; boundary={k}'


def tone_wav(seconds, sr=16000):
    pcm = b''.join(struct.pack('<h', int(8000 * math.sin(2 * math.pi * 220 * i / sr))) for i in range(int(seconds * sr)))
    return b'RIFF' + struct.pack('<I', 36 + len(pcm)) + b'WAVEfmt ' + struct.pack('<IHHIIHH', 16, 1, 1, sr, sr * 2, 2, 16) + b'data' + struct.pack('<I', len(pcm)) + pcm


# --- health: wait for the model to load
for _ in range(120):
    st, _, b, _ = call('GET', '/health')
    health = json.loads(b) if st == 200 else {}
    if health.get('status') != 'loading': break
    time.sleep(2)
check('/health ready', health.get('status') == 'ready' and health.get('voices'), json.dumps(health))

st, _, b, _ = call('GET', '/sentences'); sents = json.loads(b) if st == 200 else {}
check('/sentences', st == 200 and sents and all({'display', 'spoken', 'placeholders'} <= s.keys() for s in sents.values()), f'{len(sents)} sentences')

# --- speech
key = next((k for k, s in sents.items() if s['placeholders']), next(iter(sents), None))
if key:
    values = {p: 300 for p in sents[key]['placeholders']}
    r = speak_ok(f'/speak sentence "{key}"', {'sentence': key, 'values': values, 'seed': 1})
    if r: check('  sentence spoken text has no digits', not re.search(r'\d', r[2]))
SEED = int(time.time())  # new each run, so the first request is really generated, not served from the cache
r = speak_ok('/speak free text', {'text': 'Ihri Franchise isch 300 Franke. De Sälbschtbehalt isch 10 Prozänt.', 'seed': SEED})
if r: check('  streamed header says "length unknown"', r[1] == 0xFFFFFFFF - 36)
r2 = speak_ok('/speak same request again (cache)', {'text': 'Ihri Franchise isch 300 Franke. De Sälbschtbehalt isch 10 Prozänt.', 'seed': SEED})
if r and r2: check('  repeat gives identical audio', r[3][44:] == r2[3][44:])
r = speak_ok('/speak stream=false', {'text': 'Grüezi mitenand.', 'raw': True, 'stream': False})
if r: check('  buffered header has exact length', r[1] == len(r[3]) - 44)

# --- validation
error_is('text and sentence together -> 400', 400, 'POST', '/speak', {'text': 'a', 'sentence': key})
error_is('neither text nor sentence -> 400', 400, 'POST', '/speak', {})
error_is('empty text -> 400', 400, 'POST', '/speak', {'text': '   '})
error_is('text too long -> 413', 413, 'POST', '/speak', {'text': 'Hallo. ' * 300})
error_is('unknown voice -> 404', 404, 'POST', '/speak', {'text': 'Hallo.', 'voice': 'nobody'})
error_is('unknown sentence -> 404', 404, 'POST', '/speak', {'sentence': 'no_such_key'})
if key and sents[key]['placeholders']:
    error_is('missing sentence values -> 400', 400, 'POST', '/speak', {'sentence': key, 'values': {}})
transcript = 'Grüezi mitenand, das isch en Test vo de Stimm.'
for name, fields, audio, status in (
        ('voice name with path trick -> 400', {'name': '../evil', 'transcript': transcript, 'consent': 'true'}, tone_wav(8), 400),
        ('voice without consent -> 400', {'name': 'smoke-test', 'transcript': transcript}, tone_wav(8), 400),
        ('voice without transcript -> 400', {'name': 'smoke-test', 'transcript': '', 'consent': 'true'}, tone_wav(8), 400),
        ('voice recording 20 s -> 400', {'name': 'smoke-test', 'transcript': transcript, 'consent': 'true'}, tone_wav(20), 400),
        ('voice file not audio -> 400', {'name': 'smoke-test', 'transcript': transcript, 'consent': 'true'}, b'hello' * 100, 400),
        ('voice file too big -> 413', {'name': 'smoke-test', 'transcript': transcript, 'consent': 'true'}, b'\0' * (5 * 2**20 + 10), 413)):
    error_is(name, status, 'POST', '/voices', *multipart(fields, audio))
st = call('DELETE', '/voices/..%2Fvoices')[0]; check('delete with path trick refused', st in (400, 404), f'HTTP {st}')
error_is('delete unknown voice -> 404', 404, 'DELETE', '/voices/no-such-voice')

# --- add and delete a voice (an 8 s tone stands in for a recording; browser webm/opus too if PyAV is here)
audio = tone_wav(8)
try:
    import av, numpy as np
    buf = io.BytesIO()
    with av.open(buf, 'w', format='webm') as f:
        s = f.add_stream('libopus', rate=48000); s.layout = 'mono'
        x = (0.3 * np.sin(2 * np.pi * 220 * np.arange(8 * 48000) / 48000)).astype(np.float32)
        for i in range(0, len(x), 960):
            fr = av.AudioFrame.from_ndarray(x[None, i:i + 960], format='flt', layout='mono'); fr.sample_rate = 48000
            for p in s.encode(fr): f.mux(p)
        for p in s.encode(None): f.mux(p)
    audio, kind = buf.getvalue(), 'webm/opus'
except ImportError:
    kind = 'wav'
call('DELETE', '/voices/smoke-test')
st, _, b, _ = call('POST', '/voices', *multipart({'name': 'smoke-test', 'transcript': transcript, 'consent': 'true'}, audio))
check(f'add voice from {kind}', st == 201 and 7 < json.loads(b).get('seconds', 0) < 9, b[:200].decode(errors='replace'))
error_is('add same voice again -> 409', 409, 'POST', '/voices', *multipart({'name': 'smoke-test', 'transcript': transcript, 'consent': 'true'}, audio))
v = json.loads(call('GET', '/voices')[2])
check('css-be is not the default beside another voice', v['default_voice'] != 'css-be' or v['voices'] == ['css-be'], v['default_voice'])
check('voice listed', 'smoke-test' in json.loads(call('GET', '/voices')[2])['voices'])
check('delete voice', call('DELETE', '/voices/smoke-test')[0] == 200 and 'smoke-test' not in json.loads(call('GET', '/voices')[2])['voices'])

print(f'\n{len(failed)} failed' + (': ' + ', '.join(failed) if failed else ''))
sys.exit(1 if failed else 0)
