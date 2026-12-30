# Measures results/dyn -> results/dyn/m/<scene>_<method>.json. usage: dynm.py scenes(,) methods(,)|all
import sys,json,time,glob; sys.path.insert(0,'tools'); import numpy as np,run,metrics; from img import relmse,load; from dyn import D,CO,REP
from concurrent.futures import ProcessPoolExecutor
ME=['PT','GI','FG','FGPLUS','GRPT','GRPTU','COND','CONDU','SPLATB','AREAPT','GATHER','HIST','BDPT','GDPT']
def one(a):
    s,me=a; r=metrics.ref(s,me); em=load(run.R/'results/dn'/s/'guide1/x_a00.VB.emissive.0.exr').max(-1)>0   # directly visible light sources are excluded from the ratio
    o={}; q=lambda x:x.reshape(18,40,32,40,3).mean((1,3,4)); g=lambda v:np.clip(np.where(v<=.0031308,12.92*v,1.055*np.maximum(v,1e-9)**(1/2.4)-.055),0,1); R=np.minimum(r,50)
    for c in CO:
        X=[metrics.frame(f,me) for f in sorted(glob.glob(str(D/s/f"{me}_{c or 'S'}_0?.A.output.0.exr")))[:REP]]
        if len(X)<REP: return a,None
        A=np.mean([np.minimum(x,50) for x in X],0); b=q(A)/np.maximum(q(R),1e-3)-1
        o[c or 'S']=dict(relmse=float(np.mean([relmse(x,r) for x in X])),psnr=float(np.mean([-10*np.log10(((g(np.maximum(x,0))-g(r))**2).mean()) for x in X])),dev=float(np.median(np.abs(b))),ratio=float(A[~em].mean()/R[~em].mean()),emit=float(A[em].mean()/R[em].mean()) if em.mean()>.005 else None)
    return a,o
if __name__=='__main__':
    M=D/'m'; M.mkdir(parents=True,exist_ok=True); ms=ME if sys.argv[2]=='all' else sys.argv[2].split(',')
    T=[(s,m) for s in sys.argv[1].split(',') for m in ms if not (M/f'{s}_{m}.json').exists() and (D/s/f'{m}_CLO_03.A.output.0.exr').exists()]
    with ProcessPoolExecutor(3) as e:
        for (s,m),o in e.map(one,T):
            if o: (M/f'{s}_{m}.json').write_text(json.dumps(o)); print(s,f'{m:7s}',' '.join(f"{c}:{v['relmse']:.3f}/{v['ratio']:.2f}" for c,v in o.items()),flush=True)
