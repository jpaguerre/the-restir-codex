"""Launches one rendering job in the program of the given method.

usage: run.py scene=... method=... mode=... [key=value ...]
"""

import json, os, pathlib, subprocess, sys, time

ROOT = pathlib.Path(__file__).resolve().parents[1]
for folder in ("results/diag", "output/figures"):
    (ROOT / folder).mkdir(parents=True, exist_ok=True)

BOUNCES = 9  # surface bounces allowed for global illumination

# connections from the visibility buffer to the render pass: (output, input)
EDGES = [("vbuffer", "vbuffer"), ("mvec", "mvec")]
EDGES_PATH = [("vbuffer", "vbuffer"), ("viewW", "viewW"), ("mvec", "mvec")]
EDGES_FG = EDGES + [("viewW", "view")]
EDGES_AREA = EDGES_PATH + [(name, name) for name in ("vbufferCenter", "depth", "subPixelUV", "lensUV")]
EDGES_GRADIENT = EDGES_PATH + [("vbufferCenter", "vbufferCenter"), ("subPixelUV", "subPixelUV")]

RAY_TRACED = {"biasCorrection": "RayTraced"}  # unbiased weights in the direct illumination stage


def path_tracer(bounces, **options):
    """Options of Falcor's path tracer. By default, it ignores emitters inside glass."""
    return {
        "samplesPerPixel": 1,
        "maxSurfaceBounces": bounces,
        "maxDiffuseBounces": bounces,
        "maxSpecularBounces": bounces,
        "maxTransmissionBounces": bounces,
        "useLightsInDielectricVolumes": True,
        **options,
    }


def splatting(reuse, gather=None):
    """A method of the Reservoir-Splatting program."""
    options = {"temporalReuse": reuse}
    if gather:
        options["gatherOption"] = gather
    return "Reservoir-Splatting", "ReservoirSplatting", path_tracer(BOUNCES, **options), EDGES


def extension(**options):
    """One of our reimplementations, based on GATHER."""
    options = path_tracer(BOUNCES, temporalReuse="GatherOnly", gatherOption="Clamped", **options)
    return "Reservoir-Splatting", "ReservoirExt", options, EDGES


def gradient(**options):
    options = dict(
        useRTXDI=True, useReSTIRPT=1, emissiveSampler="Power", useLambertianDiffuse=False, **options
    )
    return "gradient-restir", "PathTracer", path_tracer(BOUNCES, **options), EDGES_PATH


def conditional(**options):
    options = dict(useRTXDI=True, useConditionalReSTIR=True, useLambertianDiffuse=False, **options)
    return "conditional-restir", "PathTracer", path_tracer(BOUNCES, **options), EDGES_PATH


def final_gathering(render_mode):
    options = {"UseLambertianDiffuseBRDF": False, "RenderMode": render_mode}
    return "ReSTIR-FG", "ReSTIR_FG", options, EDGES


AREA_OPTIONS = dict(
    reuseLensSample=False,
    reuseSubpixelSample=True,
    resampleEmissionMode="None",
    useTemporalResampling=True,
    useSpatialResampling=True,
    temporalMode="FractionalMotion_Shifting2RIS",
    temporalShiftMappingModeRIS1="OnlyRandomReplay",
    temporalShiftMappingModeRIS2="MIS",
    spatialShiftMappingMode="MIS",
    optimizeShift2RIS=False,
)
GRADIENT_OPTIONS = dict(
    samplesPerPixel=1,
    numInitialSamples=1,
    diffIntegrator=1,
    maxBounces=BOUNCES,
    useNEE=True,
    useTemporalReuse=True,
    useSpatialReuse=True,
    numSpatialNeighbours=1,
    shiftMappingType=2,
)

# name: (folder in methods, render pass, options, connections)
METHODS = {
    # path tracing; PTAA integrates over the pixel area and is a control for the denoising study
    "PT_DI": ("ReSTIR-PT-Enhanced", "PathTracer", path_tracer(0), EDGES_PATH),
    "PT": ("ReSTIR-PT-Enhanced", "PathTracer", path_tracer(BOUNCES), EDGES_PATH),
    "PTAA": ("Area-ReSTIR", "PathTracer", path_tracer(BOUNCES), EDGES_AREA),
    # direct illumination
    "RTXDI": ("ReSTIR-PT-Enhanced", "RTXDIPass", {}, EDGES),
    "RTXDIU": ("ReSTIR-PT-Enhanced", "RTXDIPass", {"options": RAY_TRACED}, EDGES),
    "PT_RTXDI": ("ReSTIR-PT-Enhanced", "PathTracer", path_tracer(BOUNCES, useRTXDI=True), EDGES_PATH),
    "AREA": (
        "Area-ReSTIR",
        "PathTracer",
        path_tracer(0, useReSTIR=True, emissiveSampler="Power", areaReSTIROptions=AREA_OPTIONS),
        EDGES_AREA,
    ),
    # global illumination
    "PTE": (
        "ReSTIR-PT-Enhanced",
        "ReSTIRPTPass",
        {"maxPathLength": BOUNCES + 1, "useLightsInDielectricVolumes": True},
        EDGES + [("depth", "depth")],
    ),
    "SPLAT": splatting("ScatterOnly"),
    "SPLATB": splatting("ScatterBackup", "Clamped"),
    "GATHER": splatting("GatherOnly", "Clamped"),
    "AREAPT": splatting("GatherOnly", "Robust"),
    "BDPT": ("ReSTIR-BDPT", "ReSTIRBDPT", {"maxBounces": BOUNCES, "useSuffixShift": False}, EDGES_PATH),
    "FG": final_gathering(render_mode=1),
    "GI": final_gathering(render_mode=2),
    "FGPLUS": ("Guided-ReSTIR-FG-Plus", "ReSTIR_FG_Plus", {}, EDGES_FG),
    "FGLITE": ("Guided-ReSTIR-FG-Plus", "ReSTIR_FG_Lite", {}, EDGES),
    "RPT": ("Guided-ReSTIR-FG-Plus", "ReSTIR_PT", {}, EDGES_FG),
    "GRPT": gradient(),
    "GRPTU": gradient(RTXDIOptions=RAY_TRACED),
    "GDPT": ("gradient-restir", "GPathTracer", GRADIENT_OPTIONS, EDGES_GRADIENT),
    "COND": conditional(),
    "CONDU": conditional(RTXDIOptions=RAY_TRACED),
    # our reimplementations; EXT0 is an unmodified GATHER that serves as a check of the plugin
    "EXT0": extension(),
    "SPMIS": extension(stochasticPairwise=True),
    "CGNS": extension(neighborSelection=1, poolSize=32, neighborCount=1),
    "HIST": extension(neighborSelection=2),
    "CV": extension(neighborSelection=3, neighborCount=3, gatherRadius=20.0),
    "MCMC": extension(mutations=1),
    "PG": extension(pathGuiding=True),
}

