# Renders the camera path of every scene (positions only) and reports how the visible depth changes; detects paths that leave the room
import sys; sys.path.insert(0,'tools'); import run,bench,re,numpy as np; from img import load
for s in sys.argv[1].split(','):
    st,z=bench.step(s); d=run.R/'results/ref'/s; c=re.search(r'camera \[(.*?)\] \[(.*?)\] \[(.*?)\]',(d/'pos.txt').read_text()); P,T,U=[np.array([float(x) for x in c.group(i).split(',')]) for i in (1,2,3)]
    F=(T-P)/np.linalg.norm(T-P); o=[]
    for sg in (1,-1):
        for k in (24,16,8,1):
            q=P-sg*k*np.array(st); out=run.R/'results/path'/s; tag=f'p{sg}_{k}'
            run.CAM.clear(); run.run(run.scene(s),'PT','pos',tag,out,cam=dict(position=q.tolist(),target=(q+T-P).tolist(),up=U.tolist()))
            X=load(out/f'{tag}.G.posW.0.exr'); v=np.abs(X).sum(-1)>0; D=((X-q)@F)[v]; o.append(f'{100*(~v).mean():.0f}%/{np.median(D)/z:.2f}/{np.percentile(D,5)/z:.2f}')
    print(f'{s:15s} +: '+'  '.join(o[:4])+'   -: '+'  '.join(o[4:]),flush=True)
