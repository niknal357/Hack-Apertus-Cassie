"""Own copy of the voice model with a steering hook on the talker's residual stream. Run with the css-tts python (read only).

  gen.py vectors OUT.pt                 EmoDB happy-minus-neutral directions per talker layer (same speaker, same sentence)
  gen.py run JOBS.jsonl OUT_DIR         one clip per job line; resumes; writes OUT_DIR/manifest.jsonl
  gen.py acts LIST.jsonl OUT.pt         per-clip activations (round two; directions.py builds the directions from them on CPU)
  gen.py custom LIST.jsonl OUT_DIR      clips from the CustomVoice model with a style instruction (contrast source, round two)
  gen.py speed                          ms per codec step and first-audio time: no hook / hook with zeros / hook steering

A job: {id, de, spoken, dialect, group, seed, cond, layer?, alpha?, vec? ('emodb'|'random'), steer? [[layer, alpha, vec], ...], gen_only?, norm_of?, temperature?, instruct?, ref? (dir with ref.wav+ref.txt)}
The hook adds a static buffer to a layer's output. It is registered BEFORE the first generation, because faster_qwen3_tts captures
the decode step as a CUDA graph on first use: an op present at capture time is replayed for ever, and reading a buffer that is
rewritten in place is how the strength changes afterwards (zeros = off). `speed` also tests a hook added after capture.
Generation follows css-tts/engine.py: same settings, streaming in 12-step chunks, same seeding, same levelling.
"""
import json, os, sys, time
from pathlib import Path

os.environ.setdefault('HF_HUB_OFFLINE', '1')
import numpy as np, soundfile as sf, torch

HERE = Path(__file__).parent
HOME = Path(os.environ.get('EMOTIVE_HOME', '.'))
sys.path.insert(0, str(HERE.parents[1] / 'css-tts'))
import engine as css  # split/level/settings of the live service; importing it loads no model

VOICES = Path(os.environ.get('CSS_VOICES', HERE.parents[1] / 'css-tts' / 'voices'))
LAYERS = (6, 10, 12, 13, 14, 15, 16, 18, 22)  # of 28; round one used 6, 10, 14, 18, 22
EMODB_TEXT = dict(a01='Der Lappen liegt auf dem Eisschrank.', a02='Das will sie am Mittwoch abgeben.', a04='Heute abend könnte ich es ihm sagen.',
                  a05='Das schwarze Stück Papier befindet sich da oben neben dem Holzstück.', a07='In sieben Stunden wird es soweit sein.',
                  b01='Was sind denn das für Tüten, die da unter dem Tisch stehen?', b02='Sie haben es gerade hochgetragen und jetzt gehen sie wieder runter.',
                  b03='An den Wochenenden bin ich jetzt immer nach Hause gefahren und habe Agnes besucht.',
                  b09='Ich will das eben wegbringen und dann mit Karl was trinken gehen.', b10='Die wird auf dem Platz sein, wo wir sie immer hinlegen.')


