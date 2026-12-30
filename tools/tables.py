# Motion, perceptual quality and caustics tables. Missing data yield dashes.
import sys,json; sys.path.insert(0,'tools'); sys.argv=sys.argv[:1]; import numpy as np, run, report as R
from img import load,relmse
P=R.P; f=R.f; GI=R.GI; DI=R.DI; Qf=R.D/'quality.json'; Q=json.loads(Qf.read_text()) if Qf.exists() else {}
X={'GATHER':'Gather','MCMC':'MCMC','HIST':'Hist','PG':'PG','SPMIS':'SPMIS','CGNS':'CGNS','CV':'CV'}; R.N.update(X)
def motion():
    h=' & '.join(R.N[m] for m in DI+GI); t=(P/'tab_static.tex').read_text(); i=t.index(r'\midrule'); 
    t=r'''\begin{table*}[t]
\centering
\caption{Relative mean squared error of single frames at the end of a camera motion, averaged over four translations. The lowest value among the methods for direct illumination and among those for global illumination is in bold, and a dash denotes a combination that is not supported or did not complete}
\label{tab:motion}'''+t[t.index('\n\\fontsize'):i]+r'\midrule'+'\n'+'\n'.join(R.table('move'))+'\n\\midrule\nGeometric mean & '+' & '.join(f(R.gm(m,'move')) for m in DI+GI)+' \\\\\n\\bottomrule\n\\end{tabular}\n\\end{table*}\n'
    (P/'tab_motion.tex').write_text(t)
