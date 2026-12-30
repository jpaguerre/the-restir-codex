# Tables and figures of the paper from results/main/metrics.json
import sys,json; sys.path.insert(0,'tools'); import numpy as np, run, metrics
from img import load,tm
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
O=sys.argv[1] if len(sys.argv)>1 else 'main'; D=run.R/'results'/O; J=json.loads((D/'metrics.json').read_text()); P=run.R/'output'
N={'PT_DI':'PT-DI','RTXDI':'DI-B','RTXDIU':'DI-U','AREA':'Area-DI','PT':'PT','GI':'GI','FG':'FG','FGPLUS':'FG+','GRPT':'PT-R','AREAPT':'Area-PT','SPLATB':'Splat','COND':'Suffix','BDPT':'BDPT','GDPT':'Grad','PTE':'PT-E'}
DI=['PT_DI','RTXDI','RTXDIU','AREA']; GI=[m for m in N if m not in DI]
S={'coffee':'Coffee maker','veach-ajar':'Veach, ajar','kitchen':'Kitchen','bathroom':'Bathroom','bathroom2':'Bathroom 2','bedroom':'Bedroom','glass-of-water':'Glass of water','lamp':'Lamp','staircase':'Staircase','staircase2':'Staircase 2','bistro':'Bistro interior','classroom':'Classroom','dining-room':'Dining room','living-room':'Living room'}
S={k:v for k,v in S.items() if k in J}; ENV={'classroom','dining-room','living-room'}; AR=[s for s in S if s not in ENV]
g=lambda s,m,k: J.get(s,{}).get(m,{}).get(k,np.nan)
def f(v): return '--' if not np.isfinite(v) else f'{v:.3f}' if v<1 else f'{v:.2f}' if v<10 else f'{v:.1f}' if v<100 else f'{v:.0f}'
def table(key):
    out=[]
    for s in S:
        c=[]
        for grp in (DI,GI):
            v=[g(s,m,key) for m in grp]; b=np.nanmin(v) if np.isfinite(v).any() else -1; c+=[(r'\textbf{%s}'%f(x) if x==b else f(x)) for x in v]
        if s in ENV and s==[x for x in S if x in ENV][0]: out.append(r'\midrule')
        out.append(S[s]+' & '+' & '.join(c)+r' \\')
    return out
gm=lambda m,k,sc=AR: float(np.exp(np.nanmean(np.log([g(s,m,k) for s in sc])))) if np.isfinite([g(s,m,k) for s in sc]).any() else np.nan
md=lambda m,k,sc=AR: float(np.nanmedian([g(s,m,k) for s in sc])) if np.isfinite([g(s,m,k) for s in sc]).any() else np.nan
def write():
    h=' & '.join(N[m] for m in DI+GI)
    (P/'tab_static.tex').write_text(r'''\begin{table*}[t]
\centering
\caption{Relative mean squared error of single frames for a static camera, averaged over eight frames. The lowest value among the methods for direct illumination and among those for global illumination is set in bold. The scenes in the lower part are illuminated by an environment map. A dash denotes a combination that is not supported or did not complete}
\label{tab:static}
\fontsize{7.4}{9.2}\selectfont
\setlength{\tabcolsep}{2.9pt}
\begin{tabular}{@{}l'''+'r'*len(DI)+'@{\\hspace{9pt}}'+'r'*len(GI)+r'''@{}}
\toprule
& \multicolumn{4}{c}{Direct illumination} & \multicolumn{11}{c}{Global illumination} \\
\cmidrule(r){2-5}\cmidrule(l){6-16}
Scene & '''+h+r''' \\
\midrule
'''+'\n'.join(table('still'))+'\n\\midrule\nGeometric mean & '+' & '.join(f(gm(m,'still')) for m in DI+GI)+r''' \\
\bottomrule
\end{tabular}
\end{table*}
''')
    r=[]
    for m in DI+GI:
        if m=='PT': r.append(r'\midrule')
        r.append(f"{N[m]} & {f(gm(m,'ms'))} & {f(gm(m,'still'))} & {f(gm(m,'move'))} & {md(m,'tcorr'):.2f} & {md(m,'scorr'):.3f} & {md(m,'ratio'):.3f} & {100*md(m,'bias'):.2f} \\\\")
    (P/'tab_summary.tex').write_text(r'''\begin{table}[t]
\centering
\caption{Summary over the scenes with area light sources. Time (ms) and error are geometric means; the remaining columns are medians. $\rho_t$ and $\rho_s$, temporal and spatial correlation of the error; ratio, mean of the long-run average divided by that of the reference; deviation, median absolute deviation of image blocks (\%)}
\label{tab:summary}
\fontsize{7.6}{9.4}\selectfont
\setlength{\tabcolsep}{2.6pt}
\begin{tabular}{@{}lrrrrrrr@{}}
\toprule
& Time & \multicolumn{2}{c}{relMSE} & & & & Devi- \\
\cmidrule(lr){3-4}
Method & (ms) & static & motion & $\rho_t$ & $\rho_s$ & Ratio & ation \\
\midrule
'''+'\n'.join(r)+r'''
\bottomrule
\end{tabular}
\end{table}
''')
FAM={'PT':0,'PT_DI':0,'GI':1,'GRPT':1,'AREAPT':1,'SPLATB':1,'COND':1,'GDPT':1,'PTE':1,'FG':2,'FGPLUS':2,'BDPT':2}
COL=['#666666','#257de0','#f47230']; LAB=['Path tracing','Reuse of camera paths','Light subpaths or photons']; MK=['s','o','^']
def style():
    plt.rcParams.update({'font.family':'serif','font.serif':['Times New Roman'],'mathtext.fontset':'stix','font.size':9,'axes.linewidth':.8,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42})
