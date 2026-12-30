# L1 screened Poisson reconstruction of gradient-domain ReSTIR (iteratively reweighted least squares) compared with L2 -> results/gdl1.json
import sys,json,glob; sys.path.insert(0,'tools'); import numpy as np,run,metrics; from img import load,relmse; from scipy.fft import dctn,idctn; from concurrent.futures import ProcessPoolExecutor
D=run.R/'results/main'; A=.2
gx=lambda u:np.diff(u,axis=1,append=u[:,-1:]); gy=lambda u:np.diff(u,axis=0,append=u[-1:])
def div(a,b): o=-a-b; o[:,1:]+=a[:,:-1]; o[1:]+=b[:-1]; return o       # adjoint of the gradients
def l1(p,dx,dy,it=16,cg=24):
    dx=dx.astype(np.float32).copy(); dy=dy.astype(np.float32).copy(); dx[:,-1]=0; dy[-1]=0; p=p.astype(np.float32); x=metrics.poisson(p,dx,dy).astype(np.float32); h,w=p.shape[:2]
    K=((2-2*np.cos(np.pi*np.arange(h)/h))[:,None]+(2-2*np.cos(np.pi*np.arange(w)/w))[None]+A*A).astype(np.float32)[...,None]; pre=lambda r:idctn(dctn(r,axes=(0,1),norm='ortho')/K,axes=(0,1),norm='ortho')
    for i in range(it):
        eps=.05*.7**i+1e-4; n=lambda e:1/(np.sqrt((e*e).sum(-1,keepdims=True))+eps); wp,wx,wy=n(A*(x-p)),n(gx(x)-dx),n(gy(x)-dy); s=np.median(np.concatenate([wx.ravel()[::97],wy.ravel()[::97]])); wp,wx,wy=wp/s,wx/s,wy/s
        op=lambda u:A*A*wp*u+div(wx*gx(u),wy*gy(u)); r=A*A*wp*p+div(wx*dx,wy*dy)-op(x); z=pre(r); q=z; rz=(r*z).sum()
        for _ in range(cg): Ap=op(q); a=rz/((q*Ap).sum()+1e-20); x=x+a*q; r=r-a*Ap; z=pre(r); n2=(r*z).sum(); q=z+n2/(rz+1e-20)*q; rz=n2
    return x
def one(a):
    s,k=a; r=metrics.ref(s,'GDPT'); L=lambda c:np.nan_to_num(load(str(D/s/f'GDPT_{k}.{c}.0.exr')),posinf=0,neginf=0); p,dx,dy=L('A.output'),L('M.DX'),L('M.DY'); x2=metrics.poisson(p,dx,dy); x1=l1(p,dx,dy); return s,k,relmse(p,r),relmse(x2,r),relmse(x1,r),float(x1.mean()/r.mean()),float(x2.mean()/r.mean())
if __name__=='__main__':
    f=run.R/'results/gdl1.json'; o=json.loads(f.read_text()) if f.exists() else {}
    T=[(s,k) for s in sys.argv[1].split(',') for k in ('s00','m00') if f'{s}/{k}' not in o]
    with ProcessPoolExecutor(3) as e:
        for v in e.map(one,T): print(*v[:2],'primal %.3f L2 %.4f L1 %.4f  mean L1 %.3f L2 %.3f'%v[2:],flush=True); o[f'{v[0]}/{v[1]}']=[float(z) for z in v[2:]]; f.write_text(json.dumps(o))
