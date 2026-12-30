# Figures of the paper that are computed from renderings and measurements. usage: figs.py name...
import sys,json; sys.path.insert(0,'tools'); A=sys.argv[1:]; sys.argv=sys.argv[:1]; import numpy as np, run, metrics, report as R
from img import load,relmse,tm; import matplotlib.pyplot as plt; from matplotlib.gridspec import GridSpec
P=R.P/'figures'; B,O,G='#257de0','#f47230','#00a07f'; W=6.85   # text width in inches
X={'GATHER':'Gather','MCMC':'MCMC','HIST':'Hist','PG':'PG','SPMIS':'SPMIS','CGNS':'CGNS','CV':'CV'}; R.N.update(X)
def save(F,n): F.savefig(P/f'{n}.pdf',dpi=300); F.savefig(run.R/'results/diag'/f'{n}.png',dpi=130); plt.close(F)
def nude(a):
    a.set_xticks([]); a.set_yticks([]); [s.set_visible(False) for s in a.spines.values()]
def ris():
    # one-dimensional example, computed: two-lobed integrand with an occluded part, uniform candidates
    R.style(); rng=np.random.default_rng(1); x=np.linspace(0,1,801); ph=lambda x:.25+np.exp(-((x-.3)/.07)**2)*2.2+np.exp(-((x-.72)/.11)**2)*1.2; Z=np.trapezoid(ph(x),x)
    F,a=plt.subplots(1,4,figsize=(W,1.55),sharey=True); bins=np.linspace(0,1,61)
    for i,M in enumerate((1,4,16,64)):
        n=200000; c=rng.random((n,M)); w=ph(c); k=(w.cumsum(1)>rng.random((n,1))*w.sum(1)[:,None]).argmax(1); y=c[np.arange(n),k]; I=w.mean(1); v=I.var()/Z**2 if M else 0
        a[i].hist(y,bins,density=True,color=B,alpha=.55,lw=0); a[i].plot(x,ph(x)/Z,color=O,lw=1.3); a[i].set_title(f'$M={M}$,  rel. variance {v:.3f}',fontsize=8); a[i].set_xticks([0,.5,1]); a[i].set_xlabel('sample $x$',fontsize=8,labelpad=1); a[i].tick_params(labelsize=7)
    a[0].set_ylabel('density',fontsize=8); a[0].text(.98,.93,'target $\\hat p$',color=O,transform=a[0].transAxes,ha='right',va='top',fontsize=7.5); a[0].text(.98,.78,'output of RIS',color=B,transform=a[0].transAxes,ha='right',va='top',fontsize=7.5)
    F.tight_layout(pad=.3,w_pad=.6); save(F,'f_ris')
def scenes():
    R.style(); S=[(R.S[s],lambda s=s: metrics.ref(s,'PT')) for s in R.S]; C=[('slabs','Refractive slabs'),('slab_plane','Slab and mirror'),('plane','Reflective plane'),('pool','Swimming pool')]
    for s,l in C:
        f=run.R/f'results/psms/{s}/ref.A.output.0.exr'
        if f.exists(): S.append((l,lambda f=f: np.nan_to_num(load(f))))
    F,A=plt.subplots(3,6,figsize=(W,W/6*3*.5625+.42)); A=A.ravel()
    for a,(l,g) in zip(A,S): a.imshow(tm(g())[::2,::2],interpolation='antialiased'); a.set_xlabel(l,fontsize=7,labelpad=1.5)
    for a in A: nude(a)
    for a in A[len(S):]: a.set_visible(False)
    F.subplots_adjust(left=.002,right=.998,top=.998,bottom=.05,wspace=.02,hspace=.18); save(F,'f_scenes')

EXPO={'veach-ajar':1.6,'kitchen':1.6,'bathroom':1.3,'bedroom':1.3,'staircase':1.6,'bistro':1.6,'classroom':2.5,'dining-room':1.2,'lamp':2.2,'staircase2':1.0,'glass-of-water':1.0}
CROP={'coffee':(560,330),'veach-ajar':(560,380),'kitchen':(560,440),'bathroom':(700,180),'bathroom2':(180,300),'bedroom':(560,480),'glass-of-water':(520,360),'lamp':(700,130),'staircase':(640,420),'staircase2':(560,420),'bistro':(560,330),'classroom':(330,470),'dining-room':(520,400),'living-room':(560,420)}
D=run.R/'results/main'; CS=(192,114)
def fr(s,me,k='s00'):
    if me=='REF': return metrics.ref(s,'PT')
    p=D/s/f'{me}_{k}.A.output.0.exr'; return metrics.frame(str(p),me) if p.exists() else None
