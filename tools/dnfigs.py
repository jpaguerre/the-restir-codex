# Tables and figures on denoising and dynamic scenes. usage: dnfigs.py name...
import sys; A0=sys.argv[1:]; sys.argv=sys.argv[:1]; sys.path.insert(0,'tools'); from figs import *; from scipy.stats import spearmanr
R.N.update({'PTAA':'PT (area)','GRPT':'PT-R','GRPTU':'PT-R (u)','COND':'Suffix','CONDU':'Suffix (u)','SPLATB':'Splat','GATHER':'Gather','HIST':'Hist'})
ME=['PT','GI','FG','FGPLUS','COND','CONDU','GRPT','GRPTU','SPLATB','AREAPT','GATHER','HIST','BDPT','GDPT']; DS=['veach-ajar','kitchen','bistro','coffee']; DY=['veach-ajar','kitchen']; DD=run.R/'results/dn'; YD=run.R/'results/dyn'
rd=lambda d,s,m: json.loads(p.read_text()) if (p:=d/'m'/f'{s}_{m}.json').exists() else None
geo=lambda v: float(np.exp(np.mean(np.log(v)))) if np.isfinite(v).all() else np.nan
ff=lambda v: r'$>\!10^3$' if v>1000 else R.f(v)
def bold(col): # list of values -> strings, lowest in bold
    b=np.nanmin(col); return [r'\textbf{%s}'%ff(v) if v==b else ff(v) for v in col]
def dn(m,k,z,c,sc=DS): return geo([(rd(DD,s,m) or {}).get(k,{}).get(z,{}).get(c,np.nan) if z else (rd(DD,s,m) or {}).get(k,{}).get(c,np.nan) for s in sc])
def tab(name,cap,label,head,spec,rows,fs='{7.6}{9.4}',sep='3.2pt',star='*'):
    (R.P/f'{name}.tex').write_text('\\begin{table%s}[t]\n\\centering\n\\caption{%s}\n\\label{%s}\n\\fontsize%s\\selectfont\n\\setlength{\\tabcolsep}{%s}\n\\begin{tabular}{@{}%s@{}}\n\\toprule\n%s\n\\midrule\n%s\n\\bottomrule\n\\end{tabular}\n\\end{table%s}\n'%(star,cap,label,fs,sep,spec,head,'\n'.join(rows),star),encoding='utf8')
def tab_dn():
    ME=['PT','PTAA']+globals()['ME'][1:]   # path tracing with both integration domains
    K=['noisy','optix','svgf']; cols=[[dn(m,k,z,c) for m in ME] for z,c in (('s','relmse'),('m','relmse'),('s','flip'),('m','flip')) for k in K]+[[dn(m,k,None,'flicker') for m in ME] for k in K]
    C=[bold(c) for c in cols]; rows=[R.N[m]+' & '+' & '.join(c[i] for c in C)+r' \\' for i,m in enumerate(ME)]
    h=r'''& \multicolumn{3}{c}{relMSE, static} & \multicolumn{3}{c}{relMSE, motion} & \multicolumn{3}{c}{FLIP, static} & \multicolumn{3}{c}{FLIP, motion} & \multicolumn{3}{c}{Flicker, static} \\
\cmidrule(lr){2-4}\cmidrule(lr){5-7}\cmidrule(lr){8-10}\cmidrule(lr){11-13}\cmidrule(l){14-16}
Method'''+' & Noisy & OptiX & SVGF'*5+r' \\'
    tab('tab_denoise','Error before and after denoising, geometric means over four scenes (Veach, ajar; Kitchen; Bistro interior; Coffee maker). Noisy, output of the method; OptiX, learned temporal denoiser; SVGF, spatiotemporal variance-guided filter; flicker, mean relative change between consecutive frames of a static view; PT (area), path tracing that integrates over the area of a pixel; (u), configuration with ray-traced weights in the direct illumination stage. The lowest value of each column is set in bold','tab:denoise',h,'l'+'rrr@{\\hspace{8pt}}'*4+'rrr',rows,sep='2.6pt')
    rows=[]
    C={(s,z,k):bold([(rd(DD,s,m) or {}).get(k,{}).get(z,{}).get('relmse',np.nan) for m in ME]) for s in DS for z in 'sm' for k in K}
    for z,t in (('s','Static camera'),('m','Moving camera')):
        rows+=[(r'\midrule'+'\n' if z=='m' else '')+r'\multicolumn{13}{@{}l}{\textit{%s}} \\'%t]+[R.N[m]+' & '+' & '.join(C[s,z,k][i] for s in DS for k in K)+r' \\' for i,m in enumerate(ME)]
    h=' & '.join(['']+[r'\multicolumn{3}{c}{%s}'%R.S[s] for s in DS])+r' \\'+'\n'+r'\cmidrule(lr){2-4}\cmidrule(lr){5-7}\cmidrule(lr){8-10}\cmidrule(l){11-13}'+'\nMethod'+' & Noisy & OptiX & SVGF'*4+r' \\'
    tab('tab_denoise_scenes','relMSE before and after denoising for each scene','tab:denoisescenes',h,'l'+'rrr@{\\hspace{8pt}}'*3+'rrr',rows,sep='3.4pt')