class Steered:
    def __init__(self, hooks=True):
        from faster_qwen3_tts import FasterQwen3TTS
        free = torch.cuda.mem_get_info()[0] / 2 ** 30
        if free < 4.6: print(f'WARNING only {free:.1f} GB GPU memory free; the model needs about 5', flush=True)
        self.tts = FasterQwen3TTS.from_pretrained(css.MODEL)
        self.layers = self.tts.model.model.talker.model.layers
        H = self.tts.model.model.config.talker_config.hidden_size
        self.buf = {l: torch.zeros(1, 1, H, dtype=torch.bfloat16, device='cuda') for l in LAYERS}   # added at generated frames
        self.bufp = {l: torch.zeros(1, 1, H, dtype=torch.bfloat16, device='cuda') for l in LAYERS}  # added in the prompt pass
        self.grab = None  # dict layer -> list, only while collecting activations (a Python flag: nothing of it lands in the CUDA graph)
        if hooks:
            # a decode step sees one position (this branch is frozen into the CUDA graph), the prompt pass sees many and runs in Python
            for l in LAYERS: self.layers[l].register_forward_hook(lambda m, i, o, l=l: (o[0] + (self.buf[l] if o[0].shape[1] == 1 else self.bufp[l]),) + tuple(o[1:]))
        for l in range(len(self.layers)):
            self.layers[l].register_forward_hook(lambda m, i, o, l=l: self.grab[l].append(o[0].float()) if self.grab is not None else None)
        self.prompts = {}

    def prompt(self, voice):
        """voice: name under VOICES or a folder with ref.wav + ref.txt. Same preparation as engine._prompt."""
        d = Path(voice) if Path(voice).is_dir() else VOICES / voice
        if str(d) not in self.prompts:
            txt = (d / 'ref.txt').read_text(encoding='utf-8').strip()
            a, sr = sf.read(d / 'ref.wav', dtype='float32', always_2d=True)
            a = np.concatenate([a.mean(axis=1), np.zeros(sr // 2, np.float32)])
            self.prompts[str(d)] = (self.tts.model.create_voice_clone_prompt(ref_audio=(a, sr), ref_text=txt), txt)
        return self.prompts[str(d)]

    def steer(self, layer=None, vec=None, gen_only=False):
        """layer + vec, or a dict layer -> vec. gen_only: leave the prompt (text, reference clip) untouched."""
        for b in (*self.buf.values(), *self.bufp.values()): b.zero_()
        for l, v in ({} if layer is None else layer if isinstance(layer, dict) else {layer: vec}).items():
            self.buf[l].copy_(v.to('cuda', torch.bfloat16).view(1, 1, -1))
            if not gen_only: self.bufp[l].copy_(self.buf[l])

    def say(self, text, voice='css-lu', seed=0, temperature=None, instruct=None):
        """-> (audio at 24 kHz, levelled like the service; seconds to first chunk; seconds in total; codec steps)"""
        prompt, txt = self.prompt(voice)
        settings = dict(css.SETTINGS, language='German', **({'temperature': temperature} if temperature else {}), **({'instruct': instruct} if instruct else {}))
        torch.manual_seed(seed)
        t = time.perf_counter(); first = None; parts = []; gain = None; steps = 0
        for chunk, _, timing in self.tts.generate_voice_clone_streaming(text=text, ref_text=txt, voice_clone_prompt=prompt,
                                                                       max_new_tokens=css.token_cap(text), chunk_size=css.CHUNK, **settings):
            if first is None: first = time.perf_counter() - t
            chunk, gain = css.level(chunk, gain) if gain else css.level(chunk, css.level(chunk, 1.0)[1])
            parts.append(chunk)
        x = np.concatenate(parts) if parts else np.zeros(1, np.float32)
        return x, first or 0.0, time.perf_counter() - t, round(len(x) / self.tts.sample_rate * 12.5)

    def activations(self, ref_wav, ref_text, text='Guten Tag, wie kann ich Ihnen helfen?'):
        """Mean residual per layer over the positions that hold the reference audio (the in-context codec frames) -> [28, H]."""
        a, sr = sf.read(ref_wav, dtype='float32')
        vcp = self.tts.model.create_voice_clone_prompt(ref_audio=(a, sr), ref_text=ref_text)
        m, talker, config, tie, tam, tth, tpe, ref_codes = self.tts._prepare_generation(text=text, language='German', ref_text=ref_text, voice_clone_prompt=vcp)
        n = ref_codes.shape[0]
        self.grab = {l: [] for l in range(len(self.layers))}
        with torch.inference_mode():
            talker.forward(inputs_embeds=tie, attention_mask=tam, use_cache=True, output_hidden_states=True, return_dict=True,
                           trailing_text_hidden=tth, tts_pad_embed=tpe, generation_step=None, past_hidden=None, past_key_values=None)
        g, self.grab = self.grab, None
        return torch.stack([g[l][0][0, -n:].mean(0) for l in range(len(self.layers))]).cpu()


def vectors(out):
    """Happy minus neutral, averaged over all (speaker, sentence) pairs EmoDB has in both. Speaker and words cancel within a pair."""
    wavs = {p.stem: p for p in (HOME / 'data' / 'emodb' / 'wav').glob('*.wav')}
    pairs = []
    for k in sorted(wavs):
        if k[5] != 'F': continue
        neutral = sorted(n for n in wavs if n[:5] == k[:5] and n[5] == 'N')
        if neutral: pairs.append((k, neutral[0]))
    pairs = list({(h[:5]): (h, n) for h, n in pairs}.values())  # one pair per speaker and sentence
    s = Steered(); s.steer()
    diffs, norms = [], []
    for h, n in pairs:
        a, b = (s.activations(wavs[k], EMODB_TEXT[k[2:5]]) for k in (h, n))
        diffs.append(a - b); norms.append(b.norm(dim=-1))
        print(h, n, [round(float((a - b).norm(dim=-1)[l]), 1) for l in LAYERS], flush=True)
    d = torch.stack(diffs)
    v = d.mean(0)
    # how consistent the pairs are: cosine of each pair's difference with the mean of the OTHER pairs (leave one out)
    loo = [float(torch.nn.functional.cosine_similarity(d[i], (d.sum(0) - d[i]) / (len(d) - 1), dim=-1)[l]) for l in LAYERS for i in range(len(d))]
    info = {'pairs': len(pairs), 'speakers': len({h[:2] for h, _ in pairs}),
            'layers': {l: {'norm_v': float(v[l].norm()), 'norm_h': float(torch.stack(norms).mean(0)[l]),
                           'loo_cos': float(np.mean(loo[i * len(d):(i + 1) * len(d)]))} for i, l in enumerate(LAYERS)}}
    torch.save({'v': v, 'info': info}, out)
    print(json.dumps(info, indent=1))


def acts(list_path, out):
    """Per-clip activations for a list of JSON lines {key, wav, text} -> {keys, a: [n, 28, H] float16}. Directions are built from these on CPU (directions.py)."""
    items = [json.loads(l) for l in open(list_path, encoding='utf-8')]
    s = Steered(); s.steer()
    a = torch.stack([s.activations(i['wav'], i['text']) for i in items]).half()
    torch.save({'keys': [i['key'] for i in items], 'a': a}, out); print(a.shape, flush=True)


def custom(list_path, out):
    """Contrast source: the instruction-following CustomVoice model speaks each JSON line {key, speaker, text, instruct, seed} -> OUT/key.wav."""
    from faster_qwen3_tts import FasterQwen3TTS
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    tts = FasterQwen3TTS.from_pretrained('Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice')
    for i in (json.loads(l) for l in open(list_path, encoding='utf-8')):
        if (out / f'{i["key"]}.wav').exists(): continue
        torch.manual_seed(i['seed'])
        a, sr = tts.generate_custom_voice(text=i['text'], speaker=i['speaker'], language='German', instruct=i['instruct'], max_new_tokens=css.token_cap(i['text']))
        sf.write(out / f'{i["key"]}.wav', a[0], sr, subtype='PCM_16'); print(i['key'], f'{len(a[0]) / sr:.1f}s', flush=True)


def run(jobs_path, out):
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    jobs = [json.loads(l) for l in open(jobs_path, encoding='utf-8')]
    man = out / 'manifest.jsonl'
    done = {json.loads(l)['file'] for l in open(man, encoding='utf-8')} if man.exists() else set()
    s = Steered()
    V = torch.load(HOME / 'vec' / 'emodb.pt')['v'] if (HOME / 'vec' / 'emodb.pt').exists() else None
    extra = {p.stem: torch.load(p)['v'] for p in (HOME / 'vec').glob('*.pt')} if (HOME / 'vec').exists() else {}
    s.steer(); s.say('Grüezi.')  # captures the CUDA graphs
    with open(man, 'a', encoding='utf-8') as f:
        for j in jobs:
            name = f'{j["cond"]}__{j["id"]}_s{j["seed"]}.wav'
            if name in done: continue
            spec = j.get('steer') or ([[j['layer'], j['alpha'], j.get('vec', 'emodb')]] if j.get('layer') is not None else [])
            add = {}
            for l, a, vn in spec:  # round two: [[layer, alpha, vector name], ...]; several layers at once are allowed
                base = extra[j.get('norm_of', 'emodb')][l]
                if vn == 'random':  # random direction with the norm of the real one (norm_of); the same one for every clip of a layer
                    g = torch.Generator().manual_seed(1000 + l); r = torch.randn(base.shape, generator=g); v = r / r.norm() * base.norm()
                else: v = extra[vn][l]
                add[l] = a * v
            s.steer(add, gen_only=j.get('gen_only', False))
            x, first, total, steps = s.say(j['spoken'], j.get('ref', 'css-lu'), j['seed'], j.get('temperature'), j.get('instruct'))
            sf.write(out / name, x, 24000, subtype='PCM_16')
            f.write(json.dumps(dict(j, file=name, ttfa=round(first, 3), gen_s=round(total, 3), sec=round(len(x) / 24000, 2)), ensure_ascii=False) + '\n'); f.flush()
            print(name, f'{len(x) / 24000:.1f}s in {total:.2f}s', flush=True)


def speed():
    text = 'Zäme git das en Selbstbehalt vo drühundertsibezg Franke, während d Chrankekasse sächshundertdrissg Franke zahlt.'
    res = {}
    for mode in ('no_hook', 'hook'):
        s = Steered(hooks=mode == 'hook'); s.steer(); s.say('Grüezi.')
        v = torch.load(HOME / 'vec' / 'emodb.pt')['v']

        def bench(tag):
            r = [s.say(text, seed=i) for i in range(1, 9)]
            res[tag] = dict(ttfa=float(np.median([a[1] for a in r])), s_per_s_audio=float(np.median([a[2] / (len(a[0]) / 24000) for a in r])),
                            sec=float(np.mean([len(a[0]) / 24000 for a in r])))
            return [a[0] for a in r]
        if mode == 'no_hook':
            ref = bench('no_hook')
            # a hook added AFTER the graph was captured: is it ignored by the replay?
            h = s.layers[14].register_forward_hook(lambda m, i, o: (o[0] + (8 * v[14]).to('cuda', torch.bfloat16).view(1, 1, -1),) + tuple(o[1:]))
            late = [s.say(text, seed=i)[0] for i in range(1, 4)]
            res['late_hook_changes_audio'] = [not (len(a) == len(b) and np.allclose(a, b)) for a, b in zip(late, ref)]
            h.remove()
        else:
            zero = bench('hook_zero')
            res['hook_zero_same_audio_as_no_hook'] = [bool(len(a) == len(b) and np.allclose(a, b)) for a, b in zip(zero, ref)]
            s.steer(14, 4 * v[14]); on = bench('hook_steer')
            res['hook_steer_changes_audio'] = [not (len(a) == len(b) and np.allclose(a, b)) for a, b in zip(on, zero)]
            s.steer(); again = [s.say(text, seed=i)[0] for i in range(1, 4)]
            res['hook_back_to_zero_same_as_before'] = [bool(len(a) == len(b) and np.allclose(a, b)) for a, b in zip(again, zero)]
        del s; torch.cuda.empty_cache()
    json.dump(res, open(HERE / 'results' / 'speed.json', 'w'), indent=1)
    print(json.dumps(res, indent=1))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    {'vectors': vectors, 'acts': acts, 'custom': custom, 'run': run, 'speed': speed}[sys.argv[1]](*sys.argv[2:])
