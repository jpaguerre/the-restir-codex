import OpenEXR, numpy as np
def load(p):
    with OpenEXR.File(str(p)) as f:
        c=f.channels(); k=next(iter(c)); a=c[k].pixels
        if a.ndim==2: a=np.stack([c[x].pixels for x in 'RGB'],-1)
        return a[...,:3].astype(np.float32)
def tm(a,e=1.0):
    a=np.nan_to_num(a)*e; return (np.clip(np.where(a<=.0031308,12.92*a,1.055*np.maximum(a,1e-9)**(1/2.4)-.055),0,1)*255).astype(np.uint8)
def relmse(a,r,trim=.001):
    a=np.nan_to_num(a,posinf=0,neginf=0); e=((a-r)**2/(r**2+1e-2)).mean(-1).ravel(); k=int(e.size*(1-trim)); return float(np.partition(e,k)[:k].mean())
def mape(a,r): return float((np.abs(np.nan_to_num(a)-r)/(r+1e-2)).mean())
