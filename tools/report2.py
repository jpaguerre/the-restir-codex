# Tables for the common-basis comparison (Gather and the six reimplementations) and for the convergence test.
import sys,json; sys.path.insert(0,'tools'); sys.argv=sys.argv[:1]+['main']; import numpy as np, run, converge
import report as R
P=R.P; f=R.f; X={'GATHER':'Gather','MCMC':'MCMC','HIST':'Hist','PG':'PG','SPMIS':'SPMIS','CGNS':'CGNS','CV':'CV'}; R.N.update(X); NAMES={**R.N}
def basis():
    J=R.J; S=[s for s in R.S if np.isfinite(R.g(s,'GATHER','still'))]; b=[]
    for s in S:
        v=[R.g(s,m,'still') for m in X]; lo=np.nanmin(v); b.append(R.S[s]+' & '+' & '.join(r'\textbf{%s}'%f(x) if x==lo else f(x) for x in v)+r' \\')
    G=lambda k,h=lambda s,m:1: ' & '.join(f(float(np.exp(np.nanmean(np.log([R.g(s,m,k)*h(s,m) for s in S]))))) for m in X)
    M=lambda k,p: ' & '.join(p%np.nanmedian([R.g(s,m,k) for s in S]) for m in X)
    b+=[r'\midrule','relMSE, static & '+G('still')+r' \\','relMSE, motion & '+G('move')+r' \\','Time (ms) & '+G('ms')+r' \\',r'relMSE $\times$ time & '+G('still',lambda s,m:R.g(s,m,'ms'))+r' \\',r'$\rho_t$ & '+M('tcorr','%.2f')+r' \\',r'$\rho_s$ & '+M('scorr','%.3f')+r' \\','Ratio & '+M('ratio','%.3f')+r' \\']
    (P/'tab_basis.tex').write_text(r'''\begin{table}[t]
\centering
\caption{Methods that modify a single component of the common basis Gather. The upper part lists the relMSE of single frames for a static camera. The lower part lists geometric means over the scenes and, for the last three rows, medians}
\label{tab:basis}
\fontsize{7.4}{9.2}\selectfont
\setlength{\tabcolsep}{1.25pt}
\begin{tabular}{@{}l'''+'r'*len(X)+r'''@{}}
\toprule
Scene & '''+' & '.join(X.values())+r''' \\
\midrule
'''+'\n'.join(b)+r'''
\bottomrule
\end{tabular}
\end{table}
''')
def verify():
    C=json.loads((run.R/'results/conv/conv.json').read_text()); ms=[m for m in R.N if any(m in C[s] for s in C)]; r=[]
    for m in ms:
        V=[converge.verdict({int(k):e for k,e in C[s][m].items()}) for s in C if m in C[s] and not (s=='veach-ajar' and m in R.DI)]; md=lambda k: float(np.median([v[1][k] for v in V])); n=sum(v[2]=='CONVERGES' for v in V)
        worst=max((v[1] for v in V),key=lambda e:abs(e['mean']-1))['mean']
        if m in ('PT','GATHER'): r.append(r'\midrule')
        sl=float(np.nanmedian([v[0] for v in V])); q=md('relmse'); r.append(f"{R.N[m]} & {'$-$' if sl<0 else ''}{abs(sl):.2f} & {md('mean'):.3f} & {worst:.3f} & {100*md('block'):.2f} & {'%.4f'%q if q<.01 else '%.3f'%q} & {md('mape'):.3f} & {md('psnr'):.1f} & {md('flip'):.3f} & {n}/{len(V)} \\\\")
    (P/'tab_verify.tex').write_text(r'''\begin{table*}[t]
\centering
\caption{Convergence test. The running average is compared with the converged reference; medians over the test scenes are listed for the longest average. Slope, exponent of the decrease of the relMSE with the number of frames, for which $-1$ is ideal; ratio, quotient of the mean values; worst, ratio with the largest deviation from one; deviation, median absolute deviation of image blocks; passed, number of scenes in which the method is classified as convergent. The scene Veach, ajar is omitted for direct illumination, because it receives almost no direct light}
\label{tab:verify}
\fontsize{7.8}{9.6}\selectfont
\setlength{\tabcolsep}{5pt}
\begin{tabular}{@{}lrrrrrrrrr@{}}
\toprule
Method & Slope & Ratio & Worst & Deviation (\%) & relMSE & MAPE & PSNR (dB) & FLIP & Passed \\
\midrule
'''+'\n'.join(r)+r'''
\bottomrule
\end{tabular}
\end{table*}
''')
if __name__=='__main__':
    if any('GATHER' in v for v in R.J.values()): basis()
    if (run.R/'results/conv/conv.json').exists(): verify()
    print('ok')
