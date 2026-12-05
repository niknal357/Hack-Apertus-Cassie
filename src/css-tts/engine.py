"""Swiss German read-aloud engine: Qwen3-TTS copies voice and accent from voices/<name>/ref.wav + ref.txt (its exact transcript).

speak() yields 16-bit mono PCM chunks so playback can start before the whole answer is generated.
CSS_TTS_FAKE=1 replaces the model with a tone generator (tests without a GPU).
"""
import hashlib, io, itertools, json, os, queue, re, shutil, struct, threading, time
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
MODEL = os.environ.get('CSS_TTS_MODEL', 'Qwen/Qwen3-TTS-12Hz-1.7B-Base')
FAKE = os.environ.get('CSS_TTS_FAKE') == '1'
CACHE = os.environ.get('CSS_TTS_CACHE', '1') == '1'
WAIT = float(os.environ.get('CSS_TTS_WAIT', '8'))  # seconds a request may wait for the GPU before "busy"; a caller is on the line
MAX_QUEUE = int(os.environ.get('CSS_TTS_MAX_QUEUE', '4'))  # requests that may wait at once; more get "busy" at once
MAX_CACHE_FILES = int(os.environ.get('CSS_TTS_MAX_CACHE_FILES', '500'))  # cached clips kept on disk; the oldest go first
SR = 24000           # model output rate; uploaded references are stored at this rate too
PAUSE = 0.3          # seconds of silence between sentences
CHUNK = 12           # codec steps per streamed chunk (12 = 1 s of audio)
MAX_TOKENS = 400     # hard cap per sentence: 12 steps per second, so 33 s; stops a runaway generation
MAX_REF_S, MIN_REF_S = 15.0, 3.0
LANGUAGE = {'de': 'German', 'en': 'English', 'fr': 'French', 'it': 'Italian'}  # Swiss German is 'German' too: the accent comes from the recording
SETTINGS = dict(temperature=0.9, top_k=50, repetition_penalty=1.05)


class Busy(Exception): pass
class NotReady(Exception): pass
class TooLong(Exception): pass


def split_sentences(text):
    """Sentences, and very long ones cut at a comma: long inputs make the model ramble or repeat."""
    out = []
    for s in re.split(r'(?<=[.!?])\s+', text.strip()):
        while len(s) > 200 and ', ' in s[:200]:
            i = s.rindex(', ', 0, 200) + 1
            out.append(s[:i]); s = s[i:].strip()
        if s: out.append(s)
    return out


def token_cap(sentence):
    return min(MAX_TOKENS, int(36 + 1.5 * len(sentence)))  # ~1.5 steps per character is slow speech plus 3 s


def pcm16(x):
    return (np.clip(np.asarray(x, dtype=np.float32).reshape(-1), -1, 1) * 32767).astype('<i2').tobytes()


LEVEL = 0.12  # target loudness (RMS of the loudest 0.1 s); the model sometimes fades to a whisper inside a long sentence


