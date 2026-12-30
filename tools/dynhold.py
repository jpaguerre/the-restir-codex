# Control for tools/dyn.py: 64 static frames in the START configuration before the light moves; and history cap. -> results/dynhold. Resumable; stop: results/dyn/STOP
import sys,time; sys.path.insert(0,'tools'); import run,bench
D=run.R/'results/dyn'; E=run.R/'results/dynhold'
CAP={'GATHER':'maxHistoryLength'}
if __name__=='__main__':
    for s in ('kitchen','veach-ajar'):
        for me in ['GI','FG','FGPLUS','GRPT','GRPTU','COND','SPLATB','GATHER','BDPT','HIST','GDPT']:
            if (E/s/f'{me}_L_01.A.output.0.exr').exists(): continue
            if (D/'STOP').exists(): print('STOPPED'); sys.exit()
            st,_=bench.step(s); rc,t,x=run.run(run.R/f'scenes/anim/{s}.pyscene',me,'dyn',me,E/s,step=st,timeout=300,warm=64,hold=64,dirs2=[1,-1],conds=['L'],reps=2); print(time.strftime('%H:%M:%S'),s,me,rc,f'{t:.0f}s',x[x.find('EXC'):][:200] if 'EXC' in x else '',flush=True)
    print('HOLD_FINISHED')