def scatter():
    style(); F,A=plt.subplots(1,2,figsize=(6.85,2.7))
    O2={('still','PT'):(6,-3),('still','GI'):(6,-2),('still','FG'):(-6,-4,'right'),('still','COND'):(6,-2),('still','PTE'):(6,-2),('still','FGPLUS'):(6,1),('still','GRPT'):(-6,-3,'right'),('still','SPLATB'):(-2,-11,'right'),('still','AREAPT'):(6,-3),('still','BDPT'):(-6,-3,'right'),('still','GDPT'):(-6,-3,'right'),
        ('move','PT'):(6,-3),('move','GI'):(6,-2),('move','FG'):(6,-3),('move','COND'):(6,-2),('move','PTE'):(6,-1),('move','FGPLUS'):(-6,-7,'right'),('move','GRPT'):(-6,-3,'right'),('move','SPLATB'):(6,-3),('move','AREAPT'):(6,-3),('move','BDPT'):(-6,-3,'right'),('move','GDPT'):(0,-12,'center')}
    from matplotlib.ticker import FixedLocator,FixedFormatter,NullFormatter,NullLocator
    for ax,(ky,t) in zip(A,[('still','Static camera'),('move','Camera motion')]):
        for fam in range(3):
            ms=[m for m in GI if FAM[m]==fam and np.isfinite(gm(m,ky))]; ax.scatter([gm(m,'ms') for m in ms],[gm(m,ky) for m in ms],s=30,c=COL[fam],marker=MK[fam],edgecolors='white',linewidths=.8,label=LAB[fam],zorder=3)
        ax.set_xscale('log'); ax.set_yscale('log'); ax.set_xlim(1.5,60); ax.set_ylim(.016,2.2); ax.xaxis.set_major_locator(FixedLocator([2,5,10,20,40])); ax.xaxis.set_major_formatter(FixedFormatter(['2','5','10','20','40'])); ax.xaxis.set_minor_locator(NullLocator())
        ax.yaxis.set_major_locator(FixedLocator([.02,.05,.1,.2,.5,1,2])); ax.yaxis.set_major_formatter(FixedFormatter(['0.02','0.05','0.1','0.2','0.5','1','2'])); ax.yaxis.set_minor_locator(NullLocator()); ax.grid(True,which='major',lw=.4,color='#dddddd',zorder=0); ax.set_xlabel('execution time (ms)'); ax.set_title(t,fontsize=9,pad=4)
        for m in GI:
            if np.isfinite(gm(m,ky)): o=O2.get((ky,m),(6,-3)); ax.annotate(N[m],(gm(m,'ms'),gm(m,ky)),xytext=o[:2],textcoords='offset points',fontsize=7.8,color='#191919',ha=o[2] if len(o)>2 else 'left')
    A[0].set_ylabel('relMSE'); H,L=A[0].get_legend_handles_labels(); F.legend(H,L,loc='upper center',ncol=3,frameon=False,fontsize=8.5,handletextpad=.3); F.tight_layout(rect=(0,0,1,.92)); F.savefig(P/'figures/fig_cost.pdf'); F.savefig(D/'fig_cost.png',dpi=130)
OFFS={}
def crops(spec,ms,name,sz=(150,100)):
    style(); rows=len(spec); F,A=plt.subplots(rows,len(ms)+2,figsize=(6.3,6.3/(len(ms)+2+.55)*rows*sz[1]/sz[0]*1.12+.15),gridspec_kw={'width_ratios':[1.55]+[1]*(len(ms)+1)},squeeze=False)
    for i,(s,(x,y),e) in enumerate(spec):
        r=metrics.ref(s,'PT'); a=A[i,0]; full=tm(r,e); a.imshow(full[:, max(0,min(x-420,1280-1116)):][:,:1116],interpolation='antialiased'); x0=max(0,min(x-420,1280-1116)); a.add_patch(plt.Rectangle((x-x0,y),sz[0],sz[1],fill=False,ec='#f47230',lw=1)); a.set_ylabel(S.get(s,s),fontsize=7.5)
        for j,m in enumerate(ms+['REF']):
            a=A[i,j+1]; p=D/s/f'{m}_s00.A.output.0.exr'
            im=r if m=='REF' else metrics.frame(str(p),m) if p.exists() else r*0; a.imshow(tm(im[y:y+sz[1],x:x+sz[0]],e),interpolation='nearest')
            if i==0: a.set_title('Reference' if m=='REF' else N[m],fontsize=7.5,pad=2)
    for a in A.ravel(): a.set_xticks([]); a.set_yticks([]); [sp.set_visible(False) for sp in a.spines.values()]
    F.subplots_adjust(left=.03,right=.998,top=.94,bottom=.005,wspace=.03,hspace=.04); F.savefig(P/f'figures/{name}.pdf',dpi=300); F.savefig(D/f'{name}.png',dpi=200)
if __name__=='__main__': write(); scatter(); print('ok')
