# per-scene ratio (tab_ratio.tex) and trimmed/untrimmed errors (tab_trim.tex), from results/reval
import sys,json; sys.path.insert(0,'tools'); import numpy as np; from figs import R
SC=['coffee','kitchen','veach-ajar','bathroom','bathroom2','bedroom','bistro','glass-of-water','lamp','staircase','staircase2','living-room','classroom','dining-room']; AR=SC[:11]
D={s:json.load(open(f'results/reval/{s}.json')) for s in SC}
ME=['PT_DI','RTXDI','RTXDIU','AREA','PT','GI','FG','FGPLUS','GRPT','AREAPT','SPLATB','COND','BDPT','GDPT','PTE','GATHER','MCMC','HIST','PG','SPMIS','CGNS','CV']
geo=lambda v:float(np.exp(np.mean(np.log(v))))
if __name__=='__main__':
    nm=lambda m:R.N.get(m,m)
    for m in ME: print(f'{nm(m):9s}',' '.join(f"{D[s][m]['ratio']:.2f}/{100*D[s][m]['bias']:.0f}" if m in D[s] else '  -  ' for s in SC))
    print()
    for m in ME:
        a=[D[s][m] for s in AR if m in D[s]]; print(f'{nm(m):9s} n={len(a)}','static .1/.01/0:',*['%.3f'%geo([x['s'][k] for x in a]) for k in range(3)],'motion',*['%.3f'%geo([x['m'][k] for x in a]) for k in range(3)])
    P='output/'; N=dict(R.N); N.update(PSMS='PSMS')
    H=' & '.join(['Coffee','Kitchen','Veach','Bath','Bath 2','Bedroom','Bistro','Glass','Lamp','Stairc.','Stairc. 2','Living','Class','Dining'])
    def cell(s,m):
        if m not in D[s] or (s=='veach-ajar' and m in('PT_DI','RTXDI','RTXDIU','AREA')): return '--'
        r=D[s][m]['ratio']
        if r>10: return 'div.'
        t=f'{r:.2f}'; return r'\textbf{%s}'%t if abs(r-1)>.1 else t
    rows=[]
    for m in ME:
        if m in('PT','GATHER'): rows.append(r'\midrule')
        rows.append(nm(m)+' & '+' & '.join(cell(s,m) for s in SC)+r' \\')
    open(P+'tab_ratio.tex','w',newline='\n').write(r'''\begin{table*}[t]
\centering
\caption{Mean value of the long-run average of a static view divided by that of the reference for each scene. Values that deviate from one by more than 10\% are set in bold. The averages comprise up to 2{,}000 frames and fewer for programs that reached the time limit; div., the average is dominated by diverging pixels. The last three scenes are illuminated by an environment map. A dash denotes a combination that is not supported, or direct illumination in the scene Veach, ajar, which receives almost no direct light}
\label{tab:ratio}
\fontsize{7.2}{9}\selectfont
\setlength{\tabcolsep}{3.4pt}
\begin{tabular}{@{}l*{11}{r}@{\hspace{9pt}}rrr@{}}
\toprule
Method & '''+H+r''' \\
\midrule
'''+'\n'.join(rows)+r'''
\bottomrule
\end{tabular}
\end{table*}
''')
    rows=[]
    for m in ME:
        a=[D[s][m] for s in AR if m in D[s]]
        if m in('PT','GATHER'): rows.append(r'\midrule')
        rows.append(nm(m)+' & '+' & '.join(R.f(geo([x[z][k] for x in a])) for z in 'sm' for k in range(3))+r' \\')
    open(P+'tab_trim.tex','w',newline='\n').write(r'''\begin{table*}[t]
\centering
\caption{Influence of the exclusion of the largest errors on the relMSE of single frames. The columns state the percentage of the pixels that is excluded; 0.1\% corresponds to the article. Geometric means over the eleven scenes with area light sources, computed from two frames for each scene}
\label{tab:trim}
\fontsize{7.4}{9.2}\selectfont
\setlength{\tabcolsep}{8pt}
\begin{tabular}{@{}lrrrrrr@{}}
\toprule
& \multicolumn{3}{c}{Static} & \multicolumn{3}{c}{Camera motion} \\
\cmidrule(lr){2-4}\cmidrule(l){5-7}
Method & 0.1\% & 0.01\% & 0\% & 0.1\% & 0.01\% & 0\% \\
\midrule
'''+'\n'.join(rows)+r'''
\bottomrule
\end{tabular}
\end{table*}
''')
