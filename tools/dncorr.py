# Spatial and temporal correlation of the noisy error at the end of the camera motion -> results/dn/corr_motion.json
import sys,json; sys.argv=['x']; sys.path.insert(0,'tools'); import numpy as np,metrics,run; from metrics import frame,ref,corr; from scipy.ndimage import uniform_filter
from concurrent.futures import ProcessPoolExecutor
D=run.R/'results/dn'; ME=['PT','GI','FG','FGPLUS','COND','CONDU','GRPT','GRPTU','SPLATB','AREAPT','GATHER','HIST','BDPT','GDPT']; L=np.float32([.2126,.7152,.0722])
def one(a):
    s,me=a; r=ref(s,me)@L; o=[]
    for q in 'bc':
        f=sorted((D/s/me).glob(f'x_{q}??.A.output.0.exr'))[-1]; e=(frame(str(f),me)@L-r)/(r+.01); e=np.clip(e,*np.percentile(e,[.5,99.5])); e=e-uniform_filter(e,65); o.append((corr(e),corr(e,1)))
    return a,np.mean(o,0).tolist()
if __name__=='__main__':
    S=['veach-ajar','kitchen','bistro','coffee']; J={}
    with ProcessPoolExecutor(5) as e:
        for (s,m),v in e.map(one,[(s,m) for s in S for m in ME]): J.setdefault(s,{})[m]=v
    (D/'corr_motion.json').write_text(json.dumps(J))
    for m in ME: print(f'{m:7s}',' '.join(f'{J[s][m][0]:.3f}/{J[s][m][1]:.3f}' for s in S))
    from scipy.stats import rankdata
    M=[m for m in ME if m not in('GRPTU','CONDU')]; rd=lambda s,m:json.loads((D/'m'/f'{s}_{m}.json').read_text())
    for k in('optix','svgf'):
        for w in(0,1):
            o=[]
            for s in S:
                n=np.log([rd(s,m)['noisy']['m']['relmse'] for m in M]); a=rankdata([J[s][m][w] for m in M]); b=rankdata(np.log([rd(s,m)[k]['m']['relmse'] for m in M])-n); r=np.corrcoef([a,b,rankdata(n)]); o.append((round(float(r[0,1]),2),round(float((r[0,1]-r[0,2]*r[1,2])/np.sqrt((1-r[0,2]**2)*(1-r[1,2]**2))),2)))
            print(k,('9x9','3x3')[w],'(rank corr with gain, partial)',o)
