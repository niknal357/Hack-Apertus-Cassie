"""Transcribes manifests/<set>.jsonl with one local open-weight speech model, greedy or the model card's default decoding, language = German.
Run from bench/: ../venv-asr/Scripts/python.exe run_others.py <model> <set> [<set>...]   (model = a key of MODELS)
Writes out/<set>/<model>.jsonl {id,text,sec} once the whole set is done; a clip that crashes gets an empty text and is printed as CRASH."""
import os,sys,json,time,subprocess
import torch,soundfile as sf
os.add_dll_directory(os.path.join(os.path.dirname(torch.__file__),'lib'))  # cuBLAS/cuDNN for faster-whisper
os.environ['USE_HUB_KERNELS']='NO'  # plain PyTorch, no compiled GPU code fetched from the Hub
import transformers as T
DEV='cuda' if torch.cuda.is_available() else 'cpu'  # CPU only for trying out the code (CUDA_VISIBLE_DEVICES=-1)
from huggingface_hub import snapshot_download
from accelerate.hooks import remove_hook_from_submodules

def wav(p):
    x,sr=sf.read(p,dtype='float32'); assert sr==16000 and x.ndim==1,p
    return x

def load(repo,cls,dtype=torch.bfloat16,**k):
    return T.AutoProcessor.from_pretrained(repo),cls.from_pretrained(repo,dtype=dtype,device_map=DEV,**k).eval()

def whisper(repo,sub=''):  # beam 5 is faster-whisper's default
    from faster_whisper import WhisperModel
    m=WhisperModel(os.path.join(snapshot_download(repo,allow_patterns=[sub+'/*'] if sub else ['*.json','*.bin','*.txt'],local_files_only=True),sub),device=DEV,compute_type='float16')
    return lambda x:' '.join(s.text.strip() for s in m.transcribe(x,language='de',beam_size=5,condition_on_previous_text=False)[0])

def new_text(m,inp,tok,**k):
    inp=inp.to(m.device,m.dtype); out=m.generate(**inp,max_new_tokens=512,do_sample=False,**k)
    return tok.decode(out[0,inp['input_ids'].shape[1]:],skip_special_tokens=True)

def qwen(repo):
    p,m=load(repo,T.AutoModelForMultimodalLM)
    def f(x):
        inp=p.apply_transcription_request(audio=x,language='German').to(m.device,m.dtype); out=m.generate(**inp,max_new_tokens=512,do_sample=False)
        return p.decode(out[:,inp['input_ids'].shape[1]:],return_format='transcription_only')[0]
    return f

def parakeet(repo):  # no language option: the model detects it
    p,m=load(repo,T.AutoModelForTDT,dtype=torch.float32)
    return lambda x:p.decode(m.generate(**p([x],sampling_rate=16000,return_tensors='pt').to(m.device,m.dtype),return_dict_in_generate=True).sequences,skip_special_tokens=True)[0]

def granite(repo):  # the card's "ASR (with language ID)" prompt
    p,m=load(repo,T.AutoModelForSpeechSeq2Seq)
    q=p.tokenizer.apply_chat_template([{'role':'user','content':'<|audio|>The speech is in German. Transcribe it exactly; do not translate. can you transcribe the speech into a written format?'}],tokenize=False,add_generation_prompt=True)
    return lambda x:new_text(m,p(q,torch.from_numpy(x)[None],return_tensors='pt'),p.tokenizer,num_beams=1)

def cohere(repo):
    p,m=load(repo,T.CohereAsrForConditionalGeneration)
    def f(x):
        inp=p(x,sampling_rate=16000,return_tensors='pt',language='de').to(m.device,dtype=m.dtype)
        return p.decode(m.generate(**inp,max_new_tokens=512),skip_special_tokens=True,audio_chunk_index=inp.get('audio_chunk_index'),language='de')[0]
    return f

