"""A/B of voice-cloning engines for the Swiss German read-aloud: same sentences, same reference voices, same seeds.

  python tts_ab.py gen <engine> <css-tts dir> <out dir>   engine: qwen (writes qwen-de and qwen-auto) | chatterbox | voxcpm2
  python tts_ab.py judge <css-tts dir> <out dir>          two Whisper judges, reuses css-tts/eval/evaluate.py
  python tts_ab.py list <out dir>                         group<TAB>path lines for swissness.py
  python tts_ab.py report <out dir> [swissness.csv]

Each engine runs in its own environment (qwen: css-tts/.venv). Sentences and number words come from css-tts/dialect_text.py:
'dialect' is its Zurich German text, 'standard' its Standard German text with the numbers written out.
Reruns skip clips that exist. 'right' in the report means BOTH judges heard it.
"""
import json, os, statistics, sys, time
from pathlib import Path

_calc = lambda bill, ded, part, copay: dict(bill=bill, deductible=ded, deductible_part=part, copay=copay,
                                            you_pay=part + copay, insurer_pays=bill - part - copay)
CASES = [('franchise_explained', {}), ('selbstbehalt_explained', {}), ('how_together', {}),
         ('calculation', _calc(1000, 300, 300, 70)), ('calculation', _calc(3000, 1000, 1000, 200)),
         ('franchise_used_up', {'deductible': 1500}), ('treatment_date', {}), ('ask_previous_costs', {}),
         ('no_recommendation', {}), ('emergency', {})]
TAKES = [('dev-eth-zh', 1), ('dev-eth-zh', 2), ('dev-lu-css', 1)]  # (voice, seed)
PAUSE = 0.3  # seconds between sentences, as in css-tts/engine.py


def read(path):
    return [json.loads(l) for l in open(path, encoding='utf-8')] if os.path.exists(path) else []


def gen(name, css, out):
    sys.path.insert(0, str(css))
    os.environ['CSS_TTS_CACHE'] = '0'  # read when engine is imported
    import numpy as np, soundfile as sf, torch
    import dialect_text as dt, engine

    def by_sentence(one):  # the service speaks sentence by sentence; do the same for engines without that built in
        def speak(text, voice, seed):
            ref = css / 'voices' / voice
            txt = (ref / 'ref.txt').read_text(encoding='utf-8').strip()
            parts, sr = [], None
            for i, s in enumerate(engine.split_sentences(text)):
                x, sr = one(s, ref / 'ref.wav', txt, seed + i)
                parts += [np.asarray(x, np.float32).reshape(-1), np.zeros(int(PAUSE * sr), np.float32)]
            return np.concatenate(parts[:-1]), sr
        return speak

    if name == 'qwen':  # the service's own code path; only the language setting differs
        e = engine.Engine(voices_dir=css / 'voices', cache_dir=out / 'no-cache')
        while e.status == 'loading': time.sleep(1)
        assert e.status == 'ready', e.error

        def qwen(language):
            def speak(text, voice, seed):
                engine.SETTINGS['language'] = language
                return np.frombuffer(b''.join(e.speak(text, voice, seed)[0]), '<i2').astype(np.float32) / 32767, e.sr
            return speak
        variants = {'qwen-de': qwen('German'), 'qwen-auto': qwen('Auto')}
    elif name == 'chatterbox':
        from chatterbox.mtl_tts import ChatterboxMultilingualTTS
        local = os.environ.get('CHATTERBOX_DIR')  # a folder with the weights, when the Hub download is too slow
        m = ChatterboxMultilingualTTS.from_local(Path(local), 'cuda') if local else ChatterboxMultilingualTTS.from_pretrained(device='cuda')

        def one(s, ref, txt, seed):
            torch.manual_seed(seed)
            return m.generate(s, language_id='de', audio_prompt_path=str(ref)).squeeze(0).cpu().numpy(), m.sr
        variants = {'chatterbox': by_sentence(one)}
    elif name == 'voxcpm2':
        from voxcpm import VoxCPM
        m = VoxCPM.from_pretrained(os.environ.get('VOXCPM2_DIR', 'openbmb/VoxCPM2'), load_denoiser=False, optimize=False)  # optimize = torch.compile, which needs a C compiler on Windows

        def one(s, ref, txt, seed):
            torch.manual_seed(seed)  # voxcpm 2.0.3 has no seed argument
            return m.generate(text=s, prompt_wav_path=str(ref), prompt_text=txt, reference_wav_path=str(ref)), m.tts_model.sample_rate
        variants = {'voxcpm2': by_sentence(one)}
    else:
        sys.exit(f'unknown engine {name}')

    with open(out / 'clips.jsonl', 'a', encoding='utf-8') as log:
        for engine_name, speak in variants.items():
            (out / engine_name).mkdir(parents=True, exist_ok=True)
            for i, (key, values) in enumerate(CASES):
                r = dt.render(key, **values)
                for kind, text in (('dialect', r['spoken']), ('standard', dt.prepare(r['display'], dialect=False))):
                    for voice, seed in TAKES:
                        wav = out / engine_name / f'{i:02d}_{key}_{kind}_{voice}_s{seed}.wav'
                        if wav.exists(): continue
                        t = time.perf_counter()
                        x, sr = speak(text, voice, seed)
                        took = time.perf_counter() - t
                        sf.write(wav, x, sr, subtype='PCM_16')
                        rec = dict(engine=engine_name, key=key, kind=kind, voice=voice, seed=seed, display=r['display'], text=text,
                                   wav=wav.as_posix(), sec=round(len(x) / sr, 2), gen_s=round(took, 2), settings=dict(engine.SETTINGS) if name == 'qwen' else None)
                        log.write(json.dumps(rec, ensure_ascii=False) + '\n'); log.flush()
                        print(f'{engine_name} {wav.name} {rec["sec"]} s of audio in {rec["gen_s"]} s', flush=True)


