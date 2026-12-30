# 1) Area-PT in the kitchen with a new process per movement (its error grows without bound if movements with objects are repeated); 2) recovery after the light has stopped -> results/dynrec. Resumable; stop: results/dyn/STOP
import sys,time; sys.path.insert(0,'tools'); import run,bench
D=run.R/'results/dyn'; E=run.R/'results/dynrec'; ck=lambda: (D/'STOP').exists() and (print('STOPPED',flush=True),sys.exit(0))
def go(s,me,d,tag,**kw):
    st,_=bench.step(s); return run.run(run.R/f'scenes/anim/{s}.pyscene',me,'dyn',tag,d,step=st,timeout=300,**kw)
if sys.argv[1]=='area':
    A=sys.argv[2] if len(sys.argv)>2 else 'AREAPT'
    for c in (('C','L') if A!='AREAPT' else ())+('O','CL','CO','LO','CLO'):
        for r in range(4):
            f=D/'kitchen'/f'{A}_{c}_{r:02d}.A.output.0.exr'
            if f.exists(): continue
            ck(); go('kitchen',A,D/'kitchen'/'tmp'/A,A,warm=64+4*r,dirs2=[[1,-1][r%2]]*2,conds=[c],reps=1); (D/'kitchen/tmp'/A/f'{A}_{c}_00.A.output.0.exr').rename(f); print(f.name,flush=True)
else:
    for s in ('kitchen','veach-ajar'):
        for me in ['GI','FG','FGPLUS','GRPT','SPLATB','AREAPT','GATHER','HIST','BDPT','GDPT','COND']:
            if (E/s/f'{me}_L_r0128.A.output.0.exr').exists(): continue
            ck(); rc,t,x=go(s,me,E/s,me,warm=64,dirs2=[1,-1],conds=['L'],reps=1,after=[1,2,4,8,16,32,64,128]); print(time.strftime('%H:%M:%S'),s,me,rc,f'{t:.0f}s',flush=True)
print('REC_FINISHED',sys.argv[1])
