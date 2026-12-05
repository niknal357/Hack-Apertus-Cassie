"""Scores every out/<set>/<model>.jsonl ({id,text,sec}) against manifests/<set>.jsonl ({id,audio,ref,dialect}).
Run: uv run --no-project --with jiwer --with sacrebleu --with num2words --with numpy python score.py css public
Lower WER/CER is better, higher BLEU is better. References are Standard German, so a correct paraphrase still costs WER."""
import sys,re,json,glob,os
from collections import defaultdict
import numpy as np,jiwer,sacrebleu
from num2words import num2words
def norm(s):
    s=re.sub(r"(?<=\d)[’'` .\u00a0\u202f](?=\d{3}(?!\d))",'',s.lower()).replace('ß','ss').replace('%',' prozent ')
    s=re.sub(r'\d+',lambda m:' '+num2words(int(m[0]),lang='de').replace('ß','ss')+' ',s)
    s=re.sub(r'\b(tausend|hundert)',r'ein\1',s)  # "tausend" == "eintausend"
    return ' '.join(re.sub(r'[^\w\s]',' ',s).split())
assert norm("1’000 Franken, 300!")==norm('eintausend Franken dreihundert')==norm("tausend Franken 300")
assert norm('Im Jahr 2020. 300 Leute')!=norm('im jahr 2020300 leute')
def rows(p): return [json.loads(l) for l in open(p,encoding='utf-8') if l.strip()]
res={}
for st in sys.argv[1:]:
    man=rows(f'manifests/{st}.jsonl'); res[st]={}
    for f in sorted(glob.glob(f'out/{st}/*.jsonl')):
        name=os.path.basename(f)[:-6]; hyp={r['id']:r for r in rows(f)}
        miss=[m['id'] for m in man if m['id'] not in hyp]
        if miss: print('INCOMPLETE',st,name,len(miss),'missing - skipped'); continue
        R=[norm(m['ref']) for m in man]; H=[norm(hyp[m['id']]['text']) for m in man]
        e=[]; n=[]
        for r,h in zip(R,H):
            o=jiwer.process_words(r,h); e.append(o.substitutions+o.deletions+o.insertions); n.append(len(r.split()))
        e,n=np.array(e),np.array(n); ix=np.random.default_rng(0).integers(0,len(e),(2000,len(e)))
        lo,hi=np.percentile(e[ix].sum(1)/n[ix].sum(1),[2.5,97.5]); dia=defaultdict(list)
        for i,m in enumerate(man): dia[m['dialect']].append(i)
        res[st][name]=dict(n=len(e),wer=e.sum()/n.sum(),lo=lo,hi=hi,cer=jiwer.cer(R,H),bleu=sacrebleu.corpus_bleu(H,[R]).score,
          bad=float(np.mean(e/n>.5)),empty=sum(not h for h in H),sec=float(np.median([hyp[m['id']].get('sec') or np.nan for m in man])),
          dialect={k:e[v].sum()/n[v].sum() for k,v in dia.items()})
    print(f'\n## {st}\n{"model":34} n    WER  [95% CI]      CER   BLEU  >50%wrong empty  s/clip')
    for k,v in sorted(res[st].items(),key=lambda x:x[1]['wer']):
        print(f"{k:34} {v['n']:<4} {v['wer']:5.1%} [{v['lo']:.1%}-{v['hi']:.1%}] {v['cer']:5.1%} {v['bleu']:5.1f} {v['bad']:6.0%} {v['empty']:5} {v['sec']:8.2f}   "+' '.join(f'{d}:{w:.0%}' for d,w in sorted(v['dialect'].items())))
json.dump(res,open('scores.json','w'),indent=1,default=float)