def judge(css, out):
    sys.path.insert(0, str(css / 'eval'))
    import evaluate as ev, numpy as np, scipy.io.wavfile, scipy.signal
    done = {r['wav'] for r in read(out / 'scores.jsonl')}
    todo = [r for r in read(out / 'clips.jsonl') if r['wav'] not in done]
    judges = ev.Judges()
    with open(out / 'scores.jsonl', 'a', encoding='utf-8') as f:
        for r in todo:
            sr, x = scipy.io.wavfile.read(r['wav'])
            r['heard'] = judges.hear(scipy.signal.resample_poly(x.astype(np.float32) / 32767, 16000, sr).astype(np.float32))
            r['score'] = {n: ev.score(r['display'], t) for n, t in r['heard'].items()}
            f.write(json.dumps(r, ensure_ascii=False) + '\n'); f.flush()
            print(r['engine'], Path(r['wav']).name, {n: f'{s["wer"]:.0%}' for n, s in r['score'].items()}, flush=True)


def report(out, swiss_csv=None):
    import csv
    swiss = {r['path']: float(r['swissness']) for r in csv.DictReader(open(swiss_csv, encoding='utf-8'))} if swiss_csv else {}
    groups = {}
    for r in read(out / 'scores.jsonl'): groups.setdefault((r['engine'], r['kind']), []).append(r)
    both = lambda r, k: all(s[k] for s in r['score'].values())
    frac = lambda rs, k: f'{sum(both(r, k) for r in rs)}/{len(rs)}'
    print('| Engine | Text | Clips | All amounts right | Insurance words right | Negation kept | Words that differ (swiss / large judge) '
          '| Swissness (median) | Speed |\n|---|---|---|---|---|---|---|---|---|')
    for (eng, kind), rs in sorted(groups.items()):
        wer = lambda j: statistics.mean(r['score'][j]['wer'] for r in rs)
        sw = [swiss[r['wav']] for r in rs if r['wav'] in swiss]
        print(f'| {eng} | {kind} | {len(rs)} | {frac([r for r in rs if r["score"]["swiss"]["n_amt"]], "amounts")} '
              f'| {frac([r for r in rs if r["score"]["swiss"]["kw"]], "kw_ok")} | {frac([r for r in rs if r["score"]["swiss"]["neg"]], "neg_ok")} '
              f'| {wer("swiss"):.0%} / {wer("large"):.0%} | {f"{statistics.median(sw):.2f}" if sw else "-"} '
              f'| {sum(r["sec"] for r in rs) / sum(r["gen_s"] for r in rs):.1f}x real time |')


if __name__ == '__main__':
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == 'gen': gen(args[0], Path(args[1]), Path(args[2]))
    elif cmd == 'judge': judge(Path(args[0]), Path(args[1]))
    elif cmd == 'list':
        for r in read(Path(args[0]) / 'clips.jsonl'): print(f'AB {r["engine"]}, {r["kind"]} text, voice {r["voice"]}\t{r["wav"]}')
    elif cmd == 'report': report(Path(args[0]), *args[1:2])
    else: sys.exit(__doc__)
