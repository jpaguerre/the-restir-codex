"""PSMS-ReSTIR in the scenes of its authors: references, convergence and comparison at equal time.

usage: psms.py ref|conv scenes(,) [width height frames max_seconds [methods(,)]]"""

import json, os, re, subprocess, sys, time
import run

REPOSITORY = run.ROOT / "methods/PSMS-ReSTIR"
OUT = run.ROOT / "results/psms"
INPUTS = "vbuffer viewW mvec frameS frameT posU posV normU normV".split()

# name: (script of the authors, scene file)
SCENES = dict(
    slab_plane=("SlabAndPlane", "SlabAndPlane/SlabAndPlane"),
    slabs=("DoubleRefractiveSlabs", "DoubleRefractiveSlab/DoubleRefractiveSlab"),
    plane=("ReflectivePlane", "ReflectivePlane/plane"),
    pool=("SwimmingPool", "SwimmingPool/pool"),
)


def pass_options(scene, method):
    """Options in the script of the authors, adapted to the method."""
    script = (REPOSITORY / "scripts" / f"{SCENES[scene][0]}.py").read_text()
    begin = script.index("gPathTracerParams = ") + 20
    options = eval(script[begin : script.index("PathTracer = createPass")].strip())
    options.pop("hackDI", None)
    options["useRTXDI"] = False  # same direct light in both programs, so only the caustics differ
    if method == "PT":
        options["usePSMSReSTIR"] = False
        options.pop("PSMSReSTIROptions")
    if method == "PSMS_NR":  # no reuse
        options["PSMSReSTIROptions"].update(useTemporalResampling=False, useSpatialResampling=False)
    return options


def render(scene, method, mode, width, height, frames, max_seconds):
    folder = OUT / (scene if width == 1280 else f"{scene}_{width}")
    folder.mkdir(parents=True, exist_ok=True)
    tag = "ref" if mode == "ref" else method
    job = {
        "mode": mode,
        "tag": tag,
        "out": folder.as_posix(),
        "scene": (REPOSITORY / "scenes" / f"{SCENES[scene][1]}.pyscene").as_posix(),
        "keepmat": 1,
        "w": width,
        "h": height,
        "frames": frames,
        "max_s": max_seconds,
        "half": frames // 2,
        "timing": 64 if mode == "conv" else 0,
        "pass": "PathTracer",
        "props": pass_options(scene, method),
        "edges": [[name, name] for name in INPUTS],
    }
    job_file = folder / f"{tag}_job.json"
    job_file.write_text(json.dumps(job))

    executable = run.program("PSMS-ReSTIR")
    command = [str(executable), "--headless", "--script", str(run.ROOT / "tools/harness.py")]
    environment = {**os.environ, "RESTIR_JOB": str(job_file)}
    output = folder / f"{tag}_run.log"
    settings = dict(
        cwd=executable.parent, env=environment, stderr=subprocess.STDOUT, timeout=max_seconds + 240
    )
    start = time.time()
    with open(output, "w") as file:
        try:
            code = subprocess.run(command, stdout=file, **settings).returncode
        except subprocess.TimeoutExpired:
            code = "timeout"
    seconds = round(time.time() - start, 1)
    log = folder / f"{tag}.txt"
    message = log.read_text()[-120:].replace("\n", " | ") if log.exists() else "NO LOG"
    lines = output.read_text(errors="replace").splitlines()
    errors = [line for line in lines if re.search(r"\(Fatal\)|error", line, re.I)][:6]
    print(scene, method, mode, code, seconds, message, *errors, sep="  ", flush=True)


def main():
    mode, scenes, *rest = sys.argv[1:]
    settings = [int(value) for value in rest[:4]] if len(rest) >= 4 else (1280, 720, 4096, 60)
    methods = rest[4].split(",") if len(rest) > 4 else ["PT", "PSMS"]
    for scene in scenes.split(","):
        for method in ["PT"] if mode == "ref" else methods:
            render(scene, method, mode, *settings)


if __name__ == "__main__":
    main()
