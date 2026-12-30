# Perceptual and signal measures of single frames (static and after motion) -> results/main/quality.json (resumable). usage: quality.py [scenes]
import sys,json,warnings; warnings.filterwarnings('ignore'); sys.path.insert(0,'tools'); import numpy as np,run,metrics
from concurrent.futures import ProcessPoolExecutor
D=run.R/'results/main'
from scipy.ndimage import gaussian_filter
def ssim(a,b):
    # Wang et al. 2004: Gaussian window with standard deviation 1.5, data range 1
    g=lambda v:gaussian_filter(v,1.5,truncate=3.5); ma,mb=g(a),g(b); va,vb,c=g(a*a)-ma*ma,g(b*b)-mb*mb,g(a*b)-ma*mb; return float((((2*ma*mb+1e-4)*(2*c+9e-4))/((ma*ma+mb*mb+1e-4)*(va+vb+9e-4))).mean())
def one(a):
    import flip_evaluator as F
    s,me=a; r=metrics.ref(s,me); o={}; g=lambda v:np.clip(np.where(v<=.0031308,12.92*v,1.055*np.maximum(v,1e-9)**(1/2.4)-.055),0,1); b=g(r)
    for k,t in (('s','s0[0-3]'),('m','m0[0-3]')):
        Q=[]
        for p in sorted(D.joinpath(s).glob(f'{me}_{t}.A.output.0.exr'))[:2]:
            x=np.maximum(metrics.frame(str(p),me),0); q=g(x); Q.append((-10*np.log10(((q-b)**2).mean()+1e-12),np.median(np.abs(x-r)/(r+.01)),np.abs(x-r).sum()/r.sum(),ssim((q@[.2126,.7152,.0722]).astype(np.float64),(b@[.2126,.7152,.0722]).astype(np.float64)),F.evaluate(r.astype(np.float32),x.astype(np.float32),'HDR',inputsRGB=False,applyMagma=False,computeMeanError=True)[1]))
        if Q: o[k]=dict(zip(('psnr','medape','mae','ssim','flip'),map(float,np.mean(Q,0))))
    return a,o
if __name__=='__main__':
    f=D/'quality.json'; J=json.loads(f.read_text()) if f.exists() else {}; S=sys.argv[1].split(',') if len(sys.argv)>1 else [d.name for d in D.iterdir() if d.is_dir()]
    T=[(s,p.name.split('_s00')[0]) for s in S for p in sorted((D/s).glob('*_s00.A.output.0.exr'))]; T=[t for t in T if 'm' not in J.get(t[0],{}).get(t[1],{}) and (D/t[0]/f'{t[1]}_m03.A.output.0.exr').exists()]
    with ProcessPoolExecutor(4) as e:
        for (s,m),o in e.map(one,T): J.setdefault(s,{})[m]=o
    f.write_text(json.dumps(J,indent=1)); print(len(T),'new')
