# First 40 distinct sentences of FLEURS de_de dev: Standard German sanity control for the gateway path.
import sys,os,io,csv,json,tarfile,urllib.request
out,man=sys.argv[1:3]; B='https://huggingface.co/datasets/google/fleurs/resolve/main/data/de_de/'
op=lambda u:urllib.request.urlopen(urllib.request.Request(B+u,headers={'User-Agent':'python'}),timeout=120)
ref={r[1]:(r[0],r[2]) for r in csv.reader(io.StringIO(op('dev.tsv').read().decode()),delimiter='\t',quoting=csv.QUOTE_NONE)}
seen=set(); rows=[]; t=tarfile.open(fileobj=op('audio/dev.tar.gz'),mode='r|gz')
for m in t:
    n=os.path.basename(m.name)
    if n not in ref or ref[n][0] in seen: continue
    seen.add(ref[n][0]); p=f'{out}/c{len(rows):02}.wav'; open(p,'wb').write(t.extractfile(m).read())
    rows.append(dict(id=f'c{len(rows):02}',audio=__import__('pathlib').Path(p).resolve().as_posix(),ref=ref[n][1],dialect='DE'))
    if len(rows)==40: break
open(man,'w',encoding='utf-8').writelines(json.dumps(r,ensure_ascii=False)+'\n' for r in rows)
