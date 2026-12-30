# 95% confidence intervals from the stored frames of the main experiment (results/main): 4 camera motions, 8 consecutive static frames -> results/ci.json
# Geometric mean over scenes of the mean over repetitions; delta method, Student t with Welch-Satterthwaite degrees of freedom
import sys,json; sys.argv=sys.argv[:1]; sys.path.insert(0,'tools'); import numpy as np,run,metrics; from img import relmse; from scipy.stats import t; from concurrent.futures import ProcessPoolExecutor
D=run.R/'results/main'; J=json.loads((D/'metrics.json').read_text()); SC=[s for s in J if s not in('classroom','dining-room','living-room')]
N={'PT_DI':'PT-DI','RTXDI':'DI-B','RTXDIU':'DI-U','AREA':'Area-DI','PT':'PT','GI':'GI','FG':'FG','FGPLUS':'FG+','GRPT':'PT-R','AREAPT':'Area-PT','SPLATB':'Splat','COND':'Suffix','BDPT':'BDPT','GDPT':'Grad','PTE':'PT-E'}
def one(a):
    s,m=a; r=metrics.ref(s,m); return a,{z:[float(relmse(metrics.frame(str(f),m),r)) for f in sorted((D/s).glob(f'{m}_{z}[0-9][0-9].A.output.0.exr'))] for z in 'sm'}
def ci(V):
    V=[np.array(v) for v in V]; w=np.array([v.var(ddof=1)/len(v)/v.mean()**2 for v in V]); g=float(np.exp(np.mean([np.log(v.mean()) for v in V]))); df=w.sum()**2/sum(x**2/(len(v)-1) for x,v in zip(w,V)) if w.sum() else 1
    return g,float(g*t.ppf(.975,df)*w.sum()**.5/len(V)),float(df),min(map(len,V)),len(V)
if __name__=='__main__':
    R={}
    with ProcessPoolExecutor(6) as e:
        for (s,m),o in e.map(one,[(s,m) for s in SC for m in N]): R.setdefault(m,{})[s]=o
    (run.R/'results/ci.json').write_text(json.dumps(R))
    bad=[(s,N[m],k,round(float(np.mean(R[m][s][z])),4),round(J[s][m][k],4)) for m in N for s in SC for z,k in(('s','still'),('m','move')) if R[m][s][z] and abs(np.mean(R[m][s][z])/J[s][m][k]-1)>.002]; print('differs from stored mean:',bad)
    for m in N:
        o=[]
        for z in 'ms':
            V=[R[m][s][z] for s in SC if len(R[m][s][z])>1]; g,h,df,n,k=ci(V); o.append(f'{g:.4g} +- {h:.2g} ({100*h/g:.1f}%, n={n}, scenes={k}, df={df:.0f})')
        print(f'{N[m]:8s} motion {o[0]:52s} static(consecutive) {o[1]}')
    q=sorted(((max(v)/np.median(v),s,N[m],np.round(v,3).tolist()) for m in N for s in SC if len(v:=R[m][s]['m'])),reverse=True)[:6]; print('largest motion outliers',q)
