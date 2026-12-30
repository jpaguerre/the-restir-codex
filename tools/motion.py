# Camera motion only: 64 static frames, then four translations that end at the reference view. usage: motion.py out scenes(,) methods(,)
import sys; sys.path.insert(0,'tools'); import run,bench
out,scenes,methods=sys.argv[1:4]
for s in scenes.split(','):
    st,_=bench.step(s); d=run.R/'results'/out/s; kw=dict(warm=64,step=st,move=bench.MOVE.get(s,24),dirs=bench.DIRS.get(s,[1,-1]),timeout=300)
    for me in methods.split(','):
        f=lambda i: d/f'{me}_m{i:02d}.A.output.0.exr'; T=0
        if not all(f(i).exists() for i in range(4)): _,T,x=run.run(run.scene(s),me,'moves',me+'_mv',d,reps=4,**kw)
        rn=lambda: [p.replace(d/p.name.replace(me+'_mv_m',me+'_m')) for p in d.glob(me+'_mv_m??.*.exr')]
        rn()
        for i in range(4):          # programs that crash during the sequence: one process per translation
            for k in range(3):
                if f(i).exists(): break
                _,t,x=run.run(run.scene(s),me,'moves',me+'_mv',d,reps=1,first=i,**kw); T+=t; rn()
        for p in d.glob(me+'_m??.B.output.0.exr'): p.unlink()
        print(s,me,round(T,1),'images',sum(f(i).exists() for i in range(4)),'' if f(3).exists() else x[-200:],flush=True)
