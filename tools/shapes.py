# Lists the shapes of a pbrt scene in file order with material, area light and world bounds
import sys,re,pathlib,struct,numpy as np
def plyb(p):
    b=open(p,'rb').read(); e=b.index(b'end_header\n')+11; h=b[:e].decode('latin1'); n=int(re.search(r'element vertex (\d+)',h).group(1)); v=h[h.index('element vertex'):h.index('element face')]; k=len(re.findall('property float',v))
    X=np.frombuffer(b,'<f4',n*k,e).reshape(n,k)[:,:3] if 'binary_little' in h else np.array([l.split()[:3] for l in b[e:].decode().splitlines()[:n]],float); return X
def shapes(s):
    d=pathlib.Path('scenes/bitterli')/s; mat=None; al=False; st=[]; T=np.eye(4); out=[]
    txt=re.sub(r'\n\s*(?=")',' ',open(d/'scene-v4.pbrt',errors='ignore').read()); txt=re.sub(r'\[([^\]]*)\]',lambda m:'['+' '.join(m.group(1).split())+']',txt)
    for l in txt.splitlines():
        l=l.strip()
        if l.startswith('AttributeBegin'): st.append((mat,al,T))
        elif l.startswith('AttributeEnd'): mat,al,T=st.pop()
        elif l.startswith('WorldBegin'): T=np.eye(4)
        elif l.startswith('NamedMaterial'): mat=l.split('"')[1]
        elif l.startswith('AreaLight'): al=True
        elif l.startswith('Transform') and '[' in l: T=np.array([float(x) for x in re.search(r'\[(.*?)\]',l).group(1).split()]).reshape(4,4).T
        elif l.startswith('Shape'):
            f=re.search(r'"([^"]+\.ply)"',l); P=re.search(r'point3? P"\s*\[(.*?)\]',l)
            X=plyb(d/f.group(1).strip()) if f else np.array(P.group(1).split(),float).reshape(-1,3) if P else np.zeros((1,3))
            X=X@T[:3,:3].T+T[:3,3]; out.append((mat,al,np.allclose(T,np.eye(4)),X.min(0),X.max(0),l.split('"')[1]))
    return out
if __name__=='__main__':
    for i,(m,a,I,lo,hi,k) in enumerate(shapes(sys.argv[1])): print(i,m,'LIGHT' if a else '','I' if I else 'T',k,np.round(lo,2),np.round(hi,2))
