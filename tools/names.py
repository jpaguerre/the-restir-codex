"""Names of the methods and scenes in the article, and the sets used by several scripts."""

LABELS = {
    "PT_DI": "PT-DI",
    "RTXDI": "DI-B",
    "RTXDIU": "DI-U",
    "AREA": "Area-DI",
    "PT": "PT",
    "GI": "GI",
    "FG": "FG",
    "FGPLUS": "FG+",
    "GRPT": "PT-R",
    "AREAPT": "Area-PT",
    "SPLATB": "Splat",
    "COND": "Suffix",
    "BDPT": "BDPT",
    "GDPT": "Grad",
    "PTE": "PT-E",
}
DIRECT = ["PT_DI", "RTXDI", "RTXDIU", "AREA"]
GLOBAL = [method for method in LABELS if method not in DIRECT]

# common basis and the methods that modify one of its components (plugin ReservoirExt)
BASIS_LABELS = {
    "GATHER": "Gather",
    "MCMC": "MCMC",
    "HIST": "Hist",
    "PG": "PG",
    "SPMIS": "SPMIS",
    "CGNS": "CGNS",
    "CV": "CV",
}

# (u): ray-traced weights in the direct illumination stage
STUDY_LABELS = {"PTAA": "PT (area)", "GRPTU": "PT-R (u)", "CONDU": "Suffix (u)"}
ALL_LABELS = {**LABELS, **BASIS_LABELS, **STUDY_LABELS}

# denoising study and dynamic scenes
STUDY_METHODS = (
    "PT GI FG FGPLUS COND CONDU GRPT GRPTU SPLATB AREAPT GATHER HIST BDPT GDPT"  # order of the tables
).split()
DENOISING_SCENES = ["veach-ajar", "kitchen", "bistro", "coffee"]
DYNAMIC_SCENES = ["veach-ajar", "kitchen"]

SCENES = {
    "coffee": "Coffee maker",
    "veach-ajar": "Veach, ajar",
    "kitchen": "Kitchen",
    "bathroom": "Bathroom",
    "bathroom2": "Bathroom 2",
    "bedroom": "Bedroom",
    "glass-of-water": "Glass of water",
    "lamp": "Lamp",
    "staircase": "Staircase",
    "staircase2": "Staircase 2",
    "bistro": "Bistro interior",
    "classroom": "Classroom",
    "dining-room": "Dining room",
    "living-room": "Living room",
}
ENVIRONMENT_SCENES = ["classroom", "dining-room", "living-room"]
AREA_LIGHT_SCENES = [scene for scene in SCENES if scene not in ENVIRONMENT_SCENES]
CAUSTICS_SCENES = {
    "slabs": "Refractive slabs",
    "slab_plane": "Slab and mirror",
    "plane": "Reflective plane",
    "pool": "Swimming pool",
}
