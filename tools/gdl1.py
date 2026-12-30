"""L1 and L2 reconstruction of gradient-domain ReSTIR -> results/gdl1.json. usage: gdl1.py scenes(,)

The L1 norm is minimized by iteratively reweighted least squares with a conjugate gradient solver."""

import json, sys
import metrics, numpy as np, run
from concurrent.futures import ProcessPoolExecutor
from img import finite, load, relmse
from scipy.fft import dctn, idctn

FOLDER = run.ROOT / "results/main"
ALPHA = 0.2  # weight of the primal image


def gradient_x(image):
    return np.diff(image, axis=1, append=image[:, -1:])


def gradient_y(image):
    return np.diff(image, axis=0, append=image[-1:])


def adjoint(x, y):
    """Adjoint of the gradients."""
    result = -x - y
    result[:, 1:] += x[:, :-1]
    result[1:] += y[:-1]
    return result


def inner_product(a, b):
    return (a * b).sum()


def reconstruct_l1(primal, dx, dy, iterations=16, solver_steps=24):
    primal, dx, dy = (layer.astype(np.float32) for layer in (primal, dx, dy))
    dx[:, -1] = 0
    dy[-1] = 0
    result = metrics.poisson(primal, dx, dy).astype(np.float32)
    eigenvalues = metrics.laplacian(*primal.shape[:2], ALPHA).astype(np.float32)[..., None]

    def precondition(image):
        return idctn(dctn(image, axes=(0, 1), norm="ortho") / eigenvalues, axes=(0, 1), norm="ortho")

    for i in range(iterations):
        epsilon = 0.05 * 0.7**i + 1e-4
        weight = lambda error: 1 / (np.sqrt((error * error).sum(-1, keepdims=True)) + epsilon)
        weight_primal = weight(ALPHA * (result - primal))
        weight_x = weight(gradient_x(result) - dx)
        weight_y = weight(gradient_y(result) - dy)
        scale = np.median(np.concatenate([weight_x.ravel()[::97], weight_y.ravel()[::97]]))
        weight_primal, weight_x, weight_y = weight_primal / scale, weight_x / scale, weight_y / scale

        def system(image):
            gradients = adjoint(weight_x * gradient_x(image), weight_y * gradient_y(image))
            return ALPHA * ALPHA * weight_primal * image + gradients

        right = ALPHA * ALPHA * weight_primal * primal + adjoint(weight_x * dx, weight_y * dy)
        residual = right - system(result)
        preconditioned = precondition(residual)
        direction = preconditioned
        norm = inner_product(residual, preconditioned)
        for _ in range(solver_steps):
            product = system(direction)
            step = norm / (inner_product(direction, product) + 1e-20)
            result = result + step * direction
            residual = residual - step * product
            preconditioned = precondition(residual)
            new_norm = inner_product(residual, preconditioned)
            direction = preconditioned + new_norm / (norm + 1e-20) * direction
            norm = new_norm
    return result


def measure(task):
    """relMSE of the primal image and of both reconstructions, and ratios of the mean values (L1, L2)."""
    scene, frame = task
    reference = metrics.ref(scene, "GDPT")
    layers = [FOLDER / scene / f"GDPT_{frame}.{name}.0.exr" for name in ("A.output", "M.DX", "M.DY")]
    primal, dx, dy = (finite(load(path)) for path in layers)
    l2 = metrics.poisson(primal, dx, dy)
    l1 = reconstruct_l1(primal, dx, dy)
    errors = [relmse(image, reference) for image in (primal, l2, l1)]
    return task, errors + [float(image.mean() / reference.mean()) for image in (l1, l2)]


def main():
    file = run.ROOT / "results/gdl1.json"
    results = json.loads(file.read_text()) if file.exists() else {}
    tasks = [(scene, frame) for scene in sys.argv[1].split(",") for frame in ("s00", "m00")]
    tasks = [task for task in tasks if "/".join(task) not in results]
    with ProcessPoolExecutor(3) as pool:
        for task, values in pool.map(measure, tasks):
            print(
                *task,
                "primal {:.3f} L2 {:.4f} L1 {:.4f}  mean L1 {:.3f} L2 {:.3f}".format(*values),
                flush=True,
            )
            results["/".join(task)] = values
            file.write_text(json.dumps(results))


if __name__ == "__main__":
    main()
