# Long-run averages of variants of one method against the path-traced reference.
# usage: bias.py scene method frames name:{json props} ...
import sys, json; sys.path.insert(0,'tools'); sys.stdout.reconfigure(encoding='utf-8')
import numpy as np, run; from img import load, relmse
s,m,fr=sys.argv[1:4]; d=run.R/'results/bias'/s
r=load(run.R/'results/ref'/s/f"ref_{'DI' if m.split('@')[0] in ('AREA','RTXDI','PT_DI') else 'GI'}.A.output.0.exr"); print('ref mean',r.mean())
for v in sys.argv[4:]:
    n,_,p=v.partition(':'); tag=f'{m}_{n}'.replace('@','-')
    rc,t,txt=run.run(run.scene(s),m,'ref',tag,d,frames=int(fr),max_s=40,extra=json.loads(p or '{}'))
    f=d/(tag+'.A.output.0.exr')
    if rc or not f.exists(): print(n,rc,txt[:400]); continue
    x=load(f); ok=np.isfinite(x).all(-1); lo=r.mean(-1)<np.percentile(r.mean(-1),99)
    q=x[ok].mean()/r[ok].mean(); k=np.median((x.mean(-1)/(r.mean(-1)+1e-4))[ok&lo])
    print(f'{m:22s} {n:10s} mean ratio {q:.4f}  median pixel ratio {k:.4f}  relMSE {relmse(x,r):.4f}  nonfinite {(~ok).sum()}  {t}s',flush=True)
