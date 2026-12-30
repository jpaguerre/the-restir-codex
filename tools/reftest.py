# Path tracer of each code base on one scene, to compare the light transport of the programs. usage: reftest.py scene frames [repos]
import sys; sys.path.insert(0,'tools'); import run,numpy as np
from img import load,relmse
s,n=sys.argv[1],int(sys.argv[2]); d=run.R/'results/reftest'/s; r=load(run.R/f'results/ref/{s}/ref_GI.A.output.0.exr')
for rp in (sys.argv[3].split(',') if len(sys.argv)>3 else ['ReSTIR-PT-Enhanced','ReSTIR-FG','ReSTIR-BDPT','gradient-restir','Reservoir-Splatting','conditional-restir','Guided-ReSTIR-FG-Plus','Area-ReSTIR']):
    rc,t,txt=run.run(run.scene(s),'PT@'+rp,'ref','PT_'+rp,d,frames=n,half=n//2,timeout=200)
    try: x=np.nan_to_num(load(d/f'PT_{rp}.A.output.0.exr'),posinf=0,neginf=0); print(f'{rp:24s} {t}s ratio {x.mean()/r.mean():.4f} relmse {relmse(x,r):.5f}',x[245:285,545:605].mean().round(4) if s=='lamp' else '',flush=True)
    except Exception as e: print(rp,rc,repr(e)[:80],txt[-150:],flush=True)
