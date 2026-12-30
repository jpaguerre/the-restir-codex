"""Repairs three meshes and three scene files; the originals are kept in ply_original and pbrt_original."""

import pathlib, re, shutil
import numpy as np

SCENES = pathlib.Path(__file__).resolve().parents[1] / "scenes"
HEADER_END = b"end_header\n"
MESHES = ("staircase2/models/Mesh000.ply", "staircase2/models/Mesh009.ply", "classroom/models/Mesh042.ply")
DISTANT_LIGHTS = ("lamp", "classroom", "dining-room")


def back_up(path, folder):
    folder.mkdir(parents=True, exist_ok=True)
    if not (folder / path.name).exists():
        shutil.copy2(path, folder / path.name)


def remove_empty_triangles(path):
    """Their undefined normals overwrite those of large triangles that share vertices, which turn black."""
    data = path.read_bytes()
    begin = data.index(HEADER_END) + len(HEADER_END)
    header = data[:begin].decode("latin1")
    vertex_count = int(re.search(r"vertex (\d+)", header)[1])
    face_count = int(re.search(r"face (\d+)", header)[1])
    properties = len(re.findall(r"property float (\w+)", header))

    vertices = data[begin : begin + vertex_count * 4 * properties]
    positions = np.frombuffer(vertices, "<f4").reshape(vertex_count, properties)[:, :3].astype(float)
    face_type = np.dtype([("count", "u1"), ("indices", "<i4", 3)])
    faces = np.frombuffer(data[begin + len(vertices) :], face_type, face_count)
    a, b, c = (positions[faces["indices"][:, i]] for i in range(3))
    keep = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2 > 1e-12

    name = path.relative_to(SCENES / "bitterli").as_posix()
    if keep.all():
        print(name, "already clean")
        return
    back_up(path, SCENES / "ply_original" / path.parent.parent.name)
    header = re.sub(r"element face \d+", f"element face {keep.sum()}", header)
    path.write_bytes(header.encode("latin1") + vertices + faces[keep].tobytes())
    print(name, "removed", (~keep).sum(), "of", face_count)


def remove_distant_light(path):
    """Most programs that reuse paths sample only emissive triangles and environment maps."""
    name = path.parent.name
    old = path.read_text()
    new, count = re.subn(r'LightSource "distant"\n(?:\s+"[^\n]*\n)+', "", old)
    if not count:
        print(name, "already done")
        return
    back_up(path, SCENES / "pbrt_original" / name)
    path.write_text(new, newline="\n")
    print(name, "removed", count, "distant light")


if __name__ == "__main__":
    meshes = [SCENES / "bitterli" / mesh for mesh in MESHES]
    files = [SCENES / "bitterli" / scene / "scene-v4.pbrt" for scene in DISTANT_LIGHTS]
    for path in filter(pathlib.Path.exists, meshes):
        remove_empty_triangles(path)
    for path in filter(pathlib.Path.exists, files):
        remove_distant_light(path)
