# Python side of tools/denoise/dn.dll and access to the stored guide layers
import sys,ctypes,re; sys.path.insert(0,'tools'); import numpy as np,run; from img import load; from PIL import Image
D=run.R/'results/dn'; W,H=1280,720; L=None; P=lambda a:a.ctypes.data_as(ctypes.POINTER(ctypes.c_float))
def lib():
    global L
    if L is None: L=ctypes.CDLL(str(run.R/'tools/denoise/dn.dll')); assert L.ox_init(W,H)==0 and L.sv_init(W,H)==0
    return L
def f4(a): o=np.zeros((H,W,4),np.float32); o[...,:3]=np.nan_to_num(a[...,:3],posinf=0,neginf=0); return o
def f2(a): return np.ascontiguousarray(a[...,:2],np.float32)
def png(p): return np.asarray(Image.open(p))[...,:3].astype(np.float32)/255
def svgf(col,alb,emi,nrm,lz,mv,fw,first):
    out=np.zeros((H,W,4),np.float32); t=ctypes.c_float(); A=[f4(col),f4(alb),f4(emi),f4(nrm),f2(lz),f2(mv),f2(fw)]
    assert lib().sv_run(*map(P,A),P(out),int(first),ctypes.byref(t))==0; return out[...,:3],t.value
def optix(col,alb,nrm,mv,view,first):
    # normals in camera space, flow in pixels from the previous to the current frame
    out=np.zeros((H,W,4),np.float32); t=ctypes.c_float(); A=[f4(np.maximum(col,0)),f4(np.clip(alb,0,1)),f4(nrm@view.T),f2(-mv[...,:2]*np.float32([W,H]))]
    assert lib().ox_run(*map(P,A),P(out),int(first),ctypes.byref(t))==0; return out[...,:3],t.value
def view(s):
    c=re.search(r'camera \[(.*?)\] \[(.*?)\] \[(.*?)\]',(D/s/'guide1/x.txt').read_text()); p,t,u=[np.array([float(x) for x in c.group(i).split(',')]) for i in (1,2,3)]
    z=(p-t)/np.linalg.norm(p-t); x=np.cross(u,z); x/=np.linalg.norm(x); return np.float32([x,np.cross(z,x),z])
