"""Runs inside Mogwai and executes the job described by the JSON file RESTIR_JOB (written by run.py).

The function of every mode is named mode_<mode>. Images are saved as <tag><suffix>.<pass>.<output>.0.exr."""

import json, os, sys, time, traceback
from falcor import *

job = json.load(open(os.environ["RESTIR_JOB"], encoding="utf-8"))
os.makedirs(job["out"], exist_ok=True)
log = open(os.path.join(job["out"], job["tag"] + ".txt"), "w")

# conditional-restir is based on Falcor 5.2: options as enum objects, explicit pass libraries, older names
IS_OLD = job.get("api", "") == "5.2"
MOTION_FRAMES = 24  # length of a movement in animated scenes
ANIMATION_START = {"": None, "L": 1.0, "O": 3.0, "LO": 5.0}  # seconds: light, objects, both


def say(*values):
    print(*values)
    log.write(" ".join(map(str, values)) + "\n")
    log.flush()


def output_file(suffix):
    return os.path.join(job["out"], job["tag"] + suffix)


# Render graph


def create_pass(name, options):
    if IS_OLD:
        options = dict(options)
        enums = {
            "samplePattern": "SamplePattern",
            "precisionMode": "AccumulatePrecision",
            "emissiveSampler": "EmissiveLightSamplerType",
        }
        for key, enum in enums.items():
            if isinstance(options.get(key), str):
                options[key] = getattr(globals()[enum], options[key])
        if isinstance(options.get("RTXDIOptions"), dict):
            rtxdi = RTXDIOptions()
            rtxdi.biasCorrection = getattr(RTXDIBiasCorrection, options["RTXDIOptions"]["biasCorrection"])
            options["RTXDIOptions"] = rtxdi
    return createPass(name, options)


def accumulator(enabled, precision):
    return create_pass("AccumulatePass", {"enabled": enabled, "precisionMode": precision})


def build_graph():
    """VB: visibility buffer; M: the method; A: single frames or, for references, the average; B: running average."""
    if IS_OLD:
        for library in ("AccumulatePass.dll", "GBuffer.dll", "PathTracer.dll"):
            loadRenderPassLibrary(library)
    precision = job.get("precision", "Double")
    color = "M." + job.get("color", "color")
    is_reference = job["mode"] == "ref"

    graph = RenderGraph("G")
    options = {"samplePattern": "Center", "sampleCount": 16, "useAlphaTest": True}
    options.update(job.get("vbuffer", {}))
    graph.addPass(create_pass("VBufferRT", options), "VB")
    graph.addPass(create_pass(job["pass"], job["props"]), "M")
    graph.addPass(accumulator(is_reference, precision if is_reference else "Single"), "A")
    if job["mode"] in ("bench", "conv"):
        graph.addPass(accumulator(True, precision), "B")
        graph.addEdge(color, "B.input")
        graph.markOutput("B.output")
    for source, target in job["edges"]:
        graph.addEdge("VB." + source, "M." + target)
    graph.addEdge(color, "A.input")
    graph.markOutput("A.output")
    for output in job.get("marks", []):
        graph.markOutput("M." + output)
    return graph


def replace_graph(graph):
    m.removeGraph(m.activeGraph)
    m.addGraph(graph)


GUIDE_SOURCES = {
    "color": "M.color",
    "albedo": "M.albedo",
    "spec": "M.specularAlbedo",
    "normal": "VB.guideNormalW",
    "emissive": "VB.emissive",
    "linearZ": "VB.linearZ",
    "mvec": "VB.mvec",
    "fw": "VR.pnFwidth",
    "svgf": "S.Filtered image",
    "mask": "VB.mask",
}
SVGF_EDGES = (
    ("M.color", "Color"),
    ("M.albedo", "Albedo"),
    ("VB.emissive", "Emission"),
    ("VB.posW", "WorldPosition"),
    ("VB.guideNormalW", "WorldNormal"),
    ("VR.pnFwidth", "PositionNormalFwidth"),
    ("VB.linearZ", "LinearZ"),
    ("VB.mvec", "MotionVec"),
)


