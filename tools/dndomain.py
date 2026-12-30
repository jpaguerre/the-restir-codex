# Correlation of the error vs. denoising gain, controlled for the noisy error and for the integration domain (pixel area or center)
import sys,json; sys.path.insert(0,'tools'); sys.argv=['x']; import numpy as np,metrics,run,report; from scipy.stats import rankdata
S=['veach-ajar','kitchen','bistro','coffee']; M=['PT','GI','FG','FGPLUS','COND','GRPT','SPLATB','AREAPT','GATHER','HIST','BDPT','GDPT']; aa=np.array([m in metrics.AA|metrics.RS for m in M],float); D=run.R/'results/dn'
rd=lambda s,m:json.loads((D/'m'/f'{s}_{m}.json').read_text()); CM=json.loads((D/'corr_motion.json').read_text()); J=report.J
def pc(y,x,Z):
    Z=np.c_[np.ones(len(x)),Z]; r=lambda v:v-Z@np.linalg.lstsq(Z,v,rcond=None)[0]; return np.corrcoef(r(x),r(y))[0,1]
print([m for m,a in zip(M,aa) if a])
for z in 'sm':
    for k in('optix','svgf'):
        o=[]
        for s in S:
            n=np.log([rd(s,m)['noisy'][z]['relmse'] for m in M]); g=np.log([rd(s,m)[k][z]['relmse'] for m in M])-n
            a,b,nn=rankdata([J[s][m]['scorr'] if z=='s' else CM[s][m][0] for m in M]),rankdata(g),rankdata(n)
            o.append(tuple(round(float(v),2) for v in(np.corrcoef(a,b)[0,1],pc(b,a,nn[:,None]),pc(b,a,aa[:,None]),pc(b,a,np.c_[nn,aa]))))
        print(z,k,'corr | noisy | domain | both',o)
