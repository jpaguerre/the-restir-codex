"""Image input and output, and the error measures shared by all scripts."""

import numpy as np
import OpenEXR

LUMINANCE = np.float32([0.2126, 0.7152, 0.0722])


def load(path):
    """Read the color channels of an EXR file as a float32 array."""
    with OpenEXR.File(str(path)) as file:
        channels = file.channels()
        pixels = channels[next(iter(channels))].pixels
        if pixels.ndim == 2:  # separate channels
            pixels = np.stack([channels[name].pixels for name in "RGB"], -1)
        return pixels[..., :3].astype(np.float32)


def finite(image):
    """Replace NaN and infinite values by zero."""
    return np.nan_to_num(image, posinf=0, neginf=0)


def srgb(image):
    """Gamma-corrected values between zero and one."""
    curve = np.where(image <= 0.0031308, 12.92 * image, 1.055 * np.maximum(image, 1e-9) ** (1 / 2.4) - 0.055)
    return np.clip(curve, 0, 1)


def tonemap(image, exposure=1.0):
    """8-bit version for display."""
    return (srgb(np.nan_to_num(image) * exposure) * 255).astype(np.uint8)


def blocks(image, size=40):
    """Mean value of every image block of size x size pixels, for images of 1280 x 720 pixels."""
    rows, columns = 720 // size, 1280 // size
    return image[:720, :1280].reshape(rows, size, columns, size, 3).mean((1, 3, 4))


def block_error(image, reference):
    """Relative deviation of every image block."""
    return blocks(image) / np.maximum(blocks(reference), 1e-3) - 1


def relmse(image, reference, trim=0.001):
    """Relative mean squared error without the 0.1% largest pixel errors."""
    error = ((finite(image) - reference) ** 2 / (reference**2 + 1e-2)).mean(-1).ravel()
    count = int(error.size * (1 - trim))
    return float(np.partition(error, count)[:count].mean())


def psnr(image, reference):
    """Peak signal-to-noise ratio after gamma correction, in decibels."""
    error = ((srgb(np.maximum(image, 0)) - srgb(reference)) ** 2).mean()
    return float(-10 * np.log10(error + 1e-12))


def flip(image, reference):
    """Mean perceptual difference FLIP for images of high dynamic range."""
    import flip_evaluator

    image = np.maximum(image, 0).astype(np.float32)
    options = dict(inputsRGB=False, applyMagma=False, computeMeanError=True)
    return float(flip_evaluator.evaluate(reference.astype(np.float32), image, "HDR", **options)[1])


def geometric_mean(values):
    return float(np.exp(np.mean(np.log(values))))
