"""Lists the shapes of a pbrt scene in file order with material, light and bounds. usage: shapes.py scene"""

import pathlib, re, sys
from collections import namedtuple
import numpy as np

SCENES = pathlib.Path(__file__).resolve().parents[1] / "scenes/bitterli"
HEADER_END = b"end_header\n"
Shape = namedtuple("Shape", "material is_light is_identity low high kind")  # low, high: world bounds


def read_vertices(path):
    """Vertex positions of a binary or text PLY file."""
    data = path.read_bytes()
    begin = data.index(HEADER_END) + len(HEADER_END)
    header = data[:begin].decode("latin1")
    count = int(re.search(r"element vertex (\d+)", header)[1])
    if "binary_little" not in header:
        lines = data[begin:].decode().splitlines()[:count]
        return np.array([line.split()[:3] for line in lines], float)
    vertex_section = header[header.index("element vertex") : header.index("element face")]
    properties = len(re.findall("property float", vertex_section))
    return np.frombuffer(data, "<f4", count * properties, begin).reshape(count, properties)[:, :3]


def read_points(line, folder):
    """Vertices of a shape, from its PLY file or from the scene file."""
    file = re.search(r'"([^"]+\.ply)"', line)
    if file:
        return read_vertices(folder / file[1].strip())
    points = re.search(r'point3? P"\s*\[(.*?)\]', line)
    return np.array(points[1].split(), float).reshape(-1, 3) if points else np.zeros((1, 3))


def join_lines(text):
    """Place every statement with its parameters on one line."""
    text = re.sub(r'\n\s*(?=")', " ", text)
    return re.sub(r"\[([^\]]*)\]", lambda match: "[" + " ".join(match[1].split()) + "]", text)


def shapes(scene):
    folder = SCENES / scene
    material, is_light, transform = None, False, np.eye(4)
    stack = []
    result = []
    for line in join_lines((folder / "scene-v4.pbrt").read_text(errors="ignore")).splitlines():
        line = line.strip()
        if line.startswith("AttributeBegin"):
            stack.append((material, is_light, transform))
        elif line.startswith("AttributeEnd"):
            material, is_light, transform = stack.pop()
        elif line.startswith("WorldBegin"):
            transform = np.eye(4)
        elif line.startswith("NamedMaterial"):
            material = line.split('"')[1]
        elif line.startswith("AreaLight"):
            is_light = True
        elif line.startswith("Transform") and "[" in line:
            values = re.search(r"\[(.*?)\]", line)[1].split()
            transform = np.array(values, float).reshape(4, 4).T
        elif line.startswith("Shape"):
            points = read_points(line, folder) @ transform[:3, :3].T + transform[:3, 3]
            is_identity = np.allclose(transform, np.eye(4))
            kind = line.split('"')[1]
            result.append(Shape(material, is_light, is_identity, points.min(0), points.max(0), kind))
    return result


if __name__ == "__main__":
    for i, shape in enumerate(shapes(sys.argv[1])):
        light = "LIGHT" if shape.is_light else ""
        transform = "I" if shape.is_identity else "T"
        print(i, shape.material, light, transform, shape.kind, shape.low.round(2), shape.high.round(2))