def rank():
    # does the order of the methods survive denoising?
    for z in 'sm':
        for k in ('optix','svgf'): print(z,k,'Spearman noisy/denoised per scene',[round(spearmanr([rd(DD,s,m)['noisy'][z]['relmse'] for m in ME],[rd(DD,s,m)[k][z]['relmse'] for m in ME])[0],2) for s in DS],'geomean %.2f'%spearmanr([dn(m,'noisy',z,'relmse') for m in ME],[dn(m,k,z,'relmse') for m in ME])[0])
    J=R.J; M=[m for m in ME if m not in('GRPTU','CONDU')]; q=lambda s,m: J[s].get({'SPLATB':'SPLATB'}.get(m,m),{}).get('scorr',np.nan)
    for k in ('optix','svgf'):
        x=np.array([[q(s,m) for m in M] for s in DS]); y=np.array([[np.log(rd(DD,s,m)[k]['s']['relmse']/rd(DD,s,m)['noisy']['s']['relmse']) for m in M] for s in DS]); print(k,'spatial corr vs log gain, per scene',[round(spearmanr(a,b,nan_policy='omit')[0],2) for a,b in zip(x,y)])
    print({k:np.round([rd(DD,s,m)[k]['ms'] for s in DS for m in ME],2).min() for k in('optix','svgf')})
def f_dn():
    R.style(); cols=['PT','FGPLUS','COND','GRPT','AREAPT','GATHER','HIST','BDPT','GDPT','REF']; S=['kitchen','bistro']; CC={'kitchen':(372,392),'bistro':(600,330)}; sz=(150,120); F=plt.figure(figsize=(W,6*W/10*sz[1]/sz[0]+.95)); g=F.add_gridspec(2,1,hspace=.085,left=.022,right=.998,top=.972,bottom=.02)
    for a_,s in enumerate(S):
        e=EXPO.get(s,1.); x,y=CC[s]; sub=g[a_].subgridspec(3,len(cols),wspace=.03,hspace=.2)
        for j,m in enumerate(cols):
            Z=None if m=='REF' else np.load(DD/'out'/s/f'{m}_b.npz'); r=metrics.ref(s,'PT')
            for i,k in enumerate(('noisy','optix','svgf')):
                a=F.add_subplot(sub[i,j]); nude(a); im=r if m=='REF' else Z[k].astype(np.float32); a.imshow(tm(im,e)[y:y+sz[1],x:x+sz[0]],interpolation='nearest')
                if i==0: a.set_title('Reference' if m=='REF' else R.N[m],fontsize=6.8,pad=2)
                if j==0: a.set_ylabel(('Noisy','OptiX','SVGF')[i],fontsize=6.6,labelpad=1.5)
                if m!='REF': a.text(.5,-.03,R.f(rd(DD,s,m)[k]['m']['relmse']),transform=a.transAxes,ha='center',va='top',fontsize=6)
    save(F,'f_denoise')
