# Which option of the reference path tracer changes the transport. usage: refopt.py scenes(,) frames
import sys; sys.path.insert(0,'tools'); import run,numpy as np
from img import load,relmse
from concurrent.futures import ThreadPoolExecutor
O={'base':{},'nomis':{'useMIS':False},'nonee':{'useNEE':False},'nonest':{'useNestedDielectrics':False},'power':{'emissiveSampler':'Power'},'uniform':{'emissiveSampler':'Uniform'},'vol':{'useLightsInDielectricVolumes':True},'volnomis':{'useLightsInDielectricVolumes':True,'useMIS':False},'volnonee':{'useLightsInDielectricVolumes':True,'useNEE':False}}
def one(a):
    s,o,n=a; d=run.R/'results/reftest'/s; rc,t,txt=run.run(run.scene(s),'PT','ref','opt_'+o,d,frames=n,half=n//2,timeout=200,extra=O[o]); r=load(run.R/f'results/ref/{s}/ref_GI.A.output.0.exr')
    try: x=np.nan_to_num(load(d/f'opt_{o}.A.output.0.exr'),posinf=0,neginf=0)
    except Exception as e: return f'{s} {o} {rc} {txt[-200:]}'
    q=lambda a:a[:720,:1280].reshape(18,40,32,40,3).mean((1,3,4)); b=q(x)/np.maximum(q(r),1e-3)-1
    return f'{s:14s}{o:9s} {t}s ratio {x.mean()/r.mean():.4f} relmse {relmse(x,r):.4f} max block dev {np.abs(b).max():.3f} blocks>10% {(np.abs(b)>.1).mean():.3f}'+(f' bulb {x[245:285,545:605].mean():.3f}' if s=='lamp' else '')
if __name__=='__main__':
    with ThreadPoolExecutor(3) as e:
        for l in e.map(one,[(s,o,int(sys.argv[2])) for s in sys.argv[1].split(',') for o in (sys.argv[3].split(',') if len(sys.argv)>3 else O)]): print(l,flush=True)
