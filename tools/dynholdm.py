import sys,json; sys.path.insert(0,'tools'); import numpy as np,run,metrics; from img import relmse,load; from concurrent.futures import ProcessPoolExecutor
E=run.R/'results/dynhold'
def one(a):
    s,me=a; f=[E/s/f'{me}_L_0{i}.A.output.0.exr' for i in (0,1)]
    if not all(x.exists() for x in f): return a,None
    r=metrics.ref(s,me); em=load(run.R/'results/dn'/s/'guide1/x_a00.VB.emissive.0.exr').max(-1)>0; X=[metrics.frame(str(x),me) for x in f]
    return a,([float(relmse(x,r)) for x in X],[float(np.minimum(x,50)[~em].mean()/np.minimum(r,50)[~em].mean()) for x in X])
if __name__=='__main__':
    ME=(sys.argv[2:] or ['GI','FG','FGPLUS','GRPT','GRPTU','COND','SPLATB','GATHER','BDPT','HIST','GDPT']); o=json.load(open(E/'m.json')) if (E/'m.json').exists() else {}
    print('settled start: rep0 (settled, then 24 frames) rep1 | table value (jump from final configuration)')
    with ProcessPoolExecutor(3) as e:
        for (s,m),v in e.map(one,[(s,m) for s in sys.argv[1].split(',') for m in ME]):
            if v is None: print(s,m,'missing'); continue
            t=json.load(open(f'results/dyn/m/{s}_{m}.json'))['L']; o[f'{s}/{m}']=v; print(f"{s:10s} {m:7s} relMSE {v[0][0]:.3f} {v[0][1]:.3f} | {t['relmse']:.3f}   ratio {v[1][0]:.2f} {v[1][1]:.2f} | {t['ratio']:.2f}",flush=True)
    json.dump(o,open(E/'m.json','w'))
