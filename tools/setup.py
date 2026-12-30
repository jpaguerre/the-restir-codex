"""Prepares the submodules: copies our plugin, applies the patches and installs NumPy for Falcor's Python.

Repeated execution is harmless."""

import pathlib, shutil, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
METHODS = ROOT / "methods"
PLUGIN_TARGET = METHODS / "Reservoir-Splatting/Source/RenderPasses/ReservoirExt"


def copy_plugin():
    shutil.copytree(ROOT / "plugins/ReservoirExt", PLUGIN_TARGET, dirs_exist_ok=True)
    print("plugin copied")


def apply_patch(patch):
    """Apply a patch to the submodule of the same name unless it has already been applied."""
    command = ["git", "-C", str(METHODS / patch.stem), "apply", "--ignore-whitespace"]
    reverse = subprocess.run([*command, "--reverse", "--check", str(patch)], capture_output=True)
    if reverse.returncode == 0:
        print(patch.stem, "already patched")
        return
    result = subprocess.run([*command, str(patch)], capture_output=True, text=True)
    if result.returncode:
        sys.exit(f"{patch.stem} FAILED: {result.stderr}")
    print(patch.stem, "patched")


def install_numpy():
    """Falcor contains Python 3.10, for which a separate copy is needed."""
    target = ROOT / "tools/py310"
    if (target / "numpy").exists():
        return
    command = [sys.executable, "-m", "pip", "install", "--target", str(target), "--no-deps"]
    command += ["--python-version", "3.10", "--platform", "win_amd64", "--only-binary=:all:"]
    subprocess.check_call([*command, "numpy==1.26.4"])


if __name__ == "__main__":
    missing = {folder.name for folder in METHODS.iterdir() if not (folder / "CMakeLists.txt").exists()}
    if missing:
        print("Not checked out, skipped:", ", ".join(sorted(missing)))
        print("  all programs: git submodule update --init --recursive")
    if "Reservoir-Splatting" not in missing:
        copy_plugin()
    for patch in sorted((ROOT / "patches").glob("*.patch")):
        if patch.stem not in missing:
            apply_patch(patch)
    install_numpy()
    print("setup complete")
