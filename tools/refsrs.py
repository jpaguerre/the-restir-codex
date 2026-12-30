# References for the programs without perfectly specular reflection (Area ReSTIR, reservoir splatting and the methods built on it): path tracer of the splatting code base, pixel area.
import sys; sys.path.insert(0,'tools'); import run, numpy as np; from img import load, relmse
for s in sys.argv[1:]:
    for me in ('PT','PT_DI'):
        n=16000 if me=='PT' else 8000; tag='ref_'+('GI' if me=='PT' else 'DI'); d=run.R/'results/refrs'/s
        if (d/(tag+'.A.output.0.exr')).exists(): continue
        rc,t,txt=run.run(run.scene(s),me+'@Reservoir-Splatting','ref',tag,d,frames=n,half=n//2,timeout=1500,vbuffer={'samplePattern':'Stratified','sampleCount':1024})
        try:
            a=load(d/(tag+'.A.output.0.exr')); h=load(d/(tag+'_half.A.output.0.exr')); o=load(run.R/f'results/refaa/{s}/{tag}.A.output.0.exr'); print(f'{s:16s} {tag} {t}s ratio to refaa {a.mean()/o.mean():.4f} noise {relmse(h,2*a-h)/4:.5f} difference {relmse(a,o):.5f}',flush=True)
        except Exception as e: print(s,tag,rc,repr(e),txt[:300],flush=True)
