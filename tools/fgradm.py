import sys,json; sys.path.insert(0,'tools'); import numpy as np,run,metrics; from img import relmse,load
D=run.R/'results/fgrad'; J=json.load(open('results/main/metrics.json'))
for s in sys.argv[1].split(','):
    r=metrics.ref(s,'FG'); print(s,'default relMSE %.3f ratio %.3f dev %.3f'%(J[s]['FG']['still'],J[s]['FG']['ratio'],J[s]['FG']['bias']))
    for t in ('r0.001','r0.0025','r0.005','r0.01','r0.02','r0.04'):
        X=[load(p) for p in sorted((D/s).glob(t+'_0?.A.output.0.exr'))]; Y=np.nan_to_num(load(D/s/f'{t}_long.A.output.0.exr')); q=lambda a:a.reshape(18,40,32,40,3).mean((1,3,4)); print('  ',t,'relMSE %.3f long %.4f ratio %.3f dev %.3f'%(np.mean([relmse(x,r) for x in X]),relmse(Y,r),Y.mean()/r.mean(),np.median(np.abs(q(Y)/np.maximum(q(r),1e-3)-1))),flush=True)
