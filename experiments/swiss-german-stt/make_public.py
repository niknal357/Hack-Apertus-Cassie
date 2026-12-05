"""Builds manifests/public_dev.jsonl (20) and public.jsonl (203 = 29 x 7 regions) from the FHNW All Swiss German Dialects Test Set.
Run: uv run --no-project --with pandas --with soundfile --with soxr python -I make_public.py ../data/public
Selection uses only region label, speaker id, duration 2-30 s and a fixed seed. References are copied verbatim."""
import sys,os,pathlib,json,random,hashlib
from collections import Counter
import numpy as np,pandas as pd,soundfile as sf,soxr
P=pathlib.Path(sys.argv[1]).resolve().as_posix(); M=os.path.join(os.path.dirname(os.path.abspath(__file__)),'manifests')
S=P+'/asgdts_zip/Clickworker_Test_Set/'; C=P+'/asgdts_clips/'
d=pd.read_csv(S+'all.tsv',sep='\t',keep_default_na=False,encoding='utf-8')
r=pd.concat([pd.read_csv(S+f'{n}.csv',keep_default_na=False,encoding='utf-8') for n in('public','private')])
d=d.merge(r,on='path',validate='1:1',suffixes=('','_csv')); assert len(d)==5750 and (d.sentence==d.sentence_csv).all()
d['dur']=[sf.info(C+p).duration for p in d.path]
ok=d[(d.sentence.str.strip()!='')&~d.sentence.str.contains('\ufffd')&d.dur.between(2,30)]; print('dropped',len(d)-len(ok))
rng=random.Random(20261204)
def pick(df,n):
    "n clips, round-robin over shuffled speakers"
    q={s:rng.sample(sorted(g.path),len(g)) for s,g in sorted(df.groupby('client_id'))}; spk=rng.sample(sorted(q),len(q)); out=[]
    while len(out)<n:
        for s in spk:
            if q[s] and len(out)<n: out.append(q[s].pop())
    return out
# Valais has only 3 speakers, so dev takes none of them; Graubuenden (7) gives one speaker with 2 clips.
dev=[]
for reg,n,k in [('BE',4,4),('ZH',4,4),('OST',4,4),('LU',3,3),('BS',3,3),('GR',2,1)]:
    g=ok[(ok.dialect_region==reg)&~ok.client_id.isin(ok[ok.path.isin(dev)].client_id)]
    dev+=pick(g[g.client_id.isin(rng.sample(sorted(set(g.client_id)),k))],n)
rest=ok[~ok.client_id.isin(ok[ok.path.isin(dev)].client_id)]
test=[p for reg in sorted(set(ok.dialect_region)) for p in pick(rest[rest.dialect_region==reg],29)]
os.makedirs(P+'/wav',exist_ok=True); ix=d.set_index('path'); sel=[]; seen=set()
for name,paths in (('public_dev',dev),('public',test)):
    rows=[]
    for p in paths:
        x,sr=sf.read(C+p); w=f'{P}/wav/{p[:-5]}.wav'; y=np.clip(soxr.resample(x,sr,16000,quality='VHQ'),-1,32767/32768)
        sf.write(w,y,16000,subtype='PCM_16'); t=ix.loc[p]
        rows.append(dict(id=p[:-5],audio=w,ref=t.sentence,dialect=t.dialect_region))
        sel.append(dict(set=name,id=p[:-5],region=t.dialect_region,canton=t.accent,speaker=t.client_id,sec=round(t.dur,2)))
    tmp=f'{M}/{name}.tmp'
    with open(tmp,'w',encoding='utf-8',newline='\n') as f: f.writelines(json.dumps(r,ensure_ascii=False)+'\n' for r in rows)
    # verify from disk before renaming: other agents wait for the final name
    rows=[json.loads(l) for l in open(tmp,encoding='utf-8')]; rms=[]
    for q in rows:
        i=sf.info(q['audio']); x,_=sf.read(q['audio']); h=hashlib.md5(x.tobytes()).hexdigest()
        assert (i.samplerate,i.channels,i.subtype)==(16000,1,'PCM_16') and 2<=i.duration<=30 and abs(i.duration-ix.loc[q['id']+'.flac'].dur)<.01
        rms.append(20*np.log10(np.sqrt((x**2).mean())+1e-9)); assert rms[-1]>-55,q
        assert q['ref']==ix.loc[q['id']+'.flac'].sentence and q['id'] not in seen and h not in seen; seen|={q['id'],h}
    assert not any(b in q['ref'] for q in rows for b in ('Ã','\ufffd'))
    s=pd.DataFrame([z for z in sel if z['set']==name])
    print(f"\n{name}: {len(rows)} clips, {s.sec.sum()/60:.1f} min, {s.sec.min()}-{s.sec.max()} s (median {s.sec.median()}), {s.speaker.nunique()} speakers, rms dBFS {min(rms):.1f}..{max(rms):.1f}, refs with umlaut/ß {sum(any(c in q['ref'] for c in 'äöüÄÖÜß') for q in rows)}, dup refs {len(rows)-len({q['ref'] for q in rows})}")
    print(s.groupby('region').agg(clips=('id','size'),speakers=('speaker','nunique'),sec=('sec','sum'),max_per_spk=('speaker',lambda v:max(Counter(v).values())),cantons=('canton',lambda v:dict(Counter(v)))).to_string())
    if name=='public': assert not set(s.speaker)&{z['speaker'] for z in sel if z['set']=='public_dev'}
    os.replace(tmp,f'{M}/{name}.jsonl')
pd.DataFrame(sel).to_csv(P+'/selection.csv',index=False)
