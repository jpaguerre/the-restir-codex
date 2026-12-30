# Additional studies for the figures. usage: extra.py stages|cap|neighbors|seq|equal scenes(,) [methods(,)]      results/extra/<study>/<scene>/<tag>_*
import sys,json,types; sys.path.insert(0,'tools'); import numpy as np, run, bench, metrics
from img import load,relmse
r2=types.ModuleType('run2'); r2.__file__=run.__file__; exec(open(run.__file__).read().replace('tools/harness.py','tools/harness2.py'),r2.__dict__)
what,scenes=sys.argv[1:3]; ms=sys.argv[3].split(',') if len(sys.argv)>3 else None; OUT=run.R/'results/extra'/what
def go(s,me,mode,tag,extra=None,**kw):
    d=OUT/s; pat=[f for f in d.glob(tag+'_*.A.output.0.exr')]+[f for f in d.glob(tag+'.A.output.0.exr')]
    if pat and mode!='x': return
    rc,t,txt=r2.run(r2.scene(s),me,mode,tag,d,extra=extra,timeout=500,**kw); ok=len(list(d.glob(tag+'*.A.output.0.exr'))); print(s,what,tag,rc,t,'images',ok,'' if ok else txt[-200:].replace('\n',' '),flush=True)
for s in scenes.split(','):
    if what=='stages':
        for tag,t,sp in (('init',0,0),('temporal',1,0),('spatial',0,1),('both',1,1)): go(s,'GATHER','still',tag,dict(enableTemporalResampling=bool(t),enableSpatialResampling=bool(sp)),warm=64,n=8,timing=64)
    if what=='cap':
        for h in (1,2,5,10,20,50,100,250): go(s,'RTXDIU','still',f'h{h:03d}',{'options':{'biasCorrection':'RayTraced','maxHistoryLength':h}},warm=max(64,2*h),n=8,timing=0)
    if what=='neighbors':
        for n in (1,2,3,5,8):
            for r in (10.,30.,60.): go(s,'EXT0','still',f'n{n}_r{int(r):02d}',dict(neighborCount=n,gatherRadius=r),warm=64,n=8,timing=64)
    if what=='seq':
        for me in ms: go(s,me,'seq',me,at=[1,2,3,4,6,8,12,16,24,32,48,64])
    if what=='equal':
        J=json.loads((run.R/'results/main/metrics.json').read_text())
        for T in (10,40): n=max(1,round(T/J[s]['PT']['ms'])); go(s,'PT','ref',f'pt{T:02d}ms_{n}',frames=n)