def gemma(repo,langs='German into German'):  # the card's ASR prompt with the languages filled in, no thinking
    # full precision needs 16 GB, so the 5.6 GB per-layer embedding table stays in normal RAM (a lookup, same result); the rest runs on the GPU
    ple='model.language_model.embed_tokens_per_layer'
    p=T.AutoProcessor.from_pretrained(repo); m=T.AutoModelForMultimodalLM.from_pretrained(repo,dtype=torch.bfloat16,device_map={'':DEV,ple:'cpu'}).eval()
    remove_hook_from_submodules(m); e=m.get_submodule(ple).to('cpu')
    e.register_forward_pre_hook(lambda _,a:(a[0].cpu(),)); e.register_forward_hook(lambda _,a,o:o.to(DEV))
    q=('Transcribe the following speech segment in '+langs+' text.\n\nFollow these specific instructions for formatting the answer:\n* Only output the transcription, with no newlines.\n'
       '* When transcribing numbers, write the digits, i.e. write 1.7 and not one point seven, and write 3 instead of three.')
    return lambda x:new_text(m,p.apply_chat_template([{'role':'user','content':[{'type':'text','text':q},{'type':'audio','audio':x}]}],
        tokenize=True,return_dict=True,return_tensors='pt',add_generation_prompt=True,enable_thinking=False),p.tokenizer)

def vram():  # this process's dedicated and shared GPU memory; shared well above ~0.3 GB means it spilled into normal RAM
    q=r"""foreach($k in "Dedicated","Shared"){"$k GB "+[math]::Round(((Get-Counter "\GPU Process Memory(pid_%d*)\$k Usage").CounterSamples|measure CookedValue -Sum).Sum/1e9,2)}"""%os.getpid()
    return ' '.join(subprocess.run(['powershell','-NoProfile','-c',q],capture_output=True,text=True).stdout.split())

MODELS={
 'whisper-large-v3':(whisper,'Systran/faster-whisper-large-v3'),
 'whisper-large-v3-turbo':(whisper,'mobiuslabsgmbh/faster-whisper-large-v3-turbo'),
 'flix-swissgerman':(whisper,'malaxy/flix-swissgerman-ct2'),
 'gcoli-swissgerman-mit':(whisper,'gcoli/whisper-large-v3-swiss-german-mit','ct2'),
 'cohere-swissgerman-flurin17':(cohere,'Flurin17/cohere-transcribe-swiss-german'),
 'qwen3-asr-1.7b':(qwen,'Qwen/Qwen3-ASR-1.7B-hf'),
 'parakeet-tdt-0.6b-v3':(parakeet,'nvidia/parakeet-tdt-0.6b-v3'),
 'granite-speech-5.0-2b':(granite,'ibm-granite/granite-speech-5.0-2b'),
 'gemma-4-e4b':(gemma,'google/gemma-4-E4B-it'),
 'gemma-4-e4b--swiss':(gemma,'google/gemma-4-E4B-it','Swiss German into Standard German'),
}
if __name__=='__main__':
    name,*sets=sys.argv[1:]; fn,*args=MODELS[name]; run=torch.inference_mode()(fn(*args)); warm=False
    for st in sets:
        man=[json.loads(l) for l in open(f'manifests/{st}.jsonl',encoding='utf-8') if l.strip()]; rows=[]
        for m in man:
            x=wav(m['audio'])
            if not warm: run(x); warm=True
            t=time.time()
            try: s=run(x).strip()
            except Exception as e: s=''; print('CRASH',name,st,m['id'],repr(e)[:300],flush=True)
            rows.append(dict(id=m['id'],text=s,sec=round(time.time()-t,3)))
        os.makedirs(f'out/{st}',exist_ok=True)
        with open(f'out/{st}/{name}.jsonl','w',encoding='utf-8') as f: f.writelines(json.dumps(r,ensure_ascii=False)+'\n' for r in rows)
        print(name,st,DEV,'done',len(rows),'clips',vram(),flush=True)
