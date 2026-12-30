# Which component of the third-party ReSTIR PT Enhanced program causes its excess energy. usage: pteabl.py scene frames
import sys; sys.path.insert(0,'tools'); import run,numpy as np
from img import load,relmse
s,n=sys.argv[1],int(sys.argv[2]); d=run.R/'results/pteabl'/s; r=load(run.R/f'results/ref/{s}/ref_GI.A.output.0.exr')
F=dict(enableTemporalReuse=False,enableSpatialReuse=False)
O={'default':{},'noreuse':F,'temporal':dict(enableSpatialReuse=False),'spatial':dict(enableTemporalReuse=False),'nodup':dict(enableDuplicationMap=False),'norr':dict(enableRussianRoulette=False),'novec':dict(enableVectorWeights=False),'nodual':dict(enableDualMotion=False),'noforced':dict(enableForcedNEEReconnect=False),'nopre':dict(enablePresampledLights=False),
 'noreuse_nopre':dict(F,enablePresampledLights=False),'noreuse_norr':dict(F,enableRussianRoulette=False),'noreuse_nonee':dict(F,enableNEE=False),'noreuse_nobsdf':dict(F,enableMIS=False,enableBSDFSampling=True)}
for o,x in O.items():
    rc,t,txt=run.run(run.scene(s),'PTE','ref',o,d,frames=n,half=n//2,timeout=200,extra=x)
    try: a=np.nan_to_num(load(d/f'{o}.A.output.0.exr'),posinf=0,neginf=0); q=lambda a:a[:720,:1280].reshape(18,40,32,40,3).mean((1,3,4)); print(f'{s} {o:15s} ratio {a.mean()/r.mean():.4f} median block {np.median(q(a)/np.maximum(q(r),1e-3)):.4f} relmse {relmse(a,r):.4f}',flush=True)
    except Exception as e: print(s,o,rc,txt[-150:],flush=True)
