# Compiles and runs methods at a tiny resolution to expose shader errors. usage: smoke.py scene methods(,) [w h frames]
import sys, types, re, os, json; sys.path.insert(0,'tools'); import run
r2=types.ModuleType('run2'); r2.__file__=run.__file__; exec(open(run.__file__).read().replace('tools/harness.py','tools/harness2.py'),r2.__dict__)
import numpy as np; from img import load
s,ms=sys.argv[1:3]; w,h,n=(list(map(int,sys.argv[3:6]))+[64,36,8][len(sys.argv)-3:])
EX=json.loads(os.environ.get('EXTRA','{}')); SUF=os.environ.get('SUF',''); MS=float(os.environ.get('MAXS','45'))
for me in ms.split(','):
    d=run.R/'results/smoke'/s; rc,t,txt=r2.run(run.scene(s),me,'conv',me+SUF,d,timeout=170,frames=n,max_s=MS,extra=EX,w=w,h=h)
    log=(d/(me+SUF+'.log')); T=((d/(me+SUF+'.txt')).read_text(errors='ignore') if (d/(me+SUF+'.txt')).exists() else '')+'\n'+(log.read_text(errors='ignore') if log.exists() else 'no log'); L=T.splitlines(); e=[x for i,l in enumerate(L) if re.search(r'error|fatal|Exception',l,re.I) for x in L[i:i+2]]
    f=sorted(d.glob(me+SUF+'_c?????.B.output.0.exr')); x=load(f[-1]) if f else np.array([np.nan])
    print(s,me,'rc',rc,'t',t,'mean',float(np.nan_to_num(x).mean()),'nonfinite',int((~np.isfinite(x)).sum()),flush=True); print('\n'.join(l[:260] for l in e[:14]),flush=True)
