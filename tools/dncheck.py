# Port of SVGF against Falcor's own pass on one continuous sequence
import sys; sys.path.insert(0,'tools'); from dnlib import *
d=D/'kitchen/svgfcheck'; F=[f'x_{q}{i:02d}' for q,n in (('a',6),('b',25),('c',25)) for i in range(n)]
for k,f in enumerate(F):
    g=lambda c:load(d/f'{f}.{c}.0.exr'); import OpenEXR; n=lambda c:OpenEXR.File(str(d/f'{f}.{c}.0.exr')).channels()['RGB'].pixels.astype(np.float32)
    col=g('M.color'); o,t=svgf(col,png(d/f'{f}.M.albedo.0.png'),n('VB.emissive'),n('VB.guideNormalW'),np.load(d/f'{f}.linearZ.npy'),np.load(d/f'{f}.mvec.npy'),n('VR.pnFwidth'),k==0); r=g('S.Filtered image')
    if k in (0,1,5,6,7,12,30,31,40,55): e=np.abs(o-r); print(f,'port vs falcor: MAE/mean %.5f'%(e.mean()/r.mean()),'pixels off >1%%: %.4f'%((e>.01*np.abs(r)+1e-3).any(-1).mean()),'| noisy vs falcor %.3f'%(np.abs(col-r).mean()/r.mean()),'%.2f ms'%t,'nan',np.isnan(o).sum(),np.isnan(r).sum(),flush=True)
