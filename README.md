# The ReSTIR Codex

Code, configurations and measured results of the article

> **A survey and comparison of ReSTIR techniques for real-time rendering**<br>
> José Aguerre, Facultad de Ingeniería, Universidad de la República, Uruguay<br>
> *Under review at Computational Visual Media (CVM)*

If this repository is useful for your research, please cite the article:

```bibtex
@unpublished{aguerre2026restir,
  author = {Aguerre, Jos{\'e}},
  title  = {A survey and comparison of {ReSTIR} techniques for real-time rendering},
  note   = {Under review at Computational Visual Media},
  year   = {2026},
  url    = {https://github.com/jpaguerre/the-restir-codex}
}
```

Please also cite the original publication of every method that you use; they are linked [below](#methods).

![Single frames of the kitchen scene computed by path tracing and four ReSTIR methods](docs/figures/teaser.jpg)

*Single frames of the kitchen scene with the execution time and the relative mean squared error (relMSE) of the complete image. PT, path tracing; PT-R, ReSTIR PT; Splat, reservoir splatting; BDPT, ReSTIR BDPT.*

## What this is

Reservoir-based spatiotemporal importance resampling (ReSTIR) reuses light samples and light transport paths between pixels and frames, and has become a principal approach to real-time path tracing. The methods have been published with different scenes, settings and error measures, which makes them hard to compare.

This repository runs **eighteen methods under one protocol**: twelve from published source code and six from our own implementations. It contains:

- the evaluated programs as submodules, pinned to the tested commits;
- [`ReservoirExt`](plugins/ReservoirExt), a Falcor render pass with our six reimplementations;
- one launcher and one set of scripts for references, benchmarks, convergence tests, denoising, dynamic scenes and figures;
- the [measured values](published) behind the tables of the article.

![Chronology of the principal ReSTIR methods](docs/figures/timeline.png)

## Results

Geometric means over eleven scenes with area light sources, at 1280×720 on an NVIDIA GeForce RTX 4080 SUPER. Values after ± are half-widths of 95% confidence intervals over four camera motions. *Ratio* is the mean of the long-run average divided by that of the reference (median over the scenes; 1 is correct). The abbreviations in parentheses are used in the figures.

| Method | Time (ms) | relMSE, static | relMSE, camera motion | Ratio |
|---|---:|---:|---:|---:|
| **Direct illumination** | | | | |
| Path tracing | 0.292 | 0.153 | 0.1535 ± 0.0003 | 1.000 |
| ReSTIR DI, biased weights | 0.976 | 0.029 | 0.0306 ± 0.0001 | 0.897 |
| ReSTIR DI, ray-traced weights | 0.984 | 0.041 | 0.0447 ± 0.0003 | 0.955 |
| Area ReSTIR | 11.2 | **0.012** | **0.0146 ± 0.0006** | 0.999 |
| **Global illumination** | | | | |
| Path tracing | 1.98 | 1.23 | 1.227 ± 0.004 | 1.000 |
| ReSTIR GI (GI) | 3.36 | 0.537 | 0.6220 ± 0.0091 | 0.999 |
| ReSTIR FG (FG) | 5.11 | 0.301 | 0.4476 ± 0.0043 | 0.975 |
| Guided ReSTIR FG+ (FG+) | 8.49 | 0.128 | 0.2241 ± 0.0018 | 0.948 |
| ReSTIR PT (PT-R) | 5.48 | 0.078 | 0.1327 ± 0.0011 | 0.977 |
| Area ReSTIR for paths (Area-PT) | 11.6 | 0.085 | 0.1429 ± 0.0020 | 1.000 |
| Reservoir splatting (Splat) | 8.97 | 0.086 | 0.2748 ± 0.0032 | 1.000 |
| Suffix ReSTIR (Suffix) | 19.5 | 0.294 | 0.3123 ± 0.0013 | 0.978 |
| ReSTIR BDPT (BDPT) | 37.9 | 0.055 | **0.0909 ± 0.0006** | 0.995 |
| Gradient-domain ReSTIR (Grad) | 41.1 | **0.024** | 0.2322 ± 0.0141 | 0.994 |
| ReSTIR PT Enhanced, independent reproduction (PT-E) | 9.44 | 0.272 | 0.4300 ± 0.0067 | 1.083 |

![Error and execution time of the methods for global illumination](docs/figures/cost.png)

The six reimplementations change one component each of a common basis, Gather (reservoir reuse by backward projection). Geometric means over all fourteen scenes:

| | Gather | MCMC | Hist | PG | SPMIS | CGNS | CV |
|---|---:|---:|---:|---:|---:|---:|---:|
| relMSE, static | 0.073 | 0.071 | **0.041** | 0.073 | 0.100 | 0.069 | 0.060 |
| relMSE, camera motion | 0.195 | 0.188 | **0.100** | 0.198 | 0.164 | 0.169 | 0.130 |
| Time (ms) | **7.04** | 8.07 | 9.49 | 8.93 | 9.33 | 7.78 | 9.23 |

**Main observations**

- Most methods that reuse complete paths reduce the error of path tracing by about one order of magnitude or more in single frames. At equal execution time, the advantage falls to factors between about two and four for the methods compared directly.
- The order of the methods changes under camera motion, and no method is superior in all experiments. ReSTIR PT has the lowest product of error and time.
- Denoising reduces the differences considerably, and a low error before denoising does not reliably predict a low error afterwards.
- When a light source moves, all methods with temporal reuse lag behind the scene.
- Several programs deviate systematically from the reference in individual scenes, and some diverge over long sequences.

![Frames at the end of a camera motion](docs/figures/motion.jpg)

*Frames at the end of a camera motion. The numbers are the relMSE of the complete image.*

![Frames before and after denoising](docs/figures/denoise.jpg)

*Frames at the end of a camera motion before and after denoising with OptiX and SVGF.*

These results characterize the evaluated programs, scenes and settings; they are not general statements on the published methods.

## Methods

The first column is the name used by the scripts.

| Script name | Method | Program | Commit |
|---|---|---|---|
| `PT_DI`, `PT` | Path tracing (direct, global) | [ReSTIR-PT-Enhanced](https://github.com/EvanLuo42/ReSTIR-PT-Enhanced), Falcor path tracer | `b6d30d9` |
| `RTXDI`, `RTXDIU` | [ReSTIR DI](https://doi.org/10.1145/3386569.3392481), biased and ray-traced weights | same, RTXDI library | `b6d30d9` |
| `PTE` | [ReSTIR PT Enhanced](https://doi.org/10.1145/3804494) | same; independent reproduction, not by the authors of the method | `b6d30d9` |
| `AREA` | [Area ReSTIR](https://doi.org/10.1145/3658210) | [Area-ReSTIR](https://github.com/guiqi134/Area-ReSTIR) | `c705a82` |
| `GI` | [ReSTIR GI](https://doi.org/10.1111/cgf.14378) | [ReSTIR-FG](https://github.com/TU-Clausthal-Rendering/ReSTIR-FG) | `ce992e8` |
| `FG` | [ReSTIR FG](https://doi.org/10.2312/SR.20241155) | [ReSTIR-FG](https://github.com/TU-Clausthal-Rendering/ReSTIR-FG) | `ce992e8` |
| `FGPLUS` | [Guided ReSTIR FG+](https://doi.org/10.2312/SR20261001) | [Guided-ReSTIR-FG-Plus](https://github.com/TU-Clausthal-Rendering/Guided-ReSTIR-FG-Plus) | `9fb64c3` |
| `GRPT` | [ReSTIR PT](https://doi.org/10.1145/3528223.3530158) | [gradient-restir](https://github.com/elite-sheep/gradient-restir) | `6eef167` |
| `GDPT` | [Gradient-domain ReSTIR](https://doi.org/10.1111/cgf.70328) | [gradient-restir](https://github.com/elite-sheep/gradient-restir) | `6eef167` |
| `AREAPT`, `GATHER` | [Area ReSTIR](https://doi.org/10.1145/3658210) for paths; nearest-pixel variant | [Reservoir-Splatting](https://github.com/Jebbly/Reservoir-Splatting) | `e71e900` |
| `SPLATB` | [Reservoir splatting](https://doi.org/10.1145/3721238.3730646) with backup | [Reservoir-Splatting](https://github.com/Jebbly/Reservoir-Splatting) | `e71e900` |
| `COND` | [Suffix (conditional) ReSTIR](https://doi.org/10.1145/3610548.3618245) | [conditional-restir-prototype](https://github.com/NVlabs/conditional-restir-prototype) | `2188c20` |
| `BDPT` | [ReSTIR BDPT](https://doi.org/10.1145/3744898) | [ReSTIR-BDPT](https://github.com/Shmaug/ReSTIR-BDPT) | `b4fc2c7` |
| `PSMS` (`tools/psms.py`) | [PSMS-ReSTIR](https://doi.org/10.1145/3757377.3763927) | [PSMS-ReSTIR](https://github.com/Utah-Graphics-Lab/PSMS-ReSTIR) | `b2c0d42` |
| `MCMC` | [MCMC mutations](https://doi.org/10.1145/3629166) | our implementation, [`ReservoirExt`](plugins/ReservoirExt) | – |
| `HIST` | [Histogram stratification](https://doi.org/10.1145/3721238.3730723) | our implementation | – |
| `PG` | [ReSTIR PG](https://doi.org/10.1145/3757377.3763813) | our implementation | – |
| `SPMIS` | [Stochastic pairwise MIS](https://doi.org/10.1111/cgf.70391) | our implementation | – |
| `CGNS` | [Compatibility-guided neighbor selection](https://doi.org/10.1145/3820024) | our implementation | – |
| `CV` | [ReSTCV](https://doi.org/10.1145/3799902.3811113) | our implementation | – |

Each program is a separate version of [Falcor](https://github.com/NVIDIAGameWorks/Falcor) (5.2 to 8.0) and is built separately. `tools/run.py` starts the right one for each method with identical scenes, resolution and path length. Seven submodules point to forks of the original repositories, which keep the tested commits available. The small changes that we needed are in [`patches`](patches); none alters an algorithm.

## Getting started

Requirements: Windows, Visual Studio 2022 with the C++ workload, a Windows SDK (we used 10.0.22621), Python 3, Git Bash, and a GPU with hardware ray tracing. The denoising study also needs the CUDA Toolkit. The nine builds and the scenes take a large amount of disk space; you can build only the programs that you need.

```bash
git clone --recursive https://github.com/jpaguerre/the-restir-codex.git
cd the-restir-codex
pip install -r requirements.txt

python tools/setup.py                        # copy the plugin and apply the patches
python tools/scenes.py                       # download and repair the scenes
bash tools/build_all.sh Reservoir-Splatting  # one program, or all without an argument
```

On Windows, a short path such as `C:\codex` and `git config --global core.longpaths true` avoid problems with long file names.

Render one method in one scene (the images are written to `results/test/kitchen`):

```bash
python tools/run.py scene=kitchen method=HIST mode=still warm=64 n=1
```

Run the experiments of the article. Finished runs are skipped, so the script can be interrupted and restarted:

```bash
bash tools/build_all.sh
cmd //c "tools\\denoise\\build.bat"      # denoisers, needed for the denoising study only
bash tools/experiments.sh                    # or a part: refs main conv studies psms evaluate denoise dynamic figures
```

Tables and figures are written to `output/`. Most tables can also be generated from the published values, without a GPU and without rendering:

```bash
cp -r published results
python tools/report.py && python tools/report2.py && python tools/revtab.py && python tools/dnfigs.py tab_dn tab_dyn
```

Remove `results/` before you run the experiments, because existing values are not computed again. Timings are meaningful only if nothing else uses the GPU.

| Folder | Content |
|---|---|
| `methods/` | the evaluated programs (submodules) |
| `plugins/` | our render pass |
| `patches/` | changes applied to the submodules by `tools/setup.py` |
| `tools/` | launcher, experiments, metrics, figures |
| `scenes/anim/` | scenes with moving light and objects |
| `published/` | measured values of the article, as JSON |

## Scenes

![The evaluated scenes](docs/figures/scenes.jpg)

The scenes are not redistributed here. `tools/scenes.py` downloads them from [Benedikt Bitterli's rendering resources](https://benedikt-bitterli.me/resources/) and, for the interior of the Amazon Lumberyard Bistro, from the release of [ReSTIR FG](https://github.com/TU-Clausthal-Rendering/ReSTIR-FG). It then corrects meshes that the importer would drop or shade incorrectly and removes three directional lights that most programs cannot sample. The caustics scenes are part of PSMS-ReSTIR. Each scene has its own licence and author, stated in its folder.

## Licences

Our own scripts, scene animations and measured values (`tools/`, `scenes/anim/`, `published/`) are released under the [BSD Zero Clause License](LICENSE): use, change, redistribute or sell them for any purpose, without conditions. A citation is appreciated but not required.

This does not cover material that belongs to others or derives from it:

- every submodule, and the corresponding file in `patches/`, keeps the licence of its authors; please read it before using the code. In particular, `conditional-restir` is limited to non-commercial use, and the licence file of `gradient-restir` places conditions on the publication of derived code;
- `plugins/ReservoirExt` is derived from Reservoir Splatting and Falcor and carries [their BSD-style licence](plugins/ReservoirExt/LICENSE.md), which permits any use if the notices are kept;
- the SVGF filter in `tools/denoise/dn.cu` is derived from Falcor and carries the notice at the top of that file;
- the figures in `docs/figures` belong to the article and are not covered by the licence above.

## Acknowledgements

We thank the authors of the evaluated methods for publishing their source code. If you find an error in the use of your method, please open an issue.
