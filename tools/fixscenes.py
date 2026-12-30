# Scene repairs applied after the first run of the benchmark; originals are kept in scenes/ply_original and scenes/pbrt_original.
# 1) zero-area triangles are removed: their undefined normals overwrite those of large triangles that share vertices, which renders walls black
# 2) distant lights are removed: most path-reuse programs sample only emissive triangles and environment maps
import re,shutil,pathlib,numpy as np
B=pathlib.Path('scenes/bitterli')
for f in ('staircase2/models/Mesh000','staircase2/models/Mesh009','classroom/models/Mesh042'):
    p=B/(f+'.ply')
    if not p.exists(): continue
    b=p.read_bytes(); e=b.index(b'end_header\n')+11; h=b[:e].decode('latin1'); nv=int(re.search(r'vertex (\d+)',h)[1]); nf=int(re.search(r'face (\d+)',h)[1]); n=len(re.findall(r'property float (\w+)',h))
    v=b[e:e+nv*4*n]; P=np.frombuffer(v,'<f4').reshape(nv,n)[:,:3].astype(float); F=np.frombuffer(b[e+len(v):],np.dtype([('n','u1'),('i','<i4',3)]),nf); I=F['i']
    a=np.linalg.norm(np.cross(P[I[:,1]]-P[I[:,0]],P[I[:,2]]-P[I[:,0]]),axis=1)/2; k=a>1e-12
    if k.all(): print(f,'already clean'); continue
    bk=pathlib.Path('scenes/ply_original')/p.parent.parent.name/p.name; bk.parent.mkdir(parents=True,exist_ok=True); bk.exists() or shutil.copy2(p,bk)
    p.write_bytes(re.sub(r'element face \d+',f'element face {k.sum()}',h).encode('latin1')+v+F[k].tobytes()); print(f,'removed',(~k).sum(),'of',nf,'first byte 0x0A' if v[0]==10 else '')
for s in ('lamp','classroom','dining-room'):
    p=B/s/'scene-v4.pbrt'
    if not p.exists(): continue
    t=p.read_text(); u,c=re.subn(r'LightSource "distant"\n(?:\s+"[^\n]*\n)+','',t)
    if not c: print(s,'already done'); continue
    bk=pathlib.Path('scenes/pbrt_original')/s/p.name; bk.parent.mkdir(parents=True,exist_ok=True); bk.exists() or shutil.copy2(p,bk); p.write_text(u,newline='\n'); print(s,'removed',c,'distant light;',len(t)-len(u),'characters')
