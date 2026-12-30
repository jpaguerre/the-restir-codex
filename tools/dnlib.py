"""Interface to the denoisers in tools/denoise/dn.dll, and access to the stored guide layers."""

import ctypes
import bench, numpy as np, run
from PIL import Image

FOLDER = run.ROOT / "results/dn"
WIDTH, HEIGHT = 1280, 720
_library = None


def library():
    """Load and initialize the library at the first use."""
    global _library
    if _library is None:
        _library = ctypes.CDLL(str(run.ROOT / "tools/denoise/dn.dll"))
        assert _library.ox_init(WIDTH, HEIGHT) == 0 and _library.sv_init(WIDTH, HEIGHT) == 0
    return _library


def four_channels(image):
    result = np.zeros((HEIGHT, WIDTH, 4), np.float32)
    result[..., :3] = np.nan_to_num(image[..., :3], posinf=0, neginf=0)
    return result


def two_channels(image):
    return np.ascontiguousarray(image[..., :2], np.float32)


def load_png(path):
    return np.asarray(Image.open(path))[..., :3].astype(np.float32) / 255


def call(function, inputs, is_first):
    """Run a denoiser and return the image and the GPU time in milliseconds."""
    pointer = lambda array: array.ctypes.data_as(ctypes.POINTER(ctypes.c_float))
    output = np.zeros((HEIGHT, WIDTH, 4), np.float32)
    time = ctypes.c_float()
    assert function(*map(pointer, inputs), pointer(output), int(is_first), ctypes.byref(time)) == 0
    return output[..., :3], time.value


def svgf(color, albedo, emission, normal, depth, motion, fwidth, is_first):
    inputs = [four_channels(layer) for layer in (color, albedo, emission, normal)]
    inputs += [two_channels(layer) for layer in (depth, motion, fwidth)]
    return call(library().sv_run, inputs, is_first)


def optix(color, albedo, normal, motion, view, is_first):
    """OptiX expects normals in camera space and the flow in pixels from the previous frame."""
    inputs = [
        four_channels(np.maximum(color, 0)),
        four_channels(np.clip(albedo, 0, 1)),
        four_channels(normal @ view.T),
        two_channels(-motion[..., :2] * np.float32([WIDTH, HEIGHT])),
    ]
    return call(library().ox_run, inputs, is_first)


def view_matrix(scene):
    """Rotation from world space to camera space."""
    position, target, up, _ = bench.read_camera(FOLDER / scene / "guide1/x.txt")
    z = (position - target) / np.linalg.norm(position - target)
    x = np.cross(up, z)
    x /= np.linalg.norm(x)
    return np.float32([x, np.cross(z, x), z])
