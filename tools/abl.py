# ablation of one method on one scene: abl.py scene method warm  key=value,... per variant
import sys,json,warnings; warnings.filterwarnings('ignore'); sys.path.insert(0,'tools'); import numpy as np, run; from img import load,relmse
from concurrent.futures import ThreadPoolExecutor
s,me,w=sys.argv[1:4]; r=load(f'results/ref/{s}/ref_GI.A.output.0.exr'); out=run.R/'results/test'/s
def f(v):
    ex={k:json.loads(x) if x[:1] in '-0123456789tf"' else x for k,x in (z.split('=') for z in v.split(',') if z!='default')}
    tag=me+'_'+v.replace('=','-').replace(',','_'); rc=run.run(run.scene(s),me,'still',tag,out,warm=int(w)-1,n=1,extra=ex,timeout=400)
    try: x=load(out/f'{tag}_00.A.output.0.exr')
    except Exception as e: return v,rc
    g=np.isfinite(x).all(-1); return v,'nonfinite',int((~g).sum()),'mean',round(float(x[g].mean()/r[g].mean()),4),'median',round(float(np.nanmedian(x.sum(-1)/np.maximum(r.sum(-1),1e-4))),4),'relmse',round(relmse(x,r),4)
with ThreadPoolExecutor(2) as e:
    for z in e.map(f,sys.argv[4:]): print(*z,flush=True)