MAN={('m','HIST'):(3,-2,'left','center'),('m','BDPT'):(-2,-3,'left','top'),('m','GRPT'):(3,1,'left','center'),('m','SPLATB'):(3,-1,'left','center'),('m','COND'):(3,1,'left','center'),('m','GATHER'):(0,-3,'center','top')}
def f_dnscatter():
    R.style(); F,A=plt.subplots(1,2,figsize=(3.35,1.95),sharey=True); J=R.J
    q=lambda m: np.mean([J[s].get({'SPLATB':'SPLATB'}.get(m,m),{}).get('scorr',np.nan) for s in DS]); M=[m for m in ME if m not in('GRPTU','CONDU')]
    for a,z,t in zip(A,'sm',('static camera','moving camera')):
        X=[dn(m,'noisy',z,'relmse') for m in M]; Y=[dn(m,'optix',z,'relmse') for m in M]; a.scatter(X,Y,s=13,color=B,zorder=3,lw=0); a.set_xscale('log'); a.set_yscale('log'); a.set_title(t,fontsize=7.5,pad=2); a.set_xlabel('relMSE, noisy',fontsize=7,labelpad=1); a.tick_params(labelsize=6.3,pad=1.5)
        done=[]
        for m,x,y in sorted(zip(M,X,Y),key=lambda v:v[2]):
            if m in('AREAPT','SPLATB') and z=='s': continue
            lx=np.log10(x); ly=np.log10(y); up=any(abs(lx-u)<.42 and 0<=ly-v<.09 for u,v in done); done.append((lx,ly)); l='Gather, Splat, Area-PT' if z=='s' and m=='GATHER' else R.N[m]; right=lx>-.35; up=False
            if (z,m) in MAN: dx,dy,h,v=MAN[z,m]; a.annotate(l,(x,y),xytext=(dx,dy),textcoords='offset points',fontsize=5.4,ha=h,va=v); continue
            a.annotate(l,(x,y),xytext=(-3 if right else 3,2.5 if up else -1),textcoords='offset points',fontsize=5.4,ha='right' if right else 'left',va='bottom' if up else 'center')
    A[0].set_ylabel('relMSE after OptiX',fontsize=7,labelpad=1); F.tight_layout(pad=.25,w_pad=.5); save(F,'f_dnscatter')
def partial():
    # correlation of spatial correlation and denoising gain, controlled for the noisy error (rank partial correlation)
    from scipy.stats import rankdata; J=R.J; M=[m for m in ME if m not in('GRPTU','CONDU')]; q=lambda s,m: J[s][{'SPLATB':'SPLATB'}.get(m,m)]['scorr']
    M2=[m for m in M if m not in('AREAPT','SPLATB')]   # identical to Gather for a static camera
    for MM in (M,M2,[m for m in M2 if m!='GDPT']):
        for k in('optix','svgf'):
            o=[]
            for s in DS:
                ok=[m for m in MM if m in J[s] or m=='SPLATB']; a=rankdata([q(s,m) for m in ok]); n=np.log([rd(DD,s,m)['noisy']['s']['relmse'] for m in ok]); b=rankdata(np.log([rd(DD,s,m)[k]['s']['relmse'] for m in ok])-n); c=rankdata(n); r=np.corrcoef([a,b,c]); o.append((round(r[0,1],2),round(r[1,2],2),round((r[0,1]-r[0,2]*r[1,2])/np.sqrt((1-r[0,2]**2)*(1-r[1,2]**2)),2)))
            print(len(MM),k,'(scorr~gain, noisy~gain, partial)',o)
def tab_dyn():
    co=['S','C','L','O','CL','CO','LO','CLO']; h1=['Static','C','L','O','C+L','C+O','L+O','All']; rows=[]
    B={(s,c,k):[(rd(YD,s,m) or {}).get(c,{}).get(k,np.nan) for m in ME] for s in DY for c in co for k in('relmse','ratio')}
    for i,m in enumerate(ME): rows.append(R.N[m]+' & '+' & '.join(bold(B[s,c,'relmse'])[i] for s in DY for c in co)+r' \\')
    h=r'& \multicolumn{8}{c}{%s} & \multicolumn{8}{c}{%s} \\'%tuple(R.S[s] for s in DY)+'\n\\cmidrule(lr){2-9}\\cmidrule(l){10-17}\nMethod & '+' & '.join(h1*2)+r' \\'
    tab('tab_dynamic','relMSE in scenes with moving camera (C), light source (L), and objects (O), and their combinations. All movements last 24 frames and end in the configuration of the reference. The lowest value of each column is set in bold','tab:dynamic',h,'l'+'r'*8+'@{\\hspace{8pt}}'+'r'*8,rows,fs='{7.2}{9}',sep='2.5pt')
    rows=[R.N[m]+' & '+' & '.join('--' if not np.isfinite(B[s,c,'ratio'][i]) else f"{B[s,c,'ratio'][i]:.2f}" for s in DY for c in co)+r' \\' for i,m in enumerate(ME)]
    tab('tab_dynratio','Mean value of the image, without directly visible light sources, divided by that of the reference at the end of the movements of Table~\\ref{tab:dynamic}. Values below one indicate illumination that lags behind the brightening scene','tab:dynratio',h,'l'+'r'*8+'@{\\hspace{8pt}}'+'r'*8,rows,fs='{7.2}{9}',sep='2.5pt')
