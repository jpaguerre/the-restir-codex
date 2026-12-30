# Launches one Mogwai job. Usage: run.py key=value ...  (scene, method, mode, ...)
import json, os, subprocess, sys, time, pathlib
R = pathlib.Path(__file__).resolve().parents[1]
for _d in ('results/diag','output/figures'): (R/_d).mkdir(parents=True, exist_ok=True)
PB = 9            # surface bounces allowed for global illumination
VBE = [('vbuffer','vbuffer'),('viewW','viewW'),('mvec','mvec')]
def pt(b, **k): return dict({'samplesPerPixel':1,'maxSurfaceBounces':b,'maxDiffuseBounces':b,'maxSpecularBounces':b,'maxTransmissionBounces':b,'useLightsInDielectricVolumes':True}, **k)   # emitters inside glass are ignored by default
RTXDI = [('vbuffer','vbuffer'),('mvec','mvec')]
# method -> repo, pass, props, edges
M = {
 'PT_DI':   ('ReSTIR-PT-Enhanced','PathTracer',pt(0),VBE),
 'PT':      ('ReSTIR-PT-Enhanced','PathTracer',pt(PB),VBE),
 'RTXDI':   ('ReSTIR-PT-Enhanced','RTXDIPass',{},RTXDI),
 'RTXDIU':  ('ReSTIR-PT-Enhanced','RTXDIPass',{'options':{'biasCorrection':'RayTraced'}},RTXDI),
 'PT_RTXDI':('ReSTIR-PT-Enhanced','PathTracer',pt(PB,useRTXDI=True),VBE),
 'PTE':     ('ReSTIR-PT-Enhanced','ReSTIRPTPass',{'maxPathLength':PB+1,'useLightsInDielectricVolumes':True},[('vbuffer','vbuffer'),('mvec','mvec'),('depth','depth')]),
 'SPLAT':   ('Reservoir-Splatting','ReservoirSplatting',pt(PB,temporalReuse='ScatterOnly'),[('vbuffer','vbuffer'),('mvec','mvec')]),
 'SPLATB':  ('Reservoir-Splatting','ReservoirSplatting',pt(PB,temporalReuse='ScatterBackup',gatherOption='Clamped'),[('vbuffer','vbuffer'),('mvec','mvec')]),
 'GATHER':  ('Reservoir-Splatting','ReservoirSplatting',pt(PB,temporalReuse='GatherOnly',gatherOption='Clamped'),[('vbuffer','vbuffer'),('mvec','mvec')]),
 'PTAA':    ('Area-ReSTIR','PathTracer',pt(PB),VBE+[(x,x) for x in ('vbufferCenter','depth','subPixelUV','lensUV')]),   # path tracing integrated over the pixel area, control for the denoising study
 'AREAPT':  ('Reservoir-Splatting','ReservoirSplatting',pt(PB,temporalReuse='GatherOnly',gatherOption='Robust'),[('vbuffer','vbuffer'),('mvec','mvec')]),
 # own reimplementations (ReservoirExt); EXT0 is the unmodified GATHER in the copied plugin, used as a check
 'EXT0':  ('Reservoir-Splatting','ReservoirExt',pt(PB,temporalReuse='GatherOnly',gatherOption='Clamped'),[('vbuffer','vbuffer'),('mvec','mvec')]),
 'SPMIS':  ('Reservoir-Splatting','ReservoirExt',pt(PB,temporalReuse='GatherOnly',gatherOption='Clamped',stochasticPairwise=True),[('vbuffer','vbuffer'),('mvec','mvec')]),
 'CGNS':  ('Reservoir-Splatting','ReservoirExt',pt(PB,temporalReuse='GatherOnly',gatherOption='Clamped',neighborSelection=1,poolSize=32,neighborCount=1),[('vbuffer','vbuffer'),('mvec','mvec')]),
 'HIST':  ('Reservoir-Splatting','ReservoirExt',pt(PB,temporalReuse='GatherOnly',gatherOption='Clamped',neighborSelection=2),[('vbuffer','vbuffer'),('mvec','mvec')]),
 'MCMC':  ('Reservoir-Splatting','ReservoirExt',pt(PB,temporalReuse='GatherOnly',gatherOption='Clamped',mutations=1),[('vbuffer','vbuffer'),('mvec','mvec')]),
 'CV':  ('Reservoir-Splatting','ReservoirExt',pt(PB,temporalReuse='GatherOnly',gatherOption='Clamped',neighborSelection=3,neighborCount=3,gatherRadius=20.0),[('vbuffer','vbuffer'),('mvec','mvec')]),
 'PG':  ('Reservoir-Splatting','ReservoirExt',pt(PB,temporalReuse='GatherOnly',gatherOption='Clamped',pathGuiding=True),[('vbuffer','vbuffer'),('mvec','mvec')]),
 'BDPT':    ('ReSTIR-BDPT','ReSTIRBDPT',{'maxBounces':PB,'useSuffixShift':False},VBE),
 'FGPLUS':  ('Guided-ReSTIR-FG-Plus','ReSTIR_FG_Plus',{},[('vbuffer','vbuffer'),('mvec','mvec'),('viewW','view')]),
 'FGLITE':  ('Guided-ReSTIR-FG-Plus','ReSTIR_FG_Lite',{},[('vbuffer','vbuffer'),('mvec','mvec')]),
 'AREA':   ('Area-ReSTIR','PathTracer',dict(pt(0),useReSTIR=True,emissiveSampler='Power',areaReSTIROptions=dict(reuseLensSample=False,reuseSubpixelSample=True,resampleEmissionMode='None',useTemporalResampling=True,useSpatialResampling=True,temporalMode='FractionalMotion_Shifting2RIS',temporalShiftMappingModeRIS1='OnlyRandomReplay',temporalShiftMappingModeRIS2='MIS',spatialShiftMappingMode='MIS',optimizeShift2RIS=False)),VBE+[(x,x) for x in ('vbufferCenter','depth','subPixelUV','lensUV')]),
 'GRPT':    ('gradient-restir','PathTracer',pt(PB,useRTXDI=True,useReSTIRPT=1,emissiveSampler='Power',useLambertianDiffuse=False),VBE),
 'GDPT':    ('gradient-restir','GPathTracer',dict(samplesPerPixel=1,numInitialSamples=1,diffIntegrator=1,maxBounces=PB,useNEE=True,useTemporalReuse=True,useSpatialReuse=True,numSpatialNeighbours=1,shiftMappingType=2),VBE+[('vbufferCenter','vbufferCenter'),('subPixelUV','subPixelUV')]),
 'COND':    ('conditional-restir','PathTracer',pt(PB,useRTXDI=True,useConditionalReSTIR=True,useLambertianDiffuse=False),VBE),
 # as GRPT and COND, but with the unbiased mode of the direct illumination stage
 'GRPTU':   ('gradient-restir','PathTracer',pt(PB,useRTXDI=True,useReSTIRPT=1,emissiveSampler='Power',useLambertianDiffuse=False,RTXDIOptions={'biasCorrection':'RayTraced'}),VBE),
 'CONDU':   ('conditional-restir','PathTracer',pt(PB,useRTXDI=True,useConditionalReSTIR=True,useLambertianDiffuse=False,RTXDIOptions={'biasCorrection':'RayTraced'}),VBE),
 'FG':      ('ReSTIR-FG','ReSTIR_FG',{'UseLambertianDiffuseBRDF':False,'RenderMode':1},[('vbuffer','vbuffer'),('mvec','mvec')]),
 'GI':      ('ReSTIR-FG','ReSTIR_FG',{'UseLambertianDiffuseBRDF':False,'RenderMode':2},[('vbuffer','vbuffer'),('mvec','mvec')]),
 'RPT':     ('Guided-ReSTIR-FG-Plus','ReSTIR_PT',{},[('vbuffer','vbuffer'),('mvec','mvec'),('viewW','view')]),
}
VB = {'PTAA':{'subPixelRandom':'UnitQuad','useDOF':False,'sampleCount':1},'AREA':{'subPixelRandom':'UnitQuad','useDOF':False,'sampleCount':1},'GDPT':{'subPixelRandom':'UnitQuad','useDOF':False,'sampleCount':1}}
# viewpoints defined in the scene file but not selected on loading
CAM = {'BistroInterior_Wine_EmissiveLight': dict(position=[-1.125183,4.547436,-2.446413],target=[-0.181635,4.403361,-2.744673],up=[0,1,0])}
# a method name may carry a repository override for in-codebase references, e.g. PT@Area-ReSTIR
def run(scene, method, mode, tag, out, repo=None, timeout=300, extra=None, **kw):
    base, _, alt = method.partition('@'); rp, ps, props, edges = M[base]; rp = repo or alt or rp
    props = dict(props); props.update(extra or {})
    job = dict(scene=str(scene), mode=mode, tag=tag, out=str(out), props=props, edges=edges, w=1280, h=720); job['pass'] = ps; job['vbuffer'] = VB.get(base, {}); job['color'] = {'GDPT':'primal'}.get(base,'color'); job['api'] = '5.2' if 'conditional' in rp else ''; job['marks'] = {'GDPT':['DX','DY','color']}.get(base,[]); job['bprec'] = 'Single' if rp=='ReSTIR-BDPT' else 'Double'; job.update(kw)
    if pathlib.Path(scene).stem in CAM: job['cam'] = CAM[pathlib.Path(scene).stem]
    out = pathlib.Path(out); out.mkdir(parents=True, exist_ok=True)
    jf = out/(tag+'.json'); jf.write_text(json.dumps(job))
    exe = R/'methods'/rp/'build/windows-ninja-msvc/bin/Release/Mogwai.exe'
    env = dict(os.environ, RESTIR_JOB=str(jf), RESTIR_PY310=str(R/'tools/py310')); t = time.time()
    try: p = subprocess.run([str(exe),'--silent' if 'conditional' in rp else '--headless','-v','4' if 'conditional' in rp else '3','-l',str(out/(tag+'.log')),'-s',str(R/'tools/harness.py')], env=env, timeout=timeout, capture_output=True, text=True, errors='ignore', cwd=exe.parent); rc = p.returncode
    except subprocess.TimeoutExpired: rc = 'timeout'
    txt = (out/(tag+'.txt')).read_text() if (out/(tag+'.txt')).exists() else 'no log'
    return rc, round(time.time()-t,1), txt
EXTRA = {'bistro':'scenes/bistro_fg/BistroInterior_Wine_EmissiveLight.pyscene','kitchen-fg':'scenes/kitchen_fg/KitchenReSTIRFG.pyscene'}
def scene(n): return R/EXTRA[n] if n in EXTRA else R/'scenes/bitterli'/n/'scene-v4.pbrt'
if __name__ == '__main__':
    a = dict(x.split('=',1) for x in sys.argv[1:]); s = a.pop('scene'); me = a.pop('method'); mo = a.pop('mode'); tag = a.pop('tag', f'{me}_{mo}')
    kw = {k: json.loads(v) if v[:1] in '-0123456789[{tf"' else v for k, v in a.items()}
    out = kw.pop('out', R/'results/test'/s)
    print(*run(scene(s), me, mo, tag, out, **kw), sep='\n')