# options of the visibility buffer for the methods that resample the position on the film
PIXEL_AREA = {"subPixelRandom": "UnitQuad", "useDOF": False, "sampleCount": 1}
VISIBILITY_BUFFER = {"PTAA": PIXEL_AREA, "AREA": PIXEL_AREA, "GDPT": PIXEL_AREA}

# viewpoints that are defined in the scene file but not selected on loading
CAMERAS = {
    "BistroInterior_Wine_EmissiveLight": dict(
        position=[-1.125183, 4.547436, -2.446413], target=[-0.181635, 4.403361, -2.744673], up=[0, 1, 0]
    )
}
OTHER_SCENES = {
    "bistro": "scenes/bistro_fg/BistroInterior_Wine_EmissiveLight.pyscene",
    "kitchen-fg": "scenes/kitchen_fg/KitchenReSTIRFG.pyscene",
}


def scene(name):
    """Path of the scene file."""
    return ROOT / OTHER_SCENES.get(name, f"scenes/bitterli/{name}/scene-v4.pbrt")


def animated_scene(name):
    """Path of the version with moving light and objects (tools/mkanim.py)."""
    return ROOT / f"scenes/anim/{name}.pyscene"


def program(repository):
    return ROOT / "methods" / repository / "build/windows-ninja-msvc/bin/Release/Mogwai.exe"


def run(scene, method, mode, tag, out, timeout=300, extra=None, **settings):
    """Render one job and return (exit code, seconds, log). The modes are listed in tools/harness.py.

    PT@Area-ReSTIR, for example, runs the method PT in the program Area-ReSTIR.
    """
    method, _, other_repository = method.partition("@")
    repository, render_pass, options, edges = METHODS[method]
    repository = other_repository or repository
    is_old = repository == "conditional-restir"  # based on Falcor 5.2
    out = pathlib.Path(out)
    out.mkdir(parents=True, exist_ok=True)

    job = {
        "scene": str(scene),
        "mode": mode,
        "tag": tag,
        "out": str(out),
        "pass": render_pass,
        "props": {**options, **(extra or {})},
        "edges": edges,
        "w": 1280,
        "h": 720,
        "vbuffer": VISIBILITY_BUFFER.get(method, {}),
        "color": "primal" if method == "GDPT" else "color",
        "marks": ["DX", "DY", "color"] if method == "GDPT" else [],
        "api": "5.2" if is_old else "",
        "precision": "Single" if repository == "ReSTIR-BDPT" else "Double",
        **settings,
    }
    if pathlib.Path(scene).stem in CAMERAS:
        job.setdefault("cam", CAMERAS[pathlib.Path(scene).stem])
    job_file = out / f"{tag}.json"
    job_file.write_text(json.dumps(job))

    executable = program(repository)
    command = [str(executable), "--silent" if is_old else "--headless", "-v", "4" if is_old else "3"]
    command += ["-l", str(out / f"{tag}.log"), "-s", str(ROOT / "tools/harness.py")]
    environment = dict(os.environ, RESTIR_JOB=str(job_file), RESTIR_PY310=str(ROOT / "tools/py310"))
    start = time.time()
    try:
        code = subprocess.run(
            command, env=environment, timeout=timeout, capture_output=True, cwd=executable.parent
        ).returncode
    except subprocess.TimeoutExpired:
        code = "timeout"
    log = out / f"{tag}.txt"
    return code, round(time.time() - start, 1), log.read_text() if log.exists() else "no log"


def exception(log, length=300):
    """The part of the log that describes a Python exception, or an empty string."""
    return log[log.find("EXC") :][:length] if "EXC" in log else ""


def parse(value):
    """Numbers, lists, dictionaries and booleans are given as JSON, and everything else is text."""
    return json.loads(value) if value[:1] in '-0123456789[{tf"' else value


if __name__ == "__main__":
    arguments = dict(argument.split("=", 1) for argument in sys.argv[1:])
    name, method, mode = (arguments.pop(key) for key in ("scene", "method", "mode"))
    tag = arguments.pop("tag", f"{method}_{mode}")
    settings = {key: parse(value) for key, value in arguments.items()}
    out = settings.pop("out", ROOT / "results/test" / name)
    print(*run(scene(name), method, mode, tag, out, **settings), sep="\n")