def build_guide_graph():
    """Layers for the denoisers, for the pixel center or averaged over several samples of the pixel area."""
    is_center = job["sub"] == 1
    graph = RenderGraph("G")
    pattern = "Center" if is_center else "Stratified"
    options = {"samplePattern": pattern, "sampleCount": 16, "useAlphaTest": True}
    graph.addPass(create_pass("GBufferRT", options), "VB")
    graph.addPass(create_pass("PathTracer", job["props"]), "M")
    for name in ("vbuffer", "viewW", "mvec"):
        graph.addEdge("VB." + name, "M." + name)
    if "fw" in job["save"]:
        graph.addPass(create_pass("GBufferRaster", {"samplePattern": "Center", "cull": "None"}), "VR")
    if "svgf" in job["save"]:  # Falcor's own filter, used to check the port in tools/denoise
        graph.addPass(create_pass("SVGFPass", {}), "S")
        for source, target in SVGF_EDGES:
            graph.addEdge(source, "S." + target)
    for name in job["save"]:
        if is_center:
            graph.markOutput(GUIDE_SOURCES[name])
        else:
            graph.addPass(accumulator(True, "Single"), "A" + name)
            graph.addEdge(GUIDE_SOURCES[name], "A%s.input" % name)
            graph.markOutput("A%s.output" % name)
    return graph


# Rendering


def render(frames=1):
    for _ in range(frames):
        m.renderFrame()


def save(suffix):
    m.frameCapture.baseFilename = job["tag"] + suffix
    m.frameCapture.capture()


def render_until(count, frames, max_seconds):
    """Continue from frame 'count' to the given number of frames or up to the time limit."""
    start = time.time()
    while count < frames and time.time() - start < max_seconds:
        render()
        count += 1
    return count, round(time.time() - start, 1)


def save_timings():
    """GPU time of every pass over a number of frames."""
    profiler = m.profiler
    start = getattr(profiler, "start_capture", None) or profiler.startCapture
    end = getattr(profiler, "end_capture", None) or profiler.endCapture
    profiler.enabled = True
    render(8)
    start()
    render(job["timing"])
    capture = end()
    profiler.enabled = False
    json.dump(capture, open(output_file("_prof.json"), "w"))


class CameraPath:
    """Translation by job["step"] per frame that ends at the reference view."""

    def __init__(self):
        # the camera properties are references: without a copy, the start would change with the camera
        camera = m.scene.camera
        self.position = float3(camera.position.x, camera.position.y, camera.position.z)
        self.target = float3(camera.target.x, camera.target.y, camera.target.z)

    def place(self, direction, distance):
        """Move the camera to the given number of steps before the reference view."""
        x, y, z = [direction * component * distance for component in job["step"]]
        camera = m.scene.camera
        camera.position = float3(self.position.x - x, self.position.y - y, self.position.z - z)
        camera.target = float3(self.target.x - x, self.target.y - y, self.target.z - z)


# Modes


def mode_ref():
    """Average of many frames, with an additional image after half of them."""
    start = time.time()
    count = 0
    while count < job["frames"] and time.time() - start < job.get("max_s", 1e9):
        render()
        count += 1
        if count == job.get("half", -1):
            save("_half")
    save("")
    say("ref frames", count, "seconds", round(time.time() - start, 1))


def mode_still():
    """Single frames of a static view after a warm-up."""
    render(job["warm"])
    for i in range(job["n"]):
        render(job.get("gap", 1))
        save("_%02d" % i)


def mode_history():
    """Single frames at given times after an empty history."""
    count = 0
    for frame in job["at"]:
        render(frame - count)
        count = frame
        save("_f%04d" % frame)


def mode_conv():
    """Running average after 1, 2, 4, 8, ... frames."""
    count = 0
    start = time.time()
    while count < job["frames"] and time.time() - start < job["max_s"]:
        render()
        count += 1
        if count == 1:
            start = time.time()  # the first frame compiles the shaders
        if count & (count - 1) == 0:
            save("_c%05d" % count)
    say("conv frames", count, "seconds", round(time.time() - start, 1))


def mode_pos():
    """World position of every pixel."""
    graph = RenderGraph("P")
    graph.addPass(create_pass("GBufferRT", {"samplePattern": "Center"}), "G")
    graph.markOutput("G.posW")
    replace_graph(graph)
    render()
    save("")


