"""Downloads the scenes from their authors and repairs them (fixply.py, fixscenes.py). usage: scenes.py [names]"""

import pathlib, shutil, subprocess, sys, urllib.request, zipfile
from names import SCENES

ROOT = pathlib.Path(__file__).resolve().parents[1]
FOLDER = ROOT / "scenes"
BISTRO = "https://github.com/TU-Clausthal-Rendering/ReSTIR-FG/releases/download/1.11/Bistro_ReSTIRFG.zip"
BITTERLI = "https://benedikt-bitterli.me/resources/pbrt-v4/{}.zip"


def download(url):
    """Download a file unless it exists, and return its path."""
    path = FOLDER / "zips" / url.rsplit("/", 1)[1]
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        partial = path.with_suffix(".part")
        request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(request) as response, open(partial, "wb") as file:
            shutil.copyfileobj(response, file)
        partial.rename(path)
    return path


def install(url, target, scene_file):
    if scene_file.exists():
        print(scene_file.parent.name, "present")
        return
    archive = download(url)
    target.mkdir(parents=True, exist_ok=True)
    zipfile.ZipFile(archive).extractall(target)
    print(archive.name, "extracted")


if __name__ == "__main__":
    for name in sys.argv[1:] or SCENES:
        if name == "bistro":
            target = FOLDER / "bistro_fg"
            install(BISTRO, target, target / "BistroInterior_Wine_EmissiveLight.pyscene")
        else:
            target = FOLDER / "bitterli"
            install(BITTERLI.format(name), target, target / name / "scene-v4.pbrt")
    for script in ("fixply.py", "fixscenes.py"):
        subprocess.check_call([sys.executable, str(ROOT / "tools" / script)])
