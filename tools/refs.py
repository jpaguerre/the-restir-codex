# Path-traced references for global illumination (GI) and direct lighting (DI), each with a half-way image to measure its own noise.
import sys; sys.path.insert(0,'tools'); import run, numpy as np; from img import load, relmse
AA=sys.argv[1]=='aa'; sys.argv[1:2]=[] if AA else sys.argv[1:2]
# 'aa': integrate over the pixel area (box filter), for methods that resample the film position
fr=int(sys.argv[1]); names=sys.argv[2:] or 'bathroom bathroom2 bedroom classroom coffee dining-room glass-of-water kitchen lamp living-room staircase staircase2 veach-ajar'.split()
for s in names:
    for me in ('PT','PT_DI'):
        n=fr if me=='PT' else fr//2; tag='ref_'+('GI' if me=='PT' else 'DI'); d=run.R/('results/refaa' if AA else 'results/ref')/s
        if (d/(tag+'.A.output.0.exr')).exists(): continue
        rc,t,txt=run.run(run.scene(s),me,'ref',tag,d,frames=n,half=n//2,timeout=1500,**({'vbuffer':{'samplePattern':'Stratified','sampleCount':1024}} if AA else {}))
        try:
            a=load(d/(tag+'.A.output.0.exr')); h=load(d/(tag+'_half.A.output.0.exr'))
            b=2*a-h  # independent second half
            print(f'{s:16s} {tag} {n} spp {t}s mean {a.mean():.4f} noise relMSE of full image ~{relmse(h,b)/4:.5f} nonfinite {(~np.isfinite(a)).sum()}',flush=True)
        except Exception as e: print(s,tag,rc,repr(e),txt[:300],flush=True)
