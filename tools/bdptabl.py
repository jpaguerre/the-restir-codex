# Which component of ReSTIR BDPT causes a deviation from the reference. usage: bdptabl.py scene frames
import sys; sys.path.insert(0,'tools'); import run,numpy as np
from img import load,relmse
s,n=sys.argv[1],int(sys.argv[2]); d=run.R/'results/bdptabl'/s; r=load(run.R/f'results/ref/{s}/ref_GI.A.output.0.exr')
O={'default':{},'noreuse':dict(useTemporalReuse=False,spatialReusePasses=0),'nobpt':dict(useBPT=False),'noreuse_nobpt':dict(useTemporalReuse=False,spatialReusePasses=0,useBPT=False),'noreuse_noresampling':dict(useTemporalReuse=False,spatialReusePasses=0,useResampling=False),'plain_pt':dict(useTemporalReuse=False,spatialReusePasses=0,useResampling=False,useBPT=False)}
for o,x in O.items():
    rc,t,txt=run.run(run.scene(s),'BDPT','ref',o,d,frames=n,half=n//2,timeout=200,extra=x)
    try: a=np.nan_to_num(load(d/f'{o}.A.output.0.exr'),posinf=0,neginf=0); q=lambda a:a[:720,:1280].reshape(18,40,32,40,3).mean((1,3,4)); print(f'{s} {o:15s} ratio {a.mean()/r.mean():.4f} median block {np.median(q(a)/np.maximum(q(r),1e-3)):.4f} relmse {relmse(a,r):.4f}',flush=True)
    except Exception as e: print(s,o,rc,txt[-150:],flush=True)