def camera_motions():
    """Repeated camera translations; the last frame of each is saved."""
    path = CameraPath()
    directions = job.get("dirs", [1, -1])
    first = job.get("first", 0)
    for i in range(first, first + job["reps"]):
        for distance in range(job["move"], -1, -1):
            path.place(directions[i % len(directions)], distance)
            render()
        save("_m%02d" % i)
        say("end", m.scene.camera.position)


def mode_moves():
    render(job["warm"])
    camera_motions()


def mode_bench():
    """Main experiment: consecutive static frames, GPU time, long average, and camera motions."""
    render(job["warm"])
    for i in range(job["n"]):
        render()
        save("_s%02d" % i)
    save_timings()
    count = job["warm"] + job["n"] + job["timing"] + 8
    count, seconds = render_until(count, job["frames"], job["max_s"])
    save("_long")
    say("long frames", count, "seconds", seconds)
    camera_motions()


def save_guides(suffix):
    """EXR files are half precision, which is insufficient for the depth and the motion vectors."""
    save(suffix)
    if job["sub"] == 1:
        sys.path.insert(0, os.environ["RESTIR_PY310"])
        import numpy as np

        for name in ("linearZ", "mvec"):
            layer = m.activeGraph.getOutput(GUIDE_SOURCES[name]).to_numpy()
            np.save(output_file(suffix + "." + name + ".npy"), np.array(layer))


def frame_sequences(save_frame):
    """Sequences for the denoising study: a, static view; b and c, camera motions."""
    path = CameraPath()
    frames = job.get("sub", 1)
    if "a" in job["seqs"]:
        render(job["warm"])
        for i in range(job["n"]):
            render(frames)
            save_frame("_a%02d" % i)
    for sequence, direction in zip("bc", job["dirs2"]):
        if sequence not in job["seqs"]:
            continue
        if job["mode"] == "seq" and "a" not in job["seqs"]:
            render(job["warm"])
        for i in range(job["move"] + 1):
            path.place(direction, job["move"] - i)
            render(frames)
            save_frame("_%s%02d" % (sequence, i))


def mode_seq():
    frame_sequences(save)


def mode_guide():
    replace_graph(build_guide_graph())
    frame_sequences(save_guides)


def mode_dyn():
    """Movements of camera (C), light (L) and objects (O); all end in the original configuration."""
    path = CameraPath()
    for condition in job["conds"]:
        animation_start = ANIMATION_START[condition.replace("C", "")]
        prefix = "_%s_" % (condition or "S")
        path.place(0, 0)
        if not job.get("noclock"):
            m.clock.time = 0.0
        render(job["warm"])
        for repetition in range(job["reps"]):
            if condition == "":
                render()
            else:
                for i in range(MOTION_FRAMES + 1):
                    if animation_start is not None:
                        m.clock.time = animation_start + i / MOTION_FRAMES
                    if "C" in condition:
                        path.place(job["dirs2"][repetition % 2], MOTION_FRAMES - i)
                    render()
                    if i == 0:
                        render(job.get("hold", 0))  # settle in the start configuration
            save(prefix + "%02d" % repetition)
            if repetition == 0:  # recovery after the movement has ended
                count = 0
                for frame in job.get("after", []):
                    render(frame - count)
                    count = frame
                    save(prefix + "r%04d" % frame)
    say("conds done")


def load_scene():
    if job.get("keepmat"):
        flags = SceneBuilderFlags.DontMergeMaterials | SceneBuilderFlags.DontOptimizeMaterials
        m.loadScene(job["scene"], buildFlags=flags)
        m.scene.animated = False
    else:
        m.loadScene(job["scene"])


def main():
    m.ui = False
    m.clock.pause()
    (m.resizeSwapChain if IS_OLD else m.resizeFrameBuffer)(job["w"], job["h"])
    load_scene()
    m.addGraph(build_graph())
    m.frameCapture.outputDir = job["out"]
    camera = m.scene.camera
    if "cam" in job:
        camera.position = float3(*job["cam"]["position"])
        camera.target = float3(*job["cam"]["target"])
        camera.up = float3(*job["cam"]["up"])
    say("camera", camera.position, camera.target, camera.up, camera.focalLength)
    globals()["mode_" + job["mode"]]()
    if job.get("timing", 0):
        save_timings()
    say("DONE")


try:
    main()
except Exception:
    say("EXC", traceback.format_exc())
log.close()
exit()
