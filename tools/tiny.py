# Bias test at a tiny resolution: long averages against a path-traced average. usage: tiny.py scene w h ref methods(,)
import sys; sys.path.insert(0,'tools'); import numpy as np, run; from img import load
s,w,h,ref=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),sys.argv[4]; d=run.R/'results/smoke'/s
def last(m):
    f=sorted(d.glob(m+'_c?????.B.output.0.exr')); return np.nan_to_num(load(f[-1])[:h,:w].astype(float)),f[-1].name.split('_c')[-1][:5]
r,n=last(ref); print(s,'reference',ref,n,'mean',r.mean()); q=lambda a:a.reshape(h//4,4,w//4,4,3).mean((1,3))
for m in sys.argv[5].split(','):
    x,n=last(m); L=lambda a:a@[.2126,.7152,.0722]; e=q(x)/np.maximum(q(r),1e-3)-1
    print(f"{m:7s} n={n} mean/ref={x.mean()/r.mean():.4f} median|block|={np.median(abs(e)):.4f} signed={np.median(e):+.4f} p95={np.percentile(abs(e),95):.3f} mape={np.mean(abs(L(x)-L(r))/(L(r)+.01)):.4f}")
