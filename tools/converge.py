# Correctness test of a method: error of the running average against the converged reference as the number of frames grows.
# usage: converge.py run|report scenes(,) [methods(,)]
import sys,json,types,warnings; warnings.filterwarnings('ignore'); sys.path.insert(0,'tools'); import numpy as np, run, metrics
from img import load,relmse,tm
r2=types.ModuleType('run2'); r2.__file__=run.__file__; exec(open(run.__file__).read().replace('tools/harness.py','tools/harness2.py'),r2.__dict__)
OUT=run.R/'results/conv'
def errs(x,r):
    x=np.nan_to_num(x,posinf=0,neginf=0); B=40; q=lambda a:a[:720,:1280].reshape(18,B,32,B,3).mean((1,3,4)); d=q(x)/np.maximum(q(r),1e-3)-1
    a,b=[np.clip(np.where(v<=.0031308,12.92*v,1.055*np.maximum(v,1e-9)**(1/2.4)-.055),0,1) for v in (np.maximum(x,0),r)]
    return dict(relmse=relmse(x,r),mape=float((np.abs(x-r)/(r+.01)).mean()),psnr=float(-10*np.log10(((a-b)**2).mean()+1e-12)),block=float(np.median(np.abs(d))),signed=float(np.median(d)),mean=float(x.mean()/r.mean()))
def flip(x,r):
    import flip_evaluator as F; return float(F.evaluate(r.astype(np.float32),np.clip(np.nan_to_num(x,posinf=0,neginf=0),0,None).astype(np.float32),'HDR',inputsRGB=False,applyMagma=False,computeMeanError=True)[1])
def verdict(E):
    n=np.array(sorted(E)); e=np.array([E[k]['relmse'] for k in n]); k=n>=32; s=float(np.polyfit(np.log2(n[k]),np.log2(e[k]),1)[0]) if k.sum()>2 else np.nan; last=E[n[-1]]
    v='CONVERGES' if last['block']<.02 and abs(last['mean']-1)<.02 and last['relmse']<.05 else 'SMALL BIAS' if last['block']<.1 and abs(last['mean']-1)<.1 else 'BIASED'
    if e[-1]>2*e.min(): v='DIVERGES'
    return s,last,v
if __name__=='__main__':
    mode,scenes=sys.argv[1:3]; f=OUT/'conv.json'; J=json.loads(f.read_text()) if f.exists() else {}
    for s in scenes.split(','):
        d=OUT/s
        for me in (sys.argv[3].split(',') if len(sys.argv)>3 else sorted({p.name.split('_c0')[0] for p in d.glob('*_c00001.B.*')})):
            if mode=='run':
                rc,t,txt=r2.run(run.scene(s),me,'conv',me,d,timeout=400,frames=4096,max_s=60)
                for p in d.glob(me+'_c*.A.output.0.exr'): p.unlink(missing_ok=True)
                if not list(d.glob(me+'_c*.B.output.0.exr')): print(s,me,'FAILED',rc,txt[-200:],flush=True); continue
            r=metrics.ref(s,me); E={int(p.name.split('_c')[-1][:5]):{**errs(load(p),r),'flip':flip(load(p),r)} for p in d.glob(me+'_c?????.B.output.0.exr')}
            J.setdefault(s,{})[me]=E; sl,l,v=verdict(E); print(f"{s:15s}{me:8s}{v:11s} n={max(E):5d} slope={sl:5.2f} "+' '.join(f'{k}={x:.4g}' for k,x in l.items()),flush=True)
    OUT.mkdir(parents=True,exist_ok=True); f.write_text(json.dumps(J))