def f_dyn():
    R.style(); cols=['PT','GI','FGPLUS','COND','GRPT','SPLATB','GATHER','BDPT','GDPT','REF']; sz=(150,120); CC={'veach-ajar':(600,360),'kitchen':(372,392)}; F=plt.figure(figsize=(W,6*W/10*sz[1]/sz[0]+.95)); g=F.add_gridspec(2,1,hspace=.085,left=.022,right=.998,top=.972,bottom=.02)
    for a_,s in enumerate(DY):
        e=EXPO.get(s,1.); x,y=CC[s]; sub=g[a_].subgridspec(3,len(cols),wspace=.03,hspace=.2)
        for j,m in enumerate(cols):
            for i,(c,l) in enumerate((('S','Static'),('L','Light'),('CLO','All'))):
                a=F.add_subplot(sub[i,j]); nude(a); im=metrics.ref(s,'PT') if m=='REF' else metrics.frame(str(YD/s/f'{m}_{c}_00.A.output.0.exr'),m); a.imshow(tm(im,e)[y:y+sz[1],x:x+sz[0]],interpolation='nearest')
                if i==0: a.set_title('Reference' if m=='REF' else R.N[m],fontsize=6.8,pad=2)
                if j==0: a.set_ylabel(l,fontsize=6.6,labelpad=1.5)
                if m!='REF': a.text(.5,-.03,R.f(rd(YD,s,m)[c]['relmse']),transform=a.transAxes,ha='center',va='top',fontsize=6)
    save(F,'f_dynamic')
SR=[('GI','#8a8a8a',':'),('FG','#8a8a8a','--'),('FGPLUS',O,'-'),('COND','#8a8a8a','-.'),('GRPT',B,'--'),('SPLATB',G,'--'),('GATHER',B,'-'),('BDPT',G,'-'),('GDPT',O,'--')]
def f_rec():
    R.style(); F,A=plt.subplots(1,2,figsize=(W,1.95),sharey=True); K=[0,1,2,4,8,16,32,64,128]; out={}
    for a,s in zip(A,DY):
        em=load(run.R/'results/dn'/s/'guide1/x_a00.VB.emissive.0.exr').max(-1)>0
        for m,c,l in SR:
            r=np.minimum(metrics.ref(s,m),50)[~em].mean(); d=run.R/'results/dynrec'/s; y=[np.minimum(metrics.frame(str(d/f"{m}_L_{'00' if k==0 else 'r%04d'%k}.A.output.0.exr"),m),50)[~em].mean()/r for k in K]; out[s,m]=y; a.plot(range(len(K)),y,color=c,ls=l,lw=1.3,label=R.N[m]); print(s,m,np.round(y,2))
        a.axhline(1,color='#bbbbbb',lw=.6,zorder=0); a.set_xticks(range(len(K))); a.set_xticklabels(K); a.set_title(R.S[s],fontsize=8,pad=3); a.set_xlabel('frames after the light has stopped',fontsize=7.5,labelpad=1); a.tick_params(labelsize=7); a.set_ylim(0,1.15)
    A[0].set_ylabel('mean value / reference',fontsize=7.5); H,Lb=A[0].get_legend_handles_labels(); F.legend(H,Lb,loc='upper center',ncol=9,frameon=False,fontsize=7.2,handlelength=1.9,columnspacing=1.1,handletextpad=.4); F.tight_layout(pad=.3,rect=(0,0,1,.91)); save(F,'f_recovery')
for n in A0: globals()[n]()
