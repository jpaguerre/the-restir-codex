import sys; sys.path.insert(0,'tools'); import run,bench,numpy as np
from img import load
from concurrent.futures import ThreadPoolExecutor
s='bistro'; st,_=bench.step(s); d=run.R/'results/boom'
def one(a):
    tag,me,mv,x,w=a; _,t,txt=run.run(run.scene(s),me,'moves',tag,d,reps=1,warm=w,step=st,move=mv,dirs=[1],timeout=250,extra=x)
    fs=sorted(d.glob(tag+'_m00.A.output.0.exr'))
    if not fs: return f'{tag} no image {txt[-100:]}'
    y=load(fs[0]).max(-1); f=np.isfinite(y); return f'{tag:22s} max {y[f].max():10.1f}  >100: {int((y>100).sum()):7d}  nonfinite {int((~f).sum()):7d} mean {np.clip(y[f],0,100).mean():.4f}'
T={'a':[(f'cgns_mv{m}','CGNS',m,{},32) for m in(1,4,8,16)]+[('gather_mv16','GATHER',16,{},32),('spmis_mv4','SPMIS',4,{},32)],
 'c':[(f'cgns_w{w}','CGNS',16,{},w) for w in(500,1000,2000)]+[('spmis_w2000','SPMIS',16,{},2000),('gather_w2000','GATHER',16,{},2000),('hist_w2000','HIST',16,{},2000)],
 'd':[('cgns_fix','CGNS',16,{},2000),('spmis_fix','SPMIS',16,{},2000),('cv_fix','CV',16,{},2000),('cgns_fix4','CGNS',16,{},4000),('spmis_fix4','SPMIS',16,{},4000),('cv_fix4','CV',16,{},4000)],
 'b':[('cgns_notemp','CGNS',16,{'enableTemporalResampling':False},32),('hist16','HIST',16,{},32),('cgns_r10','CGNS',16,{'gatherRadius':10.},32),('cgns_n4','CGNS',16,{'neighborCount':4},32),('cgns_robust','CGNS',16,{'gatherOption':'Robust'},32),('ext0_16','EXT0',16,{},32)]}
with ThreadPoolExecutor(3) as e:
    for l in e.map(one,T[sys.argv[1]]): print(l,flush=True)
