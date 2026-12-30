# Renders the frame sequences of the denoising study. usage: dnseq.py scenes(,) methods(,)|guides
# Resumable: every (scene, method) pair is rendered into <method>.part and renamed when complete; finished pairs are skipped.
# To stop between pairs create the file results/dn/STOP.
import sys,time,shutil; sys.path.insert(0,'tools'); import run,bench
D=run.R/'results/dn'; WARM,N=64,32; VER='kitchen'
def go(s,name,method,mode,**kw):
    d=D/s/name
    if d.exists(): return
    if (D/'STOP').exists(): print('STOPPED before',s,name,flush=True); sys.exit(0)
    st,_=bench.step(s); mv=bench.MOVE.get(s,24); dirs=bench.DIRS.get(s,[1,-1]); dirs=(dirs*2)[:2]; w=D/s/(name+'.part')
    kw=dict(dict(warm=WARM,n=N,step=st,move=mv,dirs2=dirs,seqs='abc',timeout=600),**kw); need=lambda q:N if q=='a' else mv+1
    have=lambda q:len(list(w.glob(f'x_{q}{need(q)-1:02d}.*.exr')))>0; T=0; x=''
    if mode=='guide': kw['warm']=0 if kw.get('check') else 1; kw['n']=6 if kw.get('check') else 1
    for k in range(4):
        if k==0 and w.exists(): shutil.rmtree(w)       # leftovers of an interrupted run of this script
        todo=''.join(q for q in 'abc' if not (len(list(w.glob('x_a00.*.exr')))>0 if (mode=='guide' and q=='a') else have(q)))
        if not todo: break
        rc,t,x=run.run(run.scene(s),method,mode,'x',w,**dict(kw,seqs=todo if k==0 or method!='GDPT' else todo[0])); T+=t
        if 'EXC' in x: print(x[x.find('EXC'):][:500]); break
    else: todo=''.join(q for q in 'abc' if not (len(list(w.glob('x_a00.*.exr')))>0 if (mode=='guide' and q=='a') else have(q)))
    if todo: print('FAILED',s,name,todo,rc,flush=True); return
    for f in w.glob('x_*.M.color.0.exr'):
        if mode!='guide': f.unlink()
    w.rename(d); print(time.strftime('%H:%M:%S'),s,name,f'{T:.0f}s',sum(1 for _ in d.glob('*.exr')),'files',flush=True)
if __name__=='__main__':
    for s in sys.argv[1].split(','):
        for me in sys.argv[2].split(','):
            if me=='guides':
                go(s,'guide1','PT','guide',sub=1,save=['color','albedo','spec','normal','emissive','linearZ','mvec','fw','mask'],extra=dict(maxSurfaceBounces=0))
                if s==VER: go(s,'svgfcheck','PT','guide',sub=1,save=['color','albedo','normal','emissive','linearZ','mvec','fw','svgf'],extra=dict(maxSurfaceBounces=3),check=1)
                go(s,'guide16','PT','guide',sub=16,save=['color','albedo','spec','normal','emissive'],extra=dict(maxSurfaceBounces=0))
            else: go(s,me,me,'seq')
