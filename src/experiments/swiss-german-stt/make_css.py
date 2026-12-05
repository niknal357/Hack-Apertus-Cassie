import re,sys,glob,os,json
from pathlib import Path
d=Path(sys.argv[1]).resolve(); refs={}
for sec in re.split(r'\n## ',(d/'data_description.md').read_text(encoding='utf-8'))[1:]:
    m=re.search(r'Kundenfrage:\*\* „(.*?)“',sec)
    if m: refs[int(sec.split('.')[0])]=m.group(1)
with open(sys.argv[2],'w',encoding='utf-8') as o:
    for f in sorted(d.glob('*.wav')):
        n=int(f.name[:2])
        if n in refs: o.write(json.dumps({'id':f.stem,'audio':f.as_posix(),'ref':refs[n],'dialect':f.name.split('_')[1]},ensure_ascii=False)+'\n')
