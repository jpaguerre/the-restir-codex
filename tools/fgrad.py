# Sensitivity of ReSTIR FG to the photon radius (world units; caustic radius = a quarter of the global radius) -> results/fgrad
import sys,time; sys.path.insert(0,'tools'); import run
D=run.R/'results/fgrad'
for s in sys.argv[1].split(','):
    for r in (.001,.0025,.005,.01,.02,.04):
        t=f'r{r}'; d=D/s
        if (d/f'{t}_long.A.output.0.exr').exists(): continue
        rc,T,x=run.run(run.scene(s),'FG','still',t,d,extra={'PhotonRadiusGlobal':r,'PhotonRadiusCaustic':r/4},warm=64,n=4,gap=64,timeout=200); print(time.strftime('%H:%M:%S'),s,t,rc,T,x[x.find('EXC'):][:300] if 'EXC' in x else '',flush=True)
        rc,T,x=run.run(run.scene(s),'FG','ref',t+'_long',d,extra={'PhotonRadiusGlobal':r,'PhotonRadiusCaustic':r/4},frames=1500,timeout=200); (d/f'{t}_long.A.output.0.exr').exists() or print('no long',x[-300:],flush=True)
