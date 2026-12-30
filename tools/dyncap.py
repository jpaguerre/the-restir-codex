# Confidence cap of ReSTIR BDPT: static error, and lag behind a moving light (settled start) -> results/dyncap
import sys,json; sys.path.insert(0,'tools'); import numpy as np,run,bench,metrics; from img import relmse,load
E=run.R/'results/dyncap'; s=sys.argv[1]; st,_=bench.step(s); r=metrics.ref(s,'BDPT'); em=load(run.R/'results/dn'/s/'guide1/x_a00.VB.emissive.0.exr').max(-1)>0
for h in (1,2,5,10,20):
    f=lambda c,i:E/s/f'h{h:02d}_{c}_0{i}.A.output.0.exr'
    if not f('L',1).exists():
        rc,t,x=run.run(run.R/f'scenes/anim/{s}.pyscene','BDPT','dyn',f'h{h:02d}',E/s,extra={'Mcap':h},step=st,timeout=100,warm=64,hold=64,dirs2=[1,-1],conds=['','L'],reps=2)
        if rc: print(h,rc,x[-300:])
    o=[]
    for c in 'SL':
        X=[metrics.frame(str(f(c,i)),'BDPT') for i in (0,1)]; o+=[np.mean([relmse(x,r) for x in X]),np.mean([np.minimum(x,50)[~em].mean()/np.minimum(r,50)[~em].mean() for x in X])]
    print(s,'cap',h,'static relMSE %.3f ratio %.2f | light relMSE %.3f ratio %.2f'%tuple(o),flush=True)
