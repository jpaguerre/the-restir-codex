# Denoises the stored sequences with OptiX and SVGF and measures them -> results/dn/metrics.json (resumable). usage: dn.py [scenes(,)] [methods(,)]
import sys,json,time,warnings; warnings.filterwarnings('ignore'); sys.path.insert(0,'tools'); from dnlib import *; import metrics; from metrics import ref,frame; from img import relmse; from quality import ssim
import flip_evaluator as FL, OpenEXR
AVG=metrics.AA|metrics.RS   # methods that integrate over the pixel area receive guides averaged over the pixel area
OUT=D/'out'; LUM=np.float32([.2126,.7152,.0722]); g=lambda v:np.clip(np.where(v<=.0031308,12.92*v,1.055*np.maximum(v,1e-9)**(1/2.4)-.055),0,1)
raw=lambda p:OpenEXR.File(str(p)).channels()['RGB'].pixels.astype(np.float32)
def guides(s,q,i,avg):
    d1,d16=D/s/'guide1',D/s/'guide16'; k='x_a00' if q=='a' else f'x_{q}{i:02d}'; G={}
    if avg: G['alb']=load(d16/f'{k}.Aalbedo.output.0.exr')+load(d16/f'{k}.Aspec.output.0.exr'); G['nrm']=raw(d16/f'{k}.Anormal.output.0.exr'); G['emi']=load(d16/f'{k}.Aemissive.output.0.exr')
    else: G['alb']=png(d1/f'{k}.M.albedo.0.png')+png(d1/f'{k}.M.specularAlbedo.0.png'); G['nrm']=raw(d1/f'{k}.VB.guideNormalW.0.exr'); G['emi']=load(d1/f'{k}.VB.emissive.0.exr')
    G['alb']=np.clip(G['alb'],0,1); l=np.linalg.norm(G['nrm'],axis=-1,keepdims=True); G['nrm']=np.where(l>1e-3,G['nrm']/np.maximum(l,1e-6),0)
    G['lz']=np.load(d1/f'{k}.linearZ.npy')[...,:2]; G['mv']=np.load(d1/f'{k}.mvec.npy')[...,:2]*(0 if q=='a' else 1); G['fw']=raw(d1/f'{k}.VR.pnFwidth.0.exr')[...,:2]; G['miss']=load(d1/f'{k}.VB.mask.0.exr')[...,0]<.5; return G
def q5(x,r,fl=True):
    e=relmse(x,r); x=np.maximum(x,0); a,b=g(x),g(r); o=dict(relmse=e,psnr=float(-10*np.log10(((a-b)**2).mean()+1e-12)),ssim=ssim((a@LUM).astype(np.float64),(b@LUM).astype(np.float64)))
    if fl: o['flip']=float(FL.evaluate(r.astype(np.float32),x.astype(np.float32),'HDR',inputsRGB=False,applyMagma=False,computeMeanError=True)[1])
    return o
def one(s,me):
    r=ref(s,me); d=D/s/me; V=view(s); res={}; T={'optix':[],'svgf':[]}; GA={q:None for q in 'abc'}; GA=guides(s,'a',0,me in AVG); L=ref(s,me)@LUM+.01
    for q in 'abc':
        F=sorted(d.glob(f'x_{q}??.A.output.0.exr')); n=len(F); prev={}
        for i,f in enumerate(F):
            col=frame(str(f),me); G=GA if q=='a' else guides(s,q,i,me in AVG); im={'noisy':col}
            im['optix'],t=optix(col,G['alb'],G['nrm'],G['mv'],V,i==0); T['optix'].append(t)
            alb=np.maximum(G['alb'],.02)   # diffuse and specular albedo; the pass multiplies by the albedo at the end, which would turn black surfaces with undefined albedo dark
            im['svgf'],t=svgf(col,alb,np.minimum(G['emi'],1e6),np.where(G['miss'][...,None],np.float32([0,0,1]),G['nrm']),G['lz'],G['mv'],G['fw'],i==0); T['svgf'].append(t); im['svgf'][G['miss']]=col[G['miss']]
            last=i==n-1
            if q=='a' and i>=n-8:
                for k,x in im.items():
                    if k in prev: res.setdefault(k,{}).setdefault('flicker',[]).append(float((np.abs((x-prev[k])@LUM)/L).clip(0,10).mean()))
                    if i>=n-8 and (i-n)%4==3: res.setdefault(k,{}).setdefault('s',[]).append(q5(x,r,fl=last))
                prev=im
            if last:
                OUT.joinpath(s).mkdir(parents=True,exist_ok=True); np.savez_compressed(OUT/s/f'{me}_{q}.npz',**{k:np.clip(x,0,65000).astype(np.float16) for k,x in im.items()})
                if q!='a':
                    for k,x in im.items(): res[k].setdefault('m',[]).append(q5(x,r))
    o={}
    for k,v in res.items():
        o[k]={'flicker':float(np.mean(v['flicker']))}
        for z in 'sm': o[k][z]={c:float(np.mean([w[c] for w in v[z] if c in w])) for c in ('relmse','psnr','ssim','flip')}
    for k in T: o[k]['ms']=float(np.median(T[k]))
    return o
if __name__=='__main__':
    # every pair has its own result file, so several processes may run at once: dn.py scenes methods|all [part/parts]
    M=D/'m'; M.mkdir(exist_ok=True); S=sys.argv[1].split(','); me_=['PT','GI','FG','FGPLUS','GRPT','GRPTU','COND','CONDU','SPLATB','AREAPT','GATHER','HIST','BDPT','GDPT'] if sys.argv[2]=='all' else sys.argv[2].split(',')
    k,n=map(int,(sys.argv[3] if len(sys.argv)>3 else '0/1').split('/')); todo=[(s,m) for s in S for m in me_][k::n]; t0=time.time()
    while todo and not (D/'STOP').exists():
        r=[t for t in todo if not (M/f'{t[0]}_{t[1]}.json').exists()]; todo=r; a=[t for t in r if (D/t[0]/t[1]).exists() and (D/t[0]/'guide16').exists()]
        if not a:
            if r: time.sleep(5)
            continue
        s,me=a[0]; t=time.time(); o=one(s,me); (M/f'{s}_{me}.json').write_text(json.dumps(o,indent=1))
        print(s,f'{me:7s}',f'{time.time()-t:.0f}s',' | '.join(f"{k}: s {o[k]['s']['relmse']:.4f} m {o[k]['m']['relmse']:.4f} psnr {o[k]['s']['psnr']:.1f}/{o[k]['m']['psnr']:.1f} flip {o[k]['s']['flip']:.3f} flk {o[k]['flicker']:.3f}" for k in o),flush=True)
    print('DN_PART_END',len(todo),'left',flush=True)