def quality():
    S=[s for s in R.AR if s in Q]; r=[]; ms=DI+GI+list(X)
    v=lambda m,k,c: [Q[s][m][k][c] for s in S if m in Q[s] and k in Q[s][m]]
    M={m:[np.mean(v(m,k,c)) if v(m,k,c) else np.nan for k in 'sm' for c in ('psnr','ssim','flip','mae','medape')] for m in ms}
    best=lambda grp,j: (np.nanmax if j%5<2 else np.nanmin)([M[m][j] for m in grp]) if np.isfinite([M[m][j] for m in grp]).any() else None
    for grp in (DI,GI+list(X)):
        B=[best(grp,j) for j in range(10)]
        for m in grp:
            if m in ('PT','GATHER'): r.append(r'\midrule')
            c=[]
            for j,z in enumerate(M[m]): q='--' if not np.isfinite(z) else (f'{z:.1f}' if j%5==0 else f'{z:.3f}'); c.append(r'\textbf{%s}'%q if B[j] is not None and z==B[j] else q)
            r.append(R.N[m]+' & '+' & '.join(c)+r' \\')
    (P/'tab_quality.tex').write_text(r'''\begin{table*}[t]
\centering
\caption{Further error measures of single frames, averaged over the scenes with area light sources. PSNR (dB) and the structural similarity index SSIM are computed after gamma correction; higher values are better. For the perceptual difference FLIP, the mean absolute error relative to the mean of the reference (MAE), and the median relative error (MedRE), lower values are better}
\label{tab:quality}
\fontsize{7.6}{9.2}\selectfont
\setlength{\tabcolsep}{5pt}
\begin{tabular}{@{}lrrrrr@{\hspace{14pt}}rrrrr@{}}
\toprule
& \multicolumn{5}{c}{Static camera} & \multicolumn{5}{c}{Camera motion} \\
\cmidrule(r){2-6}\cmidrule(l){7-11}
Method & PSNR & SSIM & FLIP & MAE & MedRE & PSNR & SSIM & FLIP & MAE & MedRE \\
\midrule
'''+'\n'.join(r)+'\n\\bottomrule\n\\end{tabular}\n\\end{table*}\n')
def psms():
    import re; D=run.R/'results/psms'; S=[('slabs','Refractive slabs'),('slab_plane','Slab and mirror'),('plane','Reflective plane'),('pool','Swimming pool')]; r=[]
    g=lambda p: np.nan_to_num(load(p),posinf=0,neginf=0); last=lambda s,m: g(sorted((D/s).glob(m+'_c?????.B.output.0.exr'))[-1]); q=lambda a:a[:720,:1280].reshape(18,40,32,40,3).mean((1,3,4))
    for s,l in S:
        ref=g(D/s/'ref.A.output.0.exr')
        for m,n in (('PT','PT'),('PSMS_NR','no reuse'),('PSMS','PSMS')):
            # the path-traced image is noisy in the caustics: energy is compared with it per block, noise with the long average of the other PSMS variant
            x=last(s,m); o=last(s,'PSMS_NR' if m=='PSMS' else 'PSMS'); j=json.loads((D/s/f'{m}_prof.json').read_text()); j=j.get('events',j); k=[z for z in j if re.search(r'/M/gpu_?time$',z,re.I)][0]; ms=np.median(j[k]['records'])
            e=relmse(g(D/s/f'{m}_c00064.A.output.0.exr'),o); k=q(ref)>.01*ref.mean(); c=q(x).mean()/q(ref).mean(); b=np.mean(np.abs(q(x)[k]/q(ref)[k]-1)>.1); r.append(f"{l if m=='PT' else ''} & {n} & {ms:.1f} & {f(e)} & {f(e*ms)} & {c:.3f} & {100*b:.0f} \\\\")
        r.append(r'\midrule')
    (P/'tab_psms.tex').write_text(r'''\begin{table}[t]
\centering
\caption{Caustics. Execution time (ms), relMSE of the 64th frame, product of both, ratio of the mean value of the long-run average to that of a path-traced image, and proportion of image blocks that deviate from this image by more than 10\%, for path tracing, for manifold sampling without reuse, and for PSMS-ReSTIR. The relMSE is computed with respect to the long-run average of the other variant of manifold sampling, because path tracing does not converge in the caustics}
\label{tab:psms}
\fontsize{7.6}{9.2}\selectfont
\setlength{\tabcolsep}{2.3pt}
\begin{tabular}{@{}llrrrrr@{}}
\toprule
Scene & Method & Time & relMSE & Product & Ratio & Blocks \\
\midrule
'''+'\n'.join(r[:-1])+'\n\\bottomrule\n\\end{tabular}\n\\end{table}\n')
def equal():
    # path tracing with the time budget of the reuse methods
    import metrics; E=run.R/'results/extra/equal'; r=[]; C={k:[] for k in range(7)}
    for s in R.AR:
        d=E/s; v=[]
        for T in (10,40):
            fs=[p for p in d.glob(f'pt{T:02d}ms_*.A.output.0.exr') if '_half' not in p.name]; v.append(relmse(np.nan_to_num(load(fs[0])),metrics.ref(s,'PT')) if fs else np.nan)
        w=[R.g(s,m,'still') for m in ('GRPT','AREAPT','SPLATB')]+[R.g(s,m,'still') for m in ('BDPT','GDPT')]; a=[v[0],*w[:3],v[1],*w[3:]]
        for k,x in enumerate(a): C[k].append(x)
        b=[min(a[:4]),min(a[4:])]; r.append(R.S[s]+' & '+' & '.join((r'\textbf{%s}'%f(x) if x==b[k>3] else f(x)) if np.isfinite(x) else '--' for k,x in enumerate(a))+r' \\')
    r.append(r'\midrule Geometric mean & '+' & '.join(f(float(np.exp(np.nanmean(np.log(C[k]))))) if np.isfinite(C[k]).any() else '--' for k in range(7))+r' \\')
    (P/'tab_equal.tex').write_text(r'''\begin{table}[t]
\centering
\caption{Comparison with path tracing at equal time (relMSE, static camera). The columns PT contain as many samples per pixel as can be computed in 10~ms and 40~ms, respectively. The execution times of the methods in the left group are between 5 and 12~ms and those of the methods in the right group approximately 40~ms}
\label{tab:equal}
\fontsize{7.1}{8.8}\selectfont
\setlength{\tabcolsep}{1.6pt}
\begin{tabular}{@{}lrrrr@{\hspace{5pt}}rrr@{}}
\toprule
& \multicolumn{4}{c}{10 ms} & \multicolumn{3}{c}{40 ms} \\
\cmidrule(r){2-5}\cmidrule(l){6-8}
Scene & PT & PT-R & Area-PT & Splat & PT & BDPT & Grad \\
\midrule
'''+'\n'.join(r)+'\n\\bottomrule\n\\end{tabular}\n\\end{table}\n')
if __name__=='__main__': R.write(); motion(); quality(); psms(); equal(); print('tables ok')
