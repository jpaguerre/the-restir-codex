# Metrics for one benchmark folder. All errors are against the matching (DI/GI) path-traced reference.
import sys,json,glob,re; sys.path.insert(0,'tools'); import numpy as np, run; from img import load,relmse,tm
from scipy.ndimage import uniform_filter
from scipy.fft import dctn,idctn
DI={'PT_DI','RTXDI','RTXDIU','AREA'}; MIRROR={'bathroom','bathroom2'}   # elsewhere the restricted material model makes no difference to these methods, but their path tracer loses light inside water
AA={'GDPT','PTAA'}; RS={'AREA','AREAPT','SPLATB','SPLAT','GATHER','EXT0','SPMIS','CGNS','HIST','MCMC','CV','PG'}
# AA: integrate over the pixel area. RS: additionally, their material model has no perfectly specular reflection (references of tools/refsrs.py)
def ref(s,me): return load(run.R/('results/refrs' if me.split('-')[0] in RS and s in MIRROR else 'results/refaa' if me.split('-')[0] in AA|RS else 'results/ref')/s/f"ref_{'DI' if me.split('-')[0] in DI else 'GI'}.A.output.0.exr")
def gpu(d,me):
    p=d/f'{me}_prof.json'
    if not p.exists(): return np.nan,np.nan
    ev=json.load(open(p)); ev=ev.get('events',ev); g=lambda k: float(np.median(ev[k].get('records') or [ev[k]['stats']['mean']])) if k in ev else np.nan
    ks=[k for k in ev if re.search(r'/M/gpu_?time$',k,re.I)]; kv=[k for k in ev if re.search(r'/VB/gpu_?time$',k,re.I)]
    return (g(ks[0]) if ks else np.nan),(g(kv[0]) if kv else np.nan)
def corr(e,r=4):
    # normalised spatial autocovariance of the error, mean over the (2r+1)^2-1 neighbours; 0 for independent pixels
    v=(e*e).mean(); box=uniform_filter(e,2*r+1,mode='reflect'); n=(2*r+1)**2; return float(((box*e).mean()*n/v-1)/(n-1))
def poisson(p,dx,dy,a=.2):
    # screened Poisson reconstruction, L2, forward differences, Neumann boundaries (the released renderer outputs primal and gradients only)
    h,w=p.shape[:2]; o=np.empty_like(p); ly=2-2*np.cos(np.pi*np.arange(h)/h); lx=2-2*np.cos(np.pi*np.arange(w)/w); D=a*a+ly[:,None]+lx[None]
    for c in range(3):
        gx=dx[...,c].astype(np.float64).copy(); gx[:,-1]=0; gy=dy[...,c].astype(np.float64).copy(); gy[-1]=0
        b=a*a*p[...,c]-gx-gy; b[:,1:]+=gx[:,:-1]; b[1:]+=gy[:-1]; o[...,c]=idctn(dctn(b,type=2,norm='ortho')/D,type=2,norm='ortho')
    return o
def frame(f,me):
    x=np.nan_to_num(load(f),posinf=0,neginf=0)
    if me!='GDPT': return x
    g=lambda c: np.nan_to_num(load(f.replace('.A.output.','.M.'+c+'.')),posinf=0,neginf=0); return poisson(x,g('DX'),g('DY'))
def measure(s,me,d):
    r=ref(s,me); L=lambda x:x@np.float32([.2126,.7152,.0722]); out={}
    S=[frame(f,me) for f in sorted(glob.glob(str(d/f'{me}_s??.A.output.0.exr')))]
    M=[frame(f,me) for f in sorted(glob.glob(str(d/f'{me}_m??.A.output.0.exr')))]
    if not S: return None
    out['still']=float(np.mean([relmse(x,r) for x in S])); out['move']=float(np.mean([relmse(x,r) for x in M])) if M else np.nan
    rl=L(r); w=1/(rl+.01); cap=lambda e:np.clip(e,*np.percentile(e,[.5,99.5]))
    E=[cap((L(x)-rl)*w) for x in S]; E=[e-uniform_filter(e,65) for e in E]
    out['scorr']=float(np.mean([corr(e) for e in E]))
    out['tcorr']=float(np.mean([(a*b).mean()/np.sqrt((a*a).mean()*(b*b).mean()) for a,b in zip(E,E[1:])]))
    X=np.nan_to_num(load(d/f'{me}_long.B.output.0.exr'),posinf=0,neginf=0); B=40; q=lambda a:a[:720//B*B,:1280//B*B].reshape(720//B,B,1280//B,B,3).mean((1,3,4))
    b=q(X)/np.maximum(q(r),1e-3)-1; out['bias']=float(np.median(np.abs(b))); out['ratio']=float(X.mean()/r.mean()); out['long']=relmse(X,r)
    raw=load(d/f'{me}_s00.A.output.0.exr'); out['nonfinite']=int((~np.isfinite(raw).all(-1)).sum()); out['ms'],out['vb']=gpu(d,me); return out
if __name__=='__main__':
    from PIL import Image,ImageDraw
    s,o=sys.argv[1],sys.argv[2]; d=run.R/'results'/o/s; ms=[p.name[:-len('_long.B.output.0.exr')] for p in sorted(d.glob('*_long.B.output.0.exr'))]
    ims=[]
    for me in ms:
        m=measure(s,me,d); print(f'{me:8s}',{k:round(v,4) for k,v in m.items()})
        ims.append((me,tm(load(d/f'{me}_s00.A.output.0.exr'))[::3,::3])); ims.append((me+' long',tm(load(d/f'{me}_long.B.output.0.exr'))[::3,::3]))
    ims.append(('ref GI',tm(ref(s,'PT'))[::3,::3])); ims.append(('ref DI',tm(ref(s,'RTXDI'))[::3,::3])); h,w=ims[0][1].shape[:2]; C=6; W=Image.new('RGB',(C*w,-(-len(ims)//C)*h))
    for i,(n,a) in enumerate(ims): im=Image.fromarray(a); ImageDraw.Draw(im).text((4,2),n,fill=(255,0,0)); W.paste(im,(i%C*w,i//C*h))
    W.save(d/'sheet.png')
