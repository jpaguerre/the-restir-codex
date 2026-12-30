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
    if J['mode'] == 'bench':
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
    m.loadScene(J['scene'])
    m.addGraph(build(J['mode'] == 'ref'))
    m.frameCapture.outputDir = J['out']
    cam = m.scene.camera
    if 'cam' in J:
        cam.position, cam.target, cam.up = [float3(*J['cam'][k]) for k in ('position', 'target', 'up')]
    say('camera', cam.position, cam.target, cam.up, cam.focalLength)
    V = lambda v: float3(v.x, v.y, v.z)   # copy: the camera properties are references, so 'cam.position = p - o' would otherwise change p
    def moves():
        p, tg = V(cam.position), V(cam.target); d = J['step']; N = J['move']; S = J.get('dirs', [1, -1])
        for i in range(J.get('first', 0), J.get('first', 0) + J['reps']):
            sg = S[i % len(S)]
            for k in range(N, -1, -1):
                o = [sg * x * k for x in d]; cam.position = float3(p.x - o[0], p.y - o[1], p.z - o[2]); cam.target = float3(tg.x - o[0], tg.y - o[1], tg.z - o[2]); m.renderFrame()
            shot('_m%02d' % i); say('end', cam.position)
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
    elif J['mode'] == 'seeds':   # nearly independent repetitions: single frames separated by 'gap' frames, then further camera motions
        for _ in range(J['warm']): m.renderFrame()
        for i in range(J['n']):
            for _ in range(J['gap']): m.renderFrame()
            shot('_r%02d' % i)
        if J['reps']: moves()
    elif J['mode'] == 'pos':
        g = m.activeGraph; m.removeGraph(g); g = RenderGraph('P'); g.addPass(mk('GBufferRT', {'samplePattern': 'Center'}), 'G'); g.markOutput('G.posW'); m.addGraph(g)
        m.renderFrame(); shot('')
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
        moves()
    elif J['mode'] in ('seq', 'guide'):
        # frame sequences for the denoising study: _a static view, _b/_c translations that end at the reference view
        p, tg = V(cam.position), V(cam.target); d = J['step']; N = J['move']
        if J['mode'] == 'guide':
            g = m.activeGraph; m.removeGraph(g); g = RenderGraph('G'); ps = 'Center' if J['sub'] == 1 else 'Stratified'
            g.addPass(mk('GBufferRT', {'samplePattern': ps, 'sampleCount': 16, 'useAlphaTest': True}), 'VB'); g.addPass(mk('PathTracer', J['props']), 'M')
            for e in ('vbuffer', 'viewW', 'mvec'): g.addEdge('VB.' + e, 'M.' + e)
            src = {'color': 'M.color', 'albedo': 'M.albedo', 'spec': 'M.specularAlbedo', 'normal': 'VB.guideNormalW', 'emissive': 'VB.emissive', 'linearZ': 'VB.linearZ', 'mvec': 'VB.mvec', 'fw': 'VR.pnFwidth', 'svgf': 'S.Filtered image', 'mask': 'VB.mask'}
            if 'fw' in J['save']: g.addPass(mk('GBufferRaster', {'samplePattern': 'Center', 'cull': 'None'}), 'VR')
            if 'svgf' in J['save']:   # Falcor's own filter, used to check the port in tools/denoise
                g.addPass(mk('SVGFPass', {}), 'S')
                for a, b in (('M.color', 'Color'), ('M.albedo', 'Albedo'), ('VB.emissive', 'Emission'), ('VB.posW', 'WorldPosition'), ('VB.guideNormalW', 'WorldNormal'), ('VR.pnFwidth', 'PositionNormalFwidth'), ('VB.linearZ', 'LinearZ'), ('VB.mvec', 'MotionVec')): g.addEdge(a, 'S.' + b)
            for k in J['save']:
                if J['sub'] == 1: g.markOutput(src[k])
                else: g.addPass(mk('AccumulatePass', {'enabled': True, 'precisionMode': 'Single'}), 'A' + k); g.addEdge(src[k], 'A%s.input' % k); g.markOutput('A%s.output' % k)
            m.addGraph(g)
        def rend():
            for _ in range(J.get('sub', 1)): m.renderFrame()
        base = shot
        def shot(n):
            base(n)
            if J['mode'] == 'guide' and J['sub'] == 1:   # EXR files are half precision, which is insufficient for depth
                sys.path.insert(0, os.environ['RESTIR_PY310']); import numpy as np
                for k in ('linearZ', 'mvec'): np.save(os.path.join(J['out'], J['tag'] + n + '.' + k + '.npy'), np.array(g.getOutput(src[k]).to_numpy()))
        if 'a' in J['seqs']:
            for _ in range(J['warm']): m.renderFrame()
            for i in range(J['n']): rend(); shot('_a%02d' % i)
        for q, sg in zip('bc', J['dirs2']):
            if q not in J['seqs']: continue
            if J['mode'] == 'seq' and 'a' not in J['seqs']:
                for _ in range(J['warm']): m.renderFrame()
            for i, k in enumerate(range(N, -1, -1)):
                o = [sg * x * k for x in d]; cam.position = float3(p.x - o[0], p.y - o[1], p.z - o[2]); cam.target = float3(tg.x - o[0], tg.y - o[1], tg.z - o[2]); rend(); shot('_%s%02d' % (q, i))
    elif J['mode'] == 'dyn':
        # combinations of camera, light and object movement; every movement ends in the original configuration
        p, tg = V(cam.position), V(cam.target); d = J['step']; N = 24; seg = {'': None, 'L': 1.0, 'O': 3.0, 'LO': 5.0}
        def pose(sg, k): o = [sg * x * k for x in d]; cam.position = float3(p.x - o[0], p.y - o[1], p.z - o[2]); cam.target = float3(tg.x - o[0], tg.y - o[1], tg.z - o[2])
        for c in J['conds']:
            sc = seg[c.replace('C', '')]; mv = 'C' in c; pose(0, 0)
            if not J.get('noclock'): m.clock.time = 0.0
            for _ in range(J['warm']): m.renderFrame()
            for r in range(J['reps']):
                if c == '': m.renderFrame()
                else:
                    for j in range(N + 1):
                        if sc is not None: m.clock.time = sc + j / N
                        if mv: pose(J['dirs2'][r % 2], N - j)
                        m.renderFrame()
                        if j == 0:
                            for _ in range(J.get('hold', 0)): m.renderFrame()   # settle in the start configuration
                        if j in J.get('mid', []) and r == 0: shot('_%s_f%02d' % (c or 'S', j))
                shot('_%s_%02d' % (c or 'S', r))
                if r == 0 and J.get('after'):      # recovery after the movement has ended
                    k = 0
                    for q in J['after']:
                        while k < q: m.renderFrame(); k += 1
                        shot('_%s_r%04d' % (c or 'S', q))
        say('conds done')
    elif J['mode'] == 'moves':
        for _ in range(J['warm']): m.renderFrame()
        moves()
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