def block(F,g,s,rows,k='s00',key='still',big=True,sz=CS,fs=6.4):
    """one scene: large reference on the left, crops of the methods in rows on the right"""
    e=EXPO.get(s,1.); x,y=CROP[s]; n=len(rows[0]); sub=g.subgridspec(len(rows),n+1,width_ratios=[2.42 if big else .001]+[1]*n,wspace=.025,hspace=.17)
    if big:
        a=F.add_subplot(sub[:,0]); im=metrics.ref(s,'PT'); hh=720; ww=min(1280,int(hh*BW)); x0=int(np.clip(x+sz[0]/2-ww/2,0,1280-ww)); a.imshow(tm(im,e)[:,x0:x0+ww],interpolation='antialiased',aspect='auto'); a.add_patch(plt.Rectangle((x-x0,y),*sz,fill=False,ec=O,lw=1.1)); a.text(.02,.975,R.S.get(s,s),transform=a.transAxes,va='top',color='white',fontsize=7.5,fontweight='bold',path_effects=PE); nude(a)
    for i,row in enumerate(rows):
        for j,m in enumerate(row):
            a=F.add_subplot(sub[i,j+1]); nude(a); im=fr(s,m,k)
            if im is None: a.set_facecolor('#eeeeee'); a.set_box_aspect(sz[1]/sz[0]); a.text(.5,.5,'not\nsupported',ha='center',va='center',fontsize=6,color='#777777',transform=a.transAxes); lab=R.N[m]
            else: a.imshow(tm(im,e)[y:y+sz[1],x:x+sz[0]],interpolation='nearest'); lab='Reference' if m=='REF' else f"{R.N[m]}  {R.f(R.g(s,m,key))}"
            a.text(.5,-.035,lab,transform=a.transAxes,ha='center',va='top',fontsize=fs)
import matplotlib.patheffects as pe; PE=[pe.withStroke(linewidth=1.6,foreground='black')]; BW=1.1
R1=[['PT','GI','FG','FGPLUS','GRPT','COND'],['AREAPT','SPLATB','BDPT','GDPT','PTE','REF']]
R2=[['PT','GATHER','MCMC','HIST'],['PG','SPMIS','CGNS','CV']]
def page(name,scenes,rows,k='s00',key='still',h=None,big=True):
    R.style(); scenes=[s for s in scenes if s in R.J]; n=len(rows[0]); global BW
    cw=W/(n+(2.42 if big else 0)+.02*n); ch=cw*CS[1]/CS[0]; bh=len(rows)*(ch+.135); BW=2.42*cw/(bh-.12); F=plt.figure(figsize=(W,len(scenes)*(bh+.03)))
    g=F.add_gridspec(len(scenes),1,left=.001,right=.999,top=.999,bottom=.018*7/ max(len(scenes),1)/ (len(rows)),hspace=.045)
    for i,s in enumerate(scenes): block(F,g[i],s,rows,k,key,big)
    save(F,name)
def pageA(): page('f_pageA',['coffee','kitchen','bathroom2','bedroom','glass-of-water','staircase','bistro'],R1)
def pageB(): page('f_pageB',['veach-ajar','bathroom','lamp','staircase2','classroom','dining-room','living-room'],R1)
def motion(): page('f_motion',['kitchen','staircase','bistro'],R1,'m00','move')
def basis(): page('f_basis',['kitchen','bathroom2','staircase'],[['PT','GATHER','MCMC','HIST','PG'],['SPMIS','CGNS','CV','BDPT','REF']])
def teaser():
    R.style(); s='kitchen'; e=1.7; ms=['PT','GI','GRPT','SPLATB','BDPT','REF']; r=metrics.ref(s,'PT'); n=len(ms); out=np.zeros((720,1280,3),np.uint8); w=1280/n
    for i,m in enumerate(ms): a,b=int(round(i*w)),int(round((i+1)*w)); out[:,a:b]=tm(fr(s,m),e)[:,a:b]
    F,a=plt.subplots(figsize=(W,W*.5625*.72)); a.imshow(out[110:628],interpolation='antialiased'); nude(a)
    for i,m in enumerate(ms):
        if i: a.axvline(i*w-.5,color='white',lw=1)
        t='Reference' if m=='REF' else R.N[m]; u='16,000 spp' if m=='REF' else f"{R.g(s,m,'ms'):.1f} ms, relMSE {R.f(R.g(s,m,'still'))}"
        a.text((i+.5)*w,12,t,ha='center',va='top',color='white',fontsize=9,fontweight='bold',path_effects=PE); a.text((i+.5)*w,506,u,ha='center',va='bottom',color='white',fontsize=6.6,path_effects=PE)
    F.subplots_adjust(0,0,1,1); save(F,'f_teaser')