def level(x, gain, up=True):
    """-> (chunk at the target loudness, new gain). The gain glides from the previous chunk's, so there is no jump.
    up=False: the gain may only go down (a sentence's last chunk is often only breath and codec hiss after the words)."""
    x = np.asarray(x, dtype=np.float32).reshape(-1)
    n = SR // 10
    loud = max((float(np.sqrt((x[i:i + n] ** 2).mean())) for i in range(0, max(len(x) - n // 2, 1), n)), default=0.0)
    new = gain if loud < 0.003 else min(max(LEVEL / loud, 0.5), 12.0 if up else gain)  # silence keeps the old gain; never boost more than 12x (noise)
    ramp = np.linspace(gain, new, min(len(x), SR // 4 if new >= gain else SR // 50), dtype=np.float32)  # turn down fast, or the returning voice clips
    return np.concatenate([x[:len(ramp)] * ramp, x[len(ramp):] * new]), new


def wav_header(sr, n_bytes=None):
    """n_bytes=None: length unknown while streaming, so the sizes say 'until end of file'."""
    n = 0xFFFFFFFF - 36 if n_bytes is None else n_bytes
    return (b'RIFF' + struct.pack('<I', n + 36) + b'WAVEfmt ' + struct.pack('<IHHIIHH', 16, 1, 1, sr, sr * 2, 2, 16)
            + b'data' + struct.pack('<I', n))


def decode_audio(data):
    """Any browser recording (webm/opus, ogg, mp4, wav) -> mono float32 at SR, via PyAV (bundles ffmpeg)."""
    import av
    try:
        with av.open(io.BytesIO(data)) as f:
            if not set(f.format.name.split(',')) & {'wav', 'webm', 'matroska', 'ogg', 'mp4', 'mov', 'mp3', 'flac'}:
                raise ValueError(f.format.name)
            rs = av.AudioResampler(format='flt', layout='mono', rate=SR)
            parts, n = [], 0
            for fr in itertools.chain(f.decode(audio=0), [None]):
                for r in rs.resample(fr):
                    parts.append(r.to_ndarray().reshape(-1)); n += len(parts[-1])
                if n > 60 * SR: raise TooLong()  # a few MB of compressed silence would otherwise decode to gigabytes
    except TooLong:
        raise ValueError(f'The recording is longer than a minute; the model needs about 8 s (at most {MAX_REF_S:.0f} s).')
    except (av.FFmpegError, IndexError, ValueError) as e:
        raise ValueError(f'Could not read the audio file ({e.__class__.__name__}). Send wav, webm, ogg or mp4 audio.')
    if not parts: raise ValueError('The audio file contains no sound.')
    return np.concatenate(parts).astype(np.float32)


def trim_and_level(x):
    """Cut the silence before and after speaking (mic recordings have plenty) and bring the peak to 0.9."""
    peak = float(np.abs(x).max()) if len(x) else 0.0
    if peak < 0.01: raise ValueError('The recording is silent. Check that the right microphone is selected and allowed.')
    loud = np.flatnonzero(np.abs(x) > 0.08 * peak)
    x = x[max(0, loud[0] - int(0.15 * SR)):loud[-1] + int(0.25 * SR)]
    return x * (0.9 / peak)


class Engine:
    def __init__(self, voices_dir=HERE / 'voices', cache_dir=HERE / 'cache'):
        self.voices_dir, self.cache_dir = Path(voices_dir), Path(cache_dir)
        self.voices_dir.mkdir(exist_ok=True)
        self.status, self.error, self.load_seconds, self.sr = 'loading', None, None, SR
        self.gpu = threading.Lock()   # one generation at a time
        self.waiting, self._wlock = 0, threading.Lock()  # requests waiting for the GPU (at most MAX_QUEUE)
        self.jobs = queue.Queue()     # all model work runs on one thread (CUDA graphs are captured there)
        self.prompts = {}             # (voice, fingerprint) -> precomputed clone prompt
        threading.Thread(target=self._worker, daemon=True).start()

    # ---- voices ----
    def voices(self):
        return sorted(p.name for p in self.voices_dir.iterdir() if (p / 'ref.wav').is_file() and (p / 'ref.txt').is_file())

    def _voice(self, name):
        if name not in self.voices(): raise KeyError(name)
        d = self.voices_dir / name
        txt = (d / 'ref.txt').read_text(encoding='utf-8').strip()
        return d, txt, hashlib.sha256((d / 'ref.wav').read_bytes() + txt.encode()).hexdigest()[:16]

    def add_voice(self, name, audio_bytes, transcript, consent_text):
        """name must already be validated (safe characters) by the caller."""
        if (self.voices_dir / name).exists(): raise FileExistsError(f'A voice called "{name}" already exists. Delete it first or pick another name.')
        x = trim_and_level(decode_audio(audio_bytes)); sec = len(x) / SR
        if sec > MAX_REF_S:
            raise ValueError(f'The recording has {sec:.1f} s of speech; the model needs about 8 s (at most {MAX_REF_S:.0f} s). '
                             'Read only the one sentence, then stop. Long references make the model repeat parts of them.')
        if sec < MIN_REF_S: raise ValueError(f'The recording has only {sec:.1f} s of speech; read the whole sentence (about 8 s).')
        import soundfile as sf
        tmp = self.voices_dir / f'.{name}.tmp'
        shutil.rmtree(tmp, ignore_errors=True); tmp.mkdir()
        sf.write(tmp / 'ref.wav', x, SR, subtype='PCM_16')
        (tmp / 'ref.txt').write_text(transcript.strip(), encoding='utf-8')
        (tmp / 'consent.txt').write_text(f'{datetime.now(timezone.utc).isoformat(timespec="seconds")}\n{consent_text}\n', encoding='utf-8')
        tmp.rename(self.voices_dir / name)
        return round(sec, 1)

    def delete_voice(self, name):
        if name not in self.voices(): raise KeyError(name)
        if self.status == 'loading': raise NotReady('The voice model is still loading.')
        if not self._acquire_gpu(): raise Busy()  # never pull a voice out from under a running answer
        try:
            shutil.rmtree(self.voices_dir / name)
            shutil.rmtree(self.cache_dir / name, ignore_errors=True)  # clips spoken in that voice go with it
        finally:
            self.gpu.release()
        self.prompts = {k: v for k, v in self.prompts.items() if k[0] != name}

    def _acquire_gpu(self):
        """Take the GPU lock. Waits at most WAIT seconds, and only if fewer than MAX_QUEUE others wait already:
        a full queue answers "busy" at once instead of letting callers hang."""
        if self.gpu.acquire(blocking=False): return True
        with self._wlock:
            if self.waiting >= MAX_QUEUE: return False
            self.waiting += 1
        try:
            return self.gpu.acquire(timeout=WAIT)
        finally:
            with self._wlock: self.waiting -= 1

    def _prune_cache(self, keep=None):
        """At most MAX_CACHE_FILES clips in the cache: the least recently used go first (a hit touches its file)."""
        try:
            files = sorted(self.cache_dir.glob('*/*.pcm'), key=lambda f: f.stat().st_mtime)
        except OSError:  # a file vanished while sorting (another prune, a voice deleted): next time
            return
        for f in files[:max(0, len(files) - MAX_CACHE_FILES)]:
            if f != keep: f.unlink(missing_ok=True)

    # ---- model thread ----
    def _worker(self):
        t = time.time()
        try:
            self._load()
            self.status, self.load_seconds = 'ready', round(time.time() - t, 1)
        except Exception as e:  # keep the server up so /health can say what went wrong
            self.status, self.error = 'error', f'{e.__class__.__name__}: {e}'
            return
        while True:
            self.jobs.get()()

    def _load(self):
        if FAKE:
            time.sleep(0.5); return
        import torch
        from faster_qwen3_tts import FasterQwen3TTS
        self.torch = torch
        self.tts = FasterQwen3TTS.from_pretrained(MODEL)
        self.sr = self.tts.sample_rate
        vs = self.voices()
        for v in vs:  # precompute clone prompts, and the first voice captures the CUDA graphs
            self._prompt(v)
        if vs:
            for _ in self._generate('Grüezi.', vs[0], 0, threading.Event()): pass

    def _prompt(self, name, lang='de'):
        d, txt, fp = self._voice(name)
        if (name, fp) not in self.prompts:
            import soundfile as sf
            a, sr = sf.read(d / 'ref.wav', dtype='float32', always_2d=True)
            a = np.concatenate([a.mean(axis=1), np.zeros(sr // 2, np.float32)])  # 0.5 s silence so the last phoneme doesn't bleed in (library default)
            self.prompts[(name, fp)] = self.tts.model.create_voice_clone_prompt(ref_audio=(a, sr), ref_text=txt)
        prompt = self.prompts[(name, fp)]
        if lang == 'fr':  # the voice alone, without the Swiss German sentence of the recording: French amounts were understood more often (one-off test, not kept)
            prompt = [replace(p, ref_code=None, ref_text=None, x_vector_only_mode=True, icl_mode=False) for p in prompt]
        return prompt, txt

    def _generate(self, sentence, voice, seed, cancel, lang='de'):
        if FAKE:  # a tone as long as slow speech would be, delivered in 1 s chunks at ~3x real time
            n = int(SR * 0.07 * len(sentence)); t = np.arange(n) / SR
            x = 0.2 * np.sin(2 * np.pi * 440 * t)
            for i in range(0, n, SR):
                if cancel.is_set(): return
                time.sleep(0.3); yield x[i:i + SR], i + SR >= n
            return
        prompt, txt = self._prompt(voice, lang)
        if seed is not None: self.torch.manual_seed(seed)
        for chunk, _, timing in self.tts.generate_voice_clone_streaming(
                text=sentence, ref_text=txt, voice_clone_prompt=prompt, max_new_tokens=token_cap(sentence), chunk_size=CHUNK,
                language=LANGUAGE[lang], **SETTINGS):
            if cancel.is_set(): return
            yield chunk, timing['is_final']  # is_final: the short remainder after the last full chunk

    # ---- public ----
    def speak(self, text, voice, seed=None, lang='de'):
        """-> (iterator of PCM16 bytes at self.sr, total byte count or None if not known yet). Raises KeyError, NotReady, Busy."""
        sentences = split_sentences(text)
        if not sentences: raise ValueError('Nothing to say.')
        use_cache = CACHE and seed is not None  # without a seed every take differs, so a bad one must not stick

        def cached():
            _, _, fp = self._voice(voice)
            key = hashlib.sha256(json.dumps([MODEL, FAKE, fp, sentences, seed, PAUSE, {'language': LANGUAGE[lang], **SETTINGS}, LEVEL, 'tail-no-boost'], ensure_ascii=False).encode()).hexdigest()
            hit = self.cache_dir / voice / f'{key}.pcm'
            if not (use_cache and hit.is_file()): return hit, None
            try: os.utime(hit)  # recently used: the cache cap removes it last
            except OSError: pass

            def read():
                with open(hit, 'rb') as f:
                    while b := f.read(1 << 16): yield b
            return hit, (read(), hit.stat().st_size)
        hit, found = cached()
        if found: return found
        if self.status != 'ready': raise NotReady(self.error or 'The voice model is still loading.')
        if not self._acquire_gpu(): raise Busy()
        try:  # while we waited, the same answer may have been generated, or the voice replaced
            hit, found = cached()
        except BaseException:
            self.gpu.release(); raise
        if found:
            self.gpu.release(); return found
        out, cancel = queue.Queue(), threading.Event()

        def job():
            try:
                gain = None
                for i, s in enumerate(sentences):
                    if i: out.put(pcm16(np.zeros(int(PAUSE * self.sr))))
                    for j, (chunk, final) in enumerate(self._generate(s, voice, None if seed is None else seed + i, cancel, lang)):
                        up = j == 0 or not final  # a last chunk after speech must not lift the tail's hiss up to 12x
                        chunk, gain = level(chunk, gain, up) if gain else level(chunk, level(chunk, 1.0)[1])  # first chunk: no glide in
                        out.put(pcm16(chunk))
                    if cancel.is_set(): break
                out.put(None)
            except Exception as e:
                out.put(e)
            finally:
                self.gpu.release()
        self.jobs.put(job)

        def stream():
            tmp = hit.with_suffix(f'.{threading.get_ident()}.part') if use_cache else None
            f = None
            try:
                if tmp: hit.parent.mkdir(parents=True, exist_ok=True); f = open(tmp, 'wb')
                while (b := out.get()) is not None:
                    if isinstance(b, Exception): raise b
                    if f: f.write(b)
                    yield b
                if f and f.tell():  # only complete, non-empty answers go into the cache
                    f.close(); f = None
                    try: tmp.replace(hit)
                    except OSError: pass  # Windows: someone is reading the same clip right now; keep theirs
                    else: self._prune_cache(keep=hit)
            finally:
                cancel.set()  # client gone or error: the model thread stops at the next chunk
                if f: f.close()
                if tmp: tmp.unlink(missing_ok=True)
        return stream(), None


if __name__ == '__main__':  # self-check of the levelling: a chunk 20 dB too quiet comes out at the level of a normal one
    t = np.sin(np.arange(SR) * 0.1).astype(np.float32)
    a, g = level(0.2 * t, 1.0); b, g = level(0.02 * t, g)
    rms = lambda x: float(np.sqrt((x ** 2).mean()))
    assert abs(rms(a[SR // 2:]) - rms(b[SR // 2:])) < 0.01, (rms(a), rms(b))
    assert level(np.zeros(SR, np.float32), 3.0)[1] == 3.0 and level(1e-4 * t, 1.0)[1] == 1.0  # silence is not blown up
    assert level(0.005 * t, 0.8, up=False)[1] == 0.8 and level(0.5 * t, 0.8, up=False)[1] < 0.8  # a tail is not lifted, but may be turned down
    print('OK')
