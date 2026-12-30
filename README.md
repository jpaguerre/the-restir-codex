# The ReSTIR Codex

Code, configurations and measured results of the article

> **A survey and comparison of ReSTIR techniques for real-time rendering**<br>
> Jose Aguerre, jpaguerre@fing.edu.uy<br>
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

*Single frames of the kitchen scene with the execution time and the relative mean squared error (relMSE) of the complete image. PT, path tracing; GI, ReSTIR GI; PT-R, ReSTIR PT; Splat, reservoir splatting; BDPT, ReSTIR BDPT.*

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

## Other implementations

Implementations of ReSTIR in other languages, graphics APIs and engines, for reference. **They are not part of this study: we did not run or evaluate them**, and the variants are those stated by each project or visible in its source code (December 2026). DI, direct illumination; GI, ReSTIR GI; PT, ReSTIR PT (GRIS).

**Vulkan**

| Project | Variants | Remarks |
|---|---|---|
| [Lumen](https://github.com/yuphin/Lumen) | DI, GI, PT | GLSL; framework for bidirectional techniques |
| [Tauray](https://github.com/vga-group/tauray) | DI, PT | GLSL |
| [RTXDI](https://github.com/NVIDIA-RTX/RTXDI) | DI, GI, PT | NVIDIA's library; HLSL, Vulkan or Direct3D 12 |
| [kajiya](https://github.com/EmbarkStudios/kajiya) | GI | Rust and HLSL |
| [Vulkan-ReSTIR-PT](https://github.com/HummaWhite/Vulkan-ReSTIR-PT) | GI, PT | |
| [ReSTIR-Vulkan](https://github.com/lukedan/ReSTIR-Vulkan) | DI | GLSL |
| [Vulkan-ReSTIR-nvvk](https://github.com/NicholasMoon/Vulkan-ReSTIR-nvvk) | DI | GLSL |
| [Volume-ReSTIR-Vulkan](https://github.com/TheSmokeyGuys/Volume-ReSTIR-Vulkan) | volumes | GLSL |
| [ReSTIR-SSS](https://github.com/MircoWerner/ReSTIR-SSS) | subsurface scattering | code of the publication |
| [merian-quake](https://github.com/LDAP/merian-quake) | DI | GLSL; Quake |
| [ReSTIR (efeklisov)](https://github.com/efeklisov/ReSTIR) | DI | Linux |
| [prosper](https://github.com/sndels/prosper) | DI | GLSL |
| [SpartanEngine](https://github.com/PanosK92/SpartanEngine) | PT | HLSL; game engine, Vulkan or Direct3D 12 |
| [RayTracedGL1](https://github.com/sultim-t/RayTracedGL1) | DI, GI | library for porting games to path tracing |
| [RTX Remix](https://github.com/NVIDIAGameWorks/dxvk-remix) | DI, GI | Slang; remastering of older games |
| [Granite](https://github.com/Themaister/Granite) | lights and environment | GLSL |
| [Mastering Graphics Programming with Vulkan](https://github.com/PacktPublishing/Mastering-Graphics-Programming-With-Vulkan-2nd-Edition) | GI | GLSL; code of the book |

**WebGPU (WGSL)**

| Project | Variants | Remarks |
|---|---|---|
| [RestirPT-WebGPU](https://github.com/vork/RestirPT-WebGPU) | PT, PT Enhanced | TypeScript |
| [C2-Renderer](https://github.com/Domenicobrz/C2-Renderer) | PT | TypeScript |
| [pmndrs/pathtracer](https://github.com/pmndrs/pathtracer) | DI, GI (experimental) | TypeScript; three.js ecosystem |
| [web-gi](https://github.com/nemolize/web-gi) | DI, GI | TypeScript |
| [webgl-pathtracer](https://github.com/txst54/webgl-pathtracer) | GI | runs on WebGPU despite its name |
| [Bevy Solari](https://github.com/bevyengine/bevy/tree/main/crates/bevy_solari) | DI, GI | Rust; part of the Bevy engine |
| [strolle](https://github.com/Patryk27/strolle) | DI, GI | Rust |
| [bevy-hikari](https://github.com/cryscan/bevy-hikari) | temporal and spatial reuse | Rust |
| [wgpu-pathtracer](https://github.com/gamingdoom/wgpu-pathtracer) | DI | Rust |
| [blade](https://github.com/kvark/blade) | reservoir reuse | Rust |

**WebGL 2 and OpenGL (GLSL)**

| Project | Variants | Remarks |
|---|---|---|
| [three-realtime-rt](https://github.com/GoldwinXS/three-realtime-rt) | DI, GI (experimental) | WebGL 2; three.js |
| [raytracer-0](https://github.com/Mourtz/raytracer-0) | ReSTIR option | WebGL 2 |
| [Diffuse ReSTIR GI](https://www.shadertoy.com/view/Dll3zs) | GI | WebGL; Shadertoy |
| [RoyalGL](https://github.com/ML200/RoyalGL) | caustics | OpenGL compute shaders |
| [Alpha Piscium](https://github.com/Luna5ama/Alpha-Piscium) | screen-space GI | Minecraft shader pack |
| [photonPT](https://github.com/Ultra119/photonPT) | DI, GI | Minecraft shader pack |

**Direct3D 12 (HLSL)**

| Project | Variants | Remarks |
|---|---|---|
| [ZetaRay](https://github.com/alipbcs/ZetaRay) | DI, GI, PT | |
| [RTXPT](https://github.com/NVIDIA-RTX/RTXPT) | DI, GI | NVIDIA's path tracing sample |
| [Adria](https://github.com/mateeeeeee/Adria) | DI, GI (in progress) | |
| [Capsaicin](https://github.com/GPUOpen-LibrariesAndSDKs/Capsaicin) | world-space ReSTIR | AMD |
| [ReSTIR (tatran5)](https://github.com/tatran5/Reservoir-Spatio-Temporal-Importance-Resampling-ReSTIR) | DI | DirectX Raytracing |

**HIP, CUDA, Metal, Python and CPU**

| Project | Variants | Platform |
|---|---|---|
| [HIPRT-Path-Tracer](https://github.com/TomClabault/HIPRT-Path-Tracer) | PT, PT Enhanced, path guiding | HIP; AMD and NVIDIA |
| [ReSTIR-OptiX](https://github.com/PepcyCh/ReSTIR-OptiX) | DI | OptiX |
| [CUDA ReSTIR](https://github.com/HummaWhite/ReSTIR) | DI | CUDA |
| [Metal-PathTracer-arm64](https://github.com/dariopagliaricci/Metal-PathTracer-arm64) | DI, GI (prototype) | Metal |
| [metal-vibe-tracer](https://github.com/gabinfor/metal-vibe-tracer) | DI, GI, PT | Metal, Swift |
| [restirgi](https://github.com/DoeringChristian/restirgi) | GI (incomplete) | Python, Mitsuba 3 |
| [toy-restir](https://github.com/shader-slang/slangpy-samples/tree/main/examples/toy-restir) | teaching example | Python, SlangPy |
| [Lumen-ReSTIR-Prototype](https://github.com/LumenPT/Lumen-ReSTIR-Prototype) | prototype | C++, CPU |

**Engines and applications**

| Project | Variants | Platform |
|---|---|---|
| [TrueTrace](https://github.com/Pjbomb2/TrueTrace-Unity-Pathtracer) | GI | Unity; no ray tracing hardware required |
| [IllusionRP](https://github.com/AkiKurisu/IllusionRP) | GI | Unity, based on RTXDI |
| [Surface Cache GI](https://ben3d.ca/blog/how-unity-surface-cache-gi-works) | GI | Unity URP (description) |
| [Cycles pull request](https://projects.blender.org/blender/blender/pulls/164970) | DI | Blender; work in progress |
| [Garden Engine](https://github.com/G-A-R-D-E-N/godot) | PT | fork of Godot |

The list is certainly incomplete. Please open an issue to add an implementation or to correct an entry.
