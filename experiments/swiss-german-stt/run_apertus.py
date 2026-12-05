"""Swiss German speech -> Standard German text with Apertus 1.5 via the gateway (needs LLM_API_KEY).
Run: uv run --no-project --with numpy --with scipy --with soundfile python run_apertus.py <set> <model> <config> [out_name] [limit]
Writes out/<set>/<out_name>.jsonl {id,text,sec} plus raw/<set>/<out_name>.jsonl (untouched answer, usage, errors), only once complete."""
import sys,os,io,re,json,time,base64,random,urllib.request,urllib.error
from concurrent.futures import ThreadPoolExecutor
import numpy as np,soundfile as sf
from scipy.signal import resample_poly

URL='https://gateway.keera.ch/api/v1/chat/completions'
PROMPTS={
 'plain':'Transkribiere diese Aufnahme.',
 'de':'Transkribiere diese schweizerdeutsche Aufnahme auf Hochdeutsch (Standarddeutsch). Gib nur die Transkription aus, ohne Kommentar.',
 'eval':'Please recognize the speech and only output the recognized content:',  # the authors' own ASR prompt (swiss-ai/lmms-eval, fleurs)
 'en':'Transcribe this Swiss German recording into Standard German text. Output only the transcription, without any comment.',
}
# config name = <prompt>-<16k|24k>-<af|tf>: 16k = file as is, 24k = resampled mono + peak at -3 dBFS, af/tf = audio/text first
def config(name):
    prompt,rate,order=name.split('-'); assert rate in('16k','24k') and order in('af','tf'); return PROMPTS[prompt],rate,order

def wav_b64(path,rate):
    if rate=='16k': return base64.b64encode(open(path,'rb').read()).decode()
    x,sr=sf.read(path); x=x.mean(1) if x.ndim>1 else x
    g=np.gcd(24000,sr); x=resample_poly(x,24000//g,sr//g); x=x/max(np.abs(x).max(),1e-9)*10**(-3/20)
    b=io.BytesIO(); sf.write(b,x,24000,format='WAV',subtype='PCM_16'); return base64.b64encode(b.getvalue()).decode()

def clean(s):
    """The one fixed rule: drop leaked reasoning up to <|inner_suffix|>, then one leading 'Transkription:'-style label, then one pair of quotes around everything."""
    s=s.split('<|inner_suffix|>')[-1].strip()
    if s.startswith('<|inner_prefix|>'): return ''  # cut off while still reasoning: no answer
    s=re.sub(r'^\W*(die |the )?(transkription|transkript|transcription|transcript)\b[^:\n]{0,40}:[\s*]*','',s,flags=re.I).strip()
    m=re.fullmatch(r'["„“”«»]([^"„“”«»]*)["„“”«»]',s); return (m[1] if m else s).strip()
assert clean('**Transkription:** "Hallo du."')=='Hallo du.' and clean('Er sagte: "Ja."')=='Er sagte: "Ja."'
assert clean('<|inner_prefix|>hm<|inner_suffix|>Ja.')=='Ja.' and clean('<|inner_prefix|>hm')==''
assert clean('Die Transkription war gut.')=='Die Transkription war gut.'

def ask(m,model,cfg):
    prompt,rate,order=cfg
    parts=[{'type':'input_audio','input_audio':{'data':wav_b64(m['audio'],rate),'format':'wav'}},{'type':'text','text':prompt}]
    body=json.dumps({'model':model,'temperature':0,'max_tokens':4096 if 'thinking' in model else 512,
                     'messages':[{'role':'user','content':parts if order=='af' else parts[::-1]}]}).encode()
    errs=[]
    for i in range(7):
        t=time.time()
        try:
            r=urllib.request.Request(URL,body,{'Authorization':'Bearer '+os.environ['LLM_API_KEY'],'Content-Type':'application/json','User-Agent':'python'})
            j=json.load(urllib.request.urlopen(r,timeout=180)); c=j['choices'][0]; raw=c['message'].get('content') or ''
            return dict(id=m['id'],raw=raw,text=clean(raw),sec=round(time.time()-t,2),finish=c.get('finish_reason'),usage=j.get('usage'),errs=errs)
        except urllib.error.HTTPError as e:
            msg=f'{e.code} {e.read().decode(errors="replace")[:300]}'; errs.append(msg)
            if e.code in(401,403,404): raise SystemExit(msg)  # our mistake, not the model's: never write it out as empty answers
            if e.code<500 and e.code not in(408,429): break
        except (OSError,ValueError,KeyError) as e: errs.append(repr(e)[:300])
        time.sleep(min(60,2**i*2)+random.random())
    return dict(id=m['id'],raw='',text='',sec=round(time.time()-t,2),finish='FAILED',usage=None,errs=errs)

if __name__=='__main__':
    st,model,cfg=sys.argv[1:4]; name=sys.argv[4] if len(sys.argv)>4 else f'{model}--{cfg}'
    man=[json.loads(l) for l in open(f'manifests/{st}.jsonl',encoding='utf-8') if l.strip()]
    if len(sys.argv)>5: man=man[:int(sys.argv[5])]
    with ThreadPoolExecutor(4) as ex: res=list(ex.map(lambda m:ask(m,model,config(cfg)),man))
    for d,keys in(('raw',None),('out',('id','text','sec'))):
        os.makedirs(f'{d}/{st}',exist_ok=True)
        with open(f'{d}/{st}/{name}.jsonl','w',encoding='utf-8') as f:
            f.writelines(json.dumps({k:r[k] for k in keys or r},ensure_ascii=False)+'\n' for r in res)
    print(st,name,len(res),'clips | failed',sum(r['finish']=='FAILED' for r in res),'| empty',sum(not r['text'] for r in res),
          '| truncated',sum(r['finish']=='length' for r in res),'| needed retry',sum(bool(r['errs']) for r in res),'| cleaned',sum(r['raw'].strip()!=r['text'] for r in res))
