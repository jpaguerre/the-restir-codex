"""Additional studies -> results/extra/<study>/<scene>. usage: extra.py study scenes(,) [methods(,)]

Studies: stages, cap (history limit), neighbors, seq (empty history), equal (path tracing at equal time)."""

import json, sys
import run

METHODS = sys.argv[3].split(",") if len(sys.argv) > 3 else []
STUDY = sys.argv[1]
FRAMES = [1, 2, 3, 4, 6, 8, 12, 16, 24, 32, 48, 64]


def render(scene, method, mode, tag, extra=None, **settings):
    folder = run.ROOT / "results/extra" / STUDY / scene
    count = lambda: len(
        list(folder.glob(tag + "_*.A.output.0.exr")) + list(folder.glob(tag + ".A.output.0.exr"))
    )
    if count():
        return
    settings.update(extra=extra, timeout=500)
    code, seconds, log = run.run(run.scene(scene), method, mode, tag, folder, **settings)
    message = "" if count() else log[-200:].replace("\n", " ")
    print(scene, STUDY, tag, code, seconds, "images", count(), message, flush=True)


def stages(scene):
    for tag, temporal, spatial in (
        ("init", False, False),
        ("temporal", True, False),
        ("spatial", False, True),
        ("both", True, True),
    ):
        options = dict(enableTemporalResampling=temporal, enableSpatialResampling=spatial)
        render(scene, "GATHER", "still", tag, options, warm=64, n=8, timing=64)


def cap(scene):
    for limit in (1, 2, 5, 10, 20, 50, 100, 250):
        options = {"options": {"biasCorrection": "RayTraced", "maxHistoryLength": limit}}
        render(scene, "RTXDIU", "still", f"h{limit:03d}", options, warm=max(64, 2 * limit), n=8)


def neighbors(scene):
    for count in (1, 2, 3, 5, 8):
        for radius in (10, 30, 60):
            options = dict(neighborCount=count, gatherRadius=float(radius))
            render(scene, "EXT0", "still", f"n{count}_r{radius}", options, warm=64, n=8, timing=64)


def seq(scene):
    for method in METHODS:
        render(scene, method, "history", method, at=FRAMES)


def equal(scene):
    results = json.loads((run.ROOT / "results/main/metrics.json").read_text())
    for budget in (10, 40):  # milliseconds
        samples = max(1, round(budget / results[scene]["PT"]["ms"]))
        render(scene, "PT", "ref", f"pt{budget:02d}ms_{samples}", frames=samples)


if __name__ == "__main__":
    study = dict(stages=stages, cap=cap, neighbors=neighbors, seq=seq, equal=equal)[STUDY]
    for scene in sys.argv[2].split(","):
        study(scene)
