# Runs inside Mogwai. Job description comes from the JSON file named by RESTIR_JOB.
# modes: "ref"  - accumulate a path-traced reference
#        "still"- warm up with history, then save N consecutive un-accumulated frames
#        "move" - replay a camera translation, save the final frame (noisy), and its reference if ref_spp>0
#        "time" - GPU time of the method pass, median over frames
import json, os, sys, time, traceback
from falcor import *
J = json.load(open(os.environ['RESTIR_JOB'], encoding='utf-8'))
os.makedirs(J['out'], exist_ok=True)
log = open(os.path.join(J['out'], J['tag'] + '.txt'), 'w')
def say(*a):
    print(*a); log.write(' '.join(map(str, a)) + '\n'); log.flush()

OLD = J.get('api', '') == '5.2'   # conditional-restir is based on Falcor 5.2: enum objects, explicit pass libraries, older names
def mk(name, props):
    if OLD:
        props = dict(props); E = {'samplePattern': 'SamplePattern', 'precisionMode': 'AccumulatePrecision', 'emissiveSampler': 'EmissiveLightSamplerType'}
        for k, e in E.items():
            if isinstance(props.get(k), str): props[k] = getattr(globals()[e], props[k])
        if isinstance(props.get('RTXDIOptions'), dict): o = RTXDIOptions(); o.biasCorrection = getattr(RTXDIBiasCorrection, props['RTXDIOptions']['biasCorrection']); props['RTXDIOptions'] = o
    return createPass(name, props)

def build(accum):
    if OLD:
        for l in ('AccumulatePass.dll', 'GBuffer.dll', 'PathTracer.dll'): loadRenderPassLibrary(l)
    g = RenderGraph('G')
    vb = {'samplePattern': J.get('pattern', 'Center'), 'sampleCount': 16, 'useAlphaTest': True}
    vb.update(J.get('vbuffer', {}))
    g.addPass(mk('VBufferRT', vb), 'VB')
    g.addPass(mk(J['pass'], J['props']), 'M')
    g.addPass(mk('AccumulatePass', {'enabled': accum, 'precisionMode': J.get('bprec', 'Double') if accum else 'Single'}), 'A')
    if J['mode'] in ('bench', 'conv'):
        g.addPass(mk('AccumulatePass', {'enabled': True, 'precisionMode': J.get('bprec', 'Double')}), 'B')
        g.addEdge('M.' + J.get('color', 'color'), 'B.input'); g.markOutput('B.output')
    for s, d in J['edges']: g.addEdge('VB.' + s, 'M.' + d)
    g.addEdge('M.' + J.get('color', 'color'), 'A.input')
    g.markOutput('A.output')
    for o in J.get('marks', []): g.markOutput('M.' + o)
    return g

def run():
    m.ui = False
    m.clock.pause()
    (m.resizeSwapChain if OLD else m.resizeFrameBuffer)(J['w'], J['h'])
    if J.get('keepmat'): m.loadScene(J['scene'], buildFlags=SceneBuilderFlags.DontMergeMaterials | SceneBuilderFlags.DontOptimizeMaterials); m.scene.animated = False
    else: m.loadScene(J['scene'])
    m.addGraph(build(J['mode'] == 'ref'))
    m.frameCapture.outputDir = J['out']
    cam = m.scene.camera
    if 'cam' in J:
        cam.position, cam.target, cam.up = [float3(*J['cam'][k]) for k in ('position', 'target', 'up')]
    say('camera', cam.position, cam.target, cam.up, cam.focalLength)
    def shot(n):
        m.frameCapture.baseFilename = J['tag'] + n; m.frameCapture.capture()
    if J['mode'] == 'ref':
        t = time.time(); n = 0
        while n < J['frames'] and time.time() - t < J.get('max_s', 1e9):
            m.renderFrame(); n += 1
            if n == J.get('half', -1): shot('_half')
        shot(''); say('ref frames', n, 'seconds', round(time.time() - t, 1))
    elif J['mode'] == 'still':
        for _ in range(J['warm']): m.renderFrame()
        for i in range(J['n']):
            for _ in range(J.get('gap', 1)): m.renderFrame()
            shot('_%02d' % i)
    elif J['mode'] == 'pos':
        g = m.activeGraph; m.removeGraph(g); g = RenderGraph('P'); g.addPass(mk('GBufferRT', {'samplePattern': 'Center'}), 'G'); g.markOutput('G.posW'); m.addGraph(g)
        m.renderFrame(); shot('')
    elif J['mode'] == 'conv':
        n = 0; t = time.time()
        while n < J['frames'] and time.time() - t < J['max_s']:
            m.renderFrame(); n += 1
            if n == 1: t = time.time()   # the first frame compiles the shaders
            if n & (n - 1) == 0: shot('_c%05d' % n)
        say('conv frames', n, 'seconds', round(time.time() - t, 1))
    elif J['mode'] == 'seq':   # single frames after an empty history
        n = 0
        for k in J['at']:
            while n < k: m.renderFrame(); n += 1
            shot('_f%04d' % k)
    elif J['mode'] == 'bench':
        # 1) static view: long warm-up, then consecutive single frames; 2) GPU time; 3) long-run average; 4) camera motion ending at the reference view
        prof = m.profiler; start = getattr(prof, 'start_capture', None) or prof.startCapture; end = getattr(prof, 'end_capture', None) or prof.endCapture
        def timed(n, name):
            prof.enabled = True
            for _ in range(8): m.renderFrame()
            start()
            for _ in range(n): m.renderFrame()
            c = end(); prof.enabled = False
            json.dump(c, open(os.path.join(J['out'], J['tag'] + '_' + name + '.json'), 'w'))
        n = 0
        for _ in range(J['warm']): m.renderFrame()
        n += J['warm']
        for i in range(J['n']): m.renderFrame(); shot('_s%02d' % i); n += 1
        timed(J['timing'], 'prof'); n += J['timing'] + 8
        t = time.time()
        while n < J['frames'] and time.time() - t < J['max_s']: m.renderFrame(); n += 1
        shot('_long'); say('long frames', n, 'seconds', round(time.time() - t, 1))
        p, tg = cam.position, cam.target; d = J['step']; N = J['move']
        for i in range(J['reps']):
            sg = 1 if i % 2 == 0 else -1
            for k in range(N, -1, -1):
                o = float3(sg * d[0] * k, sg * d[1] * k, sg * d[2] * k); cam.position = p - o; cam.target = tg - o; m.renderFrame()
            shot('_m%02d' % i)
    elif J['mode'] == 'move':
        p, t = cam.position, cam.target
        d = [float(x) for x in J['step']]; N = J['warm']
        for k in range(N, -1, -1):  # ends exactly at the scene camera, so the still reference applies
            o = float3(d[0] * k, d[1] * k, d[2] * k)
            cam.position = p - o; cam.target = t - o; m.renderFrame()
        shot('_00')
    if J.get('timing', 0):
        m.profiler.enabled = True
        for _ in range(8): m.renderFrame()
        (getattr(m.profiler, 'start_capture', None) or m.profiler.startCapture)()
        for _ in range(J['timing']): m.renderFrame()
        c = (getattr(m.profiler, 'end_capture', None) or m.profiler.endCapture)()
        json.dump(c, open(os.path.join(J['out'], J['tag'] + '_prof.json'), 'w'))
    say('DONE')
try: run()
except Exception: say('EXC', traceback.format_exc())
log.close()
exit()