from matplotlib.colors import LinearSegmentedColormap; DIV=LinearSegmentedColormap.from_list('d',['#0b4fa8','#257de0','#a9cdf5','#f4f4f4','#fbc3a4','#f47230','#a83c06'])
EX=run.R/'results/extra'
def longmap(s,m):
    p=D/s/f'{m}_long.B.output.0.exr'
    if not p.exists(): return None
    x=np.nan_to_num(load(p),posinf=0,neginf=0); r=metrics.ref(s,m); q=lambda a:a[:720,:1280].reshape(90,8,160,8,3).mean((1,3,4)); r=q(r); return (q(x)-r)/np.maximum(r,.05*r.mean())   # dark areas are compared with 5% of the mean
def biasmap():
    R.style(); ms=['RTXDI','RTXDIU','AREA','GI','FG','FGPLUS','GRPT','COND','AREAPT','SPLATB','BDPT','GDPT','PTE','MCMC','HIST','PG','SPMIS','CGNS','CV']; S=['kitchen','staircase2']; ms=[m for m in ms if (D/'kitchen'/f'{m}_long.B.output.0.exr').exists()]; n=7; rows=-(-(len(ms)+1)//n)
    F,A=plt.subplots(rows*len(S),n,figsize=(W,(W/n*.5625+.17)*rows*len(S)+.3))
    for a in A.ravel(): nude(a)
    for k,s in enumerate(S):
        a=A[k*rows,0]; a.imshow(tm(metrics.ref(s,'PT'),EXPO.get(s,1))[::4,::4]); a.set_xlabel(R.S[s],fontsize=6.8,labelpad=1.5)
        for j,m in enumerate(ms):
            a=A[k*rows+(j+1)//n,(j+1)%n]; b=longmap(s,m); 
            if b is None: a.set_visible(False); continue
            h=a.imshow(b,cmap=DIV,vmin=-.3,vmax=.3,interpolation='nearest'); a.set_xlabel(f"{R.N[m]}  {R.g(s,m,'ratio'):.3f}",fontsize=6.8,labelpad=1.5)
    F.subplots_adjust(left=.002,right=.998,top=.998,bottom=.44/F.get_figheight(),wspace=.03,hspace=.24); c=F.add_axes([.3,.2/F.get_figheight(),.4,.05/F.get_figheight()]); cb=F.colorbar(h,cax=c,orientation='horizontal',ticks=[-.3,-.15,0,.15,.3]); cb.ax.set_xticklabels(['$-30$%','$-15$%','0','15%','30%']); cb.ax.tick_params(labelsize=7,length=2); cb.outline.set_linewidth(.4); [a.set_visible(False) for a in A.ravel() if not a.images]; save(F,'f_bias')
def stages():
    R.style(); S=['kitchen','veach-ajar','bathroom2']; T=[('init','Candidates only'),('temporal','Temporal'),('spatial','Spatial'),('both','Temporal and spatial'),('REF','Reference')]; sz=(256,176)
    F,A=plt.subplots(len(S),6,figsize=(W,W/6.55*.6875*len(S)+.17*len(S)),gridspec_kw={'width_ratios':[1.55]+[1]*5})
    for i,s in enumerate(S):
        e=EXPO.get(s,1); x,y=CROP[s]; r=metrics.ref(s,'PT'); a=A[i,0]; hh=590; y0=int(np.clip(y+sz[1]/2-hh/2,0,720-hh)); a.imshow(tm(r,e)[y0:y0+hh],aspect='auto'); a.add_patch(plt.Rectangle((x,y-y0),*sz,fill=False,ec=O,lw=1.1)); a.set_xlabel(R.S[s],fontsize=7,labelpad=1.5); nude(a)
        for j,(t,l) in enumerate(T):
            rp=metrics.ref(s,'GATHER'); fs=[r] if t=='REF' else [np.nan_to_num(load(p)) for p in sorted((EX/'stages'/s).glob(t+'_0?.A.*'))]; a=A[i,j+1]; a.imshow(tm(fs[0],e)[y:y+sz[1],x:x+sz[0]],interpolation='nearest'); nude(a)
            a.set_xlabel('16,000 spp' if t=='REF' else 'relMSE '+R.f(float(np.mean([relmse(z,rp) for z in fs]))),fontsize=7,labelpad=1.5)
            if i==0: a.set_title(l,fontsize=7.5,pad=2.5)
    F.subplots_adjust(left=.002,right=.998,top=.955,bottom=.045,wspace=.03,hspace=.18); save(F,'f_stages')
SER=[('PT','#666666','-'),('GI','#7fb3f0','-'),('GRPT',B,'-'),('SPLATB',G,'-'),('COND','#0b4fa8','--'),('FG','#f9b48f','-'),('FGPLUS',O,'-'),('BDPT','#a83c06','--'),('GDPT','#7b4fc9','-')]
def lines(ax,data,lab=True,mk=None):
    for m,c,st in SER:
        if m in data: x,y=data[m]; ax.plot(x,y,st,color=c,lw=1.35,label=R.N[m])
    ax.set_xscale('log',base=2); ax.set_yscale('log'); ax.grid(True,which='major',lw=.35,color='#dddddd'); ax.tick_params(labelsize=7)
def seq():
    R.style(); S=['kitchen','staircase','veach-ajar']; F,A=plt.subplots(1,3,figsize=(W,1.95))
    for a,s in zip(A,S):
        d={}
        for m,_,_ in SER:
            fs=sorted((EX/'seq'/s).glob(m+'_f????.A.output.0.exr')); fs+=[p for p in sorted((EX/'longseq'/s).glob(m+'_f????.A.output.0.exr')) if int(p.name.split('_f')[1][:4])>64]; r=metrics.ref(s,m)
            if fs: d[m]=([int(p.name.split('_f')[1][:4]) for p in fs],[relmse(metrics.frame(str(p),m),r) for p in fs])
        lines(a,d); a.set_title(R.S[s],fontsize=8,pad=3); a.set_xlabel('frames since the history was empty',fontsize=7.5,labelpad=1); a.set_xticks([1,4,16,64,256,1024]); a.set_xticklabels(['1','4','16','64','256','1024'])
    A[0].set_ylabel('relMSE of a single frame',fontsize=7.5); H,L=A[0].get_legend_handles_labels(); F.legend(H,L,loc='upper center',ncol=9,frameon=False,fontsize=7.2,handlelength=1.6,columnspacing=1.1,handletextpad=.4); F.tight_layout(pad=.3,rect=(0,0,1,.91)); save(F,'f_seq')
def conv():
    R.style(); C=json.loads((run.R/'results/conv/conv.json').read_text()); S=[s for s in ('coffee','kitchen','staircase','living-room') if s in C]; F,A=plt.subplots(2,len(S),figsize=(W,3.35),sharex=True,squeeze=False)
    for j,s in enumerate(S):
        for i,(grp,_) in enumerate((('A',0),('B',0))):
            a=A[i,j]; Z=SER if i==0 else [('GATHER','#666666','-'),('MCMC',B,'-'),('HIST',O,'-'),('PG',G,'-'),('SPMIS','#7b4fc9','-'),('CGNS','#0b4fa8','--'),('CV','#a83c06','--')]
            for m,c,st in Z:
                if m in C[s]: k=sorted(map(int,C[s][m])); a.plot(k,[C[s][m][str(q)]['relmse'] for q in k],st,color=c,lw=1.2,label=R.N[m])
            k=np.array([4,4096.]); y0=C[s]['PT']['1']['relmse']; a.plot(k,y0/k,':',color='#aaaaaa',lw=1); a.set_xscale('log',base=2); a.set_yscale('log'); a.grid(True,lw=.35,color='#dddddd'); a.tick_params(labelsize=7); a.set_xticks([1,16,256,4096]); a.set_xticklabels(['1','16','256','4096'])
            if i==0: a.set_title(R.S[s],fontsize=8,pad=3)
            if i==1: a.set_xlabel('accumulated frames',fontsize=7.5,labelpad=1)
            if j==0: a.set_ylabel('relMSE',fontsize=7.5)
    for i,yy in ((0,1.0),(1,.515)): H,L=max((A[i,j].get_legend_handles_labels() for j in range(len(S))),key=lambda z:len(z[1])); F.legend(H,L,loc='upper center',bbox_to_anchor=(.5,yy),ncol=9,frameon=False,fontsize=7.2,handlelength=1.6,columnspacing=1.1,handletextpad=.4)
    F.subplots_adjust(left=.062,right=.997,top=.905,bottom=.088,wspace=.2,hspace=.33); save(F,'f_conv')
def params():
    R.style(); S=[('kitchen',B,'o'),('bistro',O,'s'),('staircase',G,'^')]; F,A=plt.subplots(1,4,figsize=(W,1.75))
    from metrics import corr
    for s,c,mk in S:
        r=load(run.R/f'results/ref/{s}/ref_DI.A.output.0.exr'); rl=r@np.float32([.2126,.7152,.0722]); H=[];E=[];T=[]
        for h in (1,2,5,10,20,50,100,250):
            fs=[np.nan_to_num(load(p),posinf=0,neginf=0) for p in sorted((EX/'cap'/s).glob(f'h{h:03d}_0?.A.*'))]
            if not fs: continue
            H.append(h); E.append(np.mean([relmse(x,r) for x in fs])); e=[((x@np.float32([.2126,.7152,.0722]))-rl)/(rl+.01) for x in fs]; e=[np.clip(z,*np.percentile(z,[.5,99.5])) for z in e]; e=[z-z.mean() for z in e]; T.append(np.mean([(a*b).mean()/np.sqrt((a*a).mean()*(b*b).mean()) for a,b in zip(e,e[1:])]))
        A[0].plot(H,E,color=c,marker=mk,ms=3.5,lw=1.2,label=R.S[s]); A[1].plot(H,T,color=c,marker=mk,ms=3.5,lw=1.2)
        if not (EX/'neighbors'/s).exists(): continue
        g=metrics.ref(s,'GATHER'); N=[1,2,3,5,8]
        for rad,st in ((10,':'),(30,'-'),(60,'--')):
            v=[]
            for n in N: v.append(np.mean([relmse(np.nan_to_num(load(p)),g) for p in sorted((EX/'neighbors'/s).glob(f'n{n}_r{rad}_0?.A.*'))]))
            A[2].plot(N,v,st,color=c,marker=mk,ms=3,lw=1.1)
        t=[]
        for n in N: j=json.load(open(EX/'neighbors'/s/f'n{n}_r30_prof.json')); j=j.get('events',j); k=[q for q in j if q.endswith('/M/gpuTime') or q.endswith('/M/gpu_time')][0]; t.append(np.median(j[k]['records']))
        A[3].plot(N,t,color=c,marker=mk,ms=3.5,lw=1.2)
    for a in A[:2]: a.set_xscale('log'); a.set_xlabel('limit $c_{\\max}$',fontsize=7.5,labelpad=1)
    for a in A[2:]: a.set_xlabel('spatial neighbors',fontsize=7.5,labelpad=1)
    A[0].set_yscale('log'); A[2].set_yscale('log')
    for a,l in zip(A,('relMSE','temporal correlation','relMSE','time (ms)')): a.set_title(l,fontsize=8,pad=3); a.grid(True,lw=.35,color='#dddddd'); a.tick_params(labelsize=7)
    H,L=A[0].get_legend_handles_labels(); F.legend(H,L,loc='upper center',ncol=3,frameon=False,fontsize=7.5); [a.yaxis.set_minor_formatter(plt.NullFormatter()) for a in (A[0],A[2])]; A[0].set_yticks([.02,.05,.1]); A[0].set_yticklabels(['0.02','0.05','0.1']); A[2].set_yticks([.05,.07,.1]); A[2].set_yticklabels(['0.05','0.07','0.1']); F.tight_layout(pad=.3,rect=(0,0,1,.89)); save(F,'f_params')
def heat():
    R.style(); ms=[m for m in R.N if m not in R.DI and m!='PT']; S=list(R.S); V=np.array([[np.log2(R.g(s,'PT','still')/R.g(s,m,'still')) for m in ms] for s in S]); F,A=plt.subplots(1,2,figsize=(W,2.9),sharey=True)
    V2=np.array([[np.log2(R.g(s,'PT','still')*R.g(s,'PT','ms')/R.g(s,m,'still')/R.g(s,m,'ms')) for m in ms] for s in S]); cm=DIV.reversed(); cm.set_bad('#dddddd')
    for a,v,t in zip(A,(V,V2),('Error reduction per frame','Error reduction per unit of time')):
        h=a.imshow(np.ma.masked_invalid(v),cmap=cm,vmin=-6,vmax=6,aspect='auto'); a.set_xticks(range(len(ms))); a.set_xticklabels([R.N[m] for m in ms],rotation=60,ha='right',rotation_mode='anchor',fontsize=6.8); a.set_yticks(range(len(S))); a.set_yticklabels([R.S[s] for s in S],fontsize=6.8); a.set_title(t,fontsize=8,pad=3); a.tick_params(length=0); [q.set_visible(False) for q in a.spines.values()]
        for i in range(len(S)):
            for j in range(len(ms)):
                if np.isfinite(v[i,j]): z=2**v[i,j]; a.text(j,i,f'{z:.0f}' if z>=9.5 else f'{z:.1f}',ha='center',va='center',fontsize=5.2,color='white' if abs(v[i,j])>4 else '#222222')
    F.tight_layout(pad=.3); save(F,'f_heat')
def corrfig():
    """error of one frame, enlarged, and radial autocorrelation"""
    R.style(); s='staircase'; L=np.float32([.2126,.7152,.0722]); ms=[m for m in ['PT','GI','GRPT','SPLATB','BDPT','FGPLUS','GDPT','CV'] if fr(s,m) is not None]; x,y=700,300; H=1.72; F=plt.figure(figsize=(W,H)); n=4; sz=(H-.42)/2; C={m:c for m,c,_ in SER}; C['CV']='#c9a200'
    a2=F.add_axes([.70,.2,.295,.7])
    for j,m in enumerate(ms):
        rr=metrics.ref(s,m)@L; e=((fr(s,m)@L)-rr)/(rr+.01); a=F.add_axes([(j%n)*(.655/n)+.002,(1-(j//n))*.5+.095,.645/n,.4]); a.imshow(np.clip(e[y:y+70,x:x+int(70*.645/n*W/(.4*H))],-1,1),cmap=DIV,vmin=-1,vmax=1,interpolation='nearest',aspect='auto'); nude(a); a.set_xlabel(R.N[m],fontsize=7,labelpad=1.5)
        e=np.clip(e,*np.percentile(e,[.5,99.5])); e=e-metrics.uniform_filter(e,65); f=np.abs(np.fft.fft2(e))**2; ac=np.fft.ifft2(f).real; ac/=ac[0,0]; a2.plot(range(1,13),[(ac[0,k]+ac[k,0])/2 for k in range(1,13)],color=C[m],lw=1.2,label=R.N[m])
    a2.set_yscale('symlog',linthresh=.01); a2.set_ylim(-.004,6); a2.set_yticks([0,.01,.1,1]); a2.set_yticklabels(['0','0.01','0.1','1']); a2.grid(True,lw=.35,color='#dddddd'); a2.tick_params(labelsize=6.5,pad=1.5); a2.set_title('autocorrelation of the error',fontsize=7.5,pad=2); a2.set_xlabel('distance (pixels)',fontsize=7,labelpad=1); a2.legend(fontsize=5.8,frameon=False,ncol=2,loc='upper right',handlelength=1.2,columnspacing=.8,labelspacing=.2); save(F,'f_corr')
def psms():
    R.style(); S=[('slabs','Refractive slabs'),('slab_plane','Slab and mirror'),('plane','Reflective plane')]; Q=run.R/'results/psms'; F,A=plt.subplots(3,5,figsize=(W,W/5*.5625*3+.17*3+.1)); ex=dict(slabs=.35,slab_plane=1.3,plane=1.8)
    g=lambda p: np.nan_to_num(load(p),posinf=0,neginf=0); last=lambda s,m: g(sorted((Q/s).glob(m+'_c?????.B.*'))[-1])
    for i,(s,l) in enumerate(S):
        a1,a2=last(s,'PSMS'),last(s,'PSMS_NR'); I=[(g(Q/s/'PT_c00064.A.output.0.exr'),'Path tracing, one frame',a1),(g(Q/s/'PSMS_NR_c00064.A.output.0.exr'),'Manifold sampling, no reuse',a1),(g(Q/s/'PSMS_c00064.A.output.0.exr'),'PSMS-ReSTIR',a2),(a1,'PSMS-ReSTIR, average',None),(g(Q/s/'ref.A.output.0.exr'),'Path tracing, average',None)]
        for j,(z,t,o) in enumerate(I):
            a=A[i,j]; a.imshow(tm(z,ex[s])[::2,::2]); nude(a)
            if i==0: a.set_title(t,fontsize=7,pad=2.5)
            a.set_xlabel('relMSE '+R.f(relmse(z,o)) if o is not None else l if j==3 else {'slabs':'140,000','slab_plane':'220,000','plane':'130,000'}[s]+' spp',fontsize=6.8,labelpad=1.5)
    F.subplots_adjust(left=.002,right=.998,top=.955,bottom=.045,wspace=.02,hspace=.15); save(F,'f_psms')
def direct():
    R.style(); S=['bistro','staircase','bathroom2']; T=[('PT_DI','s00'),('RTXDI','s00'),('RTXDIU','s00'),('AREA','s00'),('RTXDI','long'),('RTXDIU','long'),('REF','')]; sz=(192,150); C2={'bistro':(560,330),'staircase':(300,480),'bathroom2':(180,300)}; n=len(T)
    F,A=plt.subplots(len(S),n,figsize=(W,(W/n*sz[1]/sz[0]+.15)*len(S)+.14))
    for i,s in enumerate(S):
        r=load(run.R/f'results/ref/{s}/ref_DI.A.output.0.exr'); x,y=C2[s]; e=EXPO.get(s,1)
        for j,(m,k) in enumerate(T):
            a=A[i,j]; im=r if m=='REF' else np.nan_to_num(load(D/s/f'{m}_long.B.output.0.exr')) if k=='long' else fr(s,m); a.imshow(tm(im,e)[y:y+sz[1],x:x+sz[0]],interpolation='nearest'); nude(a)
            if i==0: a.set_title('Reference' if m=='REF' else R.N[m]+(', average' if k=='long' else ''),fontsize=7.5,pad=2.5)
            a.set_xlabel(R.S[s] if m=='REF' else (f"ratio {R.g(s,m,'ratio'):.3f}" if k=='long' else f"relMSE {R.f(R.g(s,m,'still'))}"),fontsize=6.8,labelpad=1.5)
    h=F.get_figheight(); F.subplots_adjust(left=.002,right=.998,top=1-.14/h,bottom=.13/h,wspace=.025,hspace=.13); save(F,'f_direct')
def causes():
    # causes of systematic deviations: pairs (correct, deviating) of converged or long averages
    R.style(); r=run.R/'results'; L=lambda q: np.nan_to_num(load(r/q),posinf=0,neginf=0); g='ref_GI.A.output.0.exr'
    Z=[('lamp',f'ref/lamp/{g}',f'ref_nolights/lamp/{g}',(470,190,220,150),1.0,'Emitter inside glass','enabled','ignored'),
       ('bathroom2',f'refaa/bathroom2/{g}',f'refrs/bathroom2/{g}',(0,0,380,259),1.0,'Perfect mirror','supported','unsupported'),
       ('classroom',f'ref/classroom/{g}','main/classroom/GI_long.B.output.0.exr',(0,0,1056,720),2.5,'Environment map, GI','reference','GI'),
       ('classroom',f'ref/classroom/{g}','main/classroom/BDPT_long.B.output.0.exr',(0,0,1056,720),2.5,'Environment map, BDPT','reference','BDPT'),
       ('kitchen','pteabl/kitchen/noreuse.A.output.0.exr','pteabl/kitchen/default.A.output.0.exr',(380,200,660,450),1.6,'Reuse in PT-E','without reuse','with reuse')]
    F,A=plt.subplots(2,5,figsize=(W,W/5*.6818*2+.36))
    for j,(s,a,b,(x,y,w,h),e,ti,la,lb) in enumerate(Z):
        for i,(q,l) in enumerate(((a,la),(b,lb))): z=A[i,j]; z.imshow(tm(L(q)[y:y+h,x:x+w],e),aspect='auto',interpolation='antialiased'); z.text(.025,.96,l,transform=z.transAxes,va='top',color='white',fontsize=7,path_effects=PE); nude(z)
        A[0,j].set_title(f'({"abcde"[j]}) {ti}',fontsize=7.3,pad=3)
    F.subplots_adjust(left=.002,right=.998,top=.925,bottom=.005,wspace=.025,hspace=.03); save(F,'f_causes')
if __name__=='__main__':
    for n in A: globals()[n](); print(n)
