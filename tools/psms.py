# PSMS-ReSTIR on the scenes of its authors: path-traced reference, convergence and equal-time comparison.
# usage: psms.py ref|conv scenes(,) [w h frames max_s [methods]]
import sys,json,os,re,pathlib,subprocess,time
R=pathlib.Path(__file__).resolve().parent.parent; F=R/'methods/PSMS-ReSTIR'; X=F/'build/windows-ninja-msvc/bin/Release/Mogwai.exe'; OUT=R/'results/psms'
SC=dict(slab_plane=('SlabAndPlane','SlabAndPlane/SlabAndPlane'),slabs=('DoubleRefractiveSlabs','DoubleRefractiveSlab/DoubleRefractiveSlab'),plane=('ReflectivePlane','ReflectivePlane/plane'),pool=('SwimmingPool','SwimmingPool/pool'))
def props(s,me):
    t=(F/'scripts'/(SC[s][0]+'.py')).read_text(); d=eval(t[t.index('gPathTracerParams = ')+20:t.index('PathTracer = createPass')].strip())
    d.pop('hackDI',None); d['useRTXDI']=False       # direct light by next event estimation in both programs, so only the caustics differ
    if me=='PT': d['usePSMSReSTIR']=False; d.pop('PSMSReSTIROptions')
    if me=='PSMS_NR': d['PSMSReSTIROptions'].update(useTemporalResampling=False,useSpatialResampling=False)
    return d
def run(s,me,mode,w,h,frames,max_s,sub=''):
    o=OUT/(s+sub); o.mkdir(parents=True,exist_ok=True); tag=('ref' if mode=='ref' else me)
    J=dict(mode=mode,tag=tag,out=str(o).replace('\\','/'),scene=str(F/'scenes'/(SC[s][1]+'.pyscene')).replace('\\','/'),keepmat=1,w=w,h=h,frames=frames,max_s=max_s,half=frames//2,props=props(s,me),
      edges=[[a,a] for a in 'vbuffer viewW mvec frameS frameT posU posV normU normV'.split()],**{'pass':'PathTracer'})
    if mode=='conv': J['timing']=64
    j=o/(tag+'_job.json'); j.write_text(json.dumps(J)); lf=o/(tag+'_run.log'); t=time.time()
    with open(lf,'w') as f:
        try: rc=subprocess.run([str(X),'--headless','--script',str(R/'tools/harness2.py')],cwd=X.parent,env={**os.environ,'RESTIR_JOB':str(j)},stdout=f,stderr=subprocess.STDOUT,timeout=max_s+240).returncode
        except subprocess.TimeoutExpired: rc='timeout'
    L=lf.read_text(errors='replace'); bad=[l for l in L.splitlines() if re.search(r'\(Error\)|\(Fatal\)|error',l,re.I)][:6]
    tx=(o/(tag+'.txt')); print(s,me,mode,rc,round(time.time()-t,1),(tx.read_text()[-120:] if tx.exists() else 'NO LOG').replace('\n',' | '),*bad,sep='  ',flush=True)
if __name__=='__main__':
    mode,ss=sys.argv[1:3]; a=sys.argv[3:]; w,h,n,ms=[int(x) for x in (a[:4] if len(a)>=4 else (1280,720,4096,60))]; sub='' if w==1280 else f'_{w}'
    for s in ss.split(','):
        for me in (['PT'] if mode=='ref' else a[4].split(',') if len(a)>4 else ['PT','PSMS']): run(s,me,mode,w,h,n,ms,sub)
