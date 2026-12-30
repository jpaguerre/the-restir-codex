# per-scene: relMSE with several trims (8 frames of the main benchmark), ratio, block deviation -> results/reval/<scene>.json
import sys,glob,json; sys.path.insert(0,'tools'); import numpy as np,metrics
s=sys.argv[1]; J=json.load(open('results/main/metrics.json'))[s]; o={}
for m in J:
    f=[x.replace(chr(92),'/') for x in sorted(glob.glob(f'results/main/{s}/{m}_s0?.A.output.0.exr'))][::4]; g=[x.replace(chr(92),'/') for x in sorted(glob.glob(f'results/main/{s}/{m}_m0?.A.output.0.exr'))][:2]
    r=metrics.ref(s,m); q=lambda F:[float(np.mean(v)) for v in zip(*[(lambda e:[e[:int(len(e)*(1-t))].mean() for t in (.001,.0001,0)])(np.sort(((metrics.frame(x,m)-r)**2/(r*r+.01)).mean(-1).ravel())) for x in F])]
    o[m]=dict(s=q(f),m=q(g),ratio=J[m]['ratio'],bias=J[m]['bias'])
json.dump(o,open(f'results/reval/{s}.json','w'))
