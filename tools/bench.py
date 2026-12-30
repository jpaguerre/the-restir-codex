# Benchmark driver. usage: bench.py out frames max_s scenes(,) methods(,)     resumes: finished pairs are skipped
import sys, json, re, pathlib, time; sys.path.insert(0,'tools'); import run, numpy as np; from img import load
# directions along which the camera path stays inside the room (tools/pathcheck.py), and shorter paths
DIRS={'staircase2':[1],'classroom':[1],'bathroom':[-1],'living-room':[-1],'bedroom':[-1]}; MOVE={'bistro':16}
PX=8  # camera speed: pixels per frame at the median visible distance
def step(s):
    d=run.R/'results/ref'/s; f=d/'pos.G.posW.0.exr'
    if not f.exists(): print(run.run(run.scene(s),'PT','pos','pos',d))
    c=re.search(r'camera \[(.*?)\] \[(.*?)\] \[(.*?)\] (\S+)',(d/'pos.txt').read_text()); P,T,U=[np.array([float(x) for x in c.group(i).split(',')]) for i in (1,2,3)]; fl=float(c.group(4))
    X=load(f).reshape(-1,3); X=X[np.abs(X).sum(1)>0]; F=(T-P)/np.linalg.norm(T-P); z=float(np.median((X-P)@F)); R=np.cross(F,U); R/=np.linalg.norm(R)
    px=z*24.0/fl/720     # world size of one pixel at depth z (Falcor frame height 24 mm)
    return (R*px*PX).tolist(), z
if __name__=="__main__":
    out,frames,max_s,scenes,methods=sys.argv[1:6]
    for s in scenes.split(','):
        st,z=step(s)
        for me in methods.split(','):
            d=run.R/'results'/out/s; tag=me.replace('@','-')
            if (d/f'{tag}_m03.A.output.0.exr').exists(): continue
            for attempt in range(3):  # some programs crash sporadically; every attempt is logged
                rc,t,txt=run.run(run.scene(s),me,'bench',tag,d,timeout=900,warm=64,n=8,timing=64,frames=int(frames),max_s=float(max_s),move=MOVE.get(s,24),dirs=DIRS.get(s,[1,-1]),reps=4,step=st)
                if rc==0 and (d/f'{tag}_m03.A.output.0.exr').exists(): break
                print('RETRY',s,me,attempt,rc,flush=True)
                if 'EXC' in txt or rc=='timeout' or me=='GDPT': break  # GDPT: motion phase is run by motion.py
            for f in d.glob(tag+'_[sm]??.B.output.0.exr'): f.unlink(missing_ok=True)
            for f in [*d.glob(tag+'_long.A.output.0.exr'),*d.glob(tag+'_*.M.color.0.exr'),*d.glob(tag+'_long.M.*.exr')]: f.unlink(missing_ok=True)
            print(time.strftime('%H:%M:%S'),s,me,rc,f'{t}s',re.sub(r'\s+',' ',txt[txt.find('EXC'):][:300] if 'EXC' in txt else txt[txt.find('long'):][:60]),flush=True)
