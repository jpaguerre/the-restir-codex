"""References for the programs without perfectly specular reflection. usage: refsrs.py scenes

They are rendered by the path tracer of Reservoir-Splatting and integrated over the pixel area."""

import sys
import run
from refs import PIXEL_AREA, reference

for scene in sys.argv[1:]:
    folder = run.ROOT / "results/refrs" / scene
    reference(scene, "PT@Reservoir-Splatting", 16000, folder, **PIXEL_AREA)
    reference(scene, "PT_DI@Reservoir-Splatting", 8000, folder, **PIXEL_AREA)
