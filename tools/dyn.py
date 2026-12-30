# Moving camera (C), light (L) and objects (O) in all combinations -> results/dyn. usage: dyn.py scenes(,) methods(,)   Resumable; stop between pairs: touch results/dyn/STOP
import sys,time; sys.path.insert(0,'tools'); import run,bench
D=run.R/'results/dyn'; CO=['','C','L','O','CL','CO','LO','CLO']; REP=4
def go(s,me,conds=CO,reps=REP,**kw):
    d=D/s; f=lambda c,r:d/f"{me}_{c or 'S'}_{r:02d}.A.output.0.exr"; st,_=bench.step(s); dirs=(bench.DIRS.get(s,[1,-1])*2)[:2]; T=0; x=''; rc=0
    for k in range(4):   # programs that crash during movement continue with the remaining combinations
        todo=[c for c in conds if not f(c,reps-1).exists()]
        if not todo: break
        if (D/'STOP').exists(): print('STOPPED before',s,me,flush=True); sys.exit(0)
        rc,t,x=run.run(run.R/f'scenes/anim/{s}.pyscene',me,'dyn',me,d,warm=64,step=st,dirs2=dirs,conds=todo,reps=reps,timeout=600,**kw); T+=t
        if 'EXC' in x: print(x[x.find('EXC'):][:600]); break
    for g in d.glob(me+'_*.M.color.0.exr'): g.unlink()
    if T: print(time.strftime('%H:%M:%S'),s,me,f'{T:.0f}s','complete' if all(f(c,reps-1).exists() for c in conds) else f'INCOMPLETE rc={rc}',flush=True)
if __name__=='__main__':
    (D).mkdir(exist_ok=True)
    for s in sys.argv[1].split(','):
        for me in sys.argv[2].split(','): go(s,me)
