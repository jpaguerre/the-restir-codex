"""Renders the frame sequences of the denoising study. usage: dnseq.py scenes(,) methods(,)|guides

Finished pairs are skipped. To stop between two pairs, create the file results/dn/STOP."""

import shutil, sys, time
import bench, run

FOLDER = run.ROOT / "results/dn"
FRAMES = 32  # length of the static sequence
CHECK_SCENE = "kitchen"  # scene of the comparison with Falcor's own SVGF pass

CENTER_LAYERS = "color albedo spec normal emissive linearZ mvec fw mask".split()
AREA_LAYERS = "color albedo spec normal emissive".split()
CHECK_LAYERS = "color albedo normal emissive linearZ mvec fw svgf".split()


def missing_sequences(folder, mode, motion_frames):
    """The sequences, a (static), b and c (motions), whose last frame does not exist."""
    last = {"a": 0 if mode == "guide" else FRAMES - 1, "b": motion_frames, "c": motion_frames}
    return "".join(name for name in "abc" if not list(folder.glob(f"x_{name}{last[name]:02d}.*.exr")))


def render(scene, name, method, mode, **settings):
    """Render the sequences into <name>.part, which is renamed when it is complete."""
    target = FOLDER / scene / name
    if target.exists():
        return
    if (FOLDER / "STOP").exists():
        print("STOPPED before", scene, name, flush=True)
        sys.exit(0)
    partial = FOLDER / scene / f"{name}.part"
    if partial.exists():
        shutil.rmtree(partial)  # leftovers of an interrupted run of this script

    frames = bench.path_frames(scene)
    translation, _ = bench.step(scene)
    settings = dict(warm=64, n=FRAMES) | settings
    settings.update(step=translation, move=frames, dirs2=bench.two_directions(scene), timeout=600)
    total = 0
    code = None
    for attempt in range(4):
        missing = missing_sequences(partial, mode, frames)
        if not missing:
            break
        # after a crash of GDPT, every sequence is rendered by a process of its own
        sequences = missing[0] if attempt and method == "GDPT" else missing
        code, seconds, log = run.run(run.scene(scene), method, mode, "x", partial, seqs=sequences, **settings)
        total += seconds
        if "EXC" in log:
            print(run.exception(log, 500))
            break
    if missing_sequences(partial, mode, frames):
        print("FAILED", scene, name, code, flush=True)
        return
    if mode != "guide":
        for unused in partial.glob("x_*.M.color.0.exr"):
            unused.unlink()
    partial.rename(target)
    count = len(list(target.glob("*.exr")))
    print(time.strftime("%H:%M:%S"), scene, name, f"{total:.0f}s", count, "files", flush=True)


def render_guides(scene):
    """Guide layers at the pixel centers, and averaged over the pixel area."""
    only_primary = dict(maxSurfaceBounces=0)
    render(scene, "guide1", "PT", "guide", sub=1, save=CENTER_LAYERS, extra=only_primary, warm=1, n=1)
    render(scene, "guide16", "PT", "guide", sub=16, save=AREA_LAYERS, extra=only_primary, warm=1, n=1)
    if scene == CHECK_SCENE:
        options = dict(maxSurfaceBounces=3)
        render(scene, "svgfcheck", "PT", "guide", sub=1, save=CHECK_LAYERS, extra=options, warm=0, n=6)


if __name__ == "__main__":
    for scene in sys.argv[1].split(","):
        for method in sys.argv[2].split(","):
            if method == "guides":
                render_guides(scene)
            else:
                render(scene, method, method, "seq")
