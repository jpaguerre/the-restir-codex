"""Measures the finished pairs of scene and method -> results/<folder>/metrics.json. usage: collect.py folder

Pairs that are already contained in the file are not measured again."""

import json, sys
import metrics, run
from concurrent.futures import ProcessPoolExecutor

ENDING = "_long.B.output.0.exr"


def measure(task):
    scene, method, name = task
    try:
        return task, metrics.measure(scene, method, run.ROOT / "results" / name / scene)
    except Exception as error:
        return task, {"error": repr(error)}


def is_complete(result):
    return "ratio" in result and result.get("move", 0) > 0


def main():
    name = sys.argv[1]
    folder = run.ROOT / "results" / name
    file = folder / "metrics.json"
    results = json.loads(file.read_text()) if file.exists() else {}

    tasks = []
    for path in sorted(folder.glob("*/*" + ENDING)):
        scene, method = path.parent.name, path.name[: -len(ENDING)]
        if not is_complete(results.get(scene, {}).get(method, {})):
            tasks.append((scene, method, name))
    with ProcessPoolExecutor(2) as pool:
        for (scene, method, _), result in pool.map(measure, tasks):
            results.setdefault(scene, {})[method] = result

    for scene, methods in results.items():
        print(scene)
        for method, result in methods.items():
            if "ms" in result:
                result["ms"], result["vb"] = metrics.gpu(folder / scene, method)
            values = " ".join(f"{key}={value:.4g}" for key, value in result.items() if key != "error")
            print(f"  {method:7s}", result.get("error") or values)
    file.write_text(json.dumps(results, indent=1))
    print(len(tasks), "new")


if __name__ == "__main__":
    main()
